"""Exercise the frozen alpha.11 panels via installed stdio clients.

Run each phase from a clean environment. Each output line identifies the exact
input and response. The check and controls phases never start a producer.
"""
from collections import Counter
import argparse
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
gate = runpy.run_path(str(HERE.parents[2] / "companions/solver/tests/alpha11/stdio_gate.py"))
qualify = runpy.run_path(str(HERE / "qualify.py"))
digest, wire, need = gate["digest"], gate["wire"], gate["need"]


def rows(path):
    for line in path.read_bytes().splitlines():
        yield json.loads(line)


def exercise(server, phase, row, reference, verifier):
    req = row["request"]
    proof = reference.get("proof")
    if phase == "solve":
        plan = server.call(req, plan=True)
        need(plan["request_sha256"] == digest(req) and "objective_met" not in plan, "plan mismatch")
        result = server.call(req)
        for key in ("request_sha256", "status", "proof", "verification", "missing", "work", "objective_met"):
            need(wire(result.get(key)) == wire(reference.get(key)), "response mismatch at " + key)
        return dict(plan=digest(plan), response=digest(result), calls=2)
    if row["expected"] == "open":
        need(reference["status"] == "open" and reference["missing"] and not proof, "unexpected proof")
        return dict(calls=0, missing=reference["missing"])
    need(proof and reference["verification"]["formal"], "missing formal proof")
    if phase == "check":
        checked = server.call(req, proof)
        need(wire(checked) == wire(reference["verification"]), "independent receipt mismatch")
        return dict(receipt=digest(checked), calls=1)
    errors = {}
    for kind in ("arithmetic", "premise", "scope", "declaration"):
        changed, broken = qualify["mutate"](verifier, req, proof, kind)
        need(changed != req or broken != proof, "unchanged control")
        # A nonempty assumption list is illegal at the protocol boundary.
        # All other controls must reach the certificate checker.
        assumptions = changed["objective"]["allowed_assumptions"]
        code = "INVALID_INPUT" if assumptions else "CERTIFICATE_REJECTED"
        failure = server.call(changed, broken, error=code)
        if assumptions:
            need(kind == "scope" and "allowed_assumptions" in failure["message"], "wrong input error")
        errors[kind] = code
    return dict(errors=errors, calls=len(errors))


def run(args):
    verify = qualify["verifier"]()
    totals = Counter()
    seen = set()
    for corpus in args.corpus or ("development", "holdout"):
        cases = rows(HERE / (corpus + ".jsonl"))
        proofs = rows(HERE / "results" / (corpus + ".proofs.jsonl"))
        with tempfile.TemporaryDirectory() as work, gate["Server"](
            args.python.absolute(), work, args.lean.absolute(),
            args.native.absolute() if args.native else None,
        ) as server:
            for case, record in zip(cases, proofs, strict=True):
                key = digest(case["request"])
                need(case["id"] == record["id"] and key == record["request_sha256"], "archive drift")
                need(key not in seen, "duplicate question")
                seen.add(key)
                try:
                    data = exercise(server, args.phase, case, record["result"], verify)
                except Exception as error:
                    raise RuntimeError(f"{corpus} {case['id']} {args.phase}") from error
                totals["questions"] += 1
                totals["calls"] += data["calls"]
                totals.update(data.get("errors", {}).values())
                print(json.dumps(dict(corpus=corpus, id=case["id"], request=key, phase=args.phase,
                                      **data), sort_keys=True), flush=True)
    count = len(args.corpus) if args.corpus else 2
    calls = {"solve": 240, "check": 96, "controls": 384}
    need(totals["questions"] == 120 * count and totals["calls"] == calls[args.phase] * count, totals)
    print(json.dumps(totals, sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, required=True, help="installed MCP interpreter")
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--native", type=Path, help="only for the solve phase")
    parser.add_argument("--phase", choices=("solve", "check", "controls"), required=True)
    parser.add_argument("--corpus", choices=("development", "holdout"), action="append")
    opts = parser.parse_args()
    if (opts.phase == "solve") != (opts.native is not None):
        parser.error("supply --native exactly for the solve phase")
    run(opts)
