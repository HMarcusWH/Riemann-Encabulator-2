#!/usr/bin/env python3
"""Exercise the independent conditional calculus and optionally the packaged native CLI."""

import argparse
import copy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import check_conditional_proof as oracle
from check_proof_v1 import ReplayError, canonical


def bound(matrix, lower):
    return {"type": "matrixLowerBound", "matrix": matrix, "lowerBound": lower}


def assume(i):
    return {"rule": "assume", "hypothesis": i}


def add(i, j):
    return {"rule": "addLowerBounds", "left": i, "right": j}


def weaken(i, q):
    return {"rule": "weakenLowerBound", "premise": i, "lowerBound": q}


def positive(i):
    return {"rule": "positiveFromLowerBound", "premise": i}


def documents(steps, antecedents, consequent, allowed=None):
    p = {"format": oracle.PROOF_FORMAT, "steps": steps}
    g = {"format": oracle.GOAL_FORMAT, "antecedents": antecedents, "consequent": consequent}
    closed_policy = {"format": oracle.PREFIX + "rust-proof-policy-v1", "allowedAssumptions": [],
                     "allowedRules": sorted(oracle.closed.PREMISES.keys() - oracle.FILTER_RULES), "limits": dict(oracle.CEILINGS)}
    policy = {"format": oracle.POLICY_FORMAT, "allowedRules": sorted(oracle.RULES),
              "allowedAssumptions": list(antecedents) if allowed is None else allowed,
              "closedPolicy": closed_policy}
    return p, g, policy


def closed_bound():
    # Identity coordinate and zero matrix give a closed bound of zero.
    atom = bound([["0"]], "0")
    data = [
        ("m", "rationalSymmetricMatrix", [], [["0"]]),
        ("s", "rationalScalar", [], "0"),
        ("c", "orthogonalCore", ["m"], {"columns": [["1"]], "coordinates": [["1"]], "projector": [["1"]]}),
        ("e", "wholeComplementLeakage", ["c", "s"], {"eta": "0"}),
        ("l", "shiftedCorePsd", ["c", "s"], {"lower": [["1"]], "diagonal": ["0"]}),
        ("r", "spectralCoreShift", ["e", "l"], None),
    ]
    steps = [{"id": i, "rule": r, "premises": p, "witness": w} for i, r, p, w in data]
    return {"format": oracle.closed.FORMAT, "conclusion": "r", "steps": steps, "statement": atom}


class ConditionalTests(unittest.TestCase):
    binary = None

    def native(self, command, *inputs):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / f"input-{i}.json" for i in range(len(inputs))]
            for path, data in zip(paths, inputs, strict=True):
                path.write_bytes(data)
            run = subprocess.run([self.binary, command, *paths], capture_output=True, timeout=30)
        self.assertIn(run.returncode, (0, 1), run.stderr)
        value = oracle.decode(run.stdout, oracle.CEILINGS)
        return run.returncode, value

    def evaluate(self, docs, expected=None):
        raw = [value if isinstance(value, bytes) else canonical(value) for value in docs]
        if expected is None:
            with self.assertRaises(ReplayError):
                oracle.replay(*raw)
        else:
            report = oracle.replay(*raw)
            self.assertEqual(report["usedAntecedentIndices"], expected)
            self.assertEqual(report["usedAssumptions"], [docs[1]["antecedents"][i] for i in expected])
            self.assertEqual(report["statement"], docs[1]["consequent"])
            self.assertEqual(report["status"], "conditional" if expected else "established")
        if self.binary:
            code, native = self.native("verify-conditional", *raw)
            self.assertEqual(code, int(expected is None), native)
            if expected is None:
                self.assertIn(native["status"], ("rejected", "invalid_input", "unsupported", "resource_limit"))
            else:
                oracle.compare_receipt(report, native)
                self.assertEqual(native["usedAntecedentIndices"], expected)

    def test_filter_extension_is_closed_only(self):
        value = bound([["1"]], "0")
        for rule in sorted(oracle.FILTER_RULES):
            docs = documents([assume(0)], [value], value)
            docs[2]["closedPolicy"]["allowedRules"].append(rule)
            self.evaluate(docs)
        atom = {"type": "positiveRealFilterOptimum", "problemSha256": "a" * 64, "value": "1"}
        self.evaluate(documents([assume(0)], [atom], atom))
        self.evaluate(documents([assume(0)], [value], atom))

        interval = {"type": "positiveRealFilterBoundsV1", "problemSha256": "a" * 64, "lower": "1", "upper": "2"}
        self.evaluate(documents([assume(0)], [interval], interval))
        self.evaluate(documents([assume(0)], [value], interval))

    def test_exact_fractions_indices_union_and_weakening(self):
        a = bound([["1/2", "-2"], ["-2", "7"]], "1/2")
        b = bound([["1/3", "2"], ["2", "2"]], "1/3")
        unused = bound([["-20"]], "-20")
        result = {"type": "positiveDefinite", "matrix": [["5/6", "0"], ["0", "9"]]}
        self.evaluate(documents([assume(2), assume(0), add(0, 1), weaken(2, "1/7"), positive(3)],
                                [b, unused, a], result, [unused, a, b]), [0, 2])
        self.evaluate(documents([assume(0), add(0, 0)], [a],
                                bound([["1", "-4"], ["-4", "14"]], "1")), [0])
        self.evaluate(documents([assume(0), assume(0), add(0, 1)], [b],
                                bound([["2/3", "4"], ["4", "4"]], "2/3")), [0])

    def test_nested_closed_and_mixed_replay(self):
        inner = closed_bound()
        child = {"rule": "closedReplay", "proof": canonical(inner).decode()}
        assumption = bound([["2"]], "1/3")
        self.evaluate(documents([child, weaken(0, "-1")], [assumption], bound([["0"]], "-1")), [])
        self.evaluate(documents([child, assume(0), add(0, 1), positive(2)], [assumption],
                                {"type": "positiveDefinite", "matrix": [["2"]]}), [0])
        tampered = copy.deepcopy(inner)
        tampered["steps"][4]["witness"]["diagonal"] = ["1"]
        forged = {**child, "proof": canonical(tampered).decode()}
        self.evaluate(documents([forged], [], inner["statement"]))
        self.evaluate(documents([{**child, "proof": child["proof"].strip()}], [], inner["statement"]))
        denied = documents([child], [], inner["statement"])
        denied[2]["closedPolicy"]["allowedRules"].remove("shiftedCorePsd")
        self.evaluate(denied)
        budget = documents([child], [], inner["statement"])
        budget[2]["closedPolicy"]["limits"]["maxSteps"] = 6
        self.evaluate(budget)
        budget[2]["closedPolicy"]["limits"]["maxSteps"] = 7
        self.evaluate(budget, [])

    def test_typed_atoms_including_unproved_hypotheses(self):
        program = {"objective": ["1"], "constraints": [], "rhs": []}
        tree = {"nodes": [{"kind": "leaf", "cost": "-1"}], "delay": 2**32-1, "limit": "0"}
        cases = [
            {"type": "positiveDefinite", "matrix": [["0"]]},
            {"type": "notPositiveSemidefinite", "matrix": [["0"]], "witness": ["1"], "quadraticValue": "-1"},
            {"type": "uniqueGlobalMinimum", "problem": {"hessian": [["0"]], "linear": ["0"],
             "constraints": [], "rhs": []}, "value": "3/2", "point": ["0"]},
            {"type": "linearProgramOptimal", "problem": program, "value": "1", "point": ["1"]},
            {"type": "linearProgramUnbounded", "problem": program},
            {"type": "linearProgramInfeasible", "problem": program},
            {"type": "linearSystemInconsistent", "system": {"variables": 0, "matrix": [[]], "rhs": ["1"]}},
            {"type": "polynomialNonnegative", "coefficients": ["-1"]},
            {"type": "stoppingCoverExists", "problem": tree},
            {"type": "strictHighPathExists", "problem": tree},
        ]
        for atom in cases:
            with self.subTest(atom=atom["type"]):
                self.evaluate(documents([assume(0)], [atom], atom), [0])
                self.evaluate(documents([assume(0)], [{**atom, "extra": 0}], atom))

    def test_unknown_untypeable_or_unauthorized_atoms(self):
        a = bound([["1"]], "0")
        for malformed in ({"type": "unregistered"}, bound([["0", "1"], ["2", "0"]], "0"),
                          bound([["1"]], "0/2"),
                          {"type": "polynomialNonnegative", "coefficients": ["3", "0"]},
                          {"type": "positiveDefinite", "matrix": []}):
            with self.subTest(malformed=malformed):
                self.evaluate(documents([assume(0)], [a], a, [a, malformed]))
        self.evaluate(documents([assume(0)], [a], a, []))
        self.evaluate(documents([assume(0)], [a, a], a, [a]))
        self.evaluate(documents([assume(0)], [a], a, [a, a]))
        other = bound([["2"]], "0")
        self.evaluate(documents([assume(0)], [a, other], a, [a]))
        self.evaluate(documents([assume(0)], [], a, [a]))

    def test_wrong_rule_bound_matrix_index_goal_and_reachability(self):
        a, b = bound([["2"]], "1"), bound([["1", "0"], ["0", "1"]], "0")
        for steps, hypotheses, goal in [
            ([weaken(0, "0")], [a], a), ([assume(True)], [a], a), ([assume(1)], [a], a),
            ([assume(0), assume(1)], [a, b], b),
            ([assume(0), weaken(0, "4/3")], [a], a),
            ([assume(0), assume(1), add(0, 1)], [a, b], b),
            ([assume(0), positive(0)], [b], {"type": "positiveDefinite", "matrix": b["matrix"]}),
            ([assume(0), positive(0)], [a], {"type": "positiveDefinite", "matrix": [["3"]]}),
            ([assume(0), positive(0), weaken(1, "0")], [a], a),
            ([assume(0), {"rule": "axiom", "premise": 0}], [a], a),
            ([{**assume(0), "usedAssumptions": []}], [a], a),
        ]:
            with self.subTest(steps=steps):
                self.evaluate(documents(steps, hypotheses, goal))
        denied = documents([assume(0)], [a], a)
        denied[2]["allowedRules"].remove("assume")
        self.evaluate(denied)
        duplicate = documents([assume(0)], [a], a)
        duplicate[2]["allowedRules"].append("assume")
        self.evaluate(duplicate)

    def test_derived_scalar_limits_and_retained_storage(self):
        huge = "9" * 256
        a = bound([[huge]], "0")
        # The final matrix fits again after cancellation; its intermediate 2*A does not.
        opposite = bound([["-" + huge]], "0")
        self.evaluate(documents([assume(0), add(0, 0), assume(1), add(1, 2)], [a, opposite], a))
        matrix = [["1" if i == j else "0" for j in range(10)] for i in range(10)]
        a = bound(matrix, "0")
        constraints = documents([assume(0), *[weaken(i, "0") for i in range(10)]], [a], a)
        constraints[2]["closedPolicy"]["limits"]["maxWireBytes"] = max(len(canonical(constraints[i])) for i in (0, 1))
        self.evaluate(constraints)
        atoms = [bound([[str(i)]], "0") for i in range(65)]
        self.evaluate(documents([assume(0)], atoms, atoms[0]))
        self.evaluate(documents([assume(63)], atoms[:64], atoms[63]), [63])

    def test_formats_canonicality_and_receipt_comparison(self):
        a = bound([["2"]], "1")
        p, g, c = documents([assume(0)], [a], a)
        self.evaluate(({**p, "format": oracle.closed.FORMAT}, g, c))
        self.evaluate((canonical(p).replace(b"\n", b"\r\n"), g, c))
        self.evaluate((canonical(p).replace(b'"rule":', b'"rule": "assume", "rule":'), g, c))
        raw = list(map(canonical, (p, g, c)))
        report = oracle.replay(*raw)
        forged = {**report, "format": oracle.PREFIX + "conditional-receipt-v1"}
        for key in ("proofSha256", "policySha256", "goalSha256", "statement", "usedAssumptions",
                    "usedAntecedentIndices", "status", "format"):
            with self.subTest(key=key), self.assertRaises(ReplayError):
                oracle.compare_receipt(report, {**forged, key: None})
        if self.binary:
            code, receipt = self.native("verify-conditional", *raw)
            self.assertEqual(code, 0)
            code, refusal = self.native("verify", canonical(receipt), canonical(a), canonical(c["closedPolicy"]))
            self.assertEqual(code, 1, refusal)
            self.assertNotEqual(refusal["status"], "established")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, help="also check every case against this native verifier")
    args = parser.parse_args()
    ConditionalTests.binary = args.native.resolve() if args.native else None
    unittest.main(argv=[sys.argv[0]], verbosity=2)
