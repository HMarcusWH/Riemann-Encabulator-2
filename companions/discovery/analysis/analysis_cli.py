"""Build and independently replay a source-bound analytical receipt."""
import argparse
from collections.abc import Mapping
from fractions import Fraction
import hashlib
from importlib import import_module
import json
from pathlib import Path
import sys

FORMAT = "encabulator/analysis/1"
GOAL_BYTES = 524288
EVIDENCE_BYTES = 4194304
PROFILE_MODULES = {
    "spectral-inertia": "spectral",
    "spectral-complement": "spectral",
    "spectral-schur-germ": "spectral",
    "spectral-sectors": "sectors",
    "spectral-auto": "routing",
    "uniform-positive": "positivity",
    "delayed-jets": "laplace",
    "causal-neumann": "laplace",
    "uncertain-jets": "laplace",
    "signed-comb": "comb",
    "reciprocal-ray": "ray",
    "nested-compression": "nesting",
    "power-energy": "weil",
    "literal-ramp-energy": "ramp",
    "literal-ramp-moment": "ramp",
    "weil-direction": "weil",
    "canonical-weil-source": "weil_source",
    "trace-rank": "rankbound",
    "hidden-rank": "minrank",
    "positive-real-filter": "positive_real",
}


class _Profiles(Mapping):
    """Resolve only the analytical implementation selected by the request."""

    def __getitem__(self, kind):
        return import_module(PROFILE_MODULES[kind])

    def __iter__(self):
        return iter(PROFILE_MODULES)

    def __len__(self):
        return len(PROFILE_MODULES)

    def __contains__(self, kind):
        return kind in PROFILE_MODULES


PROFILES = _Profiles()


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(obj):
    return hashlib.sha256(wire(obj)).hexdigest()


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def _integer(s):
    if len(s) > 640:
        raise ArithmeticError("JSON integer limit")
    return int(s)


def _reject_float(_):
    raise ValueError("use canonical rational strings for non-integral values")


def read(path, limit):
    with Path(path).open("rb") as source:
        raw = source.read(limit + 1)
    if len(raw) > limit:
        raise ArithmeticError("input byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_object, parse_int=_integer,
                      parse_float=_reject_float, parse_constant=_reject_float)


def _requests(goal, encoded=None):
    if type(goal) is not dict:
        raise ValueError("goal object required")
    if goal.get("kind") == "all":
        if (set(goal) != {"kind", "goals"} or type(goal["goals"]) is not list
                or not 1 <= len(goal["goals"]) <= 32):
            raise ValueError("batch requires one to 32 leaf goals")
        items = goal["goals"]
    else:
        items = [goal]
    for item in items:
        if (type(item) is not dict or type(item.get("kind")) is not str
                or item["kind"] not in PROFILES):
            raise ValueError("unsupported analytical goal")
    if len(wire(goal) if encoded is None else encoded) > GOAL_BYTES:
        raise ArithmeticError("canonical goal byte limit")
    return items


def _prepare_request(goal):
    encoded = wire(goal)
    items = _requests(goal, encoded)
    target = hashlib.sha256(encoded).hexdigest()
    keys = [(target, goal)] if goal.get("kind") != "all" else [(digest(item), item) for item in items]
    return target, keys


def _hidden_goal(goal, cert):
    """Consume checked factor aggregates, including the positive-index cap."""
    return {"kind": "hidden-rank", "n": goal["dimension"], "p": cert["positive_index_cap"],
            "T": str(Fraction(cert["trace_signal"]) + Fraction(cert["trace_signed"])),
            "a": cert["trace_signal"], "F": cert["frobenius_squared"]}


def construct(goal, *, route_attempts=None, filter_lp=False, allow_bounds=False):
    if type(filter_lp) is not bool or type(allow_bounds) is not bool:
        raise ValueError("expected boolean filter opt-ins")
    target, items = _prepare_request(goal)
    if allow_bounds and not filter_lp:
        raise ValueError("--filter-bounds requires --filter-lp for discovery")
    if filter_lp and goal["kind"] != "positive-real-filter":
        raise ValueError("--filter-lp requires a single positive-real-filter goal")
    proofs = {}
    for key, item in items:
        if key in proofs:
            continue
        profile = PROFILES[item["kind"]]
        if filter_lp:
            # Keep numerical search outside the checker and all normal routes.
            from positive_real_lp import recover
            problem = profile.unwrap(item)
            matrix = profile.validate(problem, profile.Meter(profile.MAX_WORK, profile.MAX_BITS))
            if problem["signs"] != ["-1", "1"]:
                raise ValueError("--filter-lp requires both signs")
            proposal = recover(matrix, allow_bounds=allow_bounds)
            if proposal["problemSha256"] != profile.problem_sha256(problem):
                raise ValueError("LP proposal for a different matrix")
            if proposal["status"] != "verified" and not (allow_bounds and proposal["status"] == "bounded"):
                raise profile.Capacity(proposal.get("reason", "neither sign yielded a certificate"))
            if route_attempts is not None:
                route_attempts[key] = proposal["attempts"]
            cert = proposal["witness"]
        elif route_attempts is not None and item["kind"] == "spectral-auto":
            route_attempts[key] = []
            cert = profile.propose(item, attempts=route_attempts[key])
        else:
            cert = profile.propose(item)
        if item["kind"] == "trace-rank":
            cert = {"moments": cert, "optimality": PROFILES["hidden-rank"].propose(_hidden_goal(item, cert))}
        proofs[key] = cert
    evidence = {"format": FORMAT, "target": target, "proofs": proofs}
    if len(wire(evidence)) > EVIDENCE_BYTES:
        raise ArithmeticError("canonical proof byte limit")
    return evidence


def _replay(goal, cert, *, allow_bounds):
    tag = goal["kind"]
    if tag == "positive-real-filter" and allow_bounds and isinstance(cert, dict) and "upper" in cert:
        result = PROFILES[tag].verify_bounds(goal, cert)
    elif tag == "trace-rank":
        if type(cert) is not dict or set(cert) != {"moments", "optimality"}:
            raise ValueError("missing trace or optimality proof")
        result = PROFILES[tag].verify(goal, cert["moments"])
        hidden = _hidden_goal(goal, cert["moments"])
        optimum = PROFILES["hidden-rank"].verify(hidden, cert["optimality"])
        if not optimum["feasible"] or result["rank_lower"] != optimum["minimum_rank"]:
            raise ValueError("disagreement between the two rank certificates")
        result["aggregate_optimum"] = optimum
    else:
        result = PROFILES[tag].verify(goal, cert)
    if tag in ("spectral-inertia", "spectral-sectors"):
        result["exceptional_isolators"] = cert["boxes"]
    return {"kind": tag, "status": "established", **result}


def replay(goal, evidence, *, allow_bounds=False):
    if type(allow_bounds) is not bool:
        raise ValueError("expected boolean bounds opt-in")
    target, keyed = _prepare_request(goal)
    if allow_bounds and goal["kind"] != "positive-real-filter":
        raise ValueError("--filter-bounds requires a single positive-real-filter goal")
    if (type(evidence) is not dict or set(evidence) != {"format", "target", "proofs"}
            or evidence["format"] != FORMAT or evidence["target"] != target
            or type(evidence["proofs"]) is not dict):
        raise ValueError("foreign goal or malformed analytical envelope")
    if len(wire(evidence)) > EVIDENCE_BYTES:
        raise ArithmeticError("canonical proof byte limit")
    unique = dict(keyed)
    if set(unique) != set(evidence["proofs"]):
        raise ValueError("missing or unreferenced proof")
    reviewed = {k: _replay(item, evidence["proofs"][k], allow_bounds=allow_bounds) for k, item in unique.items()}
    status = "conditional" if any(v["status"] == "conditional" for v in reviewed.values()) else "established"
    return {"status": status, "target": target, "unique_goals": len(unique),
            "requested_goals": len(keyed), "results": [reviewed[key] for key, _ in keyed]}


def samples():
    return [g for module in dict.fromkeys(PROFILES.values()) for g in module.samples()]


def failure_report(error, *, proposing):
    if isinstance(error, PROFILES["spectral-inertia"].RationalWidthLimit):
        report = error.report()
        if error.attempts:
            report["attempts"] = error.attempts
        return report
    return {"status": "open" if proposing or isinstance(
        error, (ArithmeticError, RecursionError, OSError)) else "rejected",
            "reason": str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prove", "verify", "samples"))
    parser.add_argument("goal", type=Path, nargs="?")
    parser.add_argument("evidence", type=Path, nargs="?")
    parser.add_argument("--filter-lp", action="store_true",
                        help="try both signs for a two-sign filter with the optional SciPy proposer")
    parser.add_argument("--filter-bounds", action="store_true",
                        help="also allow positiveRealFilterBoundsV1 on prove --filter-lp and verify")
    parser.add_argument("--export-filter", type=Path, metavar="NEW_FILE",
                        help="on verify, encode the replayed filter claim as portable proof-v1")
    args = parser.parse_intermixed_args()
    if args.export_filter and args.action != "verify":
        parser.error("--export-filter requires verify")
    if args.filter_lp and args.action != "prove":
        parser.error("--filter-lp is only available for prove")
    if args.filter_bounds and args.action == "samples":
        parser.error("--filter-bounds requires prove --filter-lp or verify")
    if args.action == "samples":
        print(json.dumps(samples(), indent=2))
        return 0
    if args.goal is None or args.evidence is None:
        parser.error("provide a goal path and an evidence path")
    try:
        goal = read(args.goal, GOAL_BYTES)
        if args.action == "prove":
            route_attempts = {}
            evidence = construct(goal, route_attempts=route_attempts, filter_lp=args.filter_lp,
                                 allow_bounds=args.filter_bounds)
        else:
            evidence = read(args.evidence, EVIDENCE_BYTES)
        report = replay(goal, evidence, allow_bounds=args.filter_bounds)
        if args.export_filter:
            if goal["kind"] != "positive-real-filter":
                raise ValueError("--export-filter requires a single positive-real-filter goal")
            result = report["results"][0]
            statement = {k: v for k, v in result.items() if k not in ("kind", "status")}
            encoded = PROFILES[goal["kind"]].encode_filter(
                goal["problem"], evidence["proofs"][report["target"]], statement)
            with args.export_filter.open("xb") as out:
                out.write(encoded)
        if args.action == "prove":
            if route_attempts:
                report["route_attempts"] = route_attempts
            with args.evidence.open("xb") as out:
                out.write(wire(evidence))
    except (ValueError, ArithmeticError, TypeError, IndexError, KeyError,
            RecursionError, OSError, AttributeError) as error:
        report = failure_report(error, proposing=args.action == "prove")
        print(json.dumps(report, ensure_ascii=True))
        return 2
    print(json.dumps(report, sort_keys=True, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
