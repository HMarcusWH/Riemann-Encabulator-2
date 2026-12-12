import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from reconcile_profile_packages import check_host, digest, release_members
import replay_profile_packages as packages


class ArchiveInventoryTests(unittest.TestCase):
    def test_release_manifest_cannot_change_embedded_coverage(self):
        baseline = packages.RELEASE.read_bytes()
        for manifest in ("Cargo.toml", "companions/analytic-core/Cargo.toml"):
            with self.subTest(manifest=manifest), tempfile.TemporaryDirectory() as temp:
                release = json.loads(baseline)
                [row] = [row for row in release["packages"] if row["manifest"] == manifest]
                row["embedded"] = not row["embedded"]
                edited = Path(temp) / "manifest.json"
                edited.write_text(json.dumps(release), encoding="utf-8")
                with patch.object(packages, "RELEASE", edited):
                    with self.assertRaisesRegex(ValueError, "embedded portability coverage differs"):
                        release_members()

    def test_missing_and_unexpected_candidate_archives(self):
        version, release = release_members()
        names = {f"{name}-{version}.crate" for _, name, _ in release}
        self.assertEqual(len(names), 9)
        analytic = f"riemann-encabulator-2-analytic-core-{version}.crate"
        self.assertIn(analytic, names)
        checkout = "1" * 40
        probe = "2" * 64
        for archives in (names - {analytic}, names | {"unexpected.crate"}):
            with self.subTest(archives=archives), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                lock = root / "consumer.Cargo.lock"
                lock.touch()
                (root / "footprint.json").touch()
                (root / "replay.json").write_text(json.dumps({
                    "format": "encabulator-profile-package-replay-v1", "status": "technical-preview",
                    "commit": checkout, "consumerSourceSha256": probe, "consumerLockSha256": digest(lock),
                }), encoding="utf-8")
                for archive in archives:
                    (root / archive).touch()
                with self.assertRaisesRegex(ValueError, "wrong host artifact members"):
                    check_host(root, "ubuntu-latest", checkout, probe, names)


if __name__ == "__main__":
    unittest.main()
