"""Run installed W71–88 requests through real workers and fresh reviews."""
import argparse
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import time
from unittest.mock import patch

from jsonschema import Draft202012Validator
from encabulator_mcp import registry, service
from encabulator_mcp.backends import configure
from encabulator_mcp.solver_composition import _digest


async def call(server, name, arguments, error=None):
    spec = registry.specification(name)
    Draft202012Validator(spec["inputSchema"]).validate(arguments)
    response = await server.dispatch("tools/call", {"name": name, "arguments": arguments})
    data = response["structuredContent"]
    if response["isError"] != bool(error):
        raise AssertionError((name, str(data)[:320]))
    if error:
        assert data["code"] == error, data
    Draft202012Validator(spec["outputSchema"]).validate(data)
    return data


async def exercise(i):
    workflow = "W"+str(i)
    profile = "solver-composition"
    host = service.Service(profile)
    info = await call(host,"engine_status",dict(guide="workflow:"+workflow))
    assert info["entry"] == info["selector"] and info["availability"] == "ready", info["availability"]
    template = await call(host,"engine_status",dict(guide=info["entry"]))
    assert template["tool"] == "composition_plan"
    q = deepcopy(template["arguments"]["request"])
    s = q["objects"][q["subject"]]
    name = s["kind"]
    assert info["selector"] == "composition:"+name
    digest = _digest(q)
    plan = await call(host,"composition_plan",dict(request=q))
    assert not plan["missing"] and plan["request_sha256"] == digest
    begin = time.perf_counter()
    output = await call(host,"composition_solve",dict(request=q, include_transport=True))
    elapsed = time.perf_counter()-begin
    assert output["status"] == "checked" and output["delivery"]["status"] == "inline"
    proof = output["proof"]
    assert output["objective_met"] is True and output["request_sha256"] == digest
    assert output["verification"]["proof_sha256"] == _digest(proof)
    # This is a new worker. It receives no native construction provider.
    with patch.dict(os.environ, ENCABULATOR_NATIVE="", ENCABULATOR_SOLVER="", ENCABULATOR_LINEAR=""):
        reviewer = service.Service(profile)
        replay = dict(request=q, action="check", proof=proof)
        begin = time.perf_counter()
        checked = await call(reviewer,"composition_solve",replay)
        check_time = time.perf_counter()-begin
        assert _digest(checked) == _digest(output["verification"])
        changed = deepcopy(replay)
        changed["proof"]["candidate"]["nodes"][-1]["parents"] = []
        await call(reviewer,"composition_solve",changed,"CERTIFICATE_REJECTED")
        altered = deepcopy(replay)
        altered["request"]["objective"]["scope"] += "_altered"
        await call(reviewer,"composition_solve",altered,"CERTIFICATE_REJECTED")
        if i in (74,75,76):
            j = {74:"J10",75:"J11",76:"J09"}[i]
            sample = await call(reviewer, "engine_status", dict(guide="linked:"+j))
            linked = sample["arguments"]
            assert _digest(linked["question"]["request"]) == digest
            linked["proof"] = proof
            stopped = deepcopy(linked)
            stopped["proof"]["candidate"]["nodes"].pop()
            prefix = await call(reviewer,"linked_review",stopped)
            assert prefix["status"] == "stopped" and prefix["pending"] == ["root"]
            resumed = await call(reviewer,"linked_review",dict(linked,prefix=prefix))
            assert resumed["status"] == "replayed" and _digest(resumed["verification"]) == _digest(checked)
            prefix["records"][0]["id"] = "alien"
            await call(reviewer,"linked_review",dict(linked,prefix=prefix),"CERTIFICATE_REJECTED")
    assert _digest(q) == digest
    return dict(workflow=workflow, kind=name, request_sha256=digest, proof_sha256=_digest(proof),
                verification_sha256=_digest(checked), objective_met=checked["objective_met"],
                work=output["work"], delivery=output["delivery"], solve_seconds=elapsed, check_seconds=check_time)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--only",type=int,nargs="+")
    args = parser.parse_args()
    configure()
    report, failures = [], []
    for i in args.only or range(71,89):
        try:
            row = await exercise(i)
            report.append(row)
            print("PASS", row["workflow"], row["kind"], row["work"]["nodes"],flush=True)
        except Exception as exc:
            import traceback
            traceback.print_exc(limit=5)
            failures.append(dict(workflow=f"W{i}",error=str(exc)[:480]))
        args.out.write_text(json.dumps(dict(results=report,failures=failures), indent=2)+"\n", encoding="utf-8")
    assert not failures, failed_ids(failures)


def failed_ids(rows):
    return [r["workflow"] for r in rows]


if __name__ == "__main__":
    asyncio.run(main())
