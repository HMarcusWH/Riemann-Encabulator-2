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
BRIDGES = ROOT / "qa/integration/research-capabilities/cases"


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

    def test_resume_detects_a_changed_frozen_question(self):
        run_path = self.root / "case"
        with patch.object(rc.ADAPTERS["gain_exclusion"], "try_propose", side_effect=KeyboardInterrupt):
            with self.assertRaises(rc.Incomplete) as e:
                rc.pack(FIX / "plan.json", run_path)
        run = e.exception.path
        args = ["resume", "--run", run, "--out", run_path]
        plan = run / "plan.json"
        snapshot = run / read(plan)["nodes"][0]["goal"]["file"]
        original = snapshot.read_bytes()
        snapshot.write_bytes(original + b"\n")
        self.assertIn("frozen input", self.cli(2, *args)["error"])
        snapshot.write_bytes(original)
        plan.write_bytes(plan.read_bytes() + b"\n")
        self.assertIn("frozen plan", self.cli(2, *args)["error"])
        self.assertFalse(run_path.exists())
        self.cli(0, *args, "--plan", FIX / "plan.json")

    def test_hint_never_blocks_independent_work(self):
        gain, flags = self.plan["nodes"][1:]
        gain["goal"]["final_price"] = ["0", "6"]
        flags["parents"] = [dict(id="gain", conclusion="gain_exclusion", role="hint",
                                 transformation="suggest a second test")]
        out = self.root / "case"
        with self.assertRaises(rc.Incomplete) as e:
            rc.pack(self.write("plan.json", self.plan), out)
        self.assertEqual(e.exception.rows["flags"]["status"], "proposal_checked")
        self.assertFalse(out.exists())

    def test_weil_export_sees_only_the_brackets_mathematical_parent(self):
        plan = read(BRIDGES / "plans/base.json")
        want = read(BRIDGES / "expected/base.json")
        for node in plan["nodes"]:
            for key in ("goal", "evidence"):
                if "file" in node[key]:
                    node[key] = read(BRIDGES / "plans" / node[key]["file"])
            if node["id"] in ("bracket", "matrix"):
                rule = "weil_bracket" if node["id"] == "bracket" else "weil_export"
                node["parents"][0].update(role="inference", rule=rule)
                if rule == "weil_bracket":
                    node["parents"].extend([
                        dict(id="lp", conclusion="lp", transformation="motivation", role="hint"),
                        dict(id="lp-proof", conclusion="portable-lp-optimum", transformation="first", role="schedule")])
                want["nodes"][node["id"]]["parents"] = deepcopy(node["parents"])
        want["requested"] = ["matrix"]
        want["nodes"]["matrix"]["objective"] = dict(scope="exact_goal", allowed_assumptions=[],
                                                    conclusion={"type": "rational-positive-definite"})
        case = self.root / "case"
        rc.pack(self.write("plan.json", plan), case)
        result = rc.check_case(case, want)
        self.assertEqual(result["established"], ["matrix"])
        self.assertTrue(result["objectives"]["complete"])

    def test_joint_cancellation_keeps_the_requested_reading_and_domain(self):
        node = next(n for n in read(BRIDGES / "plans/bs10-11-quick.json")["nodes"] if n["id"] == "joint")
        premises = node["allowed_assumptions"]
        objective = dict(scope="exact_goal", allowed_assumptions=premises,
                         conclusion={"reading": "geometric", "status": "joint_cancellation_only"})

        def replay(name, **changes):
            row = dict(node, **changes)
            plan = dict(self.plan, nodes=[row], roots=["joint"])
            expected = dict(adapter=row["adapter"], allowed_assumptions=premises,
                            goal_sha256=rc.sha256(rc.canonical(row["goal"])), objective=objective)
            out = self.root / name
            rc.pack(self.write("plan.json", plan), out)
            return rc.check_case(out, dict(format=rc.EXPECTED, requested=["joint"], nodes={"joint": expected}))

        valid = replay("valid")
        self.assertTrue(valid["objectives"]["complete"])
        self.assertEqual(valid["conditional"], ["joint"])
        self.assertEqual(len(valid["nodes"][0]["outstanding"]), 5)
        self.assertFalse(replay("finite", parameters={})["objectives"]["complete"])
        self.assertEqual(replay("typo", parameters={"reading": "geometic"})["unresolved"], ["joint"])
        self.assertEqual(replay("bool", goal=dict(node["goal"], x={"c1": True}))["unresolved"], ["joint"])
        for key, value in (("x", {"missing": 1}), ("D", [{"missing": -1}])):
            report = replay(key, goal=dict(node["goal"], **{key: value}))
            self.assertEqual(report["unresolved"], ["joint"])
            self.assertIn("undeclared", report["nodes"][0]["first_failure"])

    def test_inference_cannot_hide_a_legacy_dependency(self):
        plan = read(BRIDGES / "plans/base.json")
        lp, proof = plan["nodes"][3:5]
        for node in (lp, proof):
            for key in ("goal", "evidence"):
                node[key] = read(BRIDGES / "plans" / node[key]["file"])
        lifts = self.plan["nodes"][0]
        plan.update(nodes=[lifts, lp, proof], roots=["lp-proof"])
        lp["parents"] = [dict(id="lifts", conclusion="simultaneous_lifts", transformation="idea")]
        proof["parents"][0].update(role="inference", rule="lp_export")
        want = read(BRIDGES / "expected/base.json")
        want["requested"] = ["lp-proof"]
        want["nodes"]["lifts"] = self.want["nodes"]["lifts"]
        want["nodes"]["lp-proof"].update(parents=proof["parents"], objective=dict(
            scope="exact_goal", conclusion={"value": "1"}, allowed_assumptions=[]))
        for role, complete in ((None, False), ("hint", True)):
            if role:
                lp["parents"][0]["role"] = role
            case = self.root / str(role)
            rc.pack(self.write("lp.json", plan), case)
            result = rc.check_case(case, want)
            self.assertEqual(result["established"], ["lp-proof"])
            self.assertEqual(result["objectives"]["complete"], complete)
            if not complete:
                self.assertEqual(result["nodes"][-1]["unclassified_edges_at"], ["lp"])

    def test_object_format_and_version_are_part_of_the_case(self):
        out = self.root / "case"
        manifest, _ = rc.pack(self.write("config.json", self.plan), out)
        changed = deepcopy(manifest)
        first = changed["nodes"][0]
        first["goal_ref"], first["evidence_ref"] = first["evidence_ref"], first["goal_ref"]
        (out / "manifest.json").write_bytes(rc.canonical(changed))
        with self.assertRaisesRegex(rc.CaseError, "wrong object format"):
            rc.read_case(out)
        manifest["producers"]["research_case"] = True
        (out / "manifest.json").write_bytes(rc.canonical(manifest))
        with self.assertRaisesRegex(rc.CaseError, "version"):
            rc.read_case(out)
        with self.assertRaisesRegex(rc.CaseError, "repeat"):
            rc.read_expected(dict(self.want, requested=["lifts", "lifts"]))

    def test_code_reuse_is_per_operation_and_every_witness_is_checked(self):
        first = self.plan["nodes"][0]
        goal = first["goal"]
        good = rc.ADAPTERS["simultaneous_lifts"].try_propose(goal)
        bad = dict(good, choices=None)
        self.plan.update(nodes=[dict(first, evidence=good), dict(first, id="bad", evidence=bad)], roots=["lifts", "bad"])
        self.want["nodes"]["bad"] = self.want["nodes"]["lifts"]
        self.want["requested"] = self.plan["roots"]
        out = self.root / "case"
        rc.pack(self.write("a.json", self.plan), out)
        with patch.object(rc.importlib.util, "module_from_spec", wraps=rc.importlib.util.module_from_spec) as factory:
            for _ in range(2):
                result = rc.check_case(out, self.want)
                self.assertEqual(result["established"], ["lifts"])
                self.assertEqual(result["unresolved"], ["bad"])
            sources = [args[0].name for args, _ in factory.call_args_list]
            self.assertEqual(sources.count("_case_simultaneous_lifts"), 2)

    def test_diff_and_recommendations_respect_typed_dependencies(self):
        before, after = self.root / "a", self.root / "b"
        lifts, gain, flags = self.plan["nodes"]
        lifts["parents"] = [dict(id="gain", role="schedule", conclusion="gain_exclusion", transformation="after")]
        flags["parents"] = [dict(id="gain", role="hint", conclusion="gain_exclusion", transformation="idea")]
        rc.pack(self.write("a.json", self.plan), before)
        gain["scope"] = "revised label"
        rc.pack(self.write("b.json", self.plan), after)
        report = rc.check_case(before, self.want)
        step = next(s for s in rc.next_steps(before, self.want, report)["next"] if s["id"] == "gain")
        self.assertEqual(step["requested_blocked"], ["gain"])
        diff = rc.diff_cases(before, after, self.want, self.want, report)
        self.assertEqual(diff["dependents"], ["lifts"])
        self.assertIn("flags", diff["unaffected_replayed"])
        with self.assertRaisesRegex(rc.CaseError, "manifest_sha256"):
            rc.diff_cases(after, after, self.want, self.want, report)
        with self.assertRaisesRegex(rc.CaseError, "expected_sha256"):
            rc.diff_cases(before, after, dict(self.want, requested=["lifts"]), self.want, report)
        with self.assertRaisesRegex(rc.CaseError, "manifest_sha256"):
            rc.next_steps(after, self.want, report)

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
