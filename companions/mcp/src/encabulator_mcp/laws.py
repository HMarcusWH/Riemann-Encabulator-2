"""Checked integer recurrences, verified law snapshots and native analytic checks."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import tempfile
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, StrictBool, StrictInt, StrictStr, with_config
from typing_extensions import TypedDict

from .bridge import native
from .failures import Code, ToolFailure
from .registry import ROOT, tool
from .worker import encode, REQUEST_LIMIT

Integer = Annotated[StrictStr, Field(max_length=40, pattern=r"^(0|-?[1-9][0-9]*)$")]
Vector = Annotated[list[Integer], Field(min_length=1, max_length=128)]
Matrix = Annotated[list[Vector], Field(min_length=1, max_length=128)]
State = Annotated[list[Integer], Field(min_length=1, max_length=64)]
Taps = Annotated[list[Integer], Field(min_length=1, max_length=65)]
Filter = Annotated[list[Integer], Field(min_length=2, max_length=65)]
Order = Annotated[StrictInt, Field(ge=0, le=64)]
Terms = Annotated[list[Integer], Field(min_length=1, max_length=4096)]
Snapshot = Annotated[StrictStr, Field(pattern=r"^([0-9a-f]{2})+$", max_length=262144)]
Source = Annotated[StrictStr, Field(max_length=128, pattern=r"^[a-zA-Z0-9._/-]+$")]
Generation = Literal["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "final"]
Sample = Annotated[StrictStr, Field(max_length=128, pattern=r"^(0|-?[1-9][0-9]*)$")]


@with_config(ConfigDict(extra="forbid", strict=True))
class Orbit(TypedDict):
    matrix: Annotated[list[State], Field(min_length=1, max_length=64)]
    output: State
    initial: State


@with_config(ConfigDict(extra="forbid", strict=True))
class Query(TypedDict):
    operation: Literal["trace-rank", "psd-budget", "signed-comb", "hidden-rank"]
    values: Annotated[list[Annotated[StrictStr, Field(max_length=81)]], Field(max_length=5)]


@tool
def native_observable(matrix: Matrix, output: Vector, initial: Vector | None = None,
                      count: Annotated[StrictInt, Field(ge=0, le=4096)] = 0,
                      taps: Annotated[list[Integer], Field(min_length=1, max_length=129)] | None = None,
                      include_basis: StrictBool = False) -> dict:
    """Discover or replay a minimal integer law for every initial state, dimension 1–128.
    Use decimal strings and ascending monic taps. Supply initial and count for a direct
    comparison with reduced evolution. Set include_basis to inspect the projection.
    """
    return native("laws", "observable", locals())


@tool
def native_orbit(model: Orbit, taps: Taps, detail: StrictBool = False) -> dict:
    """Verify a monic law for every shift of one integer orbit and test minimality.
    Supply matrix, output and initial as decimal strings, dimension 1–64. Taps
    include the final 1, so ["-2","1"] tests doubling. detail=true reports validity
    and minimality separately as holds, fails, open or not_run, so an arithmetic
    overflow in the minimality check keeps a proved validity.
    """
    return native("laws", "orbit", locals())


@tool
def native_conjecture(terms: Terms, max_order: Order = 64, bounded_order: Order | None = None,
                      saved: Annotated[list[Taps], Field(max_length=1024)] | None = None,
                      powers: Annotated[list[Order], Field(min_length=1, max_length=65)] | None = None) -> dict:
    """Fit ascending monic taps on integer samples. A proposal needs native_orbit for proof.
    Screen saved laws in order, then search through bounded_order with fallback to max_order.
    Alternatively refit on strictly increasing powers, including the leading degree.
    """
    if powers is not None:
        if not powers or bounded_order is not None or saved is not None or powers[-1] > max_order:
            raise ToolFailure(Code.INVALID, "use powers within max_order, without bounded_order or saved")
    return native("laws", "fit", locals())


@tool
def native_filter(taps: Filter, terms: Terms | None = None, factor: Filter | None = None) -> dict:
    """Return nonzero powers of a monic integer filter. Optionally filter every complete
    window of terms and multiply by a second monic factor. Maximum product order is 64.
    """
    return native("laws", "filter", locals())


@tool
def native_transfer(taps: Filter, target: Orbit, method: Literal["filter", "support"] = "filter",
                    count: Annotated[StrictInt, Field(ge=1, le=4096)] = 32,
                    max_order: Order = 64) -> dict:
    """Transfer taps to a new model and check the result against its full orbit.
    Filter count fresh target samples and fit a residual factor through max_order,
    or choose support to refit just the nonzero powers of taps on those samples.
    """
    return native("laws", "transfer", locals())


@tool
def native_law_bank(models: Annotated[dict[Source, Orbit], Field(min_length=1, max_length=1024)],
                    laws: Annotated[dict[Source, Filter], Field(min_length=1, max_length=1024)] | None = None,
                    snapshot: Snapshot | None = None) -> dict:
    """Check each law against its model for validity and minimality, then build or replay
    a deterministic hex snapshot. Use matching opaque source IDs. Keep the models and
    snapshot for replay. No server state persists between calls.
    """
    bank = native("laws", "bank", locals())
    if "snapshot" in bank:
        replay = {"models": models, "snapshot": bank["snapshot"]}
        if len(encode(["native_law_bank", replay])) > REQUEST_LIMIT:
            raise ToolFailure(Code.LIMIT, "snapshot replay would exceed the request budget, split the bank")
    return bank


# Published generation digests from research/accumulation/bank/BANK.sha256.
_DIGESTS = {
    "01": "e22e50f5737b6c0a39337494dd776412059f6ccc9e10aa1ce5867420847d03ac",
    "02": "69b715bc65a2fdcaaa1ef5a39756b5fe8e0d1eaf0dc2504a3960e5b0dff2e020",
    "03": "08e0bb06b2b55601276b1cd49ff6d124f9f0b40657b91d372ef9709915946ca8",
    "04": "535ad8edab76cca536e28ea0fceef5d5b874f38143e5145b8221bf7765d1f51e",
    "05": "7dfe521051f392eb52cf1fb1a223b61a175cdabaebf0b060dc36611d5df25c9a",
    "06": "818e8bd4c0c07827a3a3c5464068b3dd70435c14dec4d5e4b10d8fb04166ce36",
    "07": "6770594d5901c52e717251792c4cb2efd26783e6035121e792440b79afb967ec",
    "08": "de36aed2830e20feadc09d3a2f8e206fc54b34a066dba0c4d94c3f10c593119b",
    "09": "790dcf3a95d759e0160f5c22dd26b531a6b3bf9803560fb2597df83c5ac548c3",
    "10": "883fe8163ec6e3062163900d6ee7c1d53d56fbc334338094a5587ba8eb1ef6ca",
    "final": "f360df4b8d8f236bc190dc3654a69f1e62792c3473eadb7a3a9e4c630cfff89b",
}


def _generation(generation, source):
    if generation not in _DIGESTS:
        raise ToolFailure(Code.INVALID, "unknown recurrence generation")
    bank = ROOT / "research/accumulation/bank"
    path = bank / "data" / (generation + ".json")
    # Source archives may have been checked out with automatic CRLF conversion.
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != _DIGESTS[generation]:
        raise ValueError("recurrence archive digest mismatch")
    # The independent checker uses Python integers for all 32 terms, including
    # ten prefixes with terms wider than the native conjecture input range.
    spec = importlib.util.spec_from_file_location("bank_admission", bank / "admission.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    models, laws, terms, wide = {}, {}, {}, []
    for row in json.loads(data):
        key = row["id"]
        if source is not None and source != key:
            continue
        checker.admit(row)
        terms[key] = list(map(str, row["train"]))
        if any(not -(2**127) <= t < 2**127 for t in row["train"]):
            wide.append(key)
        models[key] = {"matrix": [list(map(str, r)) for r in row["A"]],
                       "output": list(map(str, row["c"])), "initial": list(map(str, row["x"]))}
        laws[key] = list(map(str, row["reference"]))
    if not models:
        raise ToolFailure(Code.INVALID, "source is absent from the requested generation")
    return models, laws, terms, wide


@tool
def native_recurrence_study(generation: Generation = "final", source: Source | None = None,
                            snapshot: Snapshot | None = None) -> dict:
    """Audit an archived generation (01–10 or final) or just one of its source IDs.
    Recheck each reference law for minimality on the original model and reject a
    changed coefficient. Return models, laws, terms and a replayable snapshot.
    wide_sources lists prefixes with terms outside signed 128-bit range.
    """
    models, laws, terms, wide = _generation(generation, source)
    audit = native("laws", "audit", {"models": models, "laws": laws, "snapshot": snapshot})
    return {**audit, "generation": generation, "sha256": _DIGESTS[generation],
            "models": models, "laws": laws, "terms": terms, "wide_sources": wide}


def _policy_model(model):
    a = [list(map(int, row)) for row in model["matrix"]]
    c, x = [list(map(int, model[key])) for key in ("output", "initial")]
    if not 1 <= len(a) <= 16 or any(len(row) != len(a) for row in [*a, c, x]):
        raise ToolFailure(Code.INVALID, "use a square model of dimension 1 through 16 with matching vectors")
    state, terms = x, []
    for _ in range(32):
        terms.append(sum(t * s for t, s in zip(c, state, strict=True)))
        state = [sum(t * s for t, s in zip(row, state, strict=True)) for row in a]
    return {"id": "mcp", "A": a, "c": c, "x": x, "train": terms}


@tool
def historical_capability(generation: Annotated[StrictInt, Field(ge=0, le=10)],
                          arm: Literal["A", "B", "C", "D"],
                          held_out: Annotated[StrictStr, Field(pattern=r"^[0-9a-f]{24}$")] | None = None,
                          terms: Annotated[list[Sample], Field(min_length=32, max_length=32)] | None = None,
                          model: Orbit | None = None) -> dict:
    """Run one frozen accumulation policy. A is static, B adds saved laws, C learns
    filters and supports, D uses conventional symbolic methods. Choose one final
    held_out ID, 32 decimal terms for a proposal, or a model of dimension 1–16
    for a proof. Held-out replays must match the archived prediction and verdict.
    """
    from .studies import _file, _installed, _python, _search_status, _wire

    if sum(value is not None for value in (held_out, terms, model)) != 1:
        raise ToolFailure(Code.INVALID, "provide exactly one of held_out, terms or model")
    acc = _installed("ENCABULATOR_ACCUMULATE")
    args = [str(generation), arm]
    with tempfile.TemporaryDirectory() as work:
        if held_out is not None:
            data = _file("research/accumulation/bank/data/final.json").read_bytes()
            if sha256(data.replace(b"\r\n", b"\n")).hexdigest() != _DIGESTS["final"]:
                raise ValueError("held-out archive digest mismatch")
            if not any(row["id"] == held_out for row in json.loads(data)):
                raise ToolFailure(Code.INVALID, "choose a source ID from native_recurrence_study generation final")
            args.extend(["--held-out", held_out])
        elif terms is not None:
            args.extend(["--samples", json.dumps(list(map(int, terms)))])
        else:
            path = Path(work) / "model.json"
            path.write_bytes(encode(_policy_model(model)))
            args.extend(["--model", str(path)])
        output = _python("research/accumulation/capability.py", *args, env={"ACC_BIN": str(acc)})
    result = json.loads(output)
    taps = list(map(str, result["prediction"]["v"]))
    status = _search_status(result, samples_only=terms is not None, proposal="proposed")
    return _wire({**result, "generation": generation, "arm": arm, "held_out": held_out,
                  "status": status, "taps": taps})


@tool
def native_analytic_batch(queries: Annotated[list[Query], Field(min_length=1, max_length=128)]) -> dict:
    """Run native analytic-core operations with canonical integer or rational strings.
    Values follow CLI order for trace-rank (a,b,F,p,w), psd-budget (epsilon,eta,gamma),
    signed-comb (m,gap) and hidden-rank (n,p,a,T,F). Check the status of each result.
    """
    return native("laws", "analytic", locals())


@tool
def law_min_support(model: Orbit, degree_cap: Order, max_terms: Annotated[StrictInt, Field(ge=1, le=6)],
                    domain: Literal["Q", "Z"] = "Q", detail: StrictBool = False,
                    scope: Literal["given_initial_state", "all_states"] = "given_initial_state") -> dict:
    """Find the monic law of one integer orbit with fewest nonzero taps, then lowest degree, and prove it.

    Candidates run by term count, degree and support up to degree_cap and max_terms. Every cheaper
    or tie-preferred support is excluded by a replayable record, so status optimal means no cheaper
    law exists within the caps. excluded_through proves no law at all within them. A work limit
    returns best_known with a lower bound, or open. Q and Z optima differ: a rational law is never
    reported as an integer winner. Choose the given initial state or all states of this output model.
    """
    problem = {"format": "encabulator/law-min-support-problem-v1", "model": model, "degree_cap": degree_cap,
               "max_terms": max_terms, "domain": domain, "scope": scope}
    checker = _engine("_encabulator_law_check", "verification/check_law_support.py")
    proposer = _engine("_encabulator_law", "companions/discovery/law_support.py")
    try:
        checker.read_problem(problem)
        evidence = proposer.propose(problem)
    except checker.Rejected as error:
        raise ToolFailure(Code.LIMIT if "exceeds" in str(error) else Code.INVALID, str(error)) from None
    try:
        replay = checker.check(problem, evidence)
    except checker.Rejected as error:
        raise ToolFailure(Code.REJECTED, f"The proposed evidence did not replay: {error}") from None
    wire = checker.canonical(evidence)
    result = {"status": evidence["status"], "verified": True, "replay": replay,
              "problem_sha256": evidence["problem_sha256"], "evidence_sha256": sha256(wire).hexdigest(),
              "evidence_bytes": len(wire)}
    win = replay.get("winner")
    if win and win["integral"] and scope == "given_initial_state":
        # Native minimality is by degree. A sparsest law can have larger
        # degree, so only a disagreement about validity is contradictory.
        try:
            orbit = native("laws", "orbit", {"model": model, "taps": win["taps"], "detail": True})
        except ToolFailure as error:
            if error.code == Code.REJECTED:
                raise
            result["orbit_check"] = {"status": "unavailable" if error.code == Code.UNAVAILABLE else "open",
                                     "code": error.code, "reason": str(error)}
        else:
            if orbit.get("status") == "rejected" or orbit.get("validity") == "fails":
                raise ToolFailure(Code.REJECTED, "Native orbit validity disagrees with the exact law replay")
            if (orbit.get("scope") != scope or orbit.get("taps") != win["taps"] or
                    (orbit.get("status"), orbit.get("validity")) not in
                    {("verified", "holds"), ("open", "open"), ("open", "not_run")}):
                raise ToolFailure(Code.FAILED, "The native orbit response does not bind this law")
            result["orbit_check"] = orbit if detail else {k: orbit[k] for k in ("status", "scope")}
    if detail and len(wire) <= 384 * 1024:
        result["evidence"] = evidence
    elif detail:
        result["evidence_omitted"] = "larger than 384 KiB. Run companions/discovery/law_support.py offline."
    return result


def _engine(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, f"{relative} is missing from this installation")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_MODEL = {"matrix": [["2", "0"], ["0", "3"]], "output": ["1", "1"], "initial": ["1", "1"]}
_TAPS = ["6", "-5", "1"]
EXAMPLES = {
    "native_observable": {**_MODEL, "count": 6, "include_basis": True},
    "native_orbit": {"model": _MODEL, "taps": _TAPS},
    "native_conjecture": {"terms": ["2", "5", "13", "35", "97", "275"], "bounded_order": 1},
    "native_filter": {"terms": ["2", "5", "13", "35"], "taps": ["-2", "1"], "factor": ["-3", "1"]},
    "native_transfer": {"taps": ["-2", "1"], "target": _MODEL, "count": 6, "max_order": 1},
    "native_law_bank": {"models": {"mixed": _MODEL}, "laws": {"mixed": _TAPS}},
    "native_recurrence_study": {"generation": "07", "source": "9816f2782ce5ba026f3d4dcc"},
    "historical_capability": {"generation": 8, "arm": "C", "held_out": "4439d495135cd7110e23d0fb"},
    "native_analytic_batch": {"queries": [
        {"operation": "trace-rank", "values": ["3", "9", "84", "1", "9"]},
        {"operation": "psd-budget", "values": ["5", "3", "2"]},
        {"operation": "signed-comb", "values": ["8", "17"]},
        {"operation": "hidden-rank", "values": ["4", "1", "3", "12", "83"]},
    ]},
}
EXAMPLES["law_min_support"] = {"model": {"matrix": [["0", "-1"], ["1", "-1"]], "output": ["1", "-1"],
                                          "initial": ["1", "0"]}, "degree_cap": 3, "max_terms": 3}
OPTIONAL = dict.fromkeys(EXAMPLES, "native")
OPTIONAL["law_min_support"] = "base"
OPTIONAL["historical_capability"] = "research"
