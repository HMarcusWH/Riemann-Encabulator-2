"""Proof graphs, exact rational quotients, and reusable discovery strategies."""

from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictInt, StrictStr

from . import analytic, discovery
from .analytic import Document, Rational
from .discovery import Mode
from .failures import Code, ToolFailure
from .registry import tool
from .worker import encode

Steps = Annotated[StrictInt, Field(ge=1, le=128)]
Plans = Annotated[list[Document], Field(min_length=1, max_length=32)]
Route = Literal["auto", "direct", "quotient"]
Pivot = Literal["first", "ordered", "growth"]
Work = Annotated[StrictInt, Field(ge=1, le=10_000_000)]
Width = Annotated[StrictInt, Field(ge=1, le=16_384)]
StrategyWork = Annotated[StrictInt, Field(ge=1, le=100_000_000)]
Total = Annotated[StrictInt, Field(ge=1, le=300_000_000)]
StrategyWidth = Annotated[StrictInt, Field(ge=1, le=12_288)]
Attempts = Annotated[StrictInt, Field(ge=1, le=256)]
Policy = Literal["qualified", "cheap-first", "refine", "adaptive", "comparison",
                 "quotient-auto", "quotient-ordered", "quotient-growth", "quotient-span", "refine-scored", "research"]
Run = Annotated[list[StrictInt | StrictStr], Field(min_length=2, max_length=2)]
Runs = Annotated[list[Run], Field(min_length=1)]


def _replay_size(**arguments):
    if len(encode(arguments)) > 248 * 1024:
        raise ToolFailure(Code.LIMIT, "Evidence exceeds the replay input budget. Narrow the problem or batch.")


def _graphs():
    analytic._api()
    import proof_graph
    return proof_graph


def _refine(api, graph, steps):
    """Refinement changes the goal. Return the new graph without mutating the caller's."""
    graph = deepcopy(graph)
    nodes = api.plan(graph)
    target = nodes[-1]
    if target.get("rule") != "weil-spectrum-bracket":
        raise ValueError("refinement requires a canonical Weil bracket target")
    source = next(n for n in nodes if n["id"] == target["parents"][0])
    goal = source.get("goal")
    if not goal or goal.get("kind") != "canonical-weil-source":
        raise ValueError("expected a canonical Weil source")
    _, conclusion, _ = api._leaf_claim(goal, api.leaf.construct(goal))
    params = target["parameters"]
    options = api._bracket_options(params)
    lo, hi = api.mb.refine(conclusion["matrix"], params["lower"], params["upper"],
                           steps=steps, **options)
    params.update(lower=lo, upper=hi)
    return graph


@tool
def compose_analysis(graph: Document, refine_steps: Steps | None = None) -> Document:
    """Construct and independently replay an encabulator/analysis-graph/1 DAG.
    Supply ordered leaf and edge nodes plus a target. Optional refinement returns
    a new canonical Weil bracket graph. Keep unresolved conditional premises.
    """
    analytic._document(graph)
    api = _graphs()
    try:
        if refine_steps is not None:
            graph = _refine(api, graph, refine_steps)
        evidence, _ = api.construct(graph)
        result = api.verify(graph, evidence)
    except ArithmeticError as exc:
        return api.leaf.failure_report(exc, proposing=True)
    _replay_size(graph=graph, evidence=evidence)
    return {**result, "graph": graph, "evidence": evidence}


@tool
def check_analysis_graph(graph: Document, evidence: Document, scope: StrictBool = False,
                         slack: Rational | None = None) -> Document:
    """Replay graph evidence against your own graph. Set scope for node dependencies
    and checker fingerprints. Positive slack requests an independently checked
    proof-v1 positiveDefinite child of a canonical Weil lower bound or bracket.
    """
    analytic._document(graph)
    analytic._document(evidence)
    api = _graphs()
    audit = api.audit_scope(graph, evidence) if scope else None
    result = audit["result"] if audit else api.verify(graph, evidence)
    report = dict(result)
    if audit:
        report["scope"] = audit
    if slack is not None:
        from .proofs import verify_proof
        goal, proof = api.export_portable(graph, evidence, slack)
        _replay_size(proof=proof, goal=goal)
        report["portable_child"] = {"proof": proof, "goal": goal, "replay": verify_proof(proof, goal)}
    return report


@tool
def analysis_graph_batch(graphs: Plans, proofs: Plans | None = None) -> Document:
    """Construct and replay up to 32 ordered graphs, sharing repeated source work
    within the request. Supply proofs in graph order for verification alone.
    Inspect each result for conditional premises.
    """
    analytic._document({"graphs": graphs, "proofs": proofs})
    api = _graphs()
    if proofs is not None:
        return api.verify_batch(graphs, proofs)
    try:
        proofs, result = api.construct_batch(graphs)
    except ArithmeticError as exc:
        return api.leaf.failure_report(exc, proposing=True)
    _replay_size(graphs=graphs, proofs=proofs)
    return {**result, "proofs": proofs}


@tool
def positive_real_filter(goal: Document, evidence: Document | None = None,
                         filter_lp: StrictBool = False, allow_bounds: StrictBool = False) -> Document:
    """Prove or replay a positive-real-filter goal and export a checked proof-v1 claim.
    For two signs, filter_lp enables numerical proposals with exact admission (NumPy
    and SciPy for multiple columns). Only allow_bounds admits a bounds claim, even
    for coincident endpoints. Supplying evidence skips discovery.
    """
    from .proofs import verify_proof
    analytic._document(goal)
    if goal.get("kind") != "positive-real-filter":
        raise ValueError("expected a single positive-real-filter analytical goal")
    if evidence is not None:
        analytic._document(evidence)
        if filter_lp:
            raise ValueError("filter_lp applies only to discovery")
    api = analytic._api()
    attempts = {}
    try:
        if evidence is None:
            evidence = api.construct(goal, filter_lp=filter_lp, allow_bounds=allow_bounds,
                                     route_attempts=attempts)
        report = api.replay(goal, evidence, allow_bounds=allow_bounds)
        statement = {k: v for k, v in report["results"][0].items() if k not in ("kind", "status")}
        oracle = api.PROFILES[goal["kind"]]
        witness = evidence["proofs"][report["target"]]
        proof = json.loads(oracle.encode_filter(goal["problem"], witness, statement))
    except ArithmeticError as exc:
        return api.failure_report(exc, proposing=evidence is None)
    policy = "bounds" if statement["type"] == oracle.BOUNDS else "filter"
    _replay_size(goal=goal, evidence=evidence)
    _replay_size(goal=statement, proof=proof)
    portable = {"proof": proof, "goal": statement, "policy": policy}
    return {**report, "evidence": evidence, "attempts": attempts,
            "portable": portable, "portable_replay": verify_proof(**portable)}


def _verify_quotient(verify, problem, evidence):
    receipt = verify.verify(problem, evidence)
    receipt.pop("verify_wall_ns")
    return receipt


Convention = Literal["observable_word", "chronological_slots", "monic_taps", "recurrence_coefficients"]


@tool
def convert_convention(convention: Convention, values: Annotated[list[StrictInt | StrictStr | list[StrictInt]],
                                                              Field(max_length=1024)]) -> Document:
    """Convert one operator word or one exact recurrence without changing its meaning.
    Observable words are matrix products. Slots act on column states in chronological
    order. Only singleton slots denote a single word. Coefficients are oldest first.
    Pass the returned convention and values together to reverse the conversion.
    """
    from fractions import Fraction
    import re

    target = {"observable_word": "chronological_slots", "chronological_slots": "observable_word",
              "monic_taps": "recurrence_coefficients", "recurrence_coefficients": "monic_taps"}
    if convention in ("observable_word", "chronological_slots"):
        if convention == "chronological_slots":
            if any(type(slot) is not list or len(slot) != 1 for slot in values):
                raise ValueError("A sum of alternatives cannot be represented by one operator word")
            converted = [slot[0] for slot in reversed(values)]
        else:
            converted = [[i] for i in reversed(values)]
        indices = converted if convention == "chronological_slots" else values
        if any(type(i) is not int or i < 0 for i in indices):
            raise ValueError("Expected nonnegative operator indices")
    else:
        taps = convention == "monic_taps"
        if taps and (not values or values[-1] != "1"):
            raise ValueError("A monic law needs a final unit coefficient")
        if not taps and len(values) >= 1024:
            raise ValueError("At most 1023 recurrence coefficients")
        converted = []
        for v in (values[:-1] if taps else values):
            if (type(v) is not str or len(v) > 512 or not re.fullmatch(r"-?[0-9]+(/[1-9][0-9]*)?", v)
                    or str(Fraction(v)) != v or len(str(-Fraction(v))) > 512):
                raise ValueError("Use reduced rational strings")
            converted.append(str(-Fraction(v)))
        if not taps:
            converted.append("1")
    return {"convention": target[convention], "values": converted,
            "source": {"convention": convention, "values": values}}


@tool
def discover_quotient(problem: Document, route: Route = "auto", reuse: Document | None = None,
                      pivot: Pivot = "first", free_columns: StrictBool = False,
                      integer_dots: StrictBool = False, prepared_columns: StrictBool = False,
                      max_work: Work = 2_000_000, max_bits: Width = 16_384) -> Document:
    """Construct a certified rational quotient or decide an observable on an affine
    fibre. Use kind quotient with outputs or observable with rows, rhs, target and word.
    For observables, word [0,1] means target * A0 * A1 * x. Reuse a previously
    checked quotient for the same operators and target.
    Returns the original-coordinate proof and any independently checked route_evidence.
    """
    discover, verify = discovery._engine()
    work = discover.Work(max_work, max_bits, integer_dots=integer_dots,
                         prepared_columns=prepared_columns)
    trace = []
    route_evidence = None
    try:
        kind, n, operators, *tail = verify.parse_problem(problem)
        data = {"dimension": n, "operators": operators}
        if kind == "quotient":
            if reuse is not None or route != "auto":
                raise ValueError("route and reuse apply only to observable problems")
            data["outputs"] = tail[0]
            discover.observe_inputs(data, work)
            cert = discover.quotient(data["outputs"], operators, n, work, trace)
        else:
            rows, rhs, target, word = tail
            data.update(rows=rows, rhs=rhs, target=target, word=word)
            discover.observe_inputs(data, work)
            restored = None
            if reuse is not None:
                if route == "direct":
                    raise ValueError("direct evaluation cannot reuse a quotient")
                verify.verify(discover.quotient_goal(problem), reuse)
                restored = discover.restore_quotient(reuse["certificate"], work)
            factor = discover.ObservationFactor(rows, rhs, n, work, trace, pivot=pivot,
                                                free_columns=free_columns)
            if factor.obstruction is None:
                target, q = discover.effective_target(data, route, work, trace, reused=restored)
                if q is not None:
                    goal = discover.quotient_goal(problem)
                    route_evidence = discover.pack(goal, q)
                    verify.verify(goal, route_evidence)
            cert = factor.observe(target)
        evidence = discover.pack(problem, cert)
        receipt = _verify_quotient(verify, problem, evidence)
    except (discover.LimitReached, verify.VerificationCapacity) as exc:
        return {"status": "open", "reason": str(exc)}
    _replay_size(problem=problem, evidence=evidence, route_evidence=route_evidence)
    result = {**receipt, "evidence": evidence, "work": work.operations, "peak_bits": work.peak_bits}
    if route_evidence is not None:
        result["route_evidence"] = route_evidence
    return result


@tool
def check_quotient(problem: Document, evidence: Document,
                   route_evidence: Document | None = None) -> Document:
    """Verify discover_quotient evidence against your original problem. Optional
    route_evidence is checked separately against the operators and target. The original
    observable certificate must always pass independently of any reduction.
    """
    discover, verify = discovery._engine()
    try:
        receipt = _verify_quotient(verify, problem, evidence)
        if route_evidence is not None:
            if problem["kind"] != "observable":
                raise ValueError("route_evidence requires an observable")
            receipt["route"] = _verify_quotient(verify, discover.quotient_goal(problem), route_evidence)
        return receipt
    except verify.VerificationCapacity as exc:
        return {"status": "open", "reason": str(exc)}
    except verify.VerificationError as exc:
        return {"status": "rejected", "reason": str(exc)}


def _write_weights(path, runs):
    discovery._engine()
    from strategy.common import number
    count, size, digest = 0, 0, sha256()
    with path.open("xb") as file:
        for repeat, weight in runs:
            if type(repeat) is not int or repeat <= 0 or count + repeat > 1 << 20:
                raise ValueError("weight runs need positive counts adding to at most 2^20")
            number(weight)
            line = (weight + "\n").encode("ascii")
            count += repeat
            size += repeat * len(line)
            if size > 4 * 1024**2:
                raise ToolFailure(Code.LIMIT, "expanded weights exceed the 4 MiB worker limit")
            chunk = line * repeat
            file.write(chunk)
            digest.update(chunk)
    return {"encoding": "rational-lines-v1", "order": "lexicographic",
            "bytes": size, "count": count, "sha256": digest.hexdigest()}


@contextmanager
def _inputs(problem, runs):
    """Materialize only canonical caller data at a server-owned, short-lived path."""
    discovery._engine()
    if "weightStream" in problem:
        raise ValueError("omit weightStream and supply weight_runs separately")
    if runs is None:
        yield problem, None
        return
    if problem.get("kind") != "orderedWordSumV1":
        raise ValueError("weight_runs requires an orderedWordSumV1 goal")
    with TemporaryDirectory() as directory:
        path = Path(directory) / "weights"
        yield {**problem, "weightStream": _write_weights(path, runs)}, path


@tool
def search_strategy(problem: Document, mode: Mode = "auto", policy: Policy | None = None,
                    knowledge: Document | None = None, weight_runs: Runs | None = None,
                    max_work: StrategyWork = 10_000_000, max_attempts: Attempts = 120,
                    max_bits: StrategyWidth = 12_288, max_total_work: Total | None = None) -> Document:
    """Run a strategy with a selectable scheduler, work accounting and reviewed reuse.
    For observables, word [0,1] means target * A0 * A1 * x. The orderedWordSumV1 masks
    apply to the column state in chronological order. For dense weights supply
    lexicographic [count, rational] pairs via weight_runs. Reuse knowledge in auto mode.
    Work above 10 million per phase requires weight_runs. The aggregate cap defaults
    to max_work. Open results prove nothing.
    """
    with _inputs(problem, weight_runs) as (goal, path):
        from strategy import engine, research_budget
        if mode not in engine.MODES:
            raise ValueError("unsupported strategy mode")
        if policy is None:
            policy = "research" if goal.get("kind") in research_budget.KINDS else "qualified"
        report = engine.solve(goal, mode, max_work, max_bits, knowledge=knowledge,
                              max_attempts=max_attempts, policy=policy,
                              max_total_work=max_total_work or max_work, weights_file=path)
    if report["status"] == "unsupported":
        raise ValueError(report["reason"])
    metrics = {k: v for k, v in report["metrics"].items() if not k.endswith("_ns")}
    attempts = [t for t in report["trace"] if t["phase"] == "strategy"]
    result = {"status": report["status"], "policy": policy, "metrics": metrics, "attempts": attempts}
    if report["status"] != "verified":
        if "budget_estimate" in report:
            result["budget_estimate"] = report["budget_estimate"]
        return {**result, "reason": report.get("reason", "no evidence admitted")}
    evidence = report["evidence"]
    _replay_size(problem=problem, weight_runs=weight_runs, evidence=evidence)
    result.update(result=report["result"], evidence=evidence)
    if goal["kind"] in research_budget.KINDS:
        result["knowledge"] = research_budget.knowledge(goal, evidence, policy)
    elif "auxiliary" in report:
        result["knowledge"] = engine.quotient_knowledge(goal, report["auxiliary"])
    elif goal["kind"] == "polynomial":
        result["knowledge"] = {"problem": goal, "evidence": evidence}
    return result


@tool
def replay_strategy(problem: Document, evidence: Document, weight_runs: Runs | None = None,
                    max_work: StrategyWork = 10_000_000, max_bits: StrategyWidth = 12_288) -> Document:
    """Replay search_strategy evidence with the original input and any dense weight_runs.
    The verifier recomputes the stream digest and checks the ordered sum independently.
    Work above 10 million requires weight_runs.
    """
    with _inputs(problem, weight_runs) as (goal, path):
        from strategy import check, research_budget
        from strategy.common import BudgetStop
        meter = research_budget.budget(max_work, max_bits, None, stream=path is not None)
        try:
            return check.admit(goal, evidence, meter, weights_file=path)
        except BudgetStop as exc:
            return {"status": "open", "reason": str(exc)}
        except ValueError as exc:
            return {"status": "rejected", "reason": str(exc)}


_GRAPH = {"format": "encabulator/analysis-graph/1", "target": "moment", "nodes": [
    {"id": "left", "goal": {"kind": "literal-ramp-energy", "lower": 4, "upper": 6}},
    {"id": "right", "goal": {"kind": "literal-ramp-energy", "lower": 6, "upper": 8}},
    {"id": "join", "rule": "join-literal-energy", "parents": ["left", "right"], "parameters": {}},
    {"id": "moment", "rule": "energy-to-literal-moment", "parents": ["join"],
     "parameters": {"interval": ["4", "8"], "strict_upper": "10"}},
]}
_RANK = analytic.EXAMPLES["verify_analysis"]
_LEAF = {"format": _GRAPH["format"], "nodes": [{"id": "rank", "goal": _RANK["goal"]}], "target": "rank"}
_OPERATORS = [[["2", "0"], ["0", "3"]]]
_QUOTIENT = {"kind": "quotient", "dimension": 2, "operators": _OPERATORS, "outputs": [["1", "0"]]}
_OBSERVABLE = {"kind": "observable", "dimension": 2, "operators": _OPERATORS, "rows": [["1", "0"]],
               "rhs": ["3"], "target": ["1", "0"], "word": [0, 0]}
_WORDS = {"kind": "orderedWordSumV1", "dimension": 1, "operators": [[["2"]], [["3"]]],
          "initial": ["1"], "masks": [[0, 1], [0, 1]]}
EXAMPLES = {
    "convert_convention": {"convention": "observable_word", "values": [0, 1]},
    "compose_analysis": {"graph": _GRAPH},
    "check_analysis_graph": {"graph": _LEAF, "scope": True, "evidence": {
        "format": "encabulator/analysis-graph-proof/1",
        "target": "e96e4003f78ee4ca301e215f03346f8724ce60286d81030d2f17179f6a63b7ae",
        "proofs": {"rank": _RANK["evidence"]}}},
    "analysis_graph_batch": {"graphs": [_LEAF, _LEAF]},
    "positive_real_filter": {"goal": {"kind": "positive-real-filter", "problem": {
        "kind": "positiveRealHingeV1", "signs": ["-1", "1"], "rows": 2, "columns": 2,
        "rowMajor": ["2", "1", "-2", "1"]}}},
    "discover_quotient": {"problem": _OBSERVABLE, "route": "quotient"},
    "check_quotient": {"problem": _QUOTIENT, "evidence": {
        "problem_sha256": "86dcf4ee9d03d3a986b060678b01d16f72de9a75151917edcd83fbfbe6bf407b",
        "certificate": {"kind": "quotient", "basis": [["1", "0"]], "origins": [["output", 0]],
                        "actions": [[["2"]]], "output_map": [["1"]]}}},
    "search_strategy": {"problem": _WORDS, "weight_runs": [[1, "1"], [1, "2"], [1, "-1"], [1, "0"]]},
    "replay_strategy": discovery.EXAMPLES["check_strategy"],
}
OPTIONAL = {}
