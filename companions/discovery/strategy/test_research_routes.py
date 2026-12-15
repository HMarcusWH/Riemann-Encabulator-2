"""Check the executable strategy catalogue against the published projection."""
import ast
from copy import deepcopy
from hashlib import sha256
import inspect
import json
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest

from . import catalog, check, engine, problems

HERE = Path(__file__).resolve().parent


def literals(fn):
    nodes = ast.walk(ast.parse(textwrap.dedent(inspect.getsource(fn))))
    return {n.value for n in nodes if isinstance(n, ast.Constant) and type(n.value) is str}


def audit(rules, registry):
    if rules != registry["strategy_routes"]:
        raise ValueError("route registry drift")
    constructors = literals(engine.Search.construct)
    admissions = literals(check.check_proof)
    shape = literals(problems.shape)
    offered = {}
    for kind in sorted({k for contract in rules.values() for k in contract["input_goal_types"]}):
        if kind not in shape:
            raise ValueError("unvalidated goal")
        probe = {"kind":kind, "dimension":3, "rows":4, "operators":[1],
                 "word":[0], "points":[1], "masks":[[0,1],[0,1]]}
        probes = [probe]
        if kind == "orderedWordSumV1":
            probes.extend((dict(probe, weightTrain=[[[["1"]], [["1"]]]]*2),
                           dict(probe, weightStream={"count":4})))
        for goal in probes:
            for mode in engine.MODES:
                for choice in engine.routes(goal, mode, reusable=True):
                    if type(choice.estimate) is not int or choice.estimate < 0 or not choice.obligations:
                        raise ValueError("route lacks cost or obligation")
                    offered.setdefault(choice.name, set()).add(kind)
    if offered.keys() != rules.keys():
        raise ValueError("unreachable strategy")
    for name, contract in rules.items():
        if name not in constructors or offered[name] != set(contract["input_goal_types"]):
            raise ValueError("strategy lacks matching construction")
        if not all(contract.get(k) for k in ("hypotheses","failure","relation","preserves","output")):
            raise ValueError("incomplete strategy contract")
        # Reuse resubmits an original bound envelope to check.admit.
        if name == "research_replay":
            if contract["admission"] != "original_leaf":
                raise ValueError("unregistered replay interface")
        elif contract["admission"] not in admissions:
            raise ValueError("strategy lacks independent admission")


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads((HERE/"contract-registry.json").read_bytes())

    def test_registered_actions(self):
        audit(catalog.RULES, self.registry)
        self.assertEqual(len(self.registry["baseline_contracts"]), 202)
        # Pin the complete source inventory and upstream provenance independently of additions.
        self.registry.pop("strategy_routes")
        before = json.dumps(self.registry, sort_keys=True, separators=(",",":")).encode()
        self.assertEqual(sha256(before).hexdigest(),
                         "d71e1db9fc8f881782d26c1a50e48554d9145d92cbdbaffefec20898005fa4e7")

    def test_orphan_and_drift(self):
        for defect in ("unregistered", "admission", "input_goal_types", "hypotheses"):
            bad = deepcopy(catalog.RULES)
            if defect == "unregistered":
                bad["phantom"] = bad["ordered_words"]
            else:
                bad["ordered_words"][defect] = {
                    "admission":"unknown_oracle", "input_goal_types":["linear_solve"],
                    "hypotheses":""}[defect]
            with self.assertRaises(ValueError):
                audit(bad, {**self.registry, "strategy_routes":bad})
        with self.assertRaisesRegex(ValueError, "registry drift"):
            audit(catalog.RULES, dict(self.registry, strategy_routes={}))

    def test_unrelated_goals_and_independent_replay_are_lazy(self):
        for code in (
                "from strategy.engine import solve; solve(dict(kind='linear_solve',dimension=1,"
                "matrix=[['1']],rhs=['1']), 'auto',100,64)",
                "from strategy.check import admit"):
            result = subprocess.check_output(
                [sys.executable, "-B", "-c", code+";import sys;print(*sys.modules)"], cwd=HERE.parent)
            self.assertFalse({"strategy.commuting_words","strategy.word_check","analysis.positive_real",
                              "strategy.positive_real_search"}.intersection(result.decode().split()))


if __name__ == "__main__":
    unittest.main()
