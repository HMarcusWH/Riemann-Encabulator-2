"""Replay both fixed panels using only the Python standard library and local evidence.

With --solver, reconstruct the proof bundle for a fresh solver.sh report. The
request order and expected verdicts come from the original frozen record.
"""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
DATA = HERE / "results"
audit = runpy.run_path(str(HERE / "solver.py"))
campaign = audit["campaign"]
need, digest, read = audit["need"], audit["digest"], audit["read"]
TAGS = ("primary", "control")


def questions(report):
    """Regenerate the original requests independently of the stored proofs."""
    baseline = read(DATA / "solver.json")
    audit["check"](report)
    for tag in TAGS:
        panel = report[tag]
        audit["check_decisions"](baseline[tag], panel)
        cases = [case for family in ("interacting", "quotients", "towers")
                 for case in campaign[family](baseline[tag]["seed"])]
        for row, (_, subject, _) in zip(panel["cases"], cases, strict=True):
            yield row, campaign["request"](subject)


def bundle(report, solver):
    coordinator = campaign["load"]("companions/discovery/composition.py")
    native = coordinator.backend(solver.resolve(strict=True))
    for row, request in questions(report):
        result = coordinator.solve(deepcopy(request), native)
        need(result["status"] == "checked" and digest(result["proof"]) == row["proof_sha256"], row["name"])
        yield [request, result["proof"]]


def verify(report, pairs):
    """Check all arithmetic, scopes and bindings, including the projected target."""
    check = campaign["load"]("verification/check_composition.py").check
    counts = Counter(certified=0, obstructed=0, unknown=0)
    for (row, q), (submitted, proof) in zip(questions(report), pairs, strict=True):
        name = row["name"]
        need(digest(submitted) == digest(q) == row["request_sha256"], name)
        need(digest(proof) == row["proof_sha256"], name)
        receipt = check(q, proof)
        need(digest(receipt) == row["receipt_sha256"] and
             digest(receipt["conclusion"]) == digest(row["conclusion"]), name)
        result = dict(verification=receipt, objective_met=receipt["objective_met"])
        status = campaign["compare"](name, q["objects"][q["subject"]], row["oracle"], result)
        counts[status] += 1
    need(counts == dict(certified=26, obstructed=22, unknown=0), "decision totals")
    return dict(counts)


def review_installed(report, pairs):
    """Run after verify() using the base wheel's interpreter, without any native workers."""
    client = runpy.run_path(str(HERE.parents[2] / "companions/mcp/tests/test_solver_composition.py"))
    rows = [row for tag in TAGS for row in report[tag]["cases"]]
    with client["installed_server"](False) as server:
        def call(name, **arguments):
            reply = server("tools/call", {"name": name, "arguments": arguments})
            need(not reply["isError"], (name, str(reply)[:300]))
            return reply["structuredContent"]

        guide = call("engine_status", guide="composition_solve")
        need(guide["actions"] == {"solve": False, "check": True}, "expected checker-only MCP")
        for row, (q, proof) in zip(rows, pairs, strict=True):
            receipt = call("composition_solve", action="check", request=q, proof=proof)
            need(digest(receipt) == row["receipt_sha256"], row["name"])
    return len(rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=DATA / "closure.json")
    parser.add_argument("--proofs", type=Path, default=DATA / "proofs.json")
    parser.add_argument("--solver", type=Path, help="rebuild into a new --proofs path")
    parser.add_argument("--mcp", action="store_true", help="also review with the installed wheel over stdio")
    args = parser.parse_args()
    report = read(args.report)
    pairs = list(bundle(report, args.solver)) if args.solver else read(args.proofs)
    summary = verify(report, pairs)
    if args.mcp:
        summary["matching_mcp_receipts"] = review_installed(report, pairs)
    if args.solver:
        with args.proofs.open("xb") as target:
            target.write(campaign["wire"](pairs))
    print(json.dumps(summary))
