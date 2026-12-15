"""Bind each formal filter theorem to an admitted packet and reject changed evidence."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
FILTERS = HERE / 'filters'


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, sort_keys=True, indent=2) + '\n').encode())


class FormalFilters(unittest.TestCase):
    def generate(self, mode, src, out, *, accepted):
        out.mkdir()
        proc = subprocess.run(['node', HERE / 'fixture_controls.mjs', src, out, f'--{mode}-only'],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        source = out / 'PortableFixtureControls.lean'
        index = out / 'portable-checker-bindings.json'
        if not accepted:
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(source.exists() or index.exists())
            return
        self.assertEqual(proc.returncode, 0, proc.stdout.decode(errors='replace'))
        binding, = load(index)
        self.assertEqual(binding['proofSha256'], digest(src / 'proof.json'))
        self.assertEqual(binding['goalSha256'], digest(src / 'goal.json'))
        self.assertEqual(binding['id'], 'positive-real-' + mode)
        if mode == 'contacts':
            self.assertEqual(binding['contactsSha256'], digest(src / 'contacts.json'))
        if mode == 'toeplitz':
            self.assertRegex(binding['factorSha256'], '^[0-9a-f]{64}$')
        emitted = source.read_text(encoding='utf8')
        self.assertIn(binding['theorem'], emitted)
        self.assertIn('decide +kernel', emitted)

    def test_bindings(self):
        for mode in ('contacts', 'bounds', 'toeplitz'):
            with self.subTest(mode), TemporaryDirectory() as work:
                source = FILTERS / mode
                root = Path(work)
                self.generate(mode, source, root / 'valid', accepted=True)
                bad = root / 'changed'
                shutil.copytree(source, bad)
                path = bad / 'goal.json'
                goal = load(path)
                goal['upper' if mode == 'bounds' else 'value'] = '3'
                write(path, goal)
                self.generate(mode, bad, root / 'wrong-goal', accepted=False)

    def test_contacts_refine_the_original_box(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            src = root / 'source'
            shutil.copytree(FILTERS / 'contacts', src)
            path = src / 'contacts.json'
            original = path.read_bytes()
            for field in ('box', 'contacts', 'sign', 'value'):
                rows = json.loads(original)
                if field in ('box', 'contacts'):
                    rows[0][field][0][1] = '1/2'
                else:
                    rows[0][field] = '1' if field == 'sign' else '0'
                write(path, rows)
                self.generate('contacts', src, root / field, accepted=False)

    def test_chunked_contacts(self):
        # Put the two original rows at opposite ends of an unbalanced tree.
        with TemporaryDirectory() as work:
            root = Path(work)
            src, out = root / 'packet', root / 'out'
            shutil.copytree(FILTERS / 'contacts', src)
            packet = load(src / 'proof.json')
            contacts = load(src / 'contacts.json')
            matrix, optimum = (step['witness'] for step in packet['steps'])
            matrix['rows'] = 33
            matrix['rowMajor'][2:2] = ['0'] * 62
            contacts[0]['box'][0][0] = optimum['lower'][0]['box'][0][0] = 32
            write(root / 'problem.json', matrix)
            packet['statement']['problemSha256'] = digest(root / 'problem.json')
            write(src / 'goal.json', packet['statement'])
            write(src / 'proof.json', packet)
            write(src / 'contacts.json', contacts)
            out.mkdir()
            cmd = ['node', HERE / 'contact_chunks.mjs', src, out]
            subprocess.run(cmd, check=True)
            binding = load(out / 'contact-chunks.json')
            for field in ('proof', 'goal', 'contacts'):
                self.assertEqual(binding[field + 'Sha256'], digest(src / (field + '.json')))
            emitted = out / 'ContactChunks.lean'
            self.assertEqual(binding['sourceSha256'], digest(emitted))
            self.assertEqual(binding['blocks'], 3)
            code = emitted.read_text(encoding='utf8')
            self.assertEqual(code.count('block_sound '), 3)
            self.assertEqual(code.count('joinBlocks_sound '), 2)
            self.assertIn('closeContacts_sound ', code)
            contacts[0]['box'][0][0] = 31
            write(src / 'contacts.json', contacts)
            bad = root / 'rejected'
            bad.mkdir()
            self.assertNotEqual(subprocess.run(cmd[:-1] + [bad], capture_output=True).returncode, 0)
            self.assertFalse(any(bad.iterdir()))

    def test_bernstein_identity_and_coverage(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            src = root / 'source'
            shutil.copytree(FILTERS / 'bounds', src)
            path = src / 'proof.json'
            original = path.read_bytes()
            for field, value in [('residual', ['2', '0']), ('tree', '10'), ('square', ['0'])]:
                proof = json.loads(original)
                proof['steps'][1]['witness']['boundary'][field] = value
                write(path, proof)
                self.generate('bounds', src, root / field, accepted=False)


if __name__ == '__main__':
    unittest.main()
