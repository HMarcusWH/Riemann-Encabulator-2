"""Independent COMP06 contracts. All questions are derived from the caller's subject.

This module needs neither a native executable nor the composition producer.
Matrices are columns for cochains and target rows for recurrence dynamics.
"""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import importlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "companions/solver/data/pilots"
SOLVER = "encabulator/solver-goal-v1"
ROUTE = "encabulator/recurrence-route-problem-v1"
DUAL = dict(ring="Q", algebra="dual_numbers", basis=["one", "epsilon"])


def _load(name):
    spec = importlib.util.spec_from_file_location("_pilot_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _require(test, reason):
    if not test:
        raise ValueError(reason)


def _raw(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode() + b"\n"


def _digest(obj):
    return sha256(_raw(obj)).hexdigest()


def _same(x, y, field):
    _require(_raw(x) == _raw(y), "composition mismatch in " + field)


def _fields(x, keys):
    _require(type(x) is dict and set(x) == set(keys), "expected fields " + " ".join(keys))


def _integer_strings(xs, count):
    _require(type(xs) is list and len(xs) == count, "wrong coordinate count")
    for x in xs:
        _require(type(x) is str and re.fullmatch(r"0|-?[1-9][0-9]{0,3}", x)
                 and abs(int(x)) <= 1024, "expected canonical small integer")


def _orbit_subject(s):
    _fields(s, ("kind", "ring", "basis", "model", "taps", "start"))
    _require(s["ring"] == "Q", "only rational model laws")
    model = s["model"]
    _fields(model, ("matrix", "output", "initial"))
    a = model["matrix"]
    _require(type(a) is list and 1 <= len(a) <= 8, "model dimension")
    n = len(a)
    for row in a + [model["initial"], model["output"]]:
        _integer_strings(row, n)
    _same(s["basis"], ["x", "y"] if n == 2 else [f"x{i}" for i in range(n)], "model basis")
    taps = s["taps"]
    _require(type(taps) is list and 2 <= len(taps) <= 9, "order must be 1 through 8")
    _integer_strings(taps, len(taps))
    _require(taps[-1] == "1", "monic law required")
    _require(type(s["start"]) is int and 0 <= s["start"] <= 64, "invalid window start")


def _filtered_subject(s):
    hom = _load("check_solver_homological")
    prime = hom.page_prime(s)
    fields = ("kind", "ring", "basis", "complex", "filtration", "page")
    _fields(s, fields + (("prime",) if prime else ()))
    _require(type(s["page"]) is int and 0 <= s["page"] <= 63, "expected adjacent pages")
    degrees, d = hom.complex_data(s["complex"], prime)
    n = len(degrees)
    basis = s["basis"]
    _require(type(basis) is list and len(basis) == n <= (36 if prime else 12)
             and all(type(x) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,64}", x) for x in basis)
             and len(set(basis)) == n, "invalid basis labels")
    levels = s["filtration"]
    if type(levels) is dict:
        _fields(levels, ("increasing",))
        _require(type(levels["increasing"]) is list, "increasing levels")
        levels = [-hom.index(x, 16, -16) for x in levels["increasing"]]
    _require(type(levels) is list and len(levels) == n
             and all(type(x) is int and -16 <= x <= 16 for x in levels)
             and all(levels[i] >= levels[j] for j, col in enumerate(d)
                     for i, x in enumerate(col) if x), "invalid filtration")


def validate(subject):
    _require(type(subject) is dict, "pilot subject must be an object")
    kind = subject.get("kind")
    if kind == "model_orbit":
        _orbit_subject(subject)
    elif kind == "filtered_pages":
        _filtered_subject(subject)
    elif kind == "dual_sequence":
        _same(subject, dict(DUAL, kind=kind, generators=["line", "dual"],
                            inclusion=[["0", "1"]], projection=[["1"], ["0"]]), "split triple")
    elif kind == "dual_action":
        if subject.get("algebra") == "interval_cochains":
            _same(subject, dict(kind=kind, ring="Q", algebra="interval_cochains",
                                basis=["left", "right", "edge"], filtration=[0]*3,
                                arity=2, degree=1, page=0), "interval action")
        else:
            _same(subject, dict(DUAL, kind=kind, filtration=[0, 1], arity=3,
                                degree=1, page=1), "filtered dual numbers")
    elif kind == "weil_export":
        _same(subject, dict(kind=kind, source=dict(kind="canonical-weil-source", aperture="49/4"),
                            bracket=dict(lower="277429/100000000000000000000000000000000",
                                         upper="27743/10000000000000000000000000000000"),
                            slack="1/1" + "0"*33), "registered analytical source")
    else:
        raise ValueError("unregistered composition pilot")


def _goal(kind, method, ring="Q", **data):
    return dict(format=SOLVER, kind=kind, method=method, ring=ring, **data)


def _concentrated(n):
    return dict(grading="cochain", degrees=[0]*n, d=[["0"]*n for _ in range(n)])


def _sequence(s):
    maps = dict(inclusion=s["inclusion"], projection=s["projection"])
    triple = _goal("chain.exact", "minor_pair", left=_concentrated(1), middle=_concentrated(2),
                   right=_concentrated(1), **maps)
    field = _goal("k.field", "field_classes", degree=0, shape=[1, 2, 1], **maps)
    line, dual = s["generators"]
    sequence = dict(left=line, middle=dual, right=line, **maps)
    presentation = _goal("k.presentation", "grothendieck_smith", "Z", dimensions=[1, 2],
                         generators=s["generators"], exact=[sequence], isomorphisms=[])
    return dict(triple=triple, field=field, presentation=presentation)


def _action(s):
    if s["algebra"] == "dual_numbers":
        c = _concentrated(2)
        one, eps, zero = ["1", "0"], ["0", "1"], ["0", "0"]
        # The identity permutation on r inputs multiplies epsilon at most
        # once. Any second occurrence gives the zero column.
        def table(r):
            return [(one, eps, zero)[min(2, i.bit_count())] for i in range(2**r)]
        operations = [table(2), [], table(3)] + [[] for _ in range(5)]
    else:
        c = dict(grading="cochain", degrees=[0, 0, 1],
                 d=[["0", "0", "-1"], ["0", "0", "1"], ["0"]*3])
        a, b, edge, zero = ["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"], ["0"]*3
        operations = [[a, zero, edge, zero, b, zero, zero, edge, zero], [zero]*8 + [edge]]
    base = dict(complex=c, filtration=s["filtration"], page=s["page"])
    return dict(action=_goal("operad.action", "bounded_barratt_eccles", **base,
                             arity=s["arity"], degree=s["degree"], operations=operations),
                page=_goal("spectral.page", "filtered_lifts", **base))


def goals(subject):
    """Return slots in inference order. Identifiers are independent of evidence ordering."""
    validate(subject)
    s = deepcopy(subject)
    kind = s["kind"]
    if kind == "filtered_pages":
        c = dict(complex=s["complex"], filtration=s["filtration"], ring=s["ring"])
        if s["ring"] == "F_p":
            c["prime"] = s["prime"]
        first = _goal("spectral.page", "filtered_lifts", page=s["page"], **c)
        return {"page": first, "next": dict(first, page=s["page"]+1),
                "target": _goal("convergence.strong", "bounded_filtration", **c)}
    if kind == "model_orbit":
        model = s["model"]
        common = dict(format=ROUTE, degree_cap=len(s["taps"])-1, stored=[s["taps"]])
        dynamics = dict(matrix=model["matrix"], output=model["output"])
        return dict(law=dict(common, model=dynamics, scope="all_states"),
                    orbit=dict(common, model=model, scope="given_initial_state"),
                    window=dict(kind="orbit.zero_window", model=model, basis=s["basis"],
                                start=s["start"], taps=s["taps"], ring=s["ring"]))
    if kind == "weil_export":
        # The externally chosen proposition is rederived from the source
        # during verification, before replaying its separate proof.
        matrix = json.loads((DATA / "weil/statement.json").read_bytes())
        return dict(source=s["source"], bracket=s["bracket"], matrix=matrix)
    if kind == "dual_sequence":
        return _sequence(s)
    return _action(s)


def _pages(subject, proof, facts):
    first, following, stable = proof["page"], proof["next"], proof["target"]
    _same(first["target"], following["source"], "adjacent page representatives")
    r, n = subject["page"], facts["target"]["target_dimension"]
    _require(facts["page"]["page"] == r and facts["next"]["page"] == r + 1
             and facts["next"]["d_rank"] == 0 and facts["target"]["strong"] is True
             and facts["page"]["next_dimension"] == n, "page still has later losses")
    # Send the actual stable representatives into E_(r+1), in their own
    # filtration slots. Invert this change of coordinates, then compose
    # with the independently checked stable-to-cohomology comparison.
    hom = _load("check_solver_homological")
    prime = hom.page_prime(subject)
    scalar = int if prime else Fraction
    _, adjacent, _, project = hom.filtered(dict(subject, method="filtered_lifts"), None, True)
    _same(first["target"], adjacent, "adjacent quotient")
    columns = [project(t, list(map(scalar, x))) for (t, _), x in zip(
        stable["stable"]["bidegrees"], stable["stable"]["lifts"], strict=True)]
    _require(len(columns) == n and hom.rank(columns, prime) == n, "stable projection")
    inverse = [hom.lift(columns, v, prime) for v in hom.eye(n)]
    compare = hom.mul([[scalar(x) for x in col] for col in stable["comparison"]], inverse, n, prime)
    _require(hom.rank(compare, prime) == n, "target comparison")
    return dict(type="page_target", page=r, differential_rank=facts["page"]["d_rank"],
                stable_by=r+1, target_dimension=n, target_basis=stable["cohomology"],
                comparison=hom.dump(compare), page_sha256=_digest(first["target"]))


def _sequence_bridge(subject, proof, facts):
    triple, field, presentation = (proof[k] for k in ("triple", "field", "presentation"))
    _require(facts["triple"]["exact"] is True and facts["field"]["additive"] is True
             and facts["field"]["degree"] == 0, "missing split exactness")
    for name in ("inclusion", "projection"):
        _same(triple[name], subject[name], "triple " + name)
    _same(triple["lifts"], field["section"], "chosen section")
    _same(field["line_basis"], triple["inclusion"] + triple["lifts"], "ordered lines")
    _same(presentation["splittings"], [field], "splitting of the named exact sequence")
    # [middle] - [left] - [right] in the ordered basis (line, dual).
    row = ["-2", "1"]
    dimensions = [len(triple["left"]), len(triple["middle"])]
    _same(dimensions, [1, 2], "dimensions of the named objects")
    _same(presentation["relations"], [row], "specified relation column")
    _require(sum(int(c)*d for c, d in zip(row, dimensions, strict=True)) == 0,
             "dimension map does not descend")
    return dict(type="additive_relation", generators=subject["generators"], relation=row,
                dimensions=dimensions, splitting_sha256=_digest(field))


def _product(subject, proof, facts, questions):
    bound = facts["action"]
    _require(bound["checked"] is True and bound["unrestricted"] is False
             and bound["arity"] == subject["arity"] and bound["degree"] == subject["degree"]
             and bound["product_at"] == facts["page"]["page"] == subject["page"],
             "wrong action truncation")
    product, page = proof["action"]["page_product"], proof["page"]["source"]
    _same(product["page"], page, "action quotient and page representatives")
    n = len(subject["basis"])
    identity = [[str(int(i == j)) for i in range(n)] for j in range(n)]
    _same(page["lifts"], identity, "ordered representatives")
    # The action verifier checks normalized cells, filtration, Koszul signs
    # and signed Leibniz after projection modulo the page denominators. In
    # these two registered bases the projected table also agrees literally.
    _same(product["binary"], questions["action"]["operations"][0], "induced binary operation")
    return dict(type="page_product", page=bound["product_at"], page_sha256=_digest(page),
                binary=product["binary"], arity=bound["arity"], degree=bound["degree"],
                unrestricted=False)


def _model(subject, questions, evidence):
    route = _load("check_recurrence_route")
    law = route.check(questions["law"], evidence["law"])
    orbit = route.check(questions["orbit"], evidence["orbit"])
    for fact in (law, orbit):
        _require(fact["status"] == "verified" and fact["checked"] is True, "non-global law")
        _same(fact["law"], dict(taps=subject["taps"]), "registered monic law")
    _load("check_case_contract").specialize(dict(goal=questions["law"], conclusion=law),
                                           questions["orbit"], orbit)
    model = subject["model"]
    row = list(map(int, model["output"]))
    cols = list(zip(*([int(x) for x in line] for line in model["matrix"]), strict=True))
    initial = list(map(int, model["initial"]))
    start, order = subject["start"], len(subject["taps"])-1
    window = []
    for t in range(start + order):
        if t >= start:
            window.append(str(sum(x*y for x, y in zip(row, initial, strict=True))))
        row = [sum(x*y for x, y in zip(row, col, strict=True)) for col in cols]
    _same(evidence["window"], dict(goal_sha256=_digest(questions["window"]), values=window),
          "zero window identity, start or values")
    # The law holds at every nonnegative time. Its unit leading coefficient
    # gives the next zero from the preceding order-many terms by induction.
    _require(order > 0 and window == ["0"]*order, "the initial window is nonzero")
    return dict(type="zero_tail", scope=orbit["scope"], start=start, order=order,
                taps=subject["taps"], window=window)


def _weil(subject, questions, evidence):
    path = str(ROOT / "companions/discovery/analysis")
    if path not in sys.path:
        sys.path.insert(0, path)
    graph = importlib.import_module("proof_graph")
    _require(Path(graph.__file__).resolve() == Path(path) / "proof_graph.py",
             "unexpected analytical checker location")
    _fields(evidence["bracket"], ["floor"])
    floor = evidence["bracket"]["floor"]
    _require(type(floor) is dict and "transport" not in floor, "unexpected matrix transport")
    proof = evidence["matrix"]
    _same(proof["statement"], questions["matrix"]["statement"], "portable proof statement")
    _same([s["rule"] for s in proof["steps"]],
          ["rationalSymmetricMatrix", "positiveByShiftedFactor"], "matrix proof rules")
    _same(proof["steps"][1]["witness"]["shift"], subject["slack"], "proof slack")
    # Use a fresh replay session. No factor construction, export or graph
    # proposal is involved in the verifier.
    session = graph._BatchSession()
    source = dict(id="source", goal=questions["source"])
    plan = dict(format=graph.GRAPH, target="source", nodes=[source])
    parent = graph._verify(graph._prepare_plan(plan), evidence["source"], session=session)
    bracket = dict(id="floor", rule="weil-spectrum-bracket", parents=["source"],
                   parameters=questions["bracket"])
    full = graph._prepare_plan(dict(plan, target="floor", nodes=[source, bracket]))
    combined = dict(format=graph.EVIDENCE, target=full[2],
                    proofs=dict(evidence["source"]["proofs"], floor=floor))
    checked = graph._verify(full, combined, session=session)
    for result in (parent, checked):
        _require(result["status"] == "established" and result["unresolved"] == [],
                 "analytical assumptions are not admitted")
    contract = _load("check_case_contract")
    contract.bracket(dict(conclusion=dict(subject_sha256=parent["claim_sha256"])),
                     questions["bracket"], checked)
    # Independent export bridge. Subtract the lower endpoint and a uniform
    # row-sum enclosure penalty from the midpoint diagonal. The distinct
    # proof slack is part of the shifted-factor witness.
    _, midpoint, radii = graph.mb.check_box(parent["conclusion"]["matrix"])
    penalty = Fraction(questions["bracket"]["lower"]) + max(radii)
    matrix = [[str(x-penalty if i == j else x) for j, x in enumerate(row)]
              for i, row in enumerate(midpoint)]
    statement = dict(type="positiveDefinite", matrix=matrix)
    _same(questions["matrix"], dict(statement=statement), "declared finite matrix")
    _load("check_proof_v1").replay(proof, statement)
    result = dict(type="finite_positivity", bridge="weil_export",
                  source_sha256=parent["claim_sha256"], bracket_sha256=checked["claim_sha256"],
                  statement_sha256=_digest(statement), dimension=len(matrix), slack=subject["slack"])
    contract.portable(dict(conclusion=checked), questions["matrix"], result)
    return result


def check(subject, evidence_by_slot):
    """Replay all leaves and the named inference, or reject without a consequence."""
    try:
        questions = goals(subject)
        _fields(evidence_by_slot, questions)
        kind = subject["kind"]
        if kind == "model_orbit":
            result = _model(subject, questions, evidence_by_slot)
        elif kind == "weil_export":
            result = _weil(subject, questions, evidence_by_slot)
        else:
            solver = _load("check_solver")
            facts, proof = {}, {}
            for name, goal in questions.items():
                ev = evidence_by_slot[name]
                facts[name], _ = solver.check(goal, ev)
                proof[name] = ev["result"]["proof"]
            if kind == "filtered_pages":
                result = _pages(subject, proof, facts)
            elif kind == "dual_sequence":
                result = _sequence_bridge(subject, proof, facts)
            else:
                result = _product(subject, proof, facts, questions)
        return dict(result, subject_sha256=_digest(subject), inherited_assumptions=[])
    except (KeyError, TypeError, IndexError, AttributeError, ArithmeticError, AssertionError,
            StopIteration) as error:
        raise ValueError(f"invalid pilot evidence: {error}") from error
