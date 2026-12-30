"""Polynomial algebra over Q: proposals by python-flint or SymPy, decisions by the exact checker."""

import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from encabulator_mcp import algebra, registry
from encabulator_mcp.failures import Code, ToolFailure

ROOT = Path(__file__).resolve().parents[3]
CHECKER = ROOT / "verification/check_polynomial.py"
FIXTURES = ROOT / "qa/integration/beilinson-soule"


def call(name, **args):
    params = registry.model(name).model_validate(args, strict=True)
    return registry.TOOLS[name](**params.model_dump(exclude_unset=True))


def proposers():
    found = []
    if importlib.util.find_spec("flint"):
        found.append("flint")
    if importlib.util.find_spec("sympy"):
        found.append("sympy")
    return found


class StoredReplies(unittest.TestCase):
    def test_coprime_certification_covers_each_unordered_pair(self):
        checker = algebra.checker()
        document = json.loads((ROOT / "qa/integration/polynomial/replies.json").read_bytes())
        reply = next(x for x in document["replies"] if x["operation"] == "squarefree")
        first, second, third = reply["coprimeCertificates"]
        for records in ([], [first, second], [first, first, third],
                        [first, second, dict(first, pair=[1, 0])],
                        [first, second, dict(third, pair=[1, 1])],
                        [first, second, dict(third, pair=[-2, -1])],
                        [first, second, dict(third, pair=[True, 2])],
                        [first, second, dict(third, pair=[0, 3])],
                        [first, second, dict(third, pair=[1])],
                        [first, second, dict(third, certificate=None)],
                        [first, second, dict(third, certificate=[{}])],
                        [first, second, dict(third, certificate=[{"variable": "?"}])]):
            with self.subTest(records=records), self.assertRaises(checker.PolynomialError):
                checker.replay(dict(reply, coprimeCertificates=records))
        malformed = copy.deepcopy(reply)
        del malformed["factors"][0]["certificate"]
        with self.assertRaises(checker.PolynomialError):
            checker.replay(malformed)
        repeated = copy.deepcopy(reply)
        points = next(x["certificate"] for x in repeated["coprimeCertificates"] if x["certificate"])
        points.extend(points[:1])
        with self.assertRaises(checker.PolynomialError):
            checker.replay(repeated)
        reordered = [third, dict(first, pair=[1, 0]), second]
        self.assertIn("pairwise coprime", checker.replay(dict(reply, coprimeCertificates=reordered)))
        partial = dict(reply, coprime="unchecked", complete=False)
        del partial["coprimeCertificates"]
        self.assertNotIn("pairwise coprime", checker.replay(partial))
        with self.assertRaises(checker.PolynomialError):
            checker.replay(dict(partial, complete=True))

    def test_flint_replies_replay_without_any_proposer(self):
        script = ("import runpy, sys\n"
                  "sys.modules['sympy'] = sys.modules['flint'] = None\n"
                  "checker, sys.argv[1:] = sys.argv[1], sys.argv[2:]\n"
                  "runpy.run_path(checker, run_name='__main__')\n")
        run = subprocess.run([sys.executable, "-IB", "-c", script, str(CHECKER),
                              str(ROOT / "qa/integration/polynomial/replies.json")],
                             capture_output=True, text=True, timeout=300, check=False)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        self.assertEqual(json.loads(run.stdout), {"status": "checked", "replies": 9, "claims": 28})


@unittest.skipUnless(proposers(), "needs python-flint or SymPy")
class Algebra(unittest.TestCase):
    def each(self):
        for name in proposers():
            with self.subTest(proposer=name), patch.dict(os.environ, ENCABULATOR_POLYNOMIAL_PROPOSER=name):
                yield name

    def test_checker_never_imports_a_proposer(self):
        tree = ast.parse(CHECKER.read_text(encoding="utf-8"))
        imported = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                    for alias in node.names}
        imported |= {node.module.split(".")[0] for node in ast.walk(tree)
                     if isinstance(node, ast.ImportFrom) and node.module}
        self.assertFalse(imported & {"flint", "sympy", "numpy", "scipy", "mpmath"}, imported)

    def test_acceptance_identities(self):
        for _ in self.each():
            result = call("polynomial_factor", polynomial="(y+5)^2-(y^3+17)")
            self.assertEqual(result["content"], "-1")
            self.assertEqual([(f["factor"], f["exponent"]) for f in result["factors"]],
                             [("y + 1", 1), ("y + 2", 1), ("y - 4", 1)])
            self.assertTrue(result["complete"] and result["verified"])
            split = call("polynomial_factor", polynomial="2*(y+5)")
            self.assertEqual((split["content"], split["factors"][0]["factor"]), ("2", "y + 5"))

    def test_every_encoder2_argument(self):
        document = json.loads((FIXTURES / "encoder2-arguments.json").read_bytes())
        self.assertEqual(len(document["arguments"]), 234)
        c = algebra.checker()
        ring = c.Ring(document["variables"])
        for _ in self.each():
            for argument in document["arguments"]:
                result = call("polynomial_factor", polynomial=argument["polynomial"], variables=["x", "y"])
                theirs = sorted((ring.format(ring.primitive(ring.parse(f))[1]), e) for f, e in argument["factors"])
                self.assertEqual(sorted((f["factor"], f["exponent"]) for f in result["factors"]), theirs)
                self.assertTrue(result["complete"], argument["polynomial"])

    def test_multivariate_certificates_and_replay(self):
        c = algebra.checker()
        for _ in self.each():
            result = call("polynomial_factor", polynomial="(1-a)*(1-b)*t*((t-a)*(t-b))^2*(t^2+a*b+1)",
                          variables=["t", "a", "b"])
            self.assertTrue(result["complete"])
            self.assertEqual({f["factor"]: f["exponent"] for f in result["factors"]},
                             {"t": 1, "a - 1": 1, "b - 1": 1, "t - a": 2, "t - b": 2, "t^2 + a*b + 1": 1})
            self.assertEqual(c.replay(result)[0], "product")
            changed = copy.deepcopy(result)
            changed["content"] = "2"
            with self.assertRaises(c.PolynomialError):
                c.replay(changed)
            lying = copy.deepcopy(result)
            item = next(f for f in lying["factors"] if f["factor"] == "t^2 + a*b + 1")
            item["certificate"] = {"method": "rabin", "prime": 3}
            with self.assertRaises(c.PolynomialError):
                c.replay(lying)
            square = call("polynomial_factor", polynomial="(t-a)^2*(t+b)^3*(t^2-a)", mode="squarefree")
            self.assertEqual(square["coprime"], "certified")
            self.assertEqual(sorted(f["exponent"] for f in square["factors"]), [1, 2, 3])
        open_case = call("polynomial_factor", polynomial="x^4+1")
        self.assertEqual(open_case["factors"][0]["irreducible"], "unchecked")
        self.assertFalse(open_case["complete"])

    def test_gcd_resultant_and_discriminant(self):
        for _ in self.each():
            gcd = call("polynomial_gcd", **registry.example("polynomial_gcd"))
            self.assertEqual((gcd["gcd"], gcd["cofactors"], gcd["maximal"]), ("x*y + y", ["x - 1", "y"], "certified"))
            zero = call("polynomial_gcd", polynomials=["(x+1)*(x-2)", "(x+1)*(x+3)", "0"])
            self.assertEqual((zero["gcd"], zero["cofactors"][2]), ("x + 1", "0"))
            res = call("polynomial_resultant", **registry.example("polynomial_resultant"))
            self.assertEqual(res["result"], "a^2 - b^3")
            disc = call("polynomial_resultant", f="t^5 - 3*a*t^2 + b*t - 1", variable="t")
            self.assertEqual(disc["checked"], ["discriminant"])
            quadratic = call("polynomial_resultant", f="a*t^2+b*t+1", variable="t")
            self.assertEqual(quadratic["result"], "-4*a + b^2")
        c = algebra.checker()
        wrong = dict(res, result="a^2 + b^3")
        with self.assertRaises(c.PolynomialError):
            c.replay(wrong)

    def test_parametric_family_and_strata(self):
        # (1-a)(1-b)t = A0 (t-a)(t-b) + A1 (t-b) + A2 (t-a): the family f = (1-a)(1-b)t/((t-a)(t-b)).
        for _ in self.each():
            result = call("parametric_solve", **registry.example("parametric_solve"))
            self.assertEqual((result["rank"], result["consistent"]), (3, True))
            self.assertEqual(result["numerators"], ["0", "a^2*b - a^2 - a*b + a", "-a*b^2 + a*b + b^2 - b"])
            self.assertEqual(result["denominator"], "a - b")
            self.assertEqual(result["strata"], [{"factor": "a - b", "exponent": 1, "irreducible": "certified"}])
        inconsistent = call("parametric_solve", matrix=[["1", "a"], ["1", "a"]], rhs=["1", "2"])
        self.assertFalse(inconsistent["consistent"])
        self.assertEqual((inconsistent["rank"], inconsistent["kernel"]), (1, [["-a", "1"]]))
        c = algebra.checker()
        tampered = copy.deepcopy(result)
        tampered["numerators"][1] = "a"
        with self.assertRaises(c.PolynomialError):
            c.replay(tampered)
        lower = copy.deepcopy(inconsistent)
        lower["rank"] = 2
        with self.assertRaises(c.PolynomialError):
            c.replay(lower)

    def test_refusals_are_typed(self):
        cases = [
            ("polynomial_factor", {"polynomial": "x^^2"}, Code.INVALID),
            ("polynomial_factor", {"polynomial": "x/y"}, Code.INVALID),
            ("polynomial_factor", {"polynomial": "0"}, Code.INVALID),
            ("polynomial_factor", {"polynomial": "z", "variables": ["x"]}, Code.INVALID),
            ("polynomial_factor", {"polynomial": "(x+y+z+w+1)^60"}, Code.LIMIT),
            ("polynomial_gcd", {"polynomials": ["0", "0"]}, Code.INVALID),
            ("polynomial_resultant", {"f": "x", "g": "x", "variable": "y", "variables": ["x"]}, Code.INVALID),
            ("parametric_solve", {"matrix": [["1", "2"]], "rhs": ["1", "2"]}, Code.INVALID),
        ]
        for name, args, code in cases:
            with self.subTest(name=name, args=args), self.assertRaises(ToolFailure) as caught:
                call(name, **args)
            self.assertEqual(caught.exception.code, code)
        with patch.dict(os.environ, ENCABULATOR_POLYNOMIAL_PROPOSER="maple"), self.assertRaises(ToolFailure) as caught:
            call("polynomial_factor", polynomial="x")
        self.assertEqual(caught.exception.code, Code.INVALID)
        # U3: the worker receives the validated option, so a forced provider is honoured or refused.
        from importlib.util import find_spec
        for forced in ("sympy", "flint"):
            with self.subTest(forced=forced), patch.dict(os.environ, ENCABULATOR_POLYNOMIAL_PROPOSER=forced):
                if find_spec(forced) is None:
                    with self.assertRaises(ToolFailure) as caught:
                        call("polynomial_factor", polynomial="x^2-1")
                    self.assertEqual(caught.exception.code, Code.UNAVAILABLE)
                else:
                    label = call("polynomial_factor", polynomial="x^2-1")["proposer"]
                    self.assertTrue(label.startswith("python-flint" if forced == "flint" else "SymPy"), label)

    def test_examples_and_reply_budget(self):
        for name in algebra.EXAMPLES:
            with self.subTest(name=name):
                result = call(name, **registry.example(name))
                self.assertTrue(result["verified"])
                self.assertLess(len(json.dumps(result)), 4096)


if __name__ == "__main__":
    unittest.main()
