"""Exercise the epoch checker against committed mutations in an isolated clone."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LEGACY = "4f7e077576c80a10bf4c953843782e8098afbf32"
HISTORICAL_PROPOSAL = "2abc4cb05ca82cec7621f644cd261b7247639b0f"
PROPOSAL = Path("verification/epochs/successor-initial.json")
CONTRACTS = Path("verification/module_contracts.json")
SUCCESS = "EPOCH_PRESERVATION_OK"


def git(root, *args):
    result = subprocess.run(
        ["git", "-c", "user.name=Epoch test", "-c", "user.email=epoch@example.invalid",
         "-c", "commit.gpgSign=false", *args],
        cwd=root, check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def change_json(path, change):
    doc = json.loads(path.read_bytes())
    change(doc)
    path.write_text(json.dumps(doc, sort_keys=True, ensure_ascii=False,
                               separators=(",", ":")) + "\n", encoding="utf-8")


class EpochPreservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="encabulator-epoch-tests-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.repo = Path(cls.temp.name) / "candidate"
        cls.candidate = git(ROOT, "rev-parse", "--verify", HISTORICAL_PROPOSAL + "^{commit}")
        git(ROOT, "clone", "--quiet", "--shared", "--no-checkout", str(ROOT), str(cls.repo))

    def setUp(self):
        git(self.repo, "checkout", "--quiet", "--detach", self.candidate)

    def run_checker(self, legacy=LEGACY):
        optimization = ["-O"] if sys.flags.optimize else []
        return subprocess.run(
            [sys.executable, "-B", *optimization, "verification/check_epoch.py", legacy, "HEAD"],
            cwd=self.repo, check=False, capture_output=True, text=True,
        )

    def reject(self, label, diagnostic):
        git(self.repo, "add", "--all")
        git(self.repo, "commit", "--quiet", "-m", label)
        result = self.run_checker()
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn(SUCCESS, result.stdout)
        self.assertIn(diagnostic, result.stderr)

    def test_committed_candidate_preserves_the_legacy_epoch(self):
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(SUCCESS, result.stdout)

    def test_legacy_ref_cannot_be_substituted(self):
        result = self.run_checker(legacy=self.candidate)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn(SUCCESS, result.stdout)
        self.assertIn("LEGACY_COMMIT", result.stderr)

    def test_missing_legacy_reference_case(self):
        def drop_case(doc):
            contract = next(row for row in doc["contracts"] if row["reference_cases"])
            contract["reference_cases"].pop()

        change_json(self.repo / CONTRACTS, drop_case)
        self.reject("Remove a pinned reference case", "LEGACY_PATH_CHANGED")

    def test_modified_frozen_source_file(self):
        source = self.repo / "src/rational.rs"
        source.write_bytes(source.read_bytes() + b"\n// Changed frozen bytes.\n")
        self.reject("Change the pinned rational source bytes", "LEGACY_PATH_CHANGED")

    def test_unselected_public_symbol(self):
        source = self.repo / "src/lib.rs"
        source.write_bytes(source.read_bytes() + b"\npub fn unselected() {}\n")
        self.reject("Add a public symbol outside the selection", "LEGACY_PATH_CHANGED")

    def test_unselected_source_file(self):
        (self.repo / "src/unselected.rs").write_bytes(b"pub fn unselected() {}\n")
        self.reject("Add an unselected Rust source path", "PROPOSAL_PATHS")

    def test_changed_version(self):
        change_json(self.repo / PROPOSAL, lambda doc: doc.update(schema_version=2))
        self.reject("Change the successor schema version", "MANIFEST_MISMATCH")

    def test_wrong_epoch(self):
        change_json(self.repo / PROPOSAL, lambda doc: doc.update(epoch="legacy-1x"))
        self.reject("Replace the successor epoch identifier", "MANIFEST_MISMATCH")

    def test_duplicate_schema_key(self):
        path = self.repo / PROPOSAL
        path.write_bytes(path.read_bytes().replace(b"{", b'{"schema_version":1,', 1))
        self.reject("Insert a duplicate JSON key", "DUPLICATE_KEY")

    def test_wrong_legacy_digest(self):
        change_json(self.repo / PROPOSAL, lambda doc: doc.update(legacy_manifest_sha256="0" * 64))
        self.reject("Replace the legacy manifest binding", "MANIFEST_MISMATCH")

    def test_candidate_cannot_provide_its_own_approval(self):
        change_json(self.repo / PROPOSAL, lambda doc: doc.update(approval={"status": "approved"}))
        self.reject("Add a candidate-provided approval", "MANIFEST_MISMATCH")

    def test_unreviewed_supersession(self):
        def add_supersession(doc):
            doc["delta"]["supersessions"].append("ctr:RATIONAL-ADD")

        change_json(self.repo / PROPOSAL, add_supersession)
        self.reject("Add an unreviewed contract supersession", "MANIFEST_MISMATCH")


if __name__ == "__main__":
    unittest.main()
