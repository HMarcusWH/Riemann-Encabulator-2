"""Portable research cases: pack, check, diff and next (issue #52, U7 and the B6-B11 adapters).

A case is a caller-owned directory with a manifest and content-addressed objects. Every
node names a registered adapter, its independent goal, its evidence, a policy, its
scope, its allowed assumptions and ordered typed parents. Checking replays every node
in topological order with the adapter's existing checker; nothing recorded in the case
is trusted as a result. Standard library only, apart from the checkers the adapters
load by path.

    python3 -B companions/discovery/research_case.py pack --plan PLAN.json --out NEW_CASE
    python3 -B companions/discovery/research_case.py check --case CASE --expect EXPECTED.json --out NEW_REPORT.json
    python3 -B companions/discovery/research_case.py diff --old CASE_A --new CASE_B \\
        --expect-old EXPECTED_A.json --expect-new EXPECTED_B.json
    python3 -B companions/discovery/research_case.py next --case CASE --expect EXPECTED.json

**Plan.** {"format": "encabulator/research-case-plan-v1", "source_revision", "roots",
"nodes": [{"id", "adapter", "adapter_version", "goal", "evidence", "policy", "scope",
"allowed_assumptions", "parents": [{"id", "conclusion", "transformation"}], "parameters"}]}.
A goal or evidence is an inline JSON value, {"file": PATH} relative to the plan,
{"files": {NAME: PATH}} for a multi-file bundle, or "propose" where the adapter can
propose. Paths are local CLI inputs; nothing in a case can name a command or a module.

**Expected.** EXPECTED.json is written independently of the evidence:
{"format": "encabulator/research-case-expected-v1", "requested": [ids], "nodes": {id:
{"adapter", "goal_sha256", "allowed_assumptions", "conclusion"}}}. A node's goal must
have exactly the expected digest. "conclusion", when given, is compared with the
replayed conclusion.

**Statuses.** check reports replayed, rejected, blocked_parent or unavailable per node.
diff reports unchanged_replayed, changed_replayed, needs_regeneration, blocked_parent,
unavailable or rejected, with the directly changed inputs and their dependents, and it
separates a changed conclusion from a changed delivery. next ranks unresolved nodes
without unresolved ancestors by blocked requested outputs, then id. It
recommends; it approves nothing.
"""
import argparse
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from collections import Counter
from fractions import Fraction
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
CASE = "encabulator/research-case-v1"
PLAN = "encabulator/research-case-plan-v1"
EXPECTED = "encabulator/research-case-expected-v1"
REPORT = "encabulator/research-case-report-v1"
MAX_OBJECT = 64 << 20
MAX_NODES = 256
ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
SHA = re.compile(r"^[0-9a-f]{64}$")


class CaseError(ValueError):
    """A malformed case, plan or expectation: never a mathematical verdict."""


class Rejected(ValueError):
    """A replayed check failed."""


class Unavailable(RuntimeError):
    """A required checker or backend cannot run here."""


def need(ok, why, error=CaseError):
    if not ok:
        raise error(why)


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(data, what):
    def pairs(items):
        keys = [k for k, _ in items]
        need(len(keys) == len(set(keys)), f"{what}: duplicate JSON keys")
        return dict(items)

    def no_float(text):
        raise CaseError(f"{what}: floats are not allowed")
    try:
        # Legacy reports have a floating-point seconds field. It is never a proof operand.
        return json.loads(data, object_pairs_hook=pairs, parse_float=str if what == "old report" else no_float,
                          parse_constant=no_float)
    except json.JSONDecodeError as error:
        raise CaseError(f"{what}: not JSON ({error.msg})") from None


def exact(doc, keys, optional=(), what="record"):
    need(isinstance(doc, dict), f"{what} must be an object")
    need(set(keys) <= set(doc) <= set(keys) | set(optional), f"{what} needs {sorted(keys)}, has {sorted(doc)}")
    return doc


def load_module(name, path):
    path = Path(path)
    if not path.is_file():
        raise Unavailable(f"checker {path.relative_to(ROOT)} is missing")
    # Keep code local to a single pack, check or diff, with distinct identities
    # for producers and reviewers. Every witness still runs through its checker.
    state = _GRAPH_SCOPE.get()
    key = (name, path)
    if state is not None and key in state:
        return state[key]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if state is not None:
        state[key] = module
    return module


def fingerprint(paths):
    """Digest of the checker sources an adapter depends on, by repository path."""
    h = hashlib.sha256()
    for rel in sorted(paths):
        p = ROOT / rel
        h.update(rel.encode() + b"\0")
        h.update(p.read_bytes() if p.is_file() else b"<missing>")
    return h.hexdigest()


class Materialized:
    """A temporary directory holding a multi-file evidence bundle, for checkers that read files."""

    def __init__(self, files):
        self.dir = Path(tempfile.mkdtemp(prefix="research-case-"))
        for name, data in files.items():
            parts = PurePosixPath(name).parts
            need(name and not PurePosixPath(name).is_absolute() and ".." not in parts, f"bad bundle name {name}")
            target = self.dir.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

    def __enter__(self):
        return self.dir

    def __exit__(self, *exc):
        shutil.rmtree(self.dir, ignore_errors=True)


# --- adapters ---------------------------------------------------------------------------
#
# Each adapter has a version, the checker sources it depends on, an optional proposer and
# check(goal, evidence, parents, params, policy) -> (conclusion, assumptions, cost). The
# goal is independent; evidence is a JSON value or {"files": {name: bytes}}; parents maps
# parent id to its replayed record. A failed check raises Rejected.

def _analysis():
    path = str(ROOT / "companions" / "discovery" / "analysis")
    if path not in sys.path:
        sys.path.insert(0, path)
    import proof_graph
    return proof_graph


# Never retain a verified answer from a previous request. Only the canonical
# source and untrusted proposal work may be shared inside this case operation.
_GRAPH_SCOPE = ContextVar("research_case_graph_scope", default=None)


@contextmanager
def _batch_item(imports):
    """Reuse only installed checker code in a single inline batch.

    Every item gets a new graph session, budget, derived facts and adapter
    state. The cache belongs to the worker and never comes from the wire.
    """
    if imports is None:
        yield
        return
    allowed = (("_case_contract", ROOT / "verification/check_case_contract.py"),
               ("_solver_checker", ROOT / "verification/check_solver.py"))
    state = {key: imports[key] for key in allowed if key in imports}
    token = _GRAPH_SCOPE.set(state)
    try:
        yield
        imports.update((key, state[key]) for key in allowed if key in state)
    finally:
        _GRAPH_SCOPE.reset(token)


def _with_graph_session(run):
    @wraps(run)
    def scoped(*args, **kwargs):
        if _GRAPH_SCOPE.get() is not None:  # diff replays two cases in one operation
            return run(*args, **kwargs)
        token = _GRAPH_SCOPE.set({})
        try:
            return run(*args, **kwargs)
        finally:
            _GRAPH_SCOPE.reset(token)
    return scoped


def _graph_session():
    state = _GRAPH_SCOPE.get()
    if state is None:
        return None
    if "session" not in state:
        state["session"] = _analysis()._BatchSession()
    return state["session"]


def _graph_stats():
    session = (_GRAPH_SCOPE.get() or {}).get("session")
    return {"source_rebuilds": session.source_rebuilds if session else 0,
            "shared_proposals": session.shared_proposals if session else 0}


def _graph_construct(plan):
    api = _analysis()
    return api._construct(api._prepare_plan(plan), None, session=_graph_session())[0]


def _graph_verify(plan, evidence):
    api = _analysis()
    try:
        return api._verify(api._prepare_plan(plan), evidence, session=_graph_session())
    except (ValueError, ArithmeticError, TypeError, KeyError) as error:
        raise Rejected(f"graph replay: {error}") from None


class WeilSource:
    version, checkers = 1, ["companions/discovery/analysis/proof_graph.py",
                            "companions/discovery/analysis/weil_source.py",
                            "companions/discovery/analysis/matrix_bounds.py"]

    def plan(self, goal):
        return {"format": "encabulator/analysis-graph/1", "target": "source",
                "nodes": [{"id": "source", "goal": goal}]}

    def propose(self, goal, parents, params):
        return _graph_construct(self.plan(goal))

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("kind", "aperture"), what="Weil source goal")
        result = _graph_verify(self.plan(goal), evidence)
        return {"type": "canonical-weil-source", "subject_sha256": result["claim_sha256"],
                "status": result["status"]}, list(result["unresolved"]), 1


class WeilBracket:
    version, checkers = 1, WeilSource.checkers

    def plan(self, goal, parent):
        return {"format": "encabulator/analysis-graph/1", "target": "floor",
                "nodes": [{"id": "source", "goal": parent["goal"]},
                          {"id": "floor", "rule": "weil-spectrum-bracket", "parents": ["source"],
                           "parameters": goal}]}

    def _parent(self, parents):
        need(len(parents) == 1, "the bracket has one source parent")
        return next(iter(parents.values()))

    def propose(self, goal, parents, params):
        parent = self._parent(parents)
        evidence = _graph_construct(self.plan(goal, parent))
        return {"floor": evidence["proofs"]["floor"]}

    def combined(self, goal, evidence, parent):
        exact(evidence, ("floor",), what="bracket evidence")
        proofs = dict(parent["evidence"]["proofs"], floor=evidence["floor"])
        plan = self.plan(goal, parent)
        try:
            identity = _analysis()._prepare_plan(plan)[2]
        except (ValueError, TypeError, KeyError) as error:
            raise Rejected(f"bracket goal: {error}") from None
        return plan, {"format": "encabulator/analysis-graph-proof/1", "target": identity, "proofs": proofs}

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("lower", "upper"), what="bracket goal")
        plan, proof = self.combined(goal, evidence, self._parent(parents))
        result = _graph_verify(plan, proof)
        return {"type": "weil-spectrum-bracket", "lower": goal["lower"], "upper": goal["upper"],
                "claim_sha256": result["claim_sha256"], "status": result["status"]}, list(result["unresolved"]), 1


class WeilPortable:
    """The rational positive-definiteness child of a replayed bracket."""
    version, own_claim = 1, True
    checkers = WeilSource.checkers + ["verification/check_proof_v1.py"]

    def _export(self, parents, params):
        need(len(parents) == 1, "the portable child has one bracket parent")
        parent = next(iter(parents.values()))
        bracket = WeilBracket()
        plan, proof = bracket.combined(parent["goal"], parent["evidence"], bracket._parent(parent["parents"]))
        try:
            return _analysis()._export_portable(plan, proof, params["slack"], _graph_session())
        except (ValueError, ArithmeticError, TypeError, KeyError) as error:
            raise Rejected(f"portable export: {error}") from None

    def derive(self, parents, params):
        return {"statement": self._export(parents, params)[0]}

    def propose(self, goal, parents, params):
        return self._export(parents, params)[1]

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("statement",), what="portable goal")
        exact(params, ("slack",), what="portable parameters")
        oracle = load_module("_case_proof_v1", ROOT / "verification" / "check_proof_v1.py")
        try:
            oracle.replay(evidence, goal["statement"])
        except oracle.ReplayError as error:
            raise Rejected(f"proof-v1 replay: {error}") from None
        own = {"type": "rational-positive-definite", "statement_sha256": sha256(canonical(goal["statement"]))}
        bridge = None
        if parents:
            expected, _ = self._export(parents, params)
            if expected != goal["statement"]:
                raise Rejected("the child statement is not the shifted matrix of the parent bracket")
            bridge = "established from the replayed parent bracket"
        return dict(own, bridge=bridge), [], 1


def _linear():
    return load_module("_case_check_linear", ROOT / "verification" / "check_linear.py")


class LinearProgram:
    version, checkers = 1, ["verification/check_linear.py"]

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("constraints", "rhs", "objective"), what="LP goal")
        need(evidence.get("kind") == "lp", "linear_program needs LP evidence", Rejected)
        linear = _linear()
        try:
            replay = linear.check(evidence, matrix=goal["constraints"], rhs=goal["rhs"], objective=goal["objective"])
        except (linear.Rejected, KeyError, TypeError) as error:
            raise Rejected(f"LP certificate: {error}") from None
        body = evidence["certificate"]
        conclusion = {"type": "lp", "status": replay["status"]}
        if replay["status"] == "optimal":
            conclusion.update(value=replay["value"], primal=body["primal"])
        cap = policy.get("max_columns")
        if cap is not None and goal["constraints"]["columns"] > cap:
            raise Rejected(f"the policy allows at most {cap} columns")
        return conclusion, [], goal["constraints"]["columns"]


class LinearProgramPortable:
    version, own_claim = 1, True
    checkers = ["verification/check_proof_v1.py", "verification/check_linear.py"]

    @staticmethod
    def _full(pairs, n):
        out = ["0"] * n
        for k, v in pairs:
            out[k] = str(Fraction(v))
        return out

    def derive(self, parents, params):
        need(len(parents) == 1, "the portable LP child has one parent")
        parent = next(iter(parents.values()))
        problem, conclusion = parent["goal"], parent["conclusion"]
        need(conclusion["status"] == "optimal", "the parent is not an optimum", Rejected)
        columns, rows = problem["constraints"]["columns"], problem["constraints"]["rows"]
        dense = [["0"] * columns for _ in range(rows)]
        for i, j, v in problem["constraints"]["entries"]:
            dense[i][j] = str(Fraction(v))
        vec = lambda doc, n: self._full(doc["entries"], n) if isinstance(doc, dict) else [str(Fraction(v)) for v in doc]  # noqa: E731
        return {"statement": {"type": "linearProgramOptimal",
                              "problem": {"objective": vec(problem["objective"], columns), "constraints": dense,
                                          "rhs": vec(problem["rhs"], rows)},
                              "point": self._full(conclusion["primal"], columns), "value": conclusion["value"]}}

    def propose(self, goal, parents, params):
        need(len(parents) == 1, "the portable LP child has one parent")
        parent = next(iter(parents.values()))
        statement = goal["statement"]
        dual = self._full(parent["evidence"]["certificate"]["dual"], len(statement["problem"]["rhs"]))
        return {"format": "riemann-encabulator/proof-v1", "statement": statement, "conclusion": "certificate",
                "steps": [{"id": "problem", "rule": "linearProgramProblem", "premises": [],
                           "witness": statement["problem"]},
                          {"id": "certificate", "rule": "linearProgramCertificate", "premises": ["problem"],
                           "witness": {"kind": "optimal", "primal": statement["point"], "dual": dual}}]}

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("statement",), what="portable LP goal")
        bridge = None
        if parents:
            if goal["statement"] != self.derive(parents, params)["statement"]:
                raise Rejected("the portable statement is not the parent's optimum")
            bridge = "established from the replayed parent certificate"
        oracle = load_module("_case_proof_v1", ROOT / "verification" / "check_proof_v1.py")
        policy_doc = {"format": oracle.LINEAR_POLICY, "allowedAssumptions": [],
                      "allowedRules": list(oracle.LINEAR_RULES), "limits": dict(oracle.LINEAR_LIMITS)}
        try:
            oracle.replay(evidence, goal["statement"], linear_policy=policy_doc)
        except oracle.ReplayError as error:
            raise Rejected(f"proof-v1 replay: {error}") from None
        return {"type": "portable-lp-optimum", "value": goal["statement"]["value"],
                "statement_sha256": sha256(canonical(goal["statement"])), "bridge": bridge}, [], 1


class LinearCertificate:
    """Any check_linear certificate on independently supplied inputs (B0/B1 parents)."""
    version, checkers = 1, ["verification/check_linear.py"]
    INPUTS = {"exactness": ("matrix", "second"), "affine_support": ("matrix", "rhs"),
              "block_quotient": ("matrix", "second", "blocks"), "gap": ("matrix", "second"),
              "solve": ("matrix", "rhs"), "rank": ("matrix",), "reduce": ("matrix", "second")}

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("kind", "inputs"), optional=("options",), what="linear goal")
        names = self.INPUTS.get(goal["kind"])
        need(names is not None and len(goal["inputs"]) == len(names), "unsupported linear goal")
        need(evidence.get("kind") == goal["kind"], "the certificate answers another question", Rejected)
        linear = _linear()
        try:
            replay = linear.check(evidence, **dict(zip(names, goal["inputs"])), **goal.get("options", {}))
        except linear.Refused as error:
            raise Unavailable(str(error)) from None
        except (linear.Rejected, KeyError, TypeError, AttributeError) as error:
            raise Rejected(f"linear certificate: {error}") from None
        return dict(replay, type=goal["kind"]), [], 1


def _pencils():
    return load_module("_case_check_pencils", ROOT / "verification" / "check_pencils.py")


class GeneratorEnlargement:
    """B6: the cubic_pencils_221_v1 candidates and the projected solve over them."""
    version, checkers = 1, ["verification/check_pencils.py", "verification/check_linear.py"]

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("enumerator", "parameters", "target", "projection"), what="enlargement goal")
        need(goal["enumerator"] == "cubic_pencils_221_v1" and goal["target"] == "corrected-nine-sum-v1"
             and goal["projection"] == "four-times-block-totals", "unknown enumerator, target or projection")
        cp = _pencils()
        try:
            with Materialized(evidence["files"]) as folder:
                result = cp.check_projected_discovery(folder)
        except (cp.Rejected, KeyError, OSError) as error:
            raise Rejected(f"projected discovery: {error}") from None
        need(goal["parameters"] == {"radius": result["radius"], "w": result["w"]},
             "the candidates answer another enumeration", Rejected)
        return {"type": "projected-solution", "candidates": result["candidates"], "selected": result["selected"],
                "projected": result["projected"]}, [], result["candidates"]


class SignedFullLift:
    """B7: a signed chain with dY = z, as a lift of a parent solve or as a direct witness."""
    version, checkers = 1, GeneratorEnlargement.checkers

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("source_cycle", "cone_mark", "claim"), what="lift goal")
        need(goal["source_cycle"] == "corrected-nine-sum-v1" and goal["cone_mark"] == 0, "unknown cycle")
        cp = _pencils()
        files = evidence["files"]
        try:
            with Materialized(files) as folder:
                if goal["claim"] == "reconstruction":
                    need(len(parents) == 1, "a reconstruction needs its projected parent")
                    parent = next(iter(parents.values()))
                    with Materialized(parent["evidence"]["files"]) as pfolder:
                        for name in ("chain.json", "matrix.json", "target.json", "solve.json"):
                            shutil.copy(folder / name, pfolder / name)
                        result = cp.check_discovery(pfolder)["full"]
                else:
                    need(goal["claim"] == "direct_witness", "the claim is reconstruction or direct_witness")
                    result = cp.check_bundle(folder)
        except (cp.Rejected, KeyError, OSError) as error:
            raise Rejected(f"signed filling: {error}") from None
        return {"type": "signed-filling", "terms": result["terms"], "rows": result["rows"],
                "chain_sha256": result["chain_sha256"], "claim": goal["claim"]}, [], result["terms"]


class LiftCostSearch:
    """B8: projected minimum and the auxiliary-mark scan for a fixed solution."""
    version, checkers = 1, GeneratorEnlargement.checkers

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("expected", "cost_order"), what="lift cost goal")
        need(goal["cost_order"] == ["terms", "rows", "marks"], "unsupported cost order")
        cp = _pencils()
        files = evidence["files"]
        limit = policy.get("scan_limit")
        try:
            minimum = cp.check_minimum(goal["expected"], strict_json(files["support.json"], "support"))
            scan = cp.check_scan(strict_json(files["scan.json"], "scan"), goal["expected"], limit)
        except cp.Rejected as error:
            raise Rejected(str(error)) from None
        conclusions = ["minimum four in the 38 projected columns"]
        if scan["status"] == "minimum_in_domain":
            conclusions += [f"minimum {scan['incumbent']['terms']} for this fixed solution and lift domain",
                            f"{scan['incumbent']['terms']} as an upper bound for unrestricted full support"]
        else:
            conclusions += [f"{scan['incumbent']['terms']} as an upper bound only (search incomplete)"]
        return {"type": "lift-cost", "projected_minimum": minimum["minimum_support"], "scan": scan,
                "conclusions": conclusions}, [], scan["replayed"]


class Coverage:
    """B9: relative image coverage of all_sums_interval_v1."""
    version, checkers = 1, ["verification/check_relative_image.py", "verification/check_pencils.py",
                            "verification/check_linear.py"]

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("adapter", "n"), what="coverage goal")
        need(goal["adapter"] == "all_sums_interval_v1", "unknown window adapter")
        cr = load_module("_case_relative", ROOT / "verification" / "check_relative_image.py")
        cap = policy.get("max_n")
        if cap is not None and goal["n"] > cap:
            raise Unavailable(f"the policy replays windows up to n = {cap}")
        try:
            with Materialized(evidence["files"]) as folder:
                result = cr.check_window(goal["n"], folder)
        except cr.Rejected as error:
            raise Rejected(str(error)) from None
        return {"type": "coverage", **{k: result[k] for k in ("wanted", "covered", "missing")},
                "scope": "this finite window only"}, [], result["pencils"]


class JointCancellation:
    """B10: generic joint cancellation; the geometric premises stay assumptions."""
    version, checkers = 1, ["verification/check_relative_image.py"]

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("H", "G", "x"), optional=("D",), what="joint goal")
        exact(params, (), optional=("reading",), what="joint cancellation parameters")
        reading = params.get("reading", "combinatorial")
        need(reading in ("combinatorial", "geometric"), "unknown joint cancellation reading")
        need(evidence == {}, "joint cancellation uses empty evidence")
        # A missing entry in a known sparse column is zero. A missing column
        # is a different domain, so it cannot make a cycle cancel.
        changes = goal.get("D", [])
        need(isinstance(changes, list), "D must be a list of changes")
        for vector in (*goal["H"].values(), *goal["G"].values(), goal["x"], *changes):
            need(isinstance(vector, dict) and all(type(v) in (str, int) for v in vector.values()),
                 "joint cancellation expects sparse integer or rational vectors")
        for vector in (goal["x"], *changes):
            need(vector.keys() <= goal["H"].keys(),
                 "joint cancellation names an undeclared relative cell")
        cr = load_module("_case_relative", ROOT / "verification" / "check_relative_image.py")
        key = lambda s: tuple(s.split(":"))  # noqa: E731
        H = {c: {key(r): v for r, v in col.items()} for c, col in goal["H"].items()}
        G = {key(r): col for r, col in goal["G"].items()}
        try:
            result = cr.joint_cancellation(H, G, goal["x"], goal.get("D"))
        except (ValueError, ArithmeticError) as error:
            raise Rejected(str(error)) from None
        conclusion = {"type": "joint-cancellation", "status": result["status"],
                      "reading": reading, "extra_directions": result["extra_directions"]}
        if "representative" in result:
            conclusion["representative"] = result["representative"]
        # The combinatorial statement is exact. Reading it as a statement about classes needs the
        # open geometric premises, which then stay visible as assumptions.
        assumptions = [o["rule"] for o in cr.OPEN_OBLIGATIONS] if reading == "geometric" else []
        return conclusion, assumptions, len(H)


class TranslateRank:
    """B11: rank_only translate test; class conclusions carry the CLOSURE hypotheses."""
    version, checkers = 1, ["verification/check_translate_rank.py"]

    def check(self, goal, evidence, parents, params, policy):
        ct = load_module("_case_translate", ROOT / "verification" / "check_translate_rank.py")
        need(isinstance(goal, dict) and isinstance(evidence, dict) and
             set(evidence) <= {"witness","dependence"} and not set(goal).intersection(evidence),
             "translate evidence may only supply independent witnesses", Rejected)
        doc = dict(goal, **evidence)
        try:
            result = ct.check_case(doc)
        except ct.Rejected as error:
            raise Rejected(str(error)) from None
        if result.get("status") == "blocked":
            raise Unavailable("chain pilots have no audited encoder: " + "; ".join(result["open_obligations"][:3]))
        assumptions = [] if result["conclusion"] in ("matrix_only", "inconclusive") else \
            ["closure-comparison-hypotheses"]
        return {"type": "translate-rank", "r_n": result["r_n"], "bounds": result["bounds"],
                "conclusion": result["conclusion"] if isinstance(result["conclusion"], str) else "conditional"}, \
            assumptions, 1


class LaurentProduct:
    """B2: a sparse Laurent product or exact quotient over Q, multiplied back by check_laurent."""
    version, checkers = 1, ["verification/check_laurent.py", "verification/check_polynomial.py"]

    def check(self, goal, evidence, parents, params, policy):
        laurent = load_module("_case_check_laurent", ROOT / "verification" / "check_laurent.py")
        try:
            replay = laurent.check(goal, evidence)
        except laurent.Rejected as error:
            raise Rejected(f"laurent: {error}") from None
        return {"type": "laurent-" + replay["operation"], "terms": replay["terms"], "extrema": replay["extrema"],
                "checks": replay["checks"]}, [], replay["terms"]

    def propose(self, goal, parents, params):
        module = load_module("_case_laurent", ROOT / "companions" / "discovery" / "laurent.py")
        return module.prove(goal)


class SignedCubicalTrace:
    """B3: a cubical reduction trace replayed by check_cubical against the problem's own input."""
    version, checkers = 1, ["verification/check_cubical.py"]

    def check(self, goal, evidence, parents, params, policy):
        exact(goal, ("problem",), what="cubical goal")
        cubical = load_module("_case_check_cubical", ROOT / "verification" / "check_cubical.py")
        problem = goal["problem"]
        need(isinstance(problem, dict) and isinstance(evidence, dict), "the goal and the trace are objects", Rejected)
        try:
            replay = cubical.check(evidence)
            same = (evidence["domain"] == problem.get("domain") and evidence["ordered_marks"] == problem.get("ordered_marks"))
            space = cubical.Space(cubical.Group(problem["domain"]), problem["ordered_marks"])
            want = Counter()
            for (family, params_, marks), q in problem["input_cycle"]:
                key, sign = space.key(family, params_, marks)
                want[key] += sign * cubical.rational(q)
            cells = {r["id"]: (*cubical.parse_cell(space, r), r) for r in evidence["cell_basis"]}
            got = cubical.canonical_chain(cells, cubical.coefficients(cells, evidence["input_cycle"], "input"))
        except (cubical.Rejected, KeyError, TypeError, ValueError) as error:
            raise Rejected(f"cubical trace: {error}") from None
        need(same and got == {k: v for k, v in want.items() if v}, "the trace reduces another input", Rejected)
        return ({"type": "cubical-" + replay["status"], "phases": [p["steps"] for p in replay["phases"]],
                 "collected_support": replay["flattened"]["collected_support"],
                 "missing_premise": replay.get("missing_premise")}, replay["conditional_on"],
                replay["flattened"]["collected_support"])

    def propose(self, goal, parents, params):
        module = load_module("_case_cubical", ROOT / "companions" / "discovery" / "cubical.py")
        return module.reduce(goal["problem"])


class IntegerSumWindow:
    """B5: the gap of a complete integer window, by formula, literal sum or matrix."""
    version, checkers = 1, ["verification/check_integer_window.py"]

    def check(self, goal, evidence, parents, params, policy):
        window = load_module("_case_check_window", ROOT / "verification" / "check_integer_window.py")
        try:
            result = window.check(goal, evidence)
        except window.Rejected as error:
            raise Rejected(f"integer window: {error}") from None
        value = result["formula_value"] if result["formula_value"] is not None else result["materialized_gap"]
        return ({"type": "integer-window-gap", "sector": result["sector"], "value": value,
                 "comparison": result["comparison"]}, result["assumptions"], 1)

    def propose(self, goal, parents, params):
        window = load_module("_case_check_window", ROOT / "verification" / "check_integer_window.py")
        return window.evaluate(goal)


class GraphPeriods:
    """B4: finite graph periods, character projections and AF5 descent on a common quotient."""
    version, checkers = 1, ["verification/check_graph_periods.py"]

    def check(self, goal, evidence, parents, params, policy):
        graph = load_module("_case_check_graph", ROOT / "verification" / "check_graph_periods.py")
        try:
            result = graph.check(goal, evidence)
        except graph.Rejected as error:
            raise Rejected(f"graph periods: {error}") from None
        t = result["transgression"]
        return ({"type": "graph-periods", "level_id": result["level_id"], "sector": result["sector"],
                 "image_dimension": result["image_dimension"], "kernel_dimension": result["kernel_dimension"],
                 "kernel_covered": result["kernel"] == "equals the span of the supplied zero loops",
                 "transgression": t["status"], "descent": t.get("descent"), "target_zero": t.get("target_zero")},
                result["dependencies"], result["edges"])

    def propose(self, goal, parents, params):
        proposer = load_module("_case_graph_periods", ROOT / "companions" / "discovery" / "graph_periods.py")
        return proposer.prove(goal)


class DescentWitness:
    """B10 trace library: finite replay of DESCENT sections 1-2; geometric premises stay assumptions."""
    version, checkers = 1, ["verification/check_descent.py"]

    def check(self, goal, evidence, parents, params, policy):
        descent = load_module("_case_check_descent", ROOT / "verification" / "check_descent.py")
        doc = evidence if evidence is not None else goal
        if doc != goal:
            raise Rejected("descent witness: the evidence must be the goal witness itself")
        try:
            result = descent.check(doc)
        except descent.Rejected as error:
            raise Rejected(f"descent witness: {error}") from None
        remaining = len(result.get("three_plus_one", [])) if result["rule"] == "fixed_pencil" else 0
        return ({"type": "descent", "rule": result["rule"], "status": result["status"],
                 "max_output_defect": result.get("max_output_defect"), "remaining": remaining},
                result["conditional_on"], result.get("added_rows", result.get("terms", 1)))

    def propose(self, goal, parents, params):
        return goal


class FiniteReplay:
    """Closed registry. Never read a module path or function name from evidence."""
    version = 1

    def __init__(self, kind, module, method, *dependencies):
        self.kind, self.method = kind, method
        self.checkers = [f"verification/{name}.py" for name in (module, "check_linear", *dependencies)]
        if kind == "trace_recurrence":
            self.checkers.extend(sorted(p.relative_to(ROOT).as_posix()
                                        for p in (ROOT / "companions/solver/data/shtuka").glob("*.json")))
        if module == "check_operator_words":
            self.checkers.append("companions/discovery/verify.py")

    def check(self, goal, evidence, parents, params, policy):
        need(not params, "this adapter takes no optional parameters")
        try:
            checker = load_module("_case_" + self.kind, ROOT / self.checkers[0])
            result = getattr(checker, self.method)(goal, evidence)
        except ImportError as error:
            raise Unavailable(str(error)) from None
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError) as error:
            raise Rejected(f"{self.kind}: {error}") from None
        outstanding = []
        for field in ("conditional_on", "open", "open_obligations"):
            items = result.get(field, [])
            need(isinstance(items, list) and all(isinstance(item, str) for item in items),
                 "invalid checker obligations", Rejected)
            outstanding.extend(items)
        return dict(result, type=self.kind), sorted(set(outstanding)), 1


class TransferCase(FiniteReplay):
    """Keep replay independent of the optional search implementation."""

    def __init__(self, kind, checker, method, producer, proposal):
        super().__init__(kind, checker, method)
        self.producer, self.proposal = producer, proposal
        if checker == "check_tensor_transfer":
            self.checkers = self.checkers[:1]

    def try_propose(self, goal, meter=None):
        module = load_module("_propose_" + self.kind, ROOT / self.producer)
        if self.kind in ("gain_exclusion", "simultaneous_lifts"):
            return getattr(module, self.proposal)(goal, meter=meter)
        return getattr(module, self.proposal)(goal)

    def propose(self, goal, parents, params):
        need(not params, "this adapter takes no optional parameters")
        try:
            evidence = self.try_propose(goal)
        except ValueError as exc:
            raise CaseError(f"{self.kind}: {exc}") from None
        need(evidence is not None, f"{self.kind}: bounded search open", Unavailable)
        return evidence


def effort(name, conclusion, meter=None):
    """Report observed units. Unknown work stays unknown, including on an open search."""
    verified = None
    if conclusion and name == "simultaneous_lifts":
        verified = {"unit": "assignments_checked", "count": conclusion.get("assignments", 1)}
    elif conclusion and name == "gain_exclusion":
        verified = {"unit": "polynomial_obligations", "count": 2 + conclusion["admissibility_checks"]}
    elif conclusion and name == "flag_descent":
        verified = {"unit": "matrix_rows", "count": conclusion["upper_rows"] + conclusion["lower_rows"]}
    return {"search": meter or None, "verification": verified, "remaining_estimate": None,
            "budget_unit": "adapter_work"}


class ShtukaAdapter:
    """Version-one case wrapper. A verified result answers its own finite question."""
    version = 1
    kind = "shtuka"
    checkers = sorted({p.relative_to(ROOT).as_posix()
                       for pattern in ("verification/check_shtuka*.py", "companions/solver/data/shtuka/*.json",
                                       "verification/check_solver*.py", "verification/check_boardman*.py",
                                       "verification/check_composition*.py", "verification/check_ic*.py",
                                       "companions/boardman/lean/*.lean", "companions/solver/lean/*.lean")
                       for p in ROOT.glob(pattern)} | {
        "verification/check_shtuka.py", "verification/check_case_contract.py",
        "verification/check_contracted_convergence.py", "companions/solver/data/composition.json",
        "verification/check_integral_schur.py", "verification/check_linear.py",
        "companions/solver/data/catalogue.json", "companions/boardman/data/boardman-claims.json",
        "companions/boardman/lean/Boardman.lean", "companions/solver/lean/FilteredTowers.lean",
        "companions/solver/lean/KCoordinates.lean",
    })

    def check(self, goal, evidence, parents, params, policy):
        exact(params, (), what="shtuka parameters")
        exact(policy, (), what="shtuka policy")
        exact(goal, ("operation", "data"), ("parent_digests",), what="shtuka question")
        reviewer = load_module("_shtuka_checker", ROOT / "verification/check_shtuka.py")
        try:
            op = goal["operation"]
            result = reviewer.check(op, goal["data"], evidence)
        except (ValueError, KeyError, TypeError, ArithmeticError, IndexError, AssertionError) as exc:
            raise Rejected(f"shtuka replay: {exc}") from exc
        # The result hash commits to every witness, including large page tables.
        # Only checked decisions are exposed as objective fields.
        claim = dict(type="shtuka", operation=op, result_sha256=reviewer.digest(result))
        for key in ("status", "metric", "scope", "common_dimension", "greatest_shift",
                    "equivalent", "decisions", "rank", "summary", "upstream_sufficient", "exp_rank",
                    "weight", "epsilon", "simple", "stable_from", "chain_bound", "preserves"):
            if key in result:
                claim[key] = result[key]
        for side in ("original", "reduced"):
            if side in result and isinstance(result[side], dict):
                claim[side] = {k: result[side][k] for k in ("stable_from", "chain_bound",
                               "stable_by_met", "chain_at_most_met") if k in result[side]}
        return claim, [], 1


def evidence_scope(record, node, evidence, results, parents, assumptions):
    """Distinguish local validity from conditions on a stronger source claim.

    Only inference parents transmit obligations. Keep their original source
    digests, including when two different premises use the same label.
    """
    provenance = {}
    for pid in parents:
        for fact in results[pid].get("dependency_provenance", []):
            provenance[canonical(fact)] = fact

    def add(kind, label, path):
        if isinstance(label, str):
            fact = dict(kind=kind, label=label, node=node["id"], path=path,
                        goal_sha256=record["goal_sha256"], evidence_sha256=record["evidence_sha256"])
            provenance[canonical(fact)] = fact

    def collect(value, path):
        # Walk the *verified* result, omitting raw requests and untrusted
        # scheduling hints. Never treat a request for a proof as that proof.
        if isinstance(value, dict):
            for key, child in value.items():
                if key in ("goal", "source", "data", "handoffs"):
                    continue
                here = path + "." + key
                if key in ("obligations", "open_obligations", "hypotheses") and isinstance(child, list):
                    for label in child:
                        add("hypothesis" if key == "hypotheses" else "obligation", label, here)
                elif key == "source_transfer" and child == "requires_formal_composition":
                    add("obligation", child, here)
                elif isinstance(child, (dict, list)):
                    collect(child, here)
        elif isinstance(value, list):
            for i, child in enumerate(value):
                if isinstance(child, (dict, list)):
                    collect(child, f"{path}[{i}]")

    for label in assumptions:
        add("hypothesis", label, "adapter")
    if isinstance(ADAPTERS[node["adapter"]], (SolverAdapter, ShtukaAdapter)):
        collect(evidence.get("result", {}), "result")
    facts = list(provenance.values())
    record["dependency_provenance"] = facts
    record["source_obligations"] = sorted({f["label"] for f in facts if f["kind"] == "obligation"})
    record["external_hypotheses"] = sorted({f["label"] for f in facts if f["kind"] == "hypothesis"})
    level = "checked_claim"
    if record["verified_scope"] == "tower_diagnostic":
        level = "diagnostic"
    elif record["verified_scope"] == "conditional_comparison":
        level = "conditional_implication"
    elif node["adapter"] == "shtuka":
        level = "finite_computation"
    elif record["outstanding"]:
        level = "conditional"
    record["evidence_level"] = level


CALCULUS_HELPERS = {"witness.synchronize": ("witness", "energy", "range", "green", "green_identity", "projection",),
                   "green.quotient": ("green", "range", "moment", "arithmetic", "energy", "projection", "green_identity",),
                   "contour.perron": ("contour", "range", "arithmetic",),
                   "arithmetic.weighted_transfer": ("arithmetic", "range", "energy", "moment",),
                   "analytic.obstruction": ("obstruction",),
                   "series.euler_maclaurin": ("series", "range",), "tail.bound": ("series",),
                   "transform.apply": ("transform", "moment",), "analytic.poles": ("transform",),
                   "structured.operator": ("operator",),
                   "spectral.flow": ("operator",), "spectral.pair": ("operator",),
                   "energy.moment": ("moment", "energy",), "growth.bound": ("moment",),
                   "energy.literal_window": ("energy",)}


class SolverAdapter:
    """One typed mathematical statement per adapter, with no producer dependency."""
    version = 1

    def __init__(self, kind, family):
        self.kind = kind
        self.checkers = ["verification/check_solver.py", "companions/solver/data/catalogue.json",
                         "verification/check_linear.py"]
        if family != "relation":
            self.checkers.append("verification/check_solver_" + family + ".py")
        self.metered = family == "calculus" or kind in ("flag.joint", "spectral.page_ranks")
        if family == "calculus":
            self.checkers.append("companions/solver/data/calculus.json")
            self.checkers.extend("verification/check_solver_calculus_"+name+".py"
                                 for name in CALCULUS_HELPERS.get(kind, ()))
        # convergence.strong is shared by translated and indexed providers.
        if family == "boardman" or kind == "convergence.strong":
            for check in ("verification/check_solver_boardman.py", "verification/check_boardman_couples.py",
                          "verification/check_boardman_towers.py", "companions/boardman/data/boardman-claims.json",
                          "companions/boardman/lean/Boardman.lean"):
                if check not in self.checkers:
                    self.checkers.append(check)
        if kind in ("flag.joint", "spectral.page_ranks"):
            # Rational replay uses no transfer theorem or native producer.
            self.checkers.append("verification/check_solver_shtuka.py")
        elif family == "homological" or kind == "convergence.strong":
            if "verification/check_solver_homological.py" not in self.checkers:
                self.checkers.append("verification/check_solver_homological.py")
            self.checkers.extend(("companions/solver/lean/FilteredTowers.lean",
                                  "companions/solver/lean/KCoordinates.lean"))

    def check(self, goal, evidence, parents, params, policy, *, max_work=None):
        exact(params, (), what="solver parameters")
        exact(policy, (), what="solver policy")
        need(goal.get("kind") == self.kind, "wrong solver adapter")
        checker = load_module("_solver_checker", ROOT / "verification/check_solver.py")
        try:
            if max_work is not None and self.metered:
                conclusion, cost = checker.check(goal, evidence, max_work=max_work)
            else:
                conclusion, cost = checker.check(goal, evidence)
        except checker.ReplayLimit as exc:
            if max_work is not None:
                raise _Budget(str(exc)) from exc
            raise Unavailable(str(exc)) from exc
        except (ValueError, KeyError, TypeError, ArithmeticError, IndexError, AssertionError) as exc:
            raise Rejected(f"solver replay: {exc}") from exc
        return conclusion, [], cost


_SOLVER_CATALOGUE = ROOT / "companions/solver/data/catalogue.json"
SOLVER_ROUTES = json.loads(_SOLVER_CATALOGUE.read_bytes())["routes"] if _SOLVER_CATALOGUE.is_file() else []
ADAPTERS = {
    "shtuka": ShtukaAdapter(),
    "trace_recurrence": FiniteReplay("trace_recurrence", "check_recurrence_route", "check_trace",
                                     "check_law_support", "check_shtuka", "check_shtuka_applications",
                                     "check_case_contract"),
    **{r["adapter"]: SolverAdapter(r["goal"], r["family"]) for r in SOLVER_ROUTES},
    "gain_exclusion": TransferCase("gain_exclusion", "check_tensor_transfer", "check_gain",
                                    "companions/discovery/tensor_transfer.py", "propose_gain"),
    "simultaneous_lifts": TransferCase("simultaneous_lifts", "check_tensor_transfer", "check_lifts",
                                        "companions/discovery/tensor_transfer.py", "propose_lifts"),
    "flag_descent": TransferCase("flag_descent", "check_flag_descent", "check",
                                  "verification/check_flag_descent.py", "try_propose"),
    "recurrence_route": FiniteReplay("recurrence_route", "check_recurrence_route", "check", "check_law_support"),
    "operator_words": FiniteReplay("operator_words", "check_operator_words", "check", "check_distinguish_models"),
    "law_min_support": FiniteReplay("law_min_support", "check_law_support", "check"),
    "distinguish_models": FiniteReplay("distinguish_models", "check_distinguish_models", "check"),
    "cubical_lift": FiniteReplay("cubical_lift", "check_cubical_lift", "check_lift", "check_cubical",
                                  "check_enlargement", "check_pivot_trace", "pivot_common"),
    "prime_transfer": FiniteReplay("prime_transfer", "check_prime_transfer", "check_prime_transfer", "check_translate_rank"),
    "graph_chain_translate": FiniteReplay("graph_chain_translate", "check_graph_chain", "check_graph_chain", "check_translate_rank"),
    "support_enlargement": FiniteReplay("support_enlargement", "check_enlargement", "check_sequence", "pivot_common"),
    "pivot_trace": FiniteReplay("pivot_trace", "check_pivot_trace", "check_trace", "pivot_common"),
    "w3_trace": FiniteReplay("w3_trace", "check_w3_trace", "check_w3_trace", "pivot_common", "check_pivot_trace"),
    "reduction_obligations": FiniteReplay("reduction_obligations", "check_induction", "check_obligations",
                                          "pivot_common", "check_pivot_trace"),
    "circle_quotient": FiniteReplay("circle_quotient", "check_affine_cases", "check_circle", "check_graph_periods"),
    "relative_filling": FiniteReplay("relative_filling", "check_affine_cases", "check_relative", "check_graph_periods"),
    "quadratic_dependency": FiniteReplay("quadratic_dependency", "check_affine_cases", "check_quadratic_dependency",
                                          "check_graph_periods"),
    "good_place_ledger": FiniteReplay("good_place_ledger", "check_affine_cases", "check_places", "check_graph_periods"),
    "signed_primitive_image": FiniteReplay("signed_primitive_image", "check_affine_cases", "check_signed_image",
                                           "check_graph_periods"),
    **{key: FiniteReplay(key, "check_relation_maps", key)
       for key in ("pullback", "symmetry", "characters", "substitution", "lp_conflict")},
    "descent_witness": DescentWitness(),
    "graph_periods": GraphPeriods(),
    "integer_sum_window": IntegerSumWindow(),
    "signed_cubical_trace": SignedCubicalTrace(),
    "laurent_product": LaurentProduct(),
    "weil_source": WeilSource(), "weil_bracket": WeilBracket(), "weil_portable": WeilPortable(),
    "linear_program": LinearProgram(), "linear_program_portable": LinearProgramPortable(),
    "linear_certificate": LinearCertificate(),
    "generator_enlargement": GeneratorEnlargement(), "signed_full_lift": SignedFullLift(),
    "lift_cost_search": LiftCostSearch(), "relative_image_coverage": Coverage(),
    "joint_face_cancellation": JointCancellation(), "disjoint_translate_rank": TranslateRank(),
}


# --- pack -----------------------------------------------------------------------------

NODE_KEYS = ("id", "adapter", "adapter_version", "goal", "evidence", "policy", "scope", "allowed_assumptions",
             "parents", "parameters")
RECORD_KEYS = ("id", "adapter", "adapter_version", "goal_ref", "evidence_ref", "policy_ref", "scope",
               "allowed_assumptions", "parents", "parameters", "checker_sha256")


def _parent_shape(parent):
    exact(parent, ("id", "conclusion", "transformation"), ("role", "rule"), what="parent")
    need(all(isinstance(v, str) and v for v in parent.values()), "parent fields must be nonempty strings")
    need(parent.get("role", "schedule") in ("schedule", "hint", "inference"), "unknown relationship")
    need(("rule" in parent) == (parent.get("role") == "inference"), "only an inference needs a rule")


def _method_hint(method):
    """Check integrity only. The planner verifies the source when it reuses this hint."""
    need(isinstance(method, dict) and method.get("format") == "encabulator/orbit-method-v1",
         "unknown method hint")
    body = {k: v for k, v in method.items() if k != "sha256"}
    # Orbit methods use the law bank encoding without a final newline.
    need(sha256(canonical(body)[:-1]) == method.get("sha256"), "method hint digest mismatch")
    return method


def _node_shape(node, keys):
    optional = ("proposal", "method") if keys == NODE_KEYS else ("method_ref",)
    exact(node, keys, optional=optional, what=f"node {node.get('id') if isinstance(node, dict) else node!r}")
    need(isinstance(node["id"], str) and ID.match(node["id"]), f"bad node id {node['id']!r}")
    need(node["adapter"] in ADAPTERS, f"unknown adapter {node['adapter']}")
    need(type(node["adapter_version"]) is int and node["adapter_version"] == ADAPTERS[node["adapter"]].version,
         f"unknown mandatory version of {node['adapter']}")
    need(isinstance(node["scope"], str), "a scope is a string")
    need(isinstance(node["allowed_assumptions"], list) and all(isinstance(a, str) for a in node["allowed_assumptions"])
         and isinstance(node["parameters"], dict) and isinstance(node["parents"], list), "bad node fields")
    if "method" in node or "method_ref" in node:
        need(node["adapter"] == "recurrence_route", "orbit method requires a recurrence")
        if "method" in node:
            _method_hint(node["method"])
    if "proposal" in node:
        need(node["evidence"] == "propose" and node["adapter"] == "reduction_obligations",
             "proposal options apply only to reduction_obligations generation")
        exact(node["proposal"], ("seeds", "source_revision"), what="proposal options")
    names = []
    for parent in node["parents"]:
        _parent_shape(parent)
        names.append(parent["id"])
    need(len(names) == len(set(names)), f"{node['id']} repeats a parent")


def topological(nodes):
    """Nodes in dependency order, keeping input order among independent nodes."""
    ids = {n["id"]: n for n in nodes}
    need(len(ids) == len(nodes), "node ids repeat")
    order, done, active = [], set(), set()

    def visit(node):
        need(node["id"] not in active, f"a cycle passes through {node['id']}")
        if node["id"] in done:
            return
        active.add(node["id"])
        for parent in node["parents"]:
            need(parent["id"] in ids, f"{node['id']} names a missing parent {parent['id']}")
            visit(ids[parent["id"]])
        active.discard(node["id"])
        done.add(node["id"])
        order.append(node)
    for node in nodes:
        visit(node)
    return order


def _plan_value(value, base, what):
    if isinstance(value, dict) and set(value) == {"file"}:
        return "json", strict_json((base / value["file"]).read_bytes(), what)
    if isinstance(value, dict) and set(value) == {"files"}:
        return "files", {name: (base / path).read_bytes() for name, path in sorted(value["files"].items())}
    return "json", value


def cache_key(node, goal, policy, parents):
    return sha256(canonical({"adapter": node["adapter"], "version": node["adapter_version"], "goal": goal,
                             "policy": policy, "parameters": node["parameters"],
                             "proposal": node.get("proposal", {}), "edges": node["parents"],
                             "parents": {k: v["conclusion_sha256"] for k, v in parents.items()},
                             "checker": fingerprint(ADAPTERS[node["adapter"]].checkers),
                             "python": list(sys.version_info[:3])}))


class Incomplete(Unavailable):
    """The run has an independent recovery directory. No case was published."""

    def __init__(self, path, rows):
        self.path, self.rows = path, rows
        super().__init__("unfinished proposals, see progress.json")


def _atomic_json(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(canonical(value))
    os.replace(tmp.name, path)


class Progress:
    """Scratch directory with a portable plan and untrusted proposal candidates."""

    def __init__(self, out, raw, plan, base, *, frozen=False):
        self.path = Path(tempfile.mkdtemp(prefix=Path(out).name + ".incomplete-", dir=Path(out).parent))
        self.rows = {}
        self.plan_hash = sha256(raw)
        self.cache = self.path / "candidates"
        self.cache.mkdir()
        (self.path / "inputs").mkdir()

        def snapshot(relative):
            data = _read_bounded(base / relative)
            name = "inputs/" + sha256(data)
            if frozen:
                need(relative == name, "frozen input differs from its recorded digest")
            if not (self.path / name).exists():
                (self.path / name).write_bytes(data)
            return name

        # Freeze the exact bytes that pack will read, including local bundles.
        try:
            for node in plan["nodes"]:
                for key in ("goal", "evidence", "policy"):
                    ref = node[key]
                    if isinstance(ref, dict) and set(ref) == {"file"}:
                        ref["file"] = snapshot(ref["file"])
                    elif isinstance(ref, dict) and set(ref) == {"files"}:
                        ref["files"] = {k: snapshot(v) for k, v in ref["files"].items()}
            self.frozen_hash = sha256(canonical(plan))
            _atomic_json(self.path / "plan.json", plan)
            self.save()
        except BaseException:
            shutil.rmtree(self.path)
            raise

    def save(self):
        _atomic_json(self.path / "progress.json", {
            "format": "encabulator/incomplete-run-v1", "plan_sha256": self.plan_hash,
            "frozen_plan_sha256": self.frozen_hash,
            "nodes": self.rows, "published": False,
            "next": [nid for nid, row in self.rows.items() if row["status"] in ("open", "interrupted", "running")],
            "action": "resume --run RUN --out NEW_CASE. Supply --plan NEW_PLAN to revise open goals."})


def _propose(node, adapter, goal, parents, meter):
    if isinstance(adapter, TransferCase):
        return adapter.try_propose(goal, meter)
    if hasattr(adapter, "propose"):
        return adapter.propose(goal, parents, node["parameters"])
    producers = load_module("_case_producers", ROOT / "companions/discovery/case_producers.py")
    need(node["adapter"] in producers.DIRECT, f"{node['adapter']} has no proposer")
    try:
        return producers.propose(node["adapter"], goal, node.get("proposal", {}), meter=meter)
    except RuntimeError as error:
        raise Unavailable(str(error)) from None


@_with_graph_session
def pack(plan_path, out, cache=None, resume=None):
    """Build a case directory from a plan. Proposals run here and are checked; check replays again."""
    plan_path = Path(plan_path)
    raw = plan_path.read_bytes()
    plan = strict_json(raw, "plan")
    exact(plan, ("format", "source_revision", "roots", "nodes"), what="plan")
    need(plan["format"] == PLAN, "unknown plan format")
    need(isinstance(plan["nodes"], list) and 0 < len(plan["nodes"]) <= MAX_NODES, "a plan has 1 to 256 nodes")
    for node in plan["nodes"]:
        _node_shape(node, NODE_KEYS)
    order = topological(plan["nodes"])
    need(set(plan["roots"]) <= {n["id"] for n in order}, "a root is not a node")
    need(not os.path.lexists(out), "case destination already exists")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    prior = None
    frozen = False
    if resume is not None:
        progress = strict_json(_read_bounded(Path(resume) / "progress.json"), "run")
        need(progress.get("format") == "encabulator/incomplete-run-v1", "unknown run format")
        prior = Path(resume) / "candidates"
        frozen = plan_path.resolve() == (Path(resume) / "plan.json").resolve()
        if frozen and "frozen_plan_sha256" in progress:
            need(sha256(raw) == progress["frozen_plan_sha256"],
                 "frozen plan changed, use --plan with a separate revised plan")
    run = Progress(out, raw, plan, plan_path.parent, frozen=frozen)
    base = run.path
    objects, records, retained, stats = {}, [], {}, {"proposed": 0, "cache_replayed": 0}

    def store(kind, value, fmt):
        if kind == "files":
            members = {name: store("bytes", data, "bytes")["sha256"] for name, data in value.items()}
            return store("json", {"format": "encabulator/research-case-files-v1", "files": members}, "files")
        data = value if kind == "bytes" else canonical(value)
        need(len(data) <= MAX_OBJECT, "an object exceeds 64 MiB")
        digest = sha256(data)
        objects.setdefault(digest, (data, set()))[1].add(fmt)
        return {"sha256": digest, "bytes": len(data), "format": fmt}

    by_id = {n["id"]: n for n in order}

    def settle(nid):
        """Check supplied evidence only when a derived goal or a proposal needs the conclusion."""
        item = retained[nid]
        if "conclusion" not in item:
            node = by_id[nid]
            for parent in item["parents"]:
                settle(parent)
            try:
                item["conclusion"] = ADAPTERS[node["adapter"]].check(item["goal"], item["evidence"], item["parents"],
                                                                     node["parameters"], item["policy"])[0]
            except (Rejected, Unavailable, CaseError, KeyError, TypeError) as error:
                raise CaseError(f"{nid} does not replay, so its children cannot be derived: {error}") from None
            item["conclusion_sha256"] = sha256(canonical(item["conclusion"]))
        return item

    def process(node, row, meter):
        adapter = ADAPTERS[node["adapter"]]
        parents = {p["id"]: retained[p["id"]] for p in node["parents"]
                   if p.get("role", "inference") == "inference"}
        _, policy = _plan_value(node["policy"], base, f"{node['id']} policy")
        if node["goal"] == "derive" or node["evidence"] == "propose":
            for parent in parents:
                settle(parent)
        if node["goal"] == "derive":
            need(hasattr(adapter, "derive"), f"{node['adapter']} cannot derive its goal")
            goal = adapter.derive(parents, node["parameters"])
        else:
            kind, goal = _plan_value(node["goal"], base, f"{node['id']} goal")
            need(kind == "json", "a goal is one JSON value")
        row["goal_sha256"] = sha256(canonical(goal))
        conclusion = False
        if node["evidence"] == "propose":
            ekind, evidence = "json", None
            key = cache_key(node, goal, policy, parents)
            for directory in (prior, cache):
                if directory is None:
                    continue
                hit = Path(directory) / f"{key}.json"
                if hit.is_file():
                    try:
                        candidate = strict_json(_read_bounded(hit), "cached evidence")
                        if node["adapter"] == "reduction_obligations":
                            # The same theorem accepts many seed sets. Bind the requested provenance too.
                            pinned = dict(seeds=candidate["seeds"], source_revision=candidate["source"])
                            if canonical(pinned) != canonical(node.get("proposal")):
                                continue
                        conclusion, _, cost = adapter.check(goal, candidate, parents, node["parameters"], policy)
                    except (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError, RecursionError):
                        continue
                    evidence = candidate
                    stats["cache_replayed"] += 1
                    row["from_cache"] = True
                    break
            if evidence is None:
                evidence = _propose(node, adapter, goal, parents, meter)
                if evidence is None:
                    raise Unavailable(f"{node['adapter']}: bounded search open")
                stats["proposed"] += 1
                conclusion, _, cost = adapter.check(goal, evidence, parents, node["parameters"], policy)
                if cache is not None:
                    Path(cache).mkdir(parents=True, exist_ok=True)
                    _atomic_json(Path(cache) / f"{key}.json", evidence)
            _atomic_json(run.cache / f"{key}.json", evidence)
            row.update(status="proposal_checked", candidate=f"candidates/{key}.json", work=cost,
                       effort=effort(node["adapter"], conclusion, meter))
        else:  # supplied evidence is packed as given; check reports any failure
            ekind, evidence = _plan_value(node["evidence"], base, f"{node['id']} evidence")
            evidence = evidence if ekind == "json" else {"files": evidence}
            row.update(status="supplied", action="replay against independent expectations")
        retained[node["id"]] = {"goal": goal, "evidence": evidence, "parents": parents, "policy": policy}
        if conclusion is not False:
            retained[node["id"]].update(conclusion=conclusion, conclusion_sha256=sha256(canonical(conclusion)))
        records.append({"id": node["id"], "adapter": node["adapter"], "adapter_version": node["adapter_version"],
                        "goal_ref": store("json", goal, "goal"),
                        "evidence_ref": store("files", evidence["files"], "evidence")
                        if ekind == "files" else store("json", evidence, "evidence"),
                        "policy_ref": store("json", policy, "policy"), "scope": node["scope"],
                        "allowed_assumptions": node["allowed_assumptions"], "parents": node["parents"],
                        "parameters": node["parameters"], "checker_sha256": fingerprint(adapter.checkers)})
        if "method" in node:
            records[-1]["method_ref"] = store("json", node["method"], "method")

    for node in order:
        nid = node["id"]
        blocked = [p["id"] for p in node["parents"] if p.get("role") != "hint" and p["id"] not in retained]
        if blocked:
            run.rows[nid] = dict(status="blocked", parents=blocked, action="resume after the named parents")
            run.save()
            continue
        row = run.rows[nid] = dict(status="running", adapter=node["adapter"])
        meter = {}
        run.save()
        try:
            process(node, row, meter)
        except (Unavailable, KeyboardInterrupt) as error:
            row.update(status="open" if isinstance(error, Unavailable) else "interrupted",
                       reason=str(error) or "interrupted", effort=effort(node["adapter"], None, meter),
                       action="retry with the required backend or revise this goal and its expectation")
            if isinstance(error, KeyboardInterrupt):
                run.save()
                raise Incomplete(run.path, run.rows) from None
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError, OSError) as exc:
            row.update(status="invalid", reason=str(exc))
            run.save()
            raise CaseError(f"{nid}: {exc}. Progress saved in {run.path}") from None
        run.save()
    if len(records) != len(order):
        raise Incomplete(run.path, run.rows)
    manifest = {"format": CASE, "source_revision": plan["source_revision"],
                "producers": {"research_case": 1,
                              **{n: ADAPTERS[n].version for n in sorted({r["adapter"] for r in records})}},
                "nodes": records, "roots": plan["roots"],
                "objects": {d: {"path": f"objects/{d}", "bytes": len(data), "formats": sorted(fmts)}
                            for d, (data, fmts) in sorted(objects.items())}}
    write_case(out, manifest, {d: data for d, (data, _) in objects.items()}, sha256(raw))
    stats["effort"] = {nid: r["effort"] for nid, r in run.rows.items() if "effort" in r}
    shutil.rmtree(run.path, ignore_errors=True)
    stats["analytic_session"] = _graph_stats()
    return manifest, stats


def write_case(out, manifest, objects, request):
    """Publish a case directory with one no-replace rename, after reading it back."""
    src = ROOT / "companions" / "mcp" / "src"
    if src.is_dir() and str(src) not in sys.path:
        sys.path.insert(0, str(src))
    from encabulator_mcp.linear_export import Bundle
    with Bundle(out, {"plan_sha256": request}) as bundle:
        for digest, data in sorted(objects.items()):
            bundle.write(f"objects/{digest}", data, limit=MAX_OBJECT)
        bundle.write("manifest.json", canonical(manifest))
        bundle.verify_inventory()
        read_case(bundle.stage)
        bundle.publish()


# --- reading and checking ---------------------------------------------------------------

def _read_bounded(path):
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        need(size <= MAX_OBJECT, "case document exceeds the object budget")
        data = stream.read(size + 1)
    need(len(data) == size, "case document changed during read")
    return data


def _manifest_order(manifest):
    """Validate metadata shared by in-memory inventory and offline replay."""
    exact(manifest, ("format", "source_revision", "producers", "nodes", "roots", "objects"), what="manifest")
    need(manifest["format"] == CASE, "unknown case format")
    need(isinstance(manifest["producers"], dict)
         and all(type(v) is int for v in manifest["producers"].values())
         and manifest["producers"].get("research_case") == 1, "unknown mandatory research_case version")
    need(isinstance(manifest["nodes"], list) and 0 < len(manifest["nodes"]) <= MAX_NODES, "1 to 256 nodes")
    need(isinstance(manifest["objects"], dict), "the object table must be a mapping")
    for digest, entry in manifest["objects"].items():
        exact(entry, ("path", "bytes", "formats"), what="object entry")
        need(isinstance(entry["formats"], list) and entry["formats"]
             and all(isinstance(fmt, str) for fmt in entry["formats"])
             and entry["formats"] == sorted(set(entry["formats"]))
             and set(entry["formats"]) <= {"goal", "evidence", "policy", "files", "bytes", "method"}, "unknown object format")
        need(SHA.fullmatch(digest) and entry["path"] == f"objects/{digest}", "objects are content-addressed")
        need(type(entry["bytes"]) is int and 0 <= entry["bytes"] <= MAX_OBJECT, "invalid object length")
    for record in manifest["nodes"]:
        _node_shape(record, RECORD_KEYS)
        need(manifest["producers"].get(record["adapter"]) == record["adapter_version"], "producer versions differ")
        for kind in ("goal", "evidence", "policy", "method"):
            if kind == "method" and "method_ref" not in record:
                continue
            what = f"{record['id']} {kind}"
            ref = exact(record[kind + "_ref"], ("sha256", "bytes", "format"), what=what)
            need(ref["format"] == kind or (kind == "evidence" and ref["format"] == "files"),
                 f"wrong object format for {what}")
            entry = manifest["objects"].get(ref["sha256"])
            need(entry is not None and ref["format"] in entry["formats"]
                 and type(ref["bytes"]) is int and ref["bytes"] == entry["bytes"], f"{what} is missing or inconsistent")
    order = topological(manifest["nodes"])
    need(isinstance(manifest["roots"], list) and set(manifest["roots"]) <= {n["id"] for n in order},
         "a root is not a node")
    return order


def read_case(folder):
    """The manifest and every object, with exact inventory, digests and node shape checks."""
    folder = Path(folder)
    manifest = strict_json(_read_bounded(folder / "manifest.json"), "manifest")
    order = _manifest_order(manifest)
    objects = {}
    for digest, entry in manifest["objects"].items():
        path = folder / "objects" / digest
        need(path.is_file() and not path.is_symlink(), f"object {digest[:12]} is missing")
        data = _read_bounded(path)
        need(len(data) == entry["bytes"] and sha256(data) == digest, f"object {digest[:12]} changed")
        objects[digest] = data
    present = sorted(p.name for p in (folder / "objects").iterdir())
    need(present == sorted(manifest["objects"]), "the objects directory has missing or extra files")
    extra = sorted(p.name for p in folder.iterdir() if p.name not in ("manifest.json", "objects"))
    need(not extra, f"the case has unlisted entries {extra}")
    referenced = {}

    def value(r, what):
        referenced.setdefault(r["sha256"], set()).add(r["format"])
        doc = strict_json(objects[r["sha256"]], what)
        if r["format"] == "files":
            exact(doc, ("format", "files"), what="file set")
            need(doc["format"] == "encabulator/research-case-files-v1" and isinstance(doc["files"], dict),
                 "unknown file set format")
            for member in doc["files"].values():
                need(member in objects and "bytes" in manifest["objects"][member]["formats"], "a bundle file is missing")
                referenced.setdefault(member, set()).add("bytes")
            return {"files": {name: objects[d] for name, d in doc["files"].items()}}
        return doc
    loaded = {n["id"]: {k: value(n[f"{k}_ref"], f"{n['id']} {k}") for k in ("goal", "evidence", "policy")}
              for n in order}
    for node in order:
        if "method_ref" in node:
            method = value(node["method_ref"], "method")
            loaded[node["id"]]["method"] = _method_hint(method)
    need(set(referenced) == set(objects), "the case has unreferenced objects")
    need(all(sorted(referenced[d]) == manifest["objects"][d]["formats"] for d in objects),
         "an object declares a format no record uses")
    return manifest, order, loaded


def read_expected(path_or_doc):
    doc = path_or_doc if isinstance(path_or_doc, dict) else strict_json(_read_bounded(Path(path_or_doc)), "expected")
    exact(doc, ("format", "requested", "nodes"), optional=("max_work",), what="expected")
    need(doc["format"] == EXPECTED, "unknown expected format")
    need(type(doc.get("max_work", 1)) is int and doc.get("max_work", 1) > 0, "max_work is a positive integer")
    need(isinstance(doc["nodes"], dict) and isinstance(doc["requested"], list)
         and all(isinstance(n, str) for n in doc["requested"]), "invalid expected nodes or request")
    need(len(doc["requested"]) == len(set(doc["requested"])), "requested outputs repeat")
    for nid, entry in doc["nodes"].items():
        exact(entry, ("adapter", "goal_sha256", "allowed_assumptions"), optional=("conclusion", "objective", "parents", "scope"),
              what=f"expected {nid}")
        need(isinstance(entry["goal_sha256"], str)
             and (entry["goal_sha256"] == "derived" or SHA.fullmatch(entry["goal_sha256"])),
             "a goal digest or 'derived'")
        need(isinstance(entry["allowed_assumptions"], list)
             and all(isinstance(a, str) for a in entry["allowed_assumptions"]),
             "expected allowed_assumptions must be a list of strings")
        need(isinstance(entry.get("conclusion", {}), dict), "expected conclusion must be an object")
        if "scope" in entry:
            need(isinstance(entry["scope"], str), "expected scope must be a string")
        if "parents" in entry:
            need(isinstance(entry["parents"], list), "expected parents must be a list")
            for edge in entry["parents"]:
                _parent_shape(edge)
        if "objective" in entry:
            obj = exact(entry["objective"], ("scope", "conclusion", "allowed_assumptions"),
                        ("allowed_hypotheses", "allowed_source_obligations"), what="objective")
            for key in ("allowed_hypotheses", "allowed_source_obligations"):
                need(type(obj.get(key, [])) is list and all(type(v) is str for v in obj.get(key, [])),
                     "expected an explicit list of strings for " + key)
            need(isinstance(obj["scope"], str) and obj["scope"]
                 and isinstance(obj["conclusion"], dict) and obj["conclusion"]
                 and isinstance(obj["allowed_assumptions"], list)
                 and all(isinstance(a, str) for a in obj["allowed_assumptions"]),
                 "an objective needs a scope, nonempty conclusion and explicit premise list")
    need(all(r in doc["nodes"] for r in doc["requested"]), "a requested output has no expectation")
    return doc


class _Blocked(Exception):
    pass


class _Budget(Exception):
    pass


def check_case(folder, expected):
    """Replay every node in order. Nothing recorded as a verdict is read."""
    return _case_view(folder, read_expected(expected))[1]


def _case_view(folder, expected, report=None):
    """Keep the node order and decisions together from a single read of the case."""
    manifest, order, loaded = read_case(folder)
    pins = dict(manifest_sha256=sha256(canonical(manifest)), expected_sha256=sha256(canonical(expected)))
    if report is None:
        report = _check_loaded(manifest, order, loaded, expected)
        report.update(pins)
    else:
        # A recorded check can have the same object digests but different edges,
        # premise permissions, or objectives. Historical reports predate the pins.
        for key, digest in pins.items():
            need(key not in report or report[key] == digest, "old report differs in " + key)
        old = {r["id"]: r for r in report["nodes"]}
        need(report.get("format") == REPORT and old.keys() == loaded.keys()
             and report["case_source_revision"] == manifest["source_revision"]
             and report["requested"] == expected["requested"]
             and all(old[node["id"]][k + "_sha256"] == node[k + "_ref"]["sha256"]
                     for node in order for k in ("goal", "policy", "evidence")),
             "old report does not describe this case")
    return order, report


@_with_graph_session
def _check_loaded(manifest, order, loaded, expected):
    """Common replay after file validation or independently bound in-memory inputs."""
    contract = load_module("_case_contract", ROOT / "verification/check_case_contract.py")
    results, retained, spent = {}, {}, 0
    budget = expected.get("max_work")
    for node in order:
        nid, adapter = node["id"], ADAPTERS[node["adapter"]]
        record = {"id": nid, "adapter": node["adapter"], "scope": node["scope"],
                  "goal_sha256": node["goal_ref"]["sha256"], "evidence_sha256": node["evidence_ref"]["sha256"],
                  "policy_sha256": node["policy_ref"]["sha256"], "recorded_checker_sha256": node["checker_sha256"],
                  "checker_sha256": fingerprint(adapter.checkers), "parents": [p["id"] for p in node["parents"]],
                  "delivery": {"location": "offline", "objects": [node["goal_ref"]["sha256"], node["evidence_ref"]["sha256"]],
                               "bytes": node["goal_ref"]["bytes"] + node["evidence_ref"]["bytes"],
                               "route": f"{node['adapter']} v{node['adapter_version']}"}}
        if "method_ref" in node:
            record["method_hint_sha256"] = node["method_ref"]["sha256"]
        want = expected["nodes"].get(nid)
        blocked = [p["id"] for p in node["parents"]
                   if p.get("role") != "hint" and results[p["id"]]["status"] != "replayed"]
        record["relationships"] = [dict(p, role=p.get("role", "legacy")) for p in node["parents"]]
        start = time.perf_counter()
        try:
            if budget is not None and spent >= budget:
                raise _Budget(f"the case budget of {budget} work units was spent before this node")
            need(want is not None, f"{nid} is not in the expected statement", Rejected)
            need(want["adapter"] == node["adapter"], "the adapter differs from the expected one", Rejected)
            derived = want["goal_sha256"] == "derived"
            need(derived or want["goal_sha256"] == node["goal_ref"]["sha256"], "the goal is not the expected question",
                 Rejected)
            need("scope" not in want or node["scope"] == want["scope"], "scope label changed", Rejected)
            if blocked and not (getattr(adapter, "own_claim", False) or isinstance(adapter, FiniteReplay)):
                raise _Blocked(blocked)
            for parent in node["parents"]:
                if results[parent["id"]]["status"] == "replayed" and parent.get("role") != "hint":
                    got = results[parent["id"]]["conclusion"]["type"]
                    need(got == parent["conclusion"], f"parent {parent['id']} concludes {got}, not {parent['conclusion']}",
                         Rejected)
            parents = {p["id"]: retained[p["id"]] for p in node["parents"]
                       if p["id"] not in blocked and p.get("role", "inference") == "inference"}
            def check_with(premises):
                limits = {}
                if isinstance(adapter, SolverAdapter) and adapter.metered:
                    limits["max_work"] = 100_000 if budget is None else budget - spent
                return adapter.check(loaded[nid]["goal"], loaded[nid]["evidence"], premises,
                                     node["parameters"], loaded[nid]["policy"], **limits)

            failed_bridge = None
            try:
                conclusion, assumptions, cost = check_with(parents)
            except (Rejected, CaseError, KeyError) as error:
                if not parents or not getattr(adapter, "own_claim", False):
                    raise
                # A stale export can still be a valid standalone proof.
                failed_bridge = str(error)
                conclusion, assumptions, cost = check_with({})
            outstanding = sorted({a for p in parents for a in results[p]["outstanding"]} | set(assumptions))
            disallowed = [a for a in outstanding if a not in want["allowed_assumptions"]
                          or a not in node["allowed_assumptions"]]
            need(not disallowed, f"assumptions not allowed here: {disallowed}", Rejected)
            if "conclusion" in want:
                differs = [k for k, v in want["conclusion"].items() if k not in conclusion or canonical(conclusion[k]) != canonical(v)]
                need(not differs, f"the replayed conclusion differs from the expected one in {differs}", Rejected)
            if budget is not None and spent + cost > budget:
                raise _Budget(f"the next node exceeds the remaining {budget - spent} work units")
            spent += cost
            record.update(status="replayed", conclusion=conclusion, outstanding=outstanding, cost=cost,
                          conclusion_sha256=sha256(canonical(conclusion)))
            record["effort"] = effort(node["adapter"], conclusion)
            record["verified_scope"] = contract.verified_scope(node["adapter"], loaded[nid]["goal"])
            evidence_scope(record, node, loaded[nid]["evidence"], results, parents, assumptions)
            unclassified = {pid for p in parents for pid in results[p].get("unclassified_edges_at", [])}
            if any("role" not in p for p in node["parents"]):
                unclassified.add(nid)
            if unclassified:
                record["unclassified_edges_at"] = sorted(unclassified)
            try:
                if failed_bridge is not None:
                    raise ValueError(failed_bridge)
                contract.bridges(node, want, parents, loaded[nid]["goal"], conclusion, loaded[nid]["evidence"])
                if any(p.get("role") == "inference" for p in node["parents"]):
                    record["inference"] = "checked"
            except ValueError as exc:
                record.update(status="own_claim_only", phase="inference", inference="unproved",
                              first_failure=str(exc), blocked_parents=blocked)
            if blocked or (derived and not conclusion.get("bridge")):
                record.update(status="own_claim_only", blocked_parents=blocked,
                              note="the node's own statement replays; nothing about its parents is established")
            retained[nid] = {"goal": loaded[nid]["goal"], "evidence": loaded[nid]["evidence"], "conclusion": conclusion,
                             "conclusion_sha256": record["conclusion_sha256"],
                             "parents": parents}
        except _Blocked as error:
            record.update(status="blocked_parent", phase="parents", blocked_parents=error.args[0], outstanding=[])
        except _Budget as error:
            record.update(status="unavailable", phase="budget", first_failure=str(error), outstanding=[])
        except Rejected as error:
            record.update(status="rejected", phase="replay", first_failure=str(error), outstanding=[])
        except Unavailable as error:
            record.update(status="unavailable", phase="checker", first_failure=str(error), outstanding=[])
        except (CaseError, KeyError, TypeError, IndexError, AttributeError) as error:
            record.update(status="rejected", phase="input", first_failure=str(error), outstanding=[])
        record["objective"] = contract.objective(
            record, node, loaded[nid]["goal"], (want or {}).get("objective"), canonical,
            lambda: load_module("_objective_recurrence", ROOT / "verification/check_recurrence_route.py"))
        record["seconds"] = round(time.perf_counter() - start, 3)
        results[nid] = record
    requested = expected["requested"]
    good = lambda r: results.get(r, {}).get("status") == "replayed"  # noqa: E731
    decisions = {key: [] for key in ("met", "unmet", "unspecified")}
    for nid in requested:
        decisions[results[nid]["objective"]["status"] if nid in results else "unmet"].append(nid)
    decisions["complete"] = bool(requested) and len(decisions["met"]) == len(requested)
    return {"format": REPORT, "objectives": decisions,
            "contract_sha256": fingerprint(["verification/check_case_contract.py"]),
            "analytic_session": _graph_stats(), "case_source_revision": manifest["source_revision"], "requested": requested,
            "missing_requested": [r for r in requested if r not in results],
            "nodes": [results[n["id"]] for n in order],
            "source_obligations": {r: results[r]["source_obligations"] for r in requested
                                   if good(r) and results[r].get("source_obligations")},
            "external_hypotheses": {r: results[r]["external_hypotheses"] for r in requested
                                    if good(r) and results[r].get("external_hypotheses")},
            "established": [r for r in requested if good(r) and not results[r]["outstanding"]],
            "conditional": [r for r in requested if good(r) and results[r]["outstanding"]],
            "unresolved": [r for r in requested if not good(r)],
            "work": {"spent": spent, "budget": budget,
                     "completed": [r["id"] for r in results.values() if r["status"] == "replayed"]}}


def descendants(order, changed):
    out = set(changed)
    for node in order:
        if any(p.get("role") != "hint" and p["id"] in out for p in node["parents"]):
            out.add(node["id"])
    return out


@_with_graph_session
def diff_cases(old_folder, new_folder, expect_old, expect_new, old_report=None):
    """Compare two cases. The new one is always replayed; the old one is replayed unless a report is given."""
    expect_old, expect_new = read_expected(expect_old), read_expected(expect_new)
    old_order, old_report = _case_view(old_folder, expect_old, old_report)
    new_order, new_report = _case_view(new_folder, expect_new)
    old = {n["id"]: n for n in old_order}
    old_res = {r["id"]: r for r in old_report["nodes"]}
    new_res = {r["id"]: r for r in new_report["nodes"]}
    inputs = {}
    for node in new_order:
        nid, before, fields = node["id"], old.get(node["id"]), []
        if before is None:
            fields = ["new node"]
        else:
            for key in ("goal", "policy", "evidence"):
                if before[f"{key}_ref"]["sha256"] != node[f"{key}_ref"]["sha256"]:
                    fields.append(key)
            for key in ("parameters", "parents", "allowed_assumptions", "adapter", "adapter_version", "scope"):
                if before[key] != node[key]:
                    fields.append(key)
            if old_res[nid]["checker_sha256"] != new_res[nid]["checker_sha256"]:
                fields.append("checker")
            want_old, want_new = expect_old["nodes"].get(nid) or {}, expect_new["nodes"].get(nid) or {}
            for key in ("adapter", "goal_sha256", "conclusion", "allowed_assumptions", "scope", "parents", "objective"):
                if canonical(want_old.get(key)) != canonical(want_new.get(key)):
                    fields.append(f"expected {key}")
        inputs[nid] = fields
    changed = [nid for nid, fields in inputs.items() if fields]
    affected = descendants(new_order, changed)
    rows = []
    for node in new_order:
        nid, fields, res, prior = node["id"], inputs[node["id"]], new_res[node["id"]], old_res.get(node["id"])
        if res["status"] in ("blocked_parent", "own_claim_only"):
            status = "blocked_parent"
        elif res["status"] == "unavailable":
            status = "unavailable"
        elif res["status"] == "replayed":
            status = "unchanged_replayed" if nid not in affected else "changed_replayed"
        elif res["phase"] == "replay" and "evidence" not in fields and nid in affected \
                and not {"policy", "allowed_assumptions", "expected allowed_assumptions", "checker"} & set(fields):
            status = "needs_regeneration"  # the retained evidence answers an older question
        else:
            status = "rejected"
        old_conclusion = prior.get("conclusion") if prior else None
        new_conclusion = res.get("conclusion")
        rows.append({"id": nid, "status": status, "changed_inputs": fields,
                     "dependent_of_change": nid in affected and not fields,
                     "theorem": {"old": old_conclusion, "new": new_conclusion,
                                 "changed": prior is not None and old_conclusion != new_conclusion
                                 and new_conclusion is not None,
                                 "validity_lost": prior is not None and prior["status"] == "replayed"
                                 and res["status"] in ("rejected",) and not fields},
                     "delivery": {"old": prior["delivery"] if prior else None, "new": res["delivery"],
                                  "route_lost": res["status"] == "unavailable"},
                     "old_status": prior["status"] if prior else None, "new_status": res["status"],
                     "first_failure": res.get("first_failure"), "own_claim_replayed": res["status"] == "own_claim_only"})
    for nid in sorted(set(old) - set(new_res)):
        rows.append({"id": nid, "status": "removed", "old_status": old_res[nid]["status"]})
    return {"format": "encabulator/research-case-diff-v1", "analytic_session": _graph_stats(),
            "provenance": {"old": old_report["case_source_revision"], "new": new_report["case_source_revision"],
                           "changed": old_report["case_source_revision"] != new_report["case_source_revision"],
                           "method_changes": sorted(nid for nid in old.keys() & new_res.keys()
                               if old_res[nid].get("method_hint_sha256") != new_res[nid].get("method_hint_sha256")),
                           "contract_changed": old_report.get("contract_sha256") != new_report["contract_sha256"]},
            "objectives": {"old": old_report.get("objectives"), "new": new_report["objectives"]},
            "directly_changed": changed,
            "dependents": sorted(affected - set(changed)), "nodes": rows,
            "unaffected_replayed": [r["id"] for r in rows if r["status"] == "unchanged_replayed"]}


def next_steps(folder, expected, report=None):
    """Unresolved nodes with no unresolved ancestor, ranked; a recommendation, never an approval."""
    expected = read_expected(expected)
    order, report = _case_view(folder, expected, report)
    status = {r["id"]: r for r in report["nodes"]}
    unresolved = {nid for nid, r in status.items() if r["status"] != "replayed" or r["outstanding"]
                  or r.get("objective", {}).get("status") == "unmet"}
    # Topological order lets us compute each closure once, even for a
    # dense graph with many requested outputs and several open premises.
    ancestors = {}
    for node in order:
        seen = ancestors[node["id"]] = set()
        for p in node["parents"]:
            if p.get("role") != "hint":
                seen.add(p["id"])
                seen.update(ancestors[p["id"]])
    failed = {nid for nid, row in status.items() if row["status"] != "replayed"}
    pending = [q for q in expected["requested"] if q in unresolved]
    out = [dict(id=nid, blocks_requested=1, requested_blocked=[nid], cost=None, effort=None,
                reason="requested output is absent from the case", missing=["missing_requested"],
                route="add the expected node to the plan and pack a new case")
           for nid in report["missing_requested"]]
    for nid in sorted(unresolved):
        r = status[nid]
        if ancestors[nid] & failed:
            continue
        blocked = [q for q in pending if q == nid or nid in ancestors[q]]
        if r["status"] == "replayed" and r.get("objective", {}).get("status") == "unmet":
            missing = r["objective"]["reasons"]
            reason = ", ".join(missing)
        elif r["status"] == "replayed":
            reason, missing = f"conditional on {r['outstanding']}", r["outstanding"]
        else:
            reason, missing = r.get("first_failure") or r["status"], [r["status"]]
        out.append({"id": nid, "blocks_requested": len(blocked), "requested_blocked": blocked,
                    "cost": r.get("cost"), "effort": r.get("effort"), "reason": reason, "missing": missing,
                    "route": r["delivery"]["route"]})
    # Adapter work and remaining search effort are different quantities.
    out.sort(key=lambda c: (-c["blocks_requested"], c["id"]))
    return {"format": "encabulator/research-case-next-v1", "recommendation_only": True, "next": out,
            "ranking": ["blocked requested outputs descending", "node id ascending"],
            "independent_successes": [r["id"] for r in report["nodes"] if r["status"] == "replayed"
                                      and r["id"] not in unresolved]}


def summary(manifest, expected):
    """In-memory inventory for MCP: structure and expectations only, never a replay."""
    order = _manifest_order(manifest)
    expected = read_expected(expected)
    rows = []
    for node in order:
        want = expected["nodes"].get(node["id"])
        rows.append({"id": node["id"], "adapter": node["adapter"], "parents": [p["id"] for p in node["parents"]],
                     "expected": want is not None,
                     "goal_matches": want is not None and want["adapter"] == node["adapter"]
                     and want["goal_sha256"] in ("derived", node["goal_ref"]["sha256"]),
                     "bytes": sum(node[f"{k}_ref"]["bytes"] for k in ("goal", "evidence", "policy"))})
    return {"kind": "inventory", "replayed": False,
            "note": "inventory only: run research_case.py check to replay", "nodes": rows,
            "requested": expected["requested"], "roots": manifest["roots"]}


def write_new(path, value):
    with open(path, "xb") as stream:
        stream.write(canonical(value))


def handoff(request_path, expected_path, out, revision):
    """Import an inline case_replay request without trusting any result or caller path within it."""
    req = strict_json(_read_bounded(request_path), "request")
    method = None
    if isinstance(req, dict) and "node" in req:
        # The planner's status and search history have no authority over replay.
        method = req.get("handoff")
        req = {"nodes": [req["node"]], **{k: req[k] for k in ("requested", "max_work") if k in req}}
    exact(req, ("nodes",), ("requested", "max_work"), what="inline request")
    need(isinstance(req["nodes"], list) and 1 <= len(req["nodes"]) <= MAX_NODES, "expected 1 to 256 nodes")
    expected = read_expected(expected_path)
    if "max_work" in req:
        # A supplied producer budget may never silently replace the
        # independent allocation or turn a bounded replay into an unlimited one.
        need(type(req["max_work"]) is int and req["max_work"] > 0, "max_work is a positive integer")
        need("max_work" in expected, "explicit max_work requires a matching independent expectation")
        need(req["max_work"] == expected["max_work"], "handoff max_work differs from independent expectation")
    nodes = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for i, raw in enumerate(req["nodes"]):
            exact(raw, ("id", "adapter", "goal", "evidence"),
                  ("adapter_version", "parameters", "scope", "allowed_assumptions", "parents", "policy",
                   "expected_conclusion", "expected_parents", "expected_goal_sha256", "objective"), "inline node")
            node = dict(adapter_version=1, parents=[], parameters={}, allowed_assumptions=[],
                        scope="finite input", policy={})
            node.update({k: v for k, v in raw.items() if k in NODE_KEYS})
            if method is not None:
                node["method"] = method
            _node_shape(node, NODE_KEYS)
            for key in ("goal", "evidence", "policy"):
                value = node[key]
                need(isinstance(value, dict) and "file" not in value, "inline documents only")
                if "files" in value:
                    need(key == "evidence" and set(value) == {"files"} and isinstance(value["files"], dict),
                         "expected inline evidence bundle")
                    members = {}
                    for j, (name, data) in enumerate(value["files"].items()):
                        # The adapter validates bundle names. Never use a member name as a path.
                        member = f"member-{i}-{j}"
                        (base / member).write_bytes(canonical(data))
                        members[name] = member
                    node[key] = {"files": members}
            nodes.append(node)
        ids = [node["id"] for node in nodes]
        roots = ids if req.get("requested") is None else req["requested"]
        need(roots == expected["requested"] and set(ids) == set(expected["nodes"]),
             "handoff and independent expectation disagree on requested outputs or nodes")
        plan = dict(format=PLAN, nodes=nodes, roots=roots, source_revision=revision)
        path = base / "plan.json"
        path.write_bytes(canonical(plan))
        pack(path, out)
    # A conditional, refuted or rejected result is still worth preserving.
    return check_case(out, expected)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("pack")
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cache", type=Path)
    resume = sub.add_parser("resume", help="retry unfinished work and independently replay prior candidates")
    resume.add_argument("--run", type=Path, required=True)
    resume.add_argument("--plan", type=Path, help="override the frozen plan to revise open goals")
    resume.add_argument("--out", type=Path, required=True)
    resume.add_argument("--cache", type=Path)
    method = sub.add_parser("method", help="extract an untrusted method hint for rechecking by the planner")
    method.add_argument("--case", type=Path, required=True)
    method.add_argument("--id", required=True)
    method.add_argument("--out", type=Path, required=True)
    h = sub.add_parser("handoff", help="move inline nodes into an independently checked portable case")
    h.add_argument("--request", type=Path, required=True)
    h.add_argument("--expect", type=Path, required=True)
    h.add_argument("--out", type=Path, required=True)
    h.add_argument("--source-revision", required=True)
    c = sub.add_parser("check")
    c.add_argument("--case", type=Path, required=True)
    c.add_argument("--expect", type=Path, required=True)
    c.add_argument("--out", type=Path)
    c.add_argument("--require-objectives", action="store_true", help="fail if any requested objective is missing or unmet")
    d = sub.add_parser("diff")
    for flag in ("--old", "--new", "--expect-old", "--expect-new"):
        d.add_argument(flag, type=Path, required=True)
    d.add_argument("--old-report", type=Path, help="compare against a recorded check of the old case")
    n = sub.add_parser("next")
    n.add_argument("--case", type=Path, required=True)
    n.add_argument("--expect", type=Path, required=True)
    a = ap.parse_args(argv)
    code = 0
    try:
        if a.command in ("pack", "resume"):
            run = getattr(a, "run", None)
            manifest, stats = pack(a.plan or run / "plan.json", a.out, a.cache, resume=run)
            result = {"packed": str(a.out), "nodes": len(manifest["nodes"]), "objects": len(manifest["objects"]), **stats}
        elif a.command == "method":
            _, _, loaded = read_case(a.case)
            hint = loaded.get(a.id, {}).get("method")
            need(hint is not None, "no method hint for this node")
            write_new(a.out, hint)
            result = {"method": str(a.out), "verified": False, "next": "recheck via native_plan_recurrence"}
        elif a.command in ("check", "handoff"):
            if a.command == "handoff":
                result = handoff(a.request, a.expect, a.out, a.source_revision)
                a.require_objectives = True
            else:
                result = check_case(a.case, read_expected(a.expect))
                if a.out:
                    write_new(a.out, result)
            code = 1 if result["unresolved"] or result["missing_requested"] else 0
            if a.require_objectives and not result["objectives"]["complete"]:
                code = 1
            result = {k: result[k] for k in ("objectives", "established", "conditional", "unresolved", "missing_requested")}
        elif a.command == "diff":
            old_report = strict_json(a.old_report.read_bytes(), "old report") if a.old_report else None
            result = diff_cases(a.old, a.new, read_expected(a.expect_old), read_expected(a.expect_new), old_report)
        else:
            result = next_steps(a.case, read_expected(a.expect))
    except Incomplete as error:
        print(json.dumps({"kind": "incomplete", "run": str(error.path), "nodes": error.rows,
                          "resume": ["resume", "--run", str(error.path), "--out", str(a.out)]}))
        return 1
    except Unavailable as error:
        print(json.dumps({"error": str(error), "kind": "unavailable"}))
        return 1
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps({"error": str(error), "kind": "invalid_case"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
