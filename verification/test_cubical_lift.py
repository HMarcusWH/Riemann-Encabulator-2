"""Full-basis B3 continuations and adverse controls for the nine-sum obstruction."""

import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verification"))
import check_cubical_lift as lift

FIXTURES = ROOT / "qa/integration/beilinson-soule/cubical"


def goal(stem="mixed-zero-totals"):
    trace = json.loads((FIXTURES / f"{stem}.trace.json").read_bytes())
    # Stop the checked prefix after the root-pair phase. Retain the entire
    # authorized dictionary and use the original orbit-block groups as moves.
    groups = [s["columns"] for phase in trace["phases"][1:] for s in phase["steps"]]
    if groups:
        trace["phases"] = trace["phases"][:1]
        trace["claim"] = dict(status="residual", missing_premise="Need extra columns", blocks=[])
    return dict(trace=trace, groups=groups, old_columns=0)


def certificate(stage, success=False):
    """Fixture-specific independent witnesses. Omitted blocks have a private separating row."""
    S, T = lift.matrix(stage["S"]), lift.matrix(stage["T"])
    g = int(not success)
    y = []
    if g:
        i, v = next((i, v) for i, _, v in T.entries if not S.by_row[i])
        y = [(0, i, 1/v)]
    c = dict(I=list(range(g)), C=lift.doc(g, 1, [(0, 0, 1)] if g else []), Y=lift.doc(g, S.rows, y),
             X=lift.doc(S.columns, 1, [] if g else [(j, 0, 1) for j in range(S.columns)]))
    return dict(format=lift.linear.CERTIFICATE_FORMAT, kind="reduce", S_sha256=S.digest(),
                T_sha256=T.digest(), certificate=c)


def evidence(p, solved=True):
    seq, _ = lift.operands(p)
    certs = [certificate(stage) for stage in seq["stages"][:-1]]
    certs.append(certificate(seq["stages"][-1], success=solved))
    return {"certificates": certs}


class MixedLift(unittest.TestCase):
    def test_mixed_reassembled_with_prefix(self):
        p = goal()
        p["old_columns"] = 1
        e = evidence(p)
        r = lift.check_lift(p, e)
        self.assertEqual(r["status"], "reduced")
        self.assertTrue(r["old_BS_zero"] and r["BS_zero"])
        self.assertEqual([s["residual_dimension"] for s in r["r2"]["stages"]], [1, 0])
        self.assertEqual(r["r2"]["stages"][1]["stale_duals"], [0])
        self.assertEqual(r["descent"]["steps"], 1)
        self.assertIsNone(r["gap"])
        self.assertIn(["c41", "2"], r["chain"])
        self.assertEqual(r["conditional_on"], ["defect3-q-faces", "j-face-identification"])
        replay = lift.cube.check(dict(p["trace"], phases=[], claim=dict(status="flat", chain=r["chain"])))
        self.assertEqual(r["flattened"], replay["flattened"])

    def test_native_frozen_gap(self):
        folder = FIXTURES.parent / "cubical-lift"
        p, e = (json.loads((folder / f"{name}.json").read_bytes()) for name in ("goal", "evidence"))
        self.assertEqual(p, dict(goal(), old_columns=1))
        r = lift.check_lift(p, e)
        self.assertEqual((r["status"], r["gap"]), ("reduced", 2))
        e["gap"]["certificate"]["gap"] = 0
        with self.assertRaises(ValueError):
            lift.check_lift(p, e)

    def test_partial_enlargement(self):
        p = goal()
        p["groups"].pop()
        r = lift.check_lift(p, evidence(p, False))
        self.assertEqual(r["status"], "residual")
        self.assertTrue(r["separator"]["entries"])
        self.assertNotIn("chain", r)

    def test_nonzero_block_sums_remain_open(self):
        p = goal("b0-witness")
        seq, _, _, _, _, _, _, remainder = lift.prepare(p)
        space, _, _ = lift.cube.read(p["trace"])
        # If the residual itself were proposed as a move, BS would fail.
        self.assertEqual(len(lift.block_test(space, remainder)), 35)
        e = {"certificates": [certificate(seq["stages"][0])]}
        r = lift.check_lift(p, e)
        self.assertEqual(r["status"], "residual")
        self.assertEqual(len(r["residual"]["blocks"]), 35)
        self.assertEqual(len(r["remainder"]), 420)
        self.assertIn("nonzero total", r["missing_premise"])

    def test_mutations(self):
        p = goal("pilot-first")
        e = evidence(p)
        for attack in ("drop", "wrong_face", "fake", "nondecrease", "gap", "omit_stage", "prefix"):
            q, f = copy.deepcopy(p), copy.deepcopy(e)
            if attack == "drop":
                q["groups"][0].pop()
            elif attack == "wrong_face":
                q["trace"]["face_maps"]["records"].pop()
            elif attack == "fake":
                q["groups"][0] = q["trace"]["input_cycle"]
            elif attack == "nondecrease":
                step = dict(phase="orbit_blocks", coefficients=[], children=[])
                f["descent"] = dict(steps=[step], base=[], children={})
            elif attack == "gap":
                f["gap"] = f["certificates"][0]
            elif attack == "omit_stage":
                f["certificates"].pop(0)
            else:
                q["trace"]["input_cycle"][0][1] = "11"
            with self.assertRaises(ValueError, msg=attack):
                lift.check_lift(q, f)

    def test_altered_lift_coefficient(self):
        p = goal()
        e = evidence(p)
        e["certificates"][-1]["certificate"]["X"]["entries"][0][2] = "2"
        with self.assertRaises(ValueError):
            lift.check_lift(p, e)
