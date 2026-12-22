"""The positive replay gate must reject incomplete work and oracle rejections."""

from pathlib import Path
import tempfile
import unittest

from replay_portable_instances import INSTANCE_IDS, WIDE, check_results, stage


class PortableReplay(unittest.TestCase):
    def test_inventory_and_missing_pair(self):
        self.assertEqual(len(INSTANCE_IDS), 14)
        self.assertEqual(set(WIDE), {"linear-inconsistency-wide"})
        self.assertTrue(all(policy.is_file() for policy in WIDE.values()))
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            fixtures = root / "instances"
            fixtures.mkdir()
            for name in INSTANCE_IDS | set(WIDE):
                case = fixtures / name
                case.mkdir()
                (case / "goal.json").write_text(name, encoding="utf-8")
                (case / "proof.json").touch()
            # Version 2 instances are replayed separately under their policy, not in the batch.
            self.assertEqual(stage(fixtures, root), [name.encode() for name in sorted(INSTANCE_IDS)])
            (fixtures / "linear-inconsistency-wide").rename(root / "wide")
            with self.assertRaises(ValueError):
                stage(fixtures, root)
            (root / "wide").rename(fixtures / "linear-inconsistency-wide")
            (fixtures / "signed-gram/proof.json").unlink()
            with self.assertRaises(FileNotFoundError):
                stage(fixtures, root)
            (fixtures / "signed-gram").rename(fixtures / "other")
            with self.assertRaises(ValueError):
                stage(fixtures, root)

    def test_failed_or_changed_result(self):
        results = sorted(INSTANCE_IDS)
        expected = [name.encode() for name in results]
        check_results(results, expected)
        for altered in (results[:-1], [None, *results[1:]], [results[0] + "\n", *results[1:]]):
            with self.assertRaises(ValueError):
                check_results(altered, expected)


if __name__ == "__main__":
    unittest.main()
