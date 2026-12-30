"""One isolated process for a dated comparison round. Receives questions, never expected answers."""
import argparse
import asyncio
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def raw(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def need(cond, message):
    if not cond:
        raise ValueError(message)


def canonical(value, peer):
    return raw(value) if peer else raw(value)+b"\n"


def evidence(proof, peer):
    if proof is None:
        return dict(proof_bytes=0, proof_sha256=None)
    blob = canonical(proof, peer)
    return dict(proof_bytes=len(blob), proof_sha256=sha256(blob).hexdigest())


def controls(name, request, proof):
    for case in ("input","role","conclusion","budget"):
        q, p = deepcopy(request), deepcopy(proof)
        nodes = p["candidate"]["nodes"]
        if case == "input":
            d = q["objects"][q["subject"]]["data"]
            if name.startswith("C06"):
                d["shift"] = "2"
            elif name.startswith("B07"):
                d["assignment"][0] += 1
            else:
                d["start"] += 1
        elif case == "role":
            nodes[0]["id"] = nodes[1]["id"]
        elif case == "conclusion":
            result = nodes[-1]["evidence"]
            if name.startswith("B07"):
                result["accepted"] = not result["accepted"]
            else:
                result["upper"] = "0"
        else:
            q["limits"]["replay_work"] = 1
        need(raw(q) != raw(request) or raw(p) != raw(proof), "ineffective control")
        yield case, q, p


def local(side, phase, questions, directory, challenge):
    peer = side == "peer"
    build = phase == "build"
    rows = {}
    if peer:
        from panel import challenge_rows, panel
        engines = {name:engine for name,engine,_ in panel()}
    else:
        from encabulator_mcp._engine.verification import check_composition as judge
        lean = os.environ["ENCABULATOR_LEAN"]
        if build:
            from encabulator_mcp._engine.companions.discovery import composition as producer
            native = producer.backend(Path(os.environ["ENCABULATOR_SOLVER"]).resolve(strict=True))
        else:
            need("ENCABULATOR_NATIVE" not in os.environ and "ENCABULATOR_SOLVER" not in os.environ,
                 "review received construction providers")
    for name, targets in questions.items():
        q = targets[side]
        path = directory / (name+".json")
        row = rows[name] = dict(input_sha256=sha256(canonical(q, peer)).hexdigest())
        if build:
            start = clock()
            if peer:
                proof = engines[name].produce(q)
            else:
                result = producer.solve(q,native,lean=lean)
                proof = result["proof"]
            middle = clock()
            blob = canonical(proof, peer)
            moved = json.loads(blob)
            end = clock()
            row.update(construct_ns=middle-start, encode_decode_ns=end-middle)
            if not peer:
                row.update(verification=result["verification"], work=result["work"],
                           status=result["status"], missing=result["missing"])
            with path.open("xb") as file:
                file.write(blob)
        else:
            moved = json.loads(path.read_bytes())
        row.update(evidence(moved, peer))
        if moved is None:
            need(not peer and name in ("B11-missing","C06-no-hit"), name+" lost evidence")
            row.update(review=None, review_ns=None)
            continue
        start = clock()
        review = engines[name].review(q,moved) if peer else judge.check(q,moved,lean=lean)
        row.update(review=review, review_ns=clock()-start)
        if build and not peer:
            need(raw(review)==raw(result["verification"]), name+" local review changed")
        if challenge and not build and (not peer or name in challenge_rows()):
            tests = engines[name].controls(q,moved) if peer else controls(name,q,moved)
            rejected = []
            for key, changed, wrong in tests:
                try:
                    if peer:
                        engines[name].review(changed,wrong)
                    else:
                        judge.check(changed,wrong,lean=lean)
                except (ValueError, OverflowError):
                    rejected.append(key)
                else:
                    raise ValueError(f"{name} accepted {key}")
            row["rejected"] = rejected
    return dict(cases=rows)


async def wire(side, questions, challenge):
    from wire import connect, call
    peer = side == "peer"
    server = [str(HERE/"peer_server.py")] if peer else ["-IB","-m","encabulator_mcp","--profile","solver-composition"]
    env = {k:os.environ[k] for k in ("Z3_LIBRARY",) if k in os.environ}
    proofs = {}
    report = dict(cases={})
    begin = clock()
    async with connect(server,env) as (session,hello,tools):
        report.update(constructor_start_ns=clock()-begin, version=hello.serverInfo.version)
        if peer:
            need(set(tools)=={"peer_solve","peer_check"}, "unexpected peer tools")
        else:
            need(len(tools)==12 and report["version"]=="0.11.0", "installed solver-composition required")
        for name, targets in questions.items():
            q = targets["peer" if peer else "online"]
            row = report["cases"][name] = dict(input_sha256=sha256(canonical(q, peer)).hexdigest())
            if peer:
                reply, ns = await call(session,"peer_solve",dict(workflow=name[:3],question=q))
                proof = reply["proof"]
                row.update(solve_ns=ns,status="constructed")
            else:
                tick = clock()
                result = await session.call_tool("composition_solve",dict(request=q,action="solve",include_transport=True))
                row["solve_ns"] = clock()-tick
                reply = result.structuredContent
                need(type(reply) is dict, (name,str(result.content)[:200]))
                if result.isError:
                    need(name.startswith("C06") and reply["code"]=="RESOURCE_LIMIT", (name,str(reply)[:260]))
                    row.update(status="offline_required",code=reply["code"])
                    continue
                need(reply["request_sha256"]==row["input_sha256"], name+" changed input")
                row.update(status=reply["status"], work=reply["work"], missing=reply["missing"])
                if reply["delivery"]["status"] != "inline":
                    need(name.startswith("C06"), "unexpected oversized result")
                    row.update(status="offline_required", delivery=reply["delivery"])
                    continue
                proof = reply["proof"]
                if proof is None:
                    need(name in ("B11-missing","C06-no-hit") and row["status"]=="open"
                         and not reply["objective_met"] and reply["verification"] is None, name+" unexpected open")
                    continue
                row["verification"] = reply["verification"]
            row.update(evidence(proof, peer),reply_bytes=len(raw(reply)))
            proofs[name] = proof
    start = clock()
    async with connect(server+(["--review-only"] if peer else []),env) as (session,hello,tools):
        report["reviewer_start_ns"] = clock()-start
        need(tools==["peer_check"] if peer else "composition_solve" in tools,"missing reviewer")
        for name, proof in proofs.items():
            row = report["cases"][name]
            q = questions[name]["peer" if peer else "online"]
            if peer:
                args = dict(workflow=name[:3],question=q,proof=proof)
                checked,ns = await call(session,"peer_check",args)
                need(checked["accepted"] is True, "peer replay")
                review = checked["review"]
            else:
                args = dict(action="check",request=q,proof=proof)
                review,ns = await call(session,"composition_solve",args)
                need(raw(review)==raw(row["verification"]),name+" wire verification changed")
                if challenge:
                    rejected = []
                    for key, changed, wrong in controls(name,q,proof):
                        reply = await session.call_tool("composition_solve",dict(action="check",request=changed,proof=wrong))
                        data = reply.structuredContent
                        need(reply.isError and data["code"] in ("CERTIFICATE_REJECTED","RESOURCE_LIMIT"),
                             (name,key,str(data)[:160]))
                        rejected.append([key,data["code"]])
                    row["rejected"] = rejected
            row.update(check_ns=ns,review=review,check_request_bytes=len(raw(args)))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--phase",choices=("build","replay","wire"),required=True)
    parser.add_argument("--side",choices=("peer","re2"),required=True)
    parser.add_argument("--challenge",action="store_true")
    args = parser.parse_args()
    questions = json.loads(args.questions.read_bytes())
    if args.phase == "wire":
        report = asyncio.run(wire(args.side, questions, args.challenge))
    else:
        report = local(args.side,args.phase,questions,args.out.parent,args.challenge)
    with args.out.open("xb") as file:
        file.write(raw(report)+b"\n")


if __name__=="__main__":
    main()
