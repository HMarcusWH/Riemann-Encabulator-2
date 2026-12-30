"""Cross-check post-merge measurement records. These tests never time the host."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

MEASURE = Path(__file__).resolve().parent / "measurements"
HERE = MEASURE / "pr64"
DATA = HERE / "results"
ROOT = MEASURE.parents[1]
REVISION = "218f24fc949f421376c631931d7b3d8cd486a3a7"
TREE = "00b21f6deafad6695e68620eb6c627b5b0906875"


def read(name):
    return json.loads((DATA / (name + ".json")).read_bytes())


class Measurements(unittest.TestCase):
    def test_closed_panels(self):
        closure = runpy.run_path(str(HERE / "closure.py"))
        report, pairs = read("closure"), read("proofs")
        original = read("solver")
        self.assertEqual(closure["verify"](report, pairs),
                         dict(certified=26, obstructed=22, unknown=0))
        revision = "694bffb8a6d5a306c66a2c114a19982b545a2e49"
        environment = report["composition"]["environment"]
        self.assertEqual(environment["revision"], revision)
        self.assertIs(environment["dirty"], False)
        generator = ROOT / "companions/solver/tests/new_problem_campaign.py"
        for tag in ("primary", "control"):
            panel = report[tag]
            self.assertEqual(panel["revision"], revision)
            self.assertEqual(panel["campaign_sha256"], sha256(generator.read_bytes()).hexdigest())
            self.assertEqual(panel["by_kind"]["causal_complex"], dict(certified=6, obstructed=6))
            self.assertEqual(panel["totals"]["correct_decisions"], 24)
            for key, value in (("oracle", {"answer": False}), ("status", "unknown"),
                               ("request_sha256", "0"*64)):
                altered = deepcopy(panel)
                altered["cases"][0][key] = value
                with self.assertRaises(ValueError):
                    closure["audit"]["check_decisions"](original[tag], altered)

    def test_rust_report(self):
        folder = MEASURE / "pr64-rust"
        text = subprocess.check_output([sys.executable, "-IB", "-X", "utf8", folder / "report.py"],
                                       encoding="utf-8")
        self.assertEqual(text, (folder / "RESULTS.md").read_text(encoding="utf-8"))

    def test_current_catalogue_is_all_or_nothing(self):
        module = runpy.run_path(str(HERE / "solver.py"))
        catalogue = json.loads((ROOT / "companions/solver/data/catalogue.json").read_bytes())
        report = read("solver")
        report["method_catalogue_sha256"] = module["digest"](catalogue)
        with self.assertRaisesRegex(ValueError, "catalogue identity"):
            module["check"](report)
        report["composition"]["environment"]["revision"] = "a" * 40
        ids = {row["route"] for row in report["methods"]}
        for row in catalogue["routes"]:
            if row["id"] not in ids:
                report["methods"].append(dict(report["methods"][0], route=row["id"]))
        module["check"](report)
        report["methods"].pop()
        with self.assertRaisesRegex(ValueError, "methods"):
            module["check"](report)

    def test_inventory_depends_on_revision(self):
        check = runpy.run_path(str(HERE / "solver.py"))["check"]
        report = read("solver")
        report["methods"][0]["route"] = "flag_joint"
        with self.assertRaisesRegex(ValueError, "methods"):
            check(report)
        report = read("solver")
        report["composition"]["environment"]["revision"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "methods"):
            check(report)
        for route in ("flag_joint", "filtered_page_ranks"):
            report["methods"].append(dict(report["methods"][0], route=route))
        check(report)
        report["methods"][-1]["route"] = "flag_joint"
        with self.assertRaisesRegex(ValueError, "methods"):
            check(report)

    def test_solver(self):
        check = runpy.run_path(str(HERE / "solver.py"))["check"]
        report = check(read("solver"))
        # Pin the original record and harness at 10757671. check() still
        # reconstructs all 48 original requests and oracles with today's code.
        original = (DATA / "solver.json").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(original).hexdigest(),
                         "c4db7baef9058a78ef810ccca3a86591a1aa95893642abd02ffde8f1a2d12634")
        self.assertEqual(report["composition"]["environment"]["revision"], REVISION)
        for tag in ("primary", "control"):
            panel = report[tag]
            self.assertEqual(panel["revision"], REVISION)
            self.assertEqual(panel["campaign_sha256"],
                             "03ada2c845ae1774dab4a1de4d84bba7d998d2282915f143f22337ba63242345")
            self.assertEqual([panel["totals"][k] for k in ("certified", "obstructed", "unknown")], [11, 9, 4])
        self.assertEqual(len({case["alpha9_smith_sha256"] for key in ("primary", "control")
                              for case in report[key]["cases"] if "manual_smith" in case}), 12)
        for path, replacement in (
            (("rust", "batch", "solve_with_replay_ns"), 1),
            (("primary", "diagnostics", "cases", 0, "status"), "unknown"),
            (("primary", "totals", "correct_decisions"), 24),
            (("control_transport", "cases", 0, "receipt_sha256"), "0" * 64),
            (("control_transport", "median_ns", "check_ns"), 0),
        ):
            changed = deepcopy(report)
            target = changed
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = replacement
            with self.assertRaises(ValueError):
                check(changed)

    def test_profiles(self):
        profiles = read("profiles")
        totals = dict(full=156, formal=18, linear=27, analysis=27, laws=30, solver=8)
        totals["solver-composition"] = 10
        for mode, counts in profiles.items():
            self.assertEqual({name: row["total"] for name, row in counts.items()}, totals)
            for row in counts.values():
                self.assertEqual(row["total"], row["passed"] + row["unavailable"])
                self.assertEqual(row["ready"], row["unavailable"] == 0)
                if mode == "clients":
                    self.assertTrue(row["ready"])
        self.assertEqual(profiles["base"]["full"]["passed"], 59)
        self.assertEqual(profiles["base"]["solver-composition"]["actions"], {"solve": False, "check": True})
        for row in (read("workflows")["mcp"], read("updated-mcp")):
            self.assertEqual(row["listing"]["tools"], totals)

    def test_panels(self):
        for name in ("studies", "workflows", "preview", "discovery", "proof"):
            data = read(name)
            self.assertEqual((data.get("commit", data.get("revision")), data["tree"]), (REVISION, TREE))
        preview = read("preview")
        self.assertEqual(preview["release_admission"], "BLOCKED")
        self.assertEqual(len(preview["archives"]), 12)
        self.assertEqual(preview["panel"], read("proof")["delivery"]["panelReplay"])
        self.assertEqual(sum(map(len, preview["shards"].values())), 41)
        self.assertEqual(read("studies")["pending"], [])
        discovery = read("discovery")
        for split, d in discovery["campaigns"].items():
            self.assertEqual(d["attempts"], d["open"] + d["verified"], split)
            self.assertEqual(sum(d["reasons"].values()), d["open"])
        self.assertEqual(discovery["campaigns"]["heldout"]["verified"], 28857)
        self.assertEqual(discovery["synthetic"]["routes"], 48)
        fresh = read("workflows")["fresh"]
        for data in fresh["panels"].values():
            arms = data["arms"]
            self.assertEqual(arms["screen_only"]["verified"] + arms["screen_then_full"]["recovered"],
                             data["models"])
            self.assertEqual(arms["screen_then_full"]["verified"], data["models"])


if __name__ == "__main__":
    unittest.main()
