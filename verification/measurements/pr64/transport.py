"""Replay a new_problem_campaign.py report through two isolated, installed MCP servers."""
from argparse import ArgumentParser
import json
from pathlib import Path
import runpy
from statistics import median
from time import perf_counter_ns

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[3]
corpus = runpy.run_path(str(ROOT / "companions/solver/tests/new_problem_campaign.py"))
client = runpy.run_path(str(ROOT / "companions/mcp/tests/test_solver_composition.py"))
digest, need = corpus["digest"], corpus["need"]


def measure(report, directory):
    rows = report["cases"]
    questions = [json.loads((directory / (r["name"] + ".json")).read_bytes()) for r in rows]
    need(len(set(map(digest, questions))) == len(rows) == 24, "unexpected corpus")
    need(digest(questions) == report["corpus_sha256"], "questions do not match the offline campaign")
    baseline = json.loads((Path(__file__).with_name("results") / "solver.json").read_bytes())
    for tag in ("primary", "control"):
        if report["seed"] == baseline[tag]["seed"]:
            runpy.run_path(str(Path(__file__).with_name("solver.py")))["check_decisions"](baseline[tag], report)
    results = []
    with client["installed_server"](True) as producer, client["installed_server"](False) as reviewer:
        plan, solve = client["PLAN"], client["SOLVE"]
        # Compile each advertised schema once. Only time the request/response round trip.
        tools = producer("tools/list", {})["tools"]
        schemas = {}
        for tool in tools:
            if tool["name"] in ("engine_status", plan, solve):
                schema = tool["outputSchema"]
                Draft202012Validator.check_schema(schema)
                schemas[tool["name"]] = Draft202012Validator(schema)

        def call(server, name, args, failure=None):
            start = perf_counter_ns()
            packet = server("tools/call", {"name": name, "arguments": args})
            elapsed = perf_counter_ns() - start
            result = packet["structuredContent"]
            need(packet["isError"] is (failure is not None), (name, str(result)[:300]))
            if failure is not None:
                need(result["code"] == failure, (name, result["code"]))
            schemas[name].validate(result)
            return result, elapsed

        book, _ = call(reviewer, "engine_status", {"guide": solve})
        need(book["actions"] == {"solve": False, "check": True}, "missing independent checker")
        for kind in sorted({r["kind"] for r in rows}):
            page, _ = call(reviewer, "engine_status", {"guide": "composition:" + kind})
            sample = page["arguments"]["request"]
            need(page["tool"] == plan and sample["objects"][sample["subject"]]["kind"] == kind, kind)
            if kind == "causal_complex":
                need({"auto", "shears", "projection", "workflow"} <= page["subject_guide"].keys(),
                     "outdated causal guide")
        for i, (row, q) in enumerate(zip(rows, questions, strict=True)):
            name = row["name"]
            need(digest(q) == row["request_sha256"], name)
            routes, plan_ns = call(producer, plan, {"request": q})
            need(routes["status"] == "planned" and routes["alternatives"] and not routes["missing"], name)
            need(routes["registry_sha256"] == report["registry_sha256"] and
                 routes["request_sha256"] == digest(q) and
                 routes["subject_sha256"] == digest(q["objects"][q["subject"]]), name)
            answer, solve_ns = call(producer, solve, {"request": q})
            proof = answer["proof"]
            need(digest(proof) == row["proof_sha256"], name)
            query = dict(request=q, action="check", proof=proof)
            receipt, check_ns = call(reviewer, solve, query)
            need(receipt == answer["verification"] and digest(receipt) == row["receipt_sha256"], name)
            need(receipt["conclusion"] == row["conclusion"], name)
            need(receipt["status"] == "verified" and receipt["conclusion"]["status"] == row["status"]
                 and receipt["objective_met"] is answer["objective_met"] is (row["status"] == "certified"), name)
            rejected = client["Code"].REJECTED
            call(reviewer, solve, dict(query, proof=corpus["changed"](proof)), rejected)
            call(reviewer, solve, dict(query, request=questions[i-1]), rejected)
            results.append(dict(name=name, plan_ns=plan_ns, solve_ns=solve_ns, check_ns=check_ns,
                                request_sha256=routes["request_sha256"], proof_sha256=digest(proof),
                                receipt_sha256=digest(receipt)))
    return dict(corpus_sha256=report["corpus_sha256"], cases=results, equal_receipts=len(results),
                rejected_mutations=len(results), rejected_substitutions=len(results),
                median_ns={k: median(r[k] for r in results) for k in ("plan_ns", "solve_ns", "check_ns")})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("requests", type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(json.loads(args.report.read_bytes()), args.requests), indent=2))
