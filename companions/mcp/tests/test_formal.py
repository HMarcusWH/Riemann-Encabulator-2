"""Fresh Lean work, archived evidence, portable consumers and the private installer."""
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from pydantic import ValidationError

from encabulator_mcp import formal, proofs
from encabulator_mcp.registry import model


SOURCE = Path(__file__).resolve().parents[3]
SETUP = SOURCE / "companions/mcp/formal_setup.py"
SPEC = importlib.util.spec_from_file_location("formal_setup", SETUP)
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)


def has_node():
    if not shutil.which("node"):
        return False
    version = subprocess.check_output(["node", "--version"], text=True).strip()
    return int(version.split(".")[0][1:]) >= 22


class PrivateInstall(unittest.TestCase):
    def test_platforms(self):
        for system, arch, key in [
                ("Darwin", "arm64", "darwin_aarch64"), ("Darwin", "x86_64", "darwin"),
                ("Windows", "AMD64", "windows"), ("Linux", "aarch64", "linux_aarch64"),
                ("Linux", "x86_64", "linux")]:
            self.assertEqual(setup.target(system, arch), key)
            self.assertEqual(len(bytes.fromhex(setup.DIGESTS[key])), 32)
        with self.assertRaises(ValueError):
            setup.target("Linux", "x86")

    def test_download_rejects_bad_digest(self):
        with TemporaryDirectory() as work, patch.object(setup, "urlopen", return_value=BytesIO(b"changed")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                setup._download(Path(work) / "runtime.zip", "runtime", setup.DIGESTS["linux"])

    def test_extract_only_compiler_runtime_and_resolve_aliases(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            archive = folder / "runtime.zip"
            with ZipFile(archive, "w") as out:
                out.writestr("runtime/bin/" + setup.EXE, b"compiler")
                out.writestr("runtime/lib/lean/Init.olean", b"init")
                out.writestr("runtime/src/Lean.lean", b"omitted")
                out.writestr("runtime/lib/example.a", b"omitted")
                link = ZipInfo("runtime/lib/example.so")
                link.external_attr = (stat.S_IFLNK | 0o777) << 16
                out.writestr(link, b"example.so.1")
                out.writestr("runtime/lib/example.so.1", b"shared")
            self.assertEqual(setup._extract(archive, folder, "runtime").read_bytes(), b"compiler")
            self.assertEqual((folder / "runtime/lib/example.so").read_bytes(), b"shared")
            self.assertTrue((folder / "runtime/lib/lean/Init.olean").is_file())
            self.assertFalse((folder / "runtime/src").exists())
            self.assertFalse((folder / "runtime/lib/example.a").exists())

    def test_rejects_archive_traversal(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            archive = folder / "runtime.zip"
            with ZipFile(archive, "w") as out:
                out.writestr("runtime/bin/../../escaped", b"bad")
            with self.assertRaises(ValueError):
                setup._extract(archive, folder, "runtime")
            self.assertFalse((folder / "escaped").exists())


@patch.dict(os.environ, {"ENCABULATOR_SOURCE": str(SOURCE)})
class Formal(unittest.TestCase):
    def test_closed_arguments(self):
        example = formal.EXAMPLES["lean_recurrence"]
        for args in ({"group": "../Local"}, {"group": "orbit", "index": -1},
                     {"group": "orbit", "index": 24}, {"group": "ring", "source": "#eval 1"}):
            with self.assertRaises(ValidationError):
                model("lean_replay").model_validate(args)
        with self.assertRaises(ValueError):
            formal.lean_replay("local", 1)
        for value in (True, 1, "-0", "01", "2/3", "1000000", "1\n#eval 0"):
            with self.assertRaises(ValidationError):
                model("lean_recurrence").model_validate({**example, "coefficients": [value]})
        with self.assertRaises(ValidationError):
            model("lean_recurrence").model_validate({**example, "coefficients": ["0"] * 9})

    def test_changed_goal_and_wrong_law(self):
        with patch.object(formal, "_compile") as compile_check:
            wrong = formal.lean_recurrence([["2"]], ["1"], ["1"])
            self.assertEqual(wrong["status"], "rejected")
            self.assertFalse(wrong["kernel_checked"])
            compile_check.assert_not_called()
        args = formal.EXAMPLES["lean_export"]
        wrong = formal.lean_export(args["proof"], {**args["goal"], "matrix": [["2"]]})
        self.assertEqual(wrong["status"], "rejected")
        self.assertFalse(wrong["kernel_checked"])

    def test_reject_changed_source_and_missing_compiler(self):
        with TemporaryDirectory() as folder, patch.dict(os.environ, {"ENCABULATOR_SOURCE": folder}):
            path = Path(folder) / "research/theorems/stability/Local.lean"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"import Init\n#eval 42")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                formal.lean_replay("local")
        with patch.dict(os.environ, {"ENCABULATOR_LEAN": "lean"}):
            with self.assertRaisesRegex(ValueError, "ENCABULATOR_LEAN"):
                formal.lean_replay("local")

    def test_reject_unknown_axioms_and_incomplete_audits(self):
        for log in ("", "'X' depends on axioms: [sorryAx]", "'Y' does not depend on any axioms",
                    "'X' does not depend on any axioms\n'X' does not depend on any axioms"):
            with self.assertRaises(ValueError):
                formal._axioms(log, {"X"})

    def test_repository_inputs(self):
        expected = {"local": 4, "ring": 3, "spectral": 2, "rule14": 13, "composition": 4, "slot-sum": 9, "gain": 10}
        for group, count in expected.items():
            files, required = formal._group(group, 0)
            self.assertEqual(len(required), count)
            self.assertEqual(len(files), 11 if group == "rule14" else 1)
        ids = set()
        for index in range(24):
            files, required = formal._group("orbit", index)
            self.assertEqual(files["Orbit.lean"].count("theorem orbit_"), 1)
            ids.update(required)
        self.assertEqual(len(ids), 24)

    def test_receipt_inventory_and_hashes(self):
        result = formal.lean_receipts()
        self.assertEqual(result["status"], "archive_only")
        self.assertFalse(result["kernel_checked"])
        self.assertEqual(len(result["registry"]["modules"]), 12)
        self.assertEqual(len(result["reports"]), 15)
        for row in result["reports"].values():
            self.assertEqual(sha256(row["report"].encode()).hexdigest(), row["kernelOutputSha256"])
            self.assertIn("'" + row["declaration"] + "'", row["report"])

    @unittest.skipUnless(has_node(), "Node.js 22+ required")
    def test_consumer_and_checker_exports(self):
        args = formal.EXAMPLES["lean_export"]
        direct = formal.lean_export(**args)
        self.assertEqual(direct["status"], "generated")
        self.assertFalse(direct["kernel_checked"])
        self.assertEqual(direct["manifest"]["rule"], "positiveByLdl")
        self.assertEqual(direct["manifest"]["goalSha256"], sha256(proofs._wire(args["goal"])).hexdigest())
        for family, adapter in (("signed-gram", "signed-gram-checker"),
                                ("spectral-core-shift", "spectral-checker")):
            base = formal.ROOT / "companions/proof-runtime/examples"
            problem, goal = [json.loads((base / f"{family}.{key}.json").read_bytes())
                             for key in ("input", "goal")]
            proof = proofs.plan_proof(family, problem, goal)["proof"]
            check = formal.lean_export(proof, goal, adapter)
            self.assertIn("refinement", check["manifest"])
            self.assertIn("premiseAccepted", check["files"]["EncabulatorConsumer.lean"])
            default = formal.lean_export(proof, goal)
            for key in ("proofSha256", "goalSha256"):
                self.assertEqual(check["manifest"][key], default["manifest"][key])
            if family == "signed-gram":
                self.assertEqual(check["files"]["EncabulatorExpected.lean"],
                                 default["files"]["EncabulatorExpected.lean"])

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LEAN"), "Supply the pinned Lean compiler")
    def test_real_kernel(self):
        with TemporaryDirectory() as folder, patch.object(setup, "_download") as download:
            setup.provision(Path(folder))
            download.assert_not_called()
        for group in ("local", "ring", "spectral", "rule14", "composition", "slot-sum", "gain", "orbit"):
            with self.subTest(group=group):
                result = formal.lean_replay(group)
                self.assertTrue(result["kernel_checked"])
                self.assertTrue(result["axioms"])
                self.assertEqual(result["trust"], 0)
                if group == "gain":
                    self.assertEqual(len(result["axioms"]), 10)
                    self.assertFalse(any(result["axioms"].values()))
        for case in (formal.EXAMPLES["lean_recurrence"],
                     {"matrix": [["-3"]], "output": ["2"], "coefficients": ["-3"]},
                     {"matrix": [["0"]], "output": ["1"], "coefficients": ["0", "0"]},
                     {"matrix": [["1"]], "output": ["0"], "coefficients": []}):
            with self.subTest(case=case):
                result = formal.lean_recurrence(**case)
                self.assertTrue(result["kernel_checked"])
                self.assertEqual(result["source_sha256"]["Recurrence.lean"],
                                 sha256(result["source"].encode()).hexdigest())
