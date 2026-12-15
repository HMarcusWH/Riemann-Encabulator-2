"""Exercise incomplete jobs, wrong proof policy, altered inputs and mixed candidate receipts."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import replay_integration as r


class Integration(unittest.TestCase):
    def setUp(self):
        self.identity = ('a' * 40, 'b' * 40, '123', '1', 'c' * 40)
        installed = r.read(r.QA / 'filter/receipts.json')
        installed.update(nativeSha256='1'*64, wasiSha256='2'*64, wheelSha256='3'*64, archiveSha256=None)
        detail = {'delivery': installed, 'spectral': r.SPECTRAL}
        self.rows = [r.lane(s, h, deepcopy(detail.get(s, {})), *self.identity) for s, h in r.LANES]

    def test_inventory(self):
        self.assertEqual(len(r.registry()), 41)
        self.assertEqual(len(r.obstructions()), 22)
        self.assertEqual(sorted(r.registry()), sorted(i for s in r.SHARDS for i in r.required(s)))
        r.check_lanes(self.rows, *self.identity)

    def test_host_or_required_row_absent(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1], self.rows[:-1] + self.rows[:1]):
            with self.assertRaises(ValueError):
                r.check_lanes(rows, *self.identity)
        for row in self.rows:
            for field in ('shard', 'tree', 'candidate', 'manifest', 'head', 'host', 'run', 'attempt', 'status'):
                with patch.dict(row, {field: 'skipped'}), self.assertRaises(ValueError):
                    r.check_lanes(self.rows, *self.identity)
            cases = row['cases']
            for change in (cases[:-1], cases+cases, cases + [dict(id='GHOST', status='passed')]):
                with patch.dict(row, cases=change), self.assertRaises(ValueError):
                    r.check_lanes(self.rows, *self.identity)
            with patch.dict(cases[0], status='open'), self.assertRaises(ValueError):
                r.check_lanes(self.rows, *self.identity)

    def test_changed_evidence(self):
        item = next(row['detail'] for row in self.rows if row['shard'] == 'delivery')
        for field in ('registrySha256', 'policySha256', 'verifierSourceSha256', 'receiptSha256',
                      'defaultRefusals', 'corruptionsRejected', 'workLimitsChecked', 'wheelSha256'):
            with patch.dict(item, {field: 'wrong'}), self.assertRaises(ValueError):
                r.check_delivery(item)
        for field in ('goalSha256', 'proofSha256', 'rows', 'work'):
            with patch.dict(item['records'][0], {field: 'wrong'}), self.assertRaises(ValueError):
                r.check_delivery(item)
        with patch.dict(item, discovered=item['discovered'][:-1]), self.assertRaises(ValueError):
            r.check_delivery(item)

    def test_panel_report_binds_each_fresh_proof(self):
        from research import panel_replay
        import tempfile
        item = next(row["detail"] for row in self.rows if row["shard"] == "delivery")
        item["archiveSha256"] = "0"*64
        with self.assertRaises(ValueError):
            r.check_delivery(item, item["archiveSha256"])
        with tempfile.TemporaryDirectory() as work:
            folder = r.Path(work)
            cases, records = [], []
            for h in range(63):
                goal = dict(type="positiveRealFilterOptimum", value="1", problemSha256="c"*64)
                case = dict(height=h, ratio="9/8", exact=True, proofSha256="a"*64,
                            problemSha256=goal["problemSha256"], value="1")
                path = folder / f"9-8-{h}" / "goal.json"
                r.write(path, goal)
                cases.append(case)
                records.append(dict(id=f"panel-9-8-{h}", goalSha256=r.digest(path), proofSha256="a"*64))
            r.write(folder / "filter-panels.json", dict(scales=cases))
            item["panelReplay"] = panel_replay.bind_report(folder, records)
            r.check_delivery(item, item["archiveSha256"])
            with patch.dict(item["panelReplay"], count=62), self.assertRaises(ValueError):
                r.check_delivery(item, item["archiveSha256"])
            for edit in (dict(id=records[0]["id"]), dict(proofSha256="b"*64), dict(goalSha256="b"*64)):
                with patch.dict(records[1], edit), self.assertRaises(ValueError):
                    panel_replay.bind_report(folder, records)

    def test_flat_theorem_follows_exact_replay(self):
        exporter = r.V / 'formal/fixture_controls.mjs'
        fixture = r.QA / 'filter/multitie'
        with r.tempfile.TemporaryDirectory() as name:
            root = r.Path(name)
            r.execute('node', exporter, fixture, root, '--filter-only')
            binding, = r.read(root / 'portable-checker-bindings.json')
            self.assertEqual(binding['rule'], 'positiveRealFilterOptimum/flat')
            self.assertEqual(binding['proofSha256'], r.hashlib.sha256((fixture / 'proof.json').read_bytes()).hexdigest())
            self.assertEqual(binding['goalSha256'], r.hashlib.sha256((fixture / 'goal.json').read_bytes()).hexdigest())

            # A valid Toeplitz lower bound can fail the stronger flat condition.
            # A changed target must also be rejected before Lean output is written.
            sub = root / 'nonflat'
            sub.mkdir()
            source = r.QA / 'filter/tie.json'
            evidence = sub / 'strategy.json'
            found = r.last(*r.PY, r.D / 'strategy_cli.py', source, '--write-evidence', evidence)
            r.last(*r.PY, r.D / 'strategy_check.py', source, evidence, '--export-filter', sub / 'proof.json')
            for value, reason in [('1', b'nonzero moment'), ('2', b'positive-real-flat')]:
                goal = sub / 'goal.json'
                goal.write_bytes(r.wire(dict(found['result'], value=value)))
                proc = r.subprocess.run(['node', exporter, sub, sub, '--filter-only'], capture_output=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(reason, proc.stderr)
                self.assertFalse((sub / 'PortableFixtureControls.lean').exists())

    def test_preview_cannot_release(self):
        c, t, run, attempt, h = self.identity
        preview = r.reconcile(self.rows, c, t, None, run, attempt, h)
        self.assertEqual(preview['status'], 'preview')
        with self.assertRaises(ValueError):
            r.validate_candidate(preview, c, t, None, run, attempt)

    def test_unknown_or_open_cannot_pass(self):
        with self.assertRaises(ValueError):
            r.unique([('status', 'open'), ('status', 'verified')])
        with r.tempfile.TemporaryDirectory() as work:
            with patch.object(r, 'last', return_value={'status': 'open'}), self.assertRaises(ValueError):
                r.smoke(r.Path(work))

    def test_required_jobs(self):
        workflow = (r.ROOT / '.github/workflows/research-integration.yml').read_text(encoding='utf8')
        for s, h in r.LANES:
            self.assertEqual(workflow.count(f'{{shard: {s}, host: {h}}}'), 1)
        self.assertNotIn('paths:', workflow)
        self.assertIn('if: always()', workflow)
        self.assertIn('needs.replay.result', workflow)
        self.assertIn('Verify staged research candidate', workflow)
        self.assertIn('github.event.pull_request.head.sha', workflow)


if __name__ == '__main__':
    unittest.main()
