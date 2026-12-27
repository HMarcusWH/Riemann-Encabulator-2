"""Recovery and reviewer handoff without the original author's environment."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "companions/discovery/research_case.py"
spec = importlib.util.spec_from_file_location("_case", SCRIPT)
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)
FIX = ROOT / "qa/integration/tensor-transfer"


def read(path):
    return json.loads(path.read_bytes())


class Continuity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = read(FIX / "plan.json")
        for n in self.plan["nodes"]:
            n["goal"] = read(FIX / n["goal"]["file"])
        self.want = read(FIX / "expected.json")

    def write(self, name, data):
        path = self.root / name
        path.write_bytes(rc.canonical(data))
        return path

    def cli(self, code, *args):
        process = subprocess.run([sys.executable, "-IB", SCRIPT, *args], capture_output=True, timeout=60)
        self.assertEqual(process.returncode, code, (process.stdout, process.stderr))
        return json.loads(process.stdout)

    def test_move_resume_and_recheck(self):
        updated = deepcopy(self.plan)
        updated["nodes"][1]["goal"]["final_price"] = ["0", "6"]
        # The checkpoint must preserve relative input documents.
        source = self.write("original.json", updated["nodes"][0]["goal"])
        updated["nodes"][0]["goal"] = {"file": source.name}
        pending = deepcopy(updated["nodes"][0])
        pending.update(id="dependent", parents=[dict(id="gain", conclusion="gain_exclusion",
                                                     role="schedule", transformation="after gain")])
        updated["nodes"].append(pending)
        out = self.root / "complete"
        result = self.cli(1, "pack", "--plan", self.write("plan.json", updated), "--out", out)
        self.assertFalse(out.exists())
        run = self.root / "moved-run"
        shutil.move(result["run"], run)
        source.unlink()
        progress = read(run / "progress.json")
        self.assertEqual(progress["next"], ["gain"])
        self.assertEqual(progress["nodes"]["dependent"]["status"], "blocked")
        self.assertEqual(progress["nodes"]["flags"]["status"], "proposal_checked")
        self.assertGreater(progress["nodes"]["gain"]["effort"]["search"]["count"], 0)
        again = self.cli(1, "resume", "--run", run, "--out", out)
        self.assertTrue(again["nodes"]["lifts"]["from_cache"])
        self.assertTrue(again["nodes"]["flags"]["from_cache"])
        # A corrupt saved certificate must be discarded even if its key still matches.
        (run / progress["nodes"]["lifts"]["candidate"]).write_text("{}")
        plan = self.write("revised.json", self.plan)
        final = self.cli(0, "resume", "--run", run, "--plan", plan, "--out", out)
        self.assertEqual((final["cache_replayed"], final["proposed"]), (1, 2))
        clean, _ = rc.pack(plan, self.root / "clean")
        self.assertEqual(clean, read(out / "manifest.json"))
        self.assertEqual(rc.check_case(out, self.want)["conditional"], ["gain", "flags"])

    def test_interrupt_during_search(self):
        path = self.write("plan.json", self.plan)
        out = self.root / "complete"
        with patch.object(rc.ADAPTERS["gain_exclusion"], "try_propose", side_effect=KeyboardInterrupt):
            with self.assertRaises(rc.Incomplete) as e:
                rc.pack(path, out)
        run = e.exception.path
        self.assertFalse(out.exists())
        self.assertEqual(read(run / "progress.json")["nodes"]["gain"]["status"], "interrupted")
        result = self.cli(0, "resume", "--run", run, "--out", out)
        self.assertEqual(result["cache_replayed"], 1)
        self.assertEqual(rc.check_case(out, self.want)["unresolved"], [])

    def test_absent_requested_and_provenance(self):
        before, after = self.root / "a", self.root / "b"
        rc.pack(self.write("a.json", self.plan), before)
        rc.pack(self.write("b.json", dict(self.plan, source_revision="new revision")), after)
        delta = rc.diff_cases(before, after, self.want, self.want)
        self.assertTrue(delta["provenance"]["changed"])
        self.assertFalse(delta["directly_changed"])
        want = self.write("expected.json", self.want)
        report_file = self.root / "report.json"
        self.cli(0, "check", "--case", before, "--expect", want, "--out", report_file)
        saved = self.cli(0, "diff", "--old", before, "--new", after, "--expect-old", want,
                         "--expect-new", want, "--old-report", report_file)
        self.assertEqual(saved["provenance"], delta["provenance"])
        self.want["nodes"]["absent"] = self.want["nodes"]["gain"]
        self.want["requested"].append("absent")
        report = rc.check_case(before, self.want)
        self.assertEqual(report["objectives"]["unmet"], ["absent"])
        action = rc.next_steps(before, self.want)
        self.assertEqual(action["next"][0]["missing"], ["missing_requested"])

    def test_successful_replay_and_strict_exit(self):
        folder = self.root / "case"
        rc.pack(self.write("a.json", self.plan), folder)
        self.want["requested"] = ["gain"]
        want = self.want["nodes"]["gain"]
        args = ["check", "--case", folder, "--expect", self.root / "want.json"]
        self.write("want.json", self.want)
        self.assertEqual(self.cli(0, *args)["objectives"]["unspecified"], ["gain"])
        self.cli(1, *args, "--require-objectives")
        obj = want["objective"] = dict(scope="integer_progression", conclusion={"status": "gain_separated"},
                                       allowed_assumptions=[])
        self.write("want.json", self.want)
        self.assertEqual(self.cli(1, *args, "--require-objectives")["conditional"], ["gain"])
        action = next(r for r in rc.next_steps(folder, self.want)["next"] if r["id"] == "gain")
        self.assertIn("excess-implies-cap", action["reason"])
        obj["allowed_assumptions"] = want["allowed_assumptions"]
        self.write("want.json", self.want)
        self.assertTrue(self.cli(0, *args, "--require-objectives")["objectives"]["complete"])
        want["scope"] = "all possible scales"
        self.assertEqual(rc.check_case(folder, self.want)["unresolved"], ["gain"])


if __name__ == "__main__":
    unittest.main()
