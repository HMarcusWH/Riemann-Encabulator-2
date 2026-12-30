from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from reconcile_profile_packages import HOSTS, check_host, digest, reconcile, release_members
import replay_profile_packages as packages


def synthetic_log():
    lines = ["    Finished compilation"]
    for bits, calls in ((16, 196), (24, 3592), (32, 53188), (64, 4096),
                        (128, 4096), (256, 4096), (512, 4096)):
        disposition = "VERIFIED_TOY_FACTOR" if bits < 64 else "OPEN_BUDGET_EXHAUSTED"
        half = 1 << (bits - 1)
        lines.extend([
            f"SYNTHETIC_BOUNDARY bits={bits} exact_limit=PASS one_bit_over=PASS signed=PASS "
            "work_limit=PASS failed_charge=PASS invalid_input=PASS",
            f"SYNTHETIC_ARITHMETIC bits={bits} min={1 - 2*half} quotient={-half} remainder=1 "
            f"exact={1 - half} fraction={1 - half}/3 zero=0/1 signed_over=Capacity underflow=Capacity "
            "zero_denominator=DivisionByZero oversized_ratio=Capacity refused=WorkLimitExceeded",
            f"SYNTHETIC_INTEGER bits={bits} shared_factor=VERIFIED coprime_control=PASS capacity_control=PASS "
            f"gcd_wall_ns=0 baseline={disposition} baseline_calls={calls} baseline_wall_ns=91",
        ])
    return "\n".join(lines) + "\n"


class SyntheticReceiptTests(unittest.TestCase):
    def test_exact_widths_and_typed_calls_without_clock_values(self):
        log = synthetic_log()
        rows = packages.synthetic_rows(log)
        self.assertEqual([r["bits"] for r in rows], [16, 24, 32, 64, 128, 256, 512])
        self.assertEqual([r["integer"]["baseline_calls"] for r in rows], [196, 3592, 53188] + [4096] * 4)
        self.assertEqual(rows[3]["integer"]["baseline"], "OPEN_BUDGET_EXHAUSTED")
        self.assertEqual(rows[6]["boundary"]["failed_charge"], "PASS")
        self.assertEqual(rows[0]["arithmetic"]["fraction"], "-32767/3")
        self.assertEqual(rows[6]["arithmetic"]["min"], str(1 - 2**512))
        self.assertNotIn("wall_ns", json.dumps(rows))
        changed = log.replace("ns=0", "ns=12").replace("ns=91", "ns=123").replace("\n", "\r\n")
        self.assertEqual(packages.synthetic_rows(changed), rows)

    def test_incomplete_or_inconsistent_stderr_is_rejected(self):
        log = synthetic_log()
        for before, after in [
            (log.splitlines()[1], ""), ("bits=16", "bits=24"), ("bits=16", "bits=016"),
            ("SYNTHETIC_BOUNDARY", "SYNTHETIC_INTEGER"), ("signed=PASS", "signed=FAIL"),
            ("work_limit=PASS", "work_limit=PASS work_limit=PASS"), ("one_bit_over", "unknown"),
            ("quotient=-32768", "quotient=-32767"), ("remainder=1", "remainder=-1"),
            ("exact=-32767", "exact=32767"), ("fraction=-32767/3", "fraction=65534/-6"),
            ("zero=0/1", "zero=0/2"), ("zero_denominator=DivisionByZero", "zero_denominator=Capacity"),
            ("refused=WorkLimitExceeded", "refused=Capacity"), ("signed_over=Capacity", "signed_over=PASS"),
            ("shared_factor=VERIFIED", "shared_factor=PASS"), ("baseline_calls=4096", "baseline_calls=4095"),
            ("OPEN_BUDGET_EXHAUSTED", "VERIFIED_TOY_FACTOR"), ("gcd_wall_ns=0", "gcd_wall_ns=-1"),
            ("baseline_wall_ns=91", "extra=91"), ("Finished compilation", "SYNTHETIC_EXTRA"),
        ]:
            with self.subTest(before=before, after=after), self.assertRaises(ValueError):
                packages.synthetic_rows(log.replace(before, after, 1))

    def test_receipt_identity_includes_all_widths_in_execution_order(self):
        lines = synthetic_log().splitlines()[1:]
        for bad in (lines[3:], lines[:3] + lines, lines[:3] + lines[:3] + lines[6:],
                    lines[3:6] + lines[:3] + lines[6:], [lines[1], lines[0], *lines[2:]]):
            with self.assertRaises(ValueError):
                packages.synthetic_rows("\n".join(bad))

    def test_consumer_preserves_stderr_and_enforces_exit_and_stdout(self):
        log = synthetic_log()
        success = "staged profile and analytic consumers passed\n"
        for code, stdout, error in [(0, success, None), (0, "", ValueError), (1, success, subprocess.CalledProcessError)]:
            result = subprocess.CompletedProcess(["cargo"], code, stdout, log)
            captured = StringIO()
            with patch.object(packages.subprocess, "run", return_value=result), redirect_stderr(captured):
                if error:
                    with self.assertRaises(error):
                        packages.run_consumer(Path.cwd(), {}, packages.MSRV, [])
                else:
                    rows, _ = packages.run_consumer(Path.cwd(), {}, packages.MSRV, [])
                    self.assertEqual(rows, packages.synthetic_rows(log))
            self.assertEqual(captured.getvalue(), log)

    def test_host_comparison_requires_both_builds_and_typed_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            lock = root / "consumer.Cargo.lock"
            lock.touch()
            host = "ubuntu-latest"
            (root / "footprint.json").write_text(json.dumps({
                "format": "encabulator-package-footprint-v1", "commit": "commit",
                "releaseManifestSha256": digest(packages.RELEASE), "archives": {}, "totalArchiveBytes": 0,
                "consumerWallNs": {"debug": 5, "release": 3},
            }), encoding="utf-8")
            report = {
                "format": "encabulator-profile-package-replay-v1", "status": "technical-preview",
                "commit": "commit", "consumerSourceSha256": "probe", "consumerLockSha256": digest(lock),
                "archives": [], "builds": {mode: f"host: {HOSTS[host]}\nrelease: {version}"
                                           for mode, version in (("debug", packages.MSRV), ("release", packages.PINNED))},
                "syntheticIntegers": {mode: packages.synthetic_rows(synthetic_log()) for mode in ("debug", "release")},
            }
            raw = json.dumps(report)

            def read(payload):
                (root / "replay.json").write_text(payload, encoding="utf-8")
                return check_host(root, host, "commit", "probe", {})[0]

            self.assertEqual(read(raw)["syntheticIntegers"], report["syntheticIntegers"])
            host = "macos-26"
            arm = raw.replace(HOSTS["ubuntu-latest"], "aarch64-apple-darwin")
            self.assertEqual(read(arm)["syntheticIntegers"], report["syntheticIntegers"])
            for stale in (raw, arm.replace("aarch64", "x86_64", 1),
                          arm.replace("host: ", "host: x86_64-apple-darwin\\nhost: ", 1)):
                with self.assertRaisesRegex(ValueError, "compiler host"):
                    read(stale)
            host = "macos-15-intel"
            with self.assertRaisesRegex(ValueError, "unexpected staging host"):
                read(arm)
            host = "ubuntu-latest"
            release = report["syntheticIntegers"]["release"]
            original = release[-1]["arithmetic"].copy()
            release[-1]["arithmetic"]["oversized_ratio"] = "DivisionByZero"
            with self.assertRaisesRegex(ValueError, "512 bits"):
                read(json.dumps(report))
            release[-1]["arithmetic"] = original
            for bad in [raw.replace('"bits": 16', '"bits": 16.0', 1),
                        raw.replace('"bits": 16', '"bits": 32, "bits": 16', 1),
                        raw.replace('"baseline_calls": 196', '"baseline_calls": 196.0', 1),
                        raw.replace('"zero": "0/1"', '"zero": "0/1", "zero": "0/1"', 1),
                        raw.replace('"remainder": "1"', '"remainder": 1', 1),
                        raw.replace('"signed": "PASS"', '"signed": true', 1)]:
                with self.assertRaises(ValueError):
                    read(bad)
            del report["syntheticIntegers"]["release"]
            with self.assertRaisesRegex(ValueError, "synthetic build"):
                read(json.dumps(report))

    def test_cross_host_drift_is_detected_before_copying_archives(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            receipts = []
            for host in HOSTS:
                (root / f"optional-profile-packages-{host}-commit-1-2").mkdir()
                builds = {mode: packages.synthetic_rows(synthetic_log()) for mode in ("debug", "release")}
                receipts.append(({"syntheticIntegers": builds}, {}))
            receipts[-1][0]["syntheticIntegers"]["release"][3]["integer"]["baseline_calls"] -= 1
            with patch("reconcile_profile_packages.check_host", side_effect=receipts):
                with self.assertRaisesRegex(ValueError, "cross-host"):
                    reconcile(root, "commit", "1", "2", root / "output")
            self.assertFalse((root / "output").exists())


class ArchiveInventoryTests(unittest.TestCase):
    def test_release_manifest_cannot_change_embedded_coverage(self):
        baseline = packages.RELEASE.read_bytes()
        for manifest in ("Cargo.toml", "companions/analytic-core/Cargo.toml",
                         *(p.relative_to(packages.ROOT).as_posix() for p in packages.COMPANIONS)):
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
        self.assertEqual(len(names), 12)
        analytic = f"riemann-encabulator-2-analytic-core-{version}.crate"
        self.assertIn(analytic, names)
        checkout = "1" * 40
        probe = "2" * 64
        for archives in [names - {name} for name in sorted(names)] + [names | {"unexpected.crate"}]:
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
