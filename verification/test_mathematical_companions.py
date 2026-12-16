"""Regression controls for the twelve-package consumer and its study inputs."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import replay_mathematical_companions as math
import replay_profile_packages as packages


class MathematicalCompanions(unittest.TestCase):
    def test_candidate_rejects_research_manifests_and_missing_companions(self):
        for path in math.COMPANIONS:
            for replacement in (None, "research/accumulation/engine/Cargo.toml"):
                with self.subTest(path=path, replacement=replacement), tempfile.TemporaryDirectory() as work:
                    release = json.loads(packages.RELEASE.read_bytes())
                    rows = release["packages"]
                    row, = [r for r in rows if packages.ROOT / r["manifest"] == path]
                    if replacement is None:
                        rows.remove(row)
                    else:
                        row["manifest"] = replacement
                    edited = Path(work) / "manifest.json"
                    edited.write_text(json.dumps(release), encoding="utf-8")
                    with patch.object(packages, "RELEASE", edited), self.assertRaisesRegex(ValueError, "missing"):
                        packages.release_members()

    def test_guide_and_archive_consumer(self):
        version, _ = packages.release_members()
        self.assertIn("verify_minimal", math.guide_source(version))
        source = math.consumer_source()
        self.assertIn(b"mathematical_consumer::replay();", source)
        self.assertIn(b"synthetic_integer_checks();", source)
        self.assertEqual(source.count(b"Case::new("), 3)
        for _, identifier in math.CASES:
            self.assertIn(identifier.encode(), source)
        for suffix in math.COMPANIONS.values():
            self.assertIn(b"riemann_encabulator_" + suffix.encode(), source)

    def test_ratio_bank_is_bound_to_the_packaged_probe(self):
        self.assertIn(b"const RATIO_INPUTS:", math.consumer_source())
        self.assertNotIn(b"const RATIO_INPUTS:", math.consumer_source(standalone=True))
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "changed.gz"
            path.write_bytes(math.RATIO_BANK.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError, "ratio benchmark drift"):
                math.ratio_source(path)

    def test_bank_identity(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder / "data").mkdir()
            (folder / "BANK.sha256").write_bytes((math.BANK / "BANK.sha256").read_bytes())
            (folder / "data/07.json").write_text("[]", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "research bank drift"):
                math.load_cases(folder, "07.json")

    def test_only_exact_integer_vectors_can_enter_probe(self):
        for row in ([True], ["1"], [1.0], [1, 2], [], [2**127], [-(2**127) - 1]):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "vector"):
                math.vector(row, 1)
        self.assertEqual(math.vector([-2**127, 2**127 - 1], 2), f"vec![{-2**127},{2**127 - 1}]")


if __name__ == "__main__":
    unittest.main()
