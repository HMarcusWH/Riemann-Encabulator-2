"""Exercise incomplete jobs, wrong proof policy, altered inputs and mixed candidate receipts."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import replay_integration as r


class Integration(unittest.TestCase):
    def setUp(self):
        self.identity = ('a' * 40, 'b' * 40, '123', '1', 'c' * 40)
        installed = r.read(r.FILTER_RECEIPTS)
        installed.update(nativeSha256='1'*64, wasiSha256='2'*64, wheelSha256='3'*64, archiveSha256=None)
        detail = {'delivery': installed, 'spectral': r.SPECTRAL}
        self.rows = [r.lane(s, h, deepcopy(detail.get(s, {})), *self.identity) for s, h in r.LANES]

    def test_inventory(self):
        self.assertEqual(len(r.registry()), 41)
        self.assertEqual(len(r.obstructions()), 22)
        self.assertEqual(sorted(r.registry()), sorted(i for s in r.SHARDS for i in r.required(s)))
        r.check_lanes(self.rows, *self.identity)

    def test_delivery_receipts_match_verifier_checkout(self):
        from check_python_proof_sdk import verifier_source_digest

        # Cargo.lock is part of the verifier identity, even for a version-only change.
        pins = r.read(r.FILTER_RECEIPTS)
        self.assertEqual(pins['verifierSourceSha256'],
                         verifier_source_digest(r.ROOT / 'companions/proof-verifier'),
                         'Rebuild and review the filter receipts with the delivery replay')

    def test_archive_survives_candidate_replay(self):
        old = r.read(r.QA / 'filter/receipts.json')
        from release_identity import release_label
        prior = release_label(r.read(r.ROOT / 'qa/calculus/versions.json')['previous']['rust'])
        previous = r.read(r.QA / f'filter/{prior}-receipts.json')
        current = r.read(r.FILTER_RECEIPTS)
        self.assertNotEqual(old['verifierSourceSha256'], current['verifierSourceSha256'])
        self.assertNotEqual(previous['verifierSourceSha256'], current['verifierSourceSha256'])
        for before, after in zip(previous['records'], current['records'], strict=True):
            self.assertNotEqual(before['receiptSha256'], after['receiptSha256'])
        for record in (old, previous, current):
            for key in ('verifierSourceSha256', 'receiptSha256'):
                record.pop(key)
            for row in record['records']:
                row.pop('receiptSha256')
        self.assertEqual(old, current)
        self.assertEqual(previous, current)

    def test_host_or_required_row_absent(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1], self.rows[:-1] + self.rows[:1]):
            with self.assertRaises(ValueError):
                r.check_lanes(rows, *self.identity)
        for row in self.rows:
            for field in ('shard', 'tree', 'candidate', 'manifest', 'head', 'host', 'machine', 'run', 'attempt', 'status'):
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

    def test_research_toolchain_isolation(self):
        workflow = (r.ROOT / '.github/workflows/research-integration.yml').read_text(encoding='utf8')
        # Both Linux Rust jobs must use one job-local toolchain through the replay step.
        install = workflow.index('rustup toolchain install')
        self.assertEqual(workflow.count('rustup toolchain install'), 1)
        self.assertIn("matrix.shard == 'finite' || matrix.shard == 'delivery'", workflow[:install])
        self.assertIn('RUSTUP_HOME=$(mktemp -d "$RUNNER_TEMP/', workflow[:install])
        self.assertIn('export RUSTUP_HOME RUSTUP_TOOLCHAIN=1.100.1', workflow[:install])
        self.assertIn('--target wasm32-wasip1', workflow[:install])
        handoff = workflow[install:workflow.index('python -B verification/replay_integration.py')]
        self.assertIn('"$RUSTUP_HOME" "$RUSTUP_TOOLCHAIN" >> "$GITHUB_ENV"', handoff)

    def test_release_source_measurements(self):
        from statistics import median
        from compare_core import summarize
        from compare_optional_profiles import COMMON

        data = r.V / 'measurements/alpha4'
        guide = (r.ROOT / 'docs/PERFORMANCE.md').read_text(encoding='utf-8')
        for suite, size in (('core', 19), ('profiles', 29)):
            with self.subTest(suite=suite):
                filename = f'release-{suite}.json'
                report = r.read(data / filename)
                self.assertEqual(report['commits'], dict(base=r.BASE,
                                 candidate='ee5697a31f7c092d1f74b5f285c9b5ca94e1f4b2'))
                self.assertEqual(report['trees']['candidate'], 'c9592a5ec516a79991d614bf16a98f5b45e3f6f8')
                self.assertEqual(report['first_in_pair'], ['base', 'candidate'] * 8)
                pairs, counts = report['rounds_ns'], report['calls_per_sample']
                self.assertEqual((len(pairs), len(counts)), (16, size))
                if suite == 'profiles':
                    self.assertEqual(counts, COMMON)
                for pair in pairs:
                    self.assertEqual(set(pair), {'base', 'candidate'})
                    for sample in pair.values():
                        self.assertEqual(sample.keys(), counts.keys())
                        self.assertTrue(all(times and min(times) > 0 for times in sample.values()))
                rows = summarize(pairs, counts)
                self.assertEqual(rows, report['summary'])
                change = median(row['paired_change_pct'] for row in rows.values())
                percent = f'{change:+.2f}%'.replace('-', '−')
                line, = (line for line in guide.splitlines() if filename in line)
                self.assertIn(f'| {size} | 16 | {percent} |', line)

    def test_paired_measurements(self):
        from statistics import median
        from compare_core import summarize
        from compare_optional_profiles import COMMON

        data = r.V / 'measurements/alpha4'
        core, profiles, node, heldout = (r.read(data / f'{name}.json')
                                         for name in ('core', 'profiles', 'node', 'heldout'))
        for report in (core, profiles, node, heldout):
            self.assertEqual(report['commits'], dict(base=r.BASE,
                             candidate='f1463d7705ccd203c37406f1ebaa0f3daf965646'))
        self.assertEqual(heldout['reports']['alpha3'], heldout['reports']['alpha4'])
        self.assertEqual(profiles['calls_per_sample'], COMMON)
        self.assertEqual(len(core['summary']), 19)
        for report in (core, profiles):
            counts = report['calls_per_sample']
            self.assertEqual(report['first_in_pair'], ['base', 'candidate'] * 8)
            self.assertEqual(len(report['rounds_ns']), 16)
            for pair in report['rounds_ns']:
                for rows in pair.values():
                    self.assertEqual(rows.keys(), counts.keys())
                    self.assertTrue(all(t > 0 for times in rows.values() for t in times))
            self.assertEqual(summarize(report['rounds_ns'], counts), report['summary'])
        self.assertEqual(len({(v['fixture'], v['stage']) for v in node['results']}), 12)
        for row in node['results']:
            for side in ('baseline', 'current'):
                times = row['samplesMs'][side]
                self.assertEqual(len(times), 9)
                self.assertEqual(median(times), row['medianMs'][side])


if __name__ == '__main__':
    unittest.main()
