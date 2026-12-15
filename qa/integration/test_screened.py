"""Run in an isolated interpreter with the locked accumulation binary and SymPy."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "research/accumulation"
sys.path.insert(0, str(STUDY))
import screened
from learn import initial
from verify import digest, validate

SAMPLES = [1] * 32
MINIMAL = [-1, 1]


def memory(*laws):
    state = initial()
    for i, law in enumerate(laws):
        state["facts"].append(dict(id=f"L{i}", v=law[:]))
    return state


class Stub:
    """One bounded proposal followed by a full-Hankel answer if requested."""

    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error
        self.calls = []

    def call(self, **args):
        self.calls.append(args)
        if args.get("wide"):
            return dict(answer=dict(form="rec", v=["-1", "1"], via="wide"),
                        error=None, ops=5, bits=3, trials=[dict(trial="full-Hankel", nullity=16)])
        return dict(answer=self.answer, error=self.error, ops=8, bits=7,
                    trials=[dict(trial="shift-1", nullity=1)])


class Screening(unittest.TestCase):
    def test_singular_matches_do_not_hide_later_minimum(self):
        state = memory([1, -2, 1], [0, -1, 1], MINIMAL)
        before = digest(state)
        result = screened.predict(SAMPLES, state, None)
        self.assertEqual((result["via"], result["v"]), ("L2", MINIMAL))
        self.assertEqual((result["reads"], result["skipped"], result["determinants"]), (3, 2, 2))
        self.assertFalse(result["fallback_used"])
        result["v"][0] = 0
        self.assertEqual(digest(state), before)

    def test_exact_pivot_and_late_sample(self):
        # A finite-field rank hint would miss this nonzero determinant.
        result = screened.predict([2147483647] * 32, memory(MINIMAL), None)
        self.assertEqual(result["via"], "L0")
        result = screened.predict([1] * 31 + [2], memory(MINIMAL), Stub(), fallback=False)
        self.assertEqual(result["v"], [])

    def test_shape_and_monicity(self):
        state = memory([1], [-1, True], [-2, 2], [-1] + [0] * 16 + [1], MINIMAL)
        self.assertEqual(screened.predict(SAMPLES, state, None)["via"], "L4")
        for seq in ([1] * 31, [1] * 33, [True] * 32, [1 << 16384] * 32):
            with self.assertRaises(ValueError):
                screened.predict(seq, state, None)
        result = screened.predict([0] * 32, state, None)
        self.assertEqual((result["v"], result["error"]), ([], "zero-sequence"))

    def test_miss_ratio_and_rejected_native_law(self):
        for answer in (None, dict(form="ratio", v=["1"]), dict(form="rec", v=["1", "-2", "1"])):
            worker = Stub(answer)
            result = screened.predict(SAMPLES, memory([0, -1, 1]), worker)
            self.assertTrue(result["fallback_used"])
            self.assertEqual(result["via"], "wide")
            self.assertEqual(result["v"], MINIMAL)
            self.assertEqual((result["peak"], result["ops"], result["kernels"]), (7, 13, 2))
            self.assertEqual((result["bounded_ops"], result["bounded_kernels"]), (8, 1))
            self.assertEqual(result["trial"], [["shift-1", 1], ["full-Hankel", 16]])
            self.assertEqual(worker.calls[-1], dict(kind="machine", train=["1"] * 32, wide=True))

    def test_budget_failures_and_bounded_only(self):
        for error in ("work", "width", "kernel-budget", "program-budget", "input-width"):
            worker = Stub(error=error)
            result = screened.predict(SAMPLES, initial(), worker)
            self.assertEqual((len(worker.calls), result["error"], result["v"]), (1, error, []))
        worker = Stub()
        result = screened.predict(SAMPLES, initial(), worker, fallback=False)
        self.assertFalse(result["fallback_used"])
        self.assertEqual((len(worker.calls), result["v"]), (1, []))

    def test_proof_bound_to_orbit(self):
        model = dict(id="constant", x=[1], c=[1], A=[[1]], train=SAMPLES)
        state = memory(MINIMAL)
        result = screened.solve(model, state, None)
        self.assertTrue(result["verified"])
        self.assertTrue(validate(model, MINIMAL, result["certificate"]))
        changed = screened.solve(dict(model, A=[[2]]), state, None)
        self.assertFalse(changed["verified"])
        self.assertIsNone(changed["certificate"])


class WorkerIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("ACC_BIN", str(STUDY / "engine/target/release/accumulate"))
        cls.bank = json.loads((STUDY / "bank/data/final.json").read_bytes())

    def test_frozen_sources_with_new_policy(self):
        state = screened.snapshot(10)
        before = digest(state)
        worker = screened.Native()
        try:
            fallbacks = 0
            for source in self.bank:
                model = {k: source[k] for k in ("id", "A", "x", "c", "train")}
                result = screened.solve(model, state, worker)
                self.assertTrue(result["verified"], source["id"])
                prediction = result["prediction"]
                self.assertEqual(prediction["v"], source["reference"])
                self.assertTrue(validate(model, prediction["v"], result["certificate"]))
                if prediction["fallback_used"]:
                    fallbacks += 1
                    self.assertEqual(prediction["via"], "wide")
                    bounded = screened.predict(model["train"], state, worker, fallback=False)
                    self.assertEqual(bounded["v"], [])
                    self.assertEqual(prediction["bounded_ops"], bounded["ops"])
        finally:
            worker.close()
            worker.p.stdout.close()
        self.assertEqual(digest(state), before)
        self.assertEqual((len(self.bank), fallbacks), (50, 13))

    def test_cli_separates_proposal_and_proof(self):
        def run(*args, expected=0):
            proc = subprocess.run([sys.executable, "-IB", str(STUDY / "screened.py"), *args],
                                  capture_output=True, text=True, cwd=ROOT, timeout=30)
            self.assertEqual(proc.returncode, expected, proc.stderr)
            return json.loads(proc.stdout)

        proposal = run("--samples", json.dumps(SAMPLES))
        self.assertEqual(proposal["prediction"]["v"], MINIMAL)
        self.assertFalse(proposal["verified"])
        self.assertIsNone(proposal["certificate"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            model = next(x for x in self.bank if x["id"] == "4d3615c508f42288ac57a69f")
            path.write_text(json.dumps({k: model[k] for k in ("id", "A", "x", "c", "train")}))
            self.assertIsNone(run("--model", str(path), "--bounded-only", expected=2)["certificate"])
            result = run("--model", str(path))
            self.assertTrue(result["verified"])
            self.assertTrue(result["prediction"]["fallback_used"])


if __name__ == "__main__":
    unittest.main()
