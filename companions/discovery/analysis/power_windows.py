"""Audit the finite binary power windows of the unweighted literal prime ramp."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

import analysis_cli as api
import ramp


KINDS = ("literal-ramp-moment", "literal-ramp-energy")


def _window(j):
    return [1 << (2 * j), 1 << (3 * j)]


def goal():
    """Build the full supported prefix independently of the submitted evidence."""
    items = []
    j = 1
    while True:
        lower, upper = _window(j)
        if upper > ramp.LIMIT:
            break
        items.extend({"kind": kind, "lower": lower, "upper": upper} for kind in KINDS)
        j += 1
    return {"kind": "all", "goals": items}


def _scaled(result, factor):
    return [str(Fraction(endpoint) * factor) for endpoint in result["interval"]]


def verify(evidence):
    """Derive coverage and finite critical-line normalizations from checked integrals."""
    request = goal()
    replayed = api.replay(request, evidence)
    if replayed["status"] != "established":
        raise ValueError("unresolved literal ramp evidence")
    rows = []
    results = replayed["results"]
    if len(results) != len(request["goals"]):
        raise ValueError("incomplete literal ramp batch")
    for j, (moment, energy) in enumerate(zip(results[::2], results[1::2], strict=True), 1):
        window = _window(j)
        for kind, result in zip(KINDS, (moment, energy)):
            if (result["kind"] != kind or result["source"] != ramp.SOURCE
                    or result["window"] != window or result["canonicalPowerWindow"] is not True):
                raise ValueError("wrong literal ramp window or profile")
        rows.append({
            "j": j, "window": window,
            "moment": moment["interval"], "energy": energy["interval"],
            "scaled_moment": _scaled(moment, 1 << j),
            "scaled_energy": _scaled(energy, Fraction(1, j)),
        })

    # Containment is stronger than intersection. Do not silently bridge gaps.
    dyadic = []
    for k in range(2, ramp.LIMIT.bit_length() - 1):
        a, b = 1 << k, 1 << (k + 1)
        owners = [row["j"] for row in rows
                  if row["window"][0] <= a and b <= row["window"][1]]
        dyadic.append({"k": k, "window": [a, b], "contained_in": owners})

    next_j = len(rows) + 1
    return {
        "format": "encabulator/finite-power-window-audit/1",
        "status": "finite-only",
        "target": replayed["target"],
        "source": ramp.SOURCE, "pin": ramp.PIN, "density": "dx/x^2",
        "endpoint_limit": ramp.LIMIT,
        "windows": rows,
        "dyadic_coverage": dyadic,
        "first_unsupported": {"j": next_j, "window": _window(next_j)},
        "obligations": {
            "uniform_tail": "open",
            "quantifier": "one fixed alternative and constants C > 0, j0 >= 1 for every integer j >= j0",
            "alternatives": ["2^j * J1 <= C", "J2 <= C * j"],
            "analytic_transfer": "unchecked",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("goal", help="print the fixed analysis/1 batch")
    for action in ("prove", "verify"):
        actions.add_parser(action).add_argument("evidence", type=Path)
    args = parser.parse_args()
    if args.action == "goal":
        print(json.dumps(goal(), sort_keys=True))
        return 0
    proposing = args.action == "prove"
    try:
        evidence = api.construct(goal()) if proposing else api.read(args.evidence, api.EVIDENCE_BYTES)
        report = verify(evidence)
        if proposing:
            with args.evidence.open("xb") as out:
                out.write(api.wire(evidence))
    except (ValueError, ArithmeticError, TypeError, IndexError, KeyError,
            RecursionError, OSError, AttributeError) as error:
        print(json.dumps(api.failure_report(error, proposing=proposing)))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
