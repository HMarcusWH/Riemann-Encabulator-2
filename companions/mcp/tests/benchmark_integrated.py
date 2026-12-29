"""Checked route comparisons with the installed server and matching native binary.

Run python -IB companions/mcp/tests/benchmark_integrated.py --rounds 3.
The warm path calls the registered handler in a loaded interpreter, with
strict validation and the worker codec. Production workers remain isolated.
No timing thresholds choose a route. The default corpus has no random inputs.
"""
import argparse
import asyncio
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

from encabulator_mcp import registry, shtuka
from encabulator_mcp.backends import configure
from encabulator_mcp.bridge import native
from encabulator_mcp.limits import decode, encode
from encabulator_mcp.worker import execute


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def solve(op, data):
    return dict(action="solve", operation=op, data=data)


def corpus():
    specs = shtuka.describe()["operations"]
    example = specs["select_candidates"]["example"]["data"]
    source = example["candidates"][:2]
    distinct = []
    for i in range(8):
        item = deepcopy(source[i % 2])
        item["source"]["sites"][1]["at"] = str(i + 1)
        distinct.append(item)
    # Large, reduced and non-integral rational entries, within the 96-bit contract.
    wide = []
    for i in range(8):
        q = str(Fraction(2**95 + 2*i + 1, 2**93))
        wide.append(dict(source=[2 if i % 2 else 0, 0], target=[0, 2],
                         columns=[[q, "1"], ["0", q]], shift=0))

    def panel(op, items, threshold):
        return ([solve(op, item) for item in items],
                [solve("select_candidates", dict(operation=op, candidates=items,
                                                 threshold=threshold))])

    # The 24 inputs include nonzero delays and both halves of the translated
    # source. Use the same ordered list in each window and reset after 8.
    base = specs["compressed_tower"]["example"]["data"]
    blocks = list(range(-16, 8))
    separate = [solve("compressed_tower", dict(base, block=i)) for i in blocks]
    windows = [solve("block_window", dict(source=base["source"], blocks=blocks,
                                          step=base["step"], start=i, limit=8, partial=False))
               for i in range(0, len(blocks), 8)]
    return {"two_distinct": panel("jets_erasure", source * 4, 1),
            "eight_distinct": panel("jets_erasure", distinct, 1),
            "wide_rationals": panel("filtered_defect", wide, 0),
            "blocks_24": (separate, windows)}


def packets(case, route):
    singles, grouped = case
    if route == "separate":
        return singles
    if route == "batch":
        return [dict(batch=singles[i:i+8]) for i in range(0, len(singles), 8)]
    return grouped


def propose(calls):
    # The ordinary batch shares successful proposals inside one envelope.
    # Replay still covers every item. The cache is reset between envelopes.
    proofs, count = [], 0
    for call in calls:
        cache = {}
        for arg in call.get("batch", [call]):
            req = dict(operation=arg["operation"], data=arg["data"])
            key = encode(req)
            if key not in cache:
                cache[key] = native("shtuka", "solve", req)
                count += 1
            proofs.append(cache[key])
    return proofs, count


def expanded(case, route, proofs):
    if route in ("separate", "batch"):
        return [p["result"] for p in proofs]
    singles, groups = case
    out = []
    for req, proof in zip(groups, proofs, strict=True):
        result = proof["result"]
        data = req["data"]
        if req["operation"] == "select_candidates":
            unique = len({digest(s) for s in singles})
            require(len(result["witnesses"]) == unique, "candidate deduplication changed")
            for row in result["decisions"]:
                witness = result["witnesses"][row["witness"]]
                metric = witness.get("common_dimension", witness.get("greatest_shift"))
                passed = metric >= data["threshold"]
                require(row["status"] == ("pass" if passed else "fail"), "wrong threshold")
                out.append(witness)
        else:
            require(result["covered"] == data["limit"] and
                    result["next"] == (len(out)+data["limit"] if len(out)+data["limit"] < len(singles)
                                       else None), "window coverage changed")
            for row in result["rows"]:
                require(row["index"] == len(out), "block order changed")
                local = dict(result["witnesses"][row["witness"]])
                objective = singles[len(out)]["data"]
                require(local["summary"]["block"] == objective["block"], "wrong translated block")
                answer = {}
                for side in ("original", "reduced"):
                    bound = dict(result["support"][side], **local.pop(side))
                    bound.update(stable_by_met=bound["stable_from"] <= objective["stable_by"],
                                 chain_at_most_met=bound["chain_bound"] <= objective["chain_at_most"])
                    if bound["scope"] == "empty_block":
                        bound.pop("active_pages")
                    answer[side] = bound
                out.append(dict(answer, subject=dict(local, schur=result["schur"])))
    require(len(out) == len(singles), "missing expanded witnesses")
    return out


def peak_rss():
    try:
        import resource
    except ImportError:
        return None
    scale = 1024 if sys.platform == "darwin" else 1
    return {name: resource.getrusage(kind).ru_maxrss / scale for name, kind in
            (("controller", resource.RUSAGE_SELF), ("largest_child", resource.RUSAGE_CHILDREN))}


def elapsed(start):
    return round((perf_counter_ns() - start) / 1e6, 4)


async def sample(name, route):
    case = corpus()[name]
    calls = packets(case, route)
    requests = [item for packet in calls for item in packet.get("batch", [packet])]
    checker = shtuka._checker()
    start = perf_counter_ns()
    proofs, proposals = propose(calls)
    timings = {"native_ms": elapsed(start)}
    rss = {"after_native": peak_rss()}
    start = perf_counter_ns()
    for req, proof in zip(requests, proofs, strict=True):
        checker.check(req["operation"], req["data"], proof)
    timings["check_ms"] = elapsed(start)
    rss["after_check"] = peak_rss()

    def warm(packet):
        _, args = decode(encode(["shtuka", packet]))
        validated = registry.model("shtuka").model_validate(args, strict=True)
        return decode(encode({"ok": shtuka.shtuka(**validated.model_dump())}))["ok"]

    registry.modules()
    warm(calls[0])
    start = perf_counter_ns()
    resident = [warm(call) for call in calls]
    timings["warm_handler_ms"] = elapsed(start)
    rss["after_warm"] = peak_rss()
    start = perf_counter_ns()
    isolated = [await execute("shtuka", call) for call in calls]
    timings["isolated_worker_ms"] = elapsed(start)
    rss["after_isolated"] = peak_rss()
    require(digest(resident) == digest(isolated), "worker altered a checked response")
    answers = []
    for result in isolated:
        if route == "batch":
            for i, item in enumerate(result["items"]):
                require(item["index"] == i and "result" in item, "missing batch answer")
                answers.append(item["result"])
        else:
            answers.append(result)
    require(all(x["verified"] is True for x in answers), "unverified worker result")
    require(digest([x["evidence"] for x in answers]) == digest(proofs),
            "worker and directly replayed evidence differ")
    return dict(**timings, rss_kib=rss, worker_calls=len(calls), proposals=proposals,
                replays=len(proofs), expanded_sha256=digest(expanded(case, route, proofs)),
                request_bytes=sum(len(encode(["shtuka", call])) for call in calls),
                response_bytes=sum(len(encode({"ok": answer})) for answer in isolated))


def measure(rounds):
    require(shtuka.producer_available(), "install a matching native shtuka producer")
    cases = corpus()
    report = dict(platform=platform.platform(), python=platform.python_version(),
                  identities=shtuka.identities(), rounds=rounds, corpus_sha256=digest(cases),
                  native_sha256=sha256(Path(os.environ["ENCABULATOR_NATIVE"]).read_bytes()).hexdigest(),
                  clock="wall ms per full panel, including native process startup",
                  memory="Cumulative high-water RSS KiB inside a fresh controller per route and "
                         "round. Largest child can include the interpreter before exec. "
                         "It is a maximum across children and excludes no earlier stages.",
                  stages="Independent clocks. Native proposals and in-process Python replay "
                         "exclude worker transport. Warm handler includes the worker codec "
                         "without process launch. Isolated workers use production execute().",
                  workloads={})
    for name, (singles, groups) in cases.items():
        distinct = len({digest(s) for s in singles})
        require(distinct == (2 if name == "two_distinct" else len(singles)),
                f"unexpected repetition in {name}")
        routes = ["separate", "batch", groups[0]["operation"]]
        samples = {route: [] for route in routes}
        expected = None
        for _ in range(rounds):
            for route in routes:
                raw = subprocess.check_output([sys.executable, "-IB", str(Path(__file__).resolve()),
                                               "--sample", name, route])
                row = decode(raw)
                expected = expected or row["expanded_sha256"]
                require(row["expanded_sha256"] == expected, f"witness mismatch in {name} {route}")
                samples[route].append(row)
            routes = routes[1:] + routes[:1]
        summary = {k: {field: median(row[field] for row in rows)
                       for field in rows[0] if field.endswith(("_ms", "_bytes"))}
                   for k, rows in samples.items()}
        report["workloads"][name] = dict(items=len(singles),
                                         distinct=distinct,
                                         equal_expanded_witnesses=True,
                                         medians=summary, samples=samples)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=3, choices=range(1, 51))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sample", nargs=2, help=argparse.SUPPRESS)
    options = parser.parse_args()
    configure()
    report = asyncio.run(sample(*options.sample)) if options.sample else measure(options.rounds)
    text = json.dumps(report, indent=2, allow_nan=False)
    if options.output:
        options.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
