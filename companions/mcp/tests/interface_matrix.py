"""Execute frozen Alpha 13 interface-plan wire rows with observed outcomes.

python -IB companions/mcp/tests/interface_matrix.py --out DIR --groups membership --jobs 2
Each invocation writes new, disjoint attempt logs. A prior refusal is never
silently replaced by a pass. Use interface_results.py to join the attempts.
"""
import argparse
import concurrent.futures
import csv
import json
from collections import defaultdict
from pathlib import Path
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from interface_wire import ROOT, MODERN, LEGACY, encode, digest, installed, read, require, server
from encabulator_mcp.__main__ import check_result
from encabulator_mcp import registry

QA = ROOT / "qa/calculus"
SOLVER = ROOT / "companions/solver"
BOOK = read(ROOT / "companions/mcp/src/encabulator_mcp/workflows.json")
WIRES = {"stdio": "stdio", "http-loopback": "http"}
NAV = {"completion", "guide", "resource", "discovery"}
GROUPS = NAV | {"membership", "case_transfer", "inline", "composition", "legacy_linked", "linked"}


def membership(client, row, state):
    name = row["operation"]
    args = registry.example(name)
    if row["fixture"] == "extra_field_raw_service":
        client.call(name, dict(args, unexpected_field=17), failure="INVALID_INPUT")
        return {"outcome": "server_reject_schema"}
    require(row["fixture"] == "advertised_example", row)
    provided = client.resource("encabulator://examples/" + name)
    require(encode(provided) == encode(args), (name, "advertised arguments changed"))
    result = client.call(name, args)
    if name == "engine_status":
        catalogue = client.resource("encabulator://catalog")
        for field in ("profile", "ready", "available_tools", "unavailable", "backends", "groups"):
            require(encode(result[field]) == encode(catalogue[field]), (name, field))
        require(result["profile"]["name"] == client.profile, client.profile)
        require(set(result["available_tools"]) | set(result["unavailable"]) == set(client.tools), "runtime inventory")
        require(result["ready"] is (not result["unavailable"]), result.get("ready"))
    else:
        if name == "case_adapters":
            require(result["profile"] == client.profile, "adapter profile")
        check_result(name, result)
    return {"outcome": "example_matched"}


def navigation(client, row, state):
    key, expected, group = row["fixture"], row["expectation"], row["group"]
    if group == "completion":
        prefix = "" if key == "*" else key
        actual = client.exchange("completion/complete", {
            "ref": {"type": "ref/resource", "uri": "encabulator://workflows/{id}"},
            "argument": {"name": "id", "value": prefix}})["completion"]
        ids = sorted(k for category in ("workflows", "journeys") for k in BOOK[category] if k.startswith(prefix))
        count = {"": 107, "W": 88, "F": 8, "J": 11}[prefix]
        require(len(ids) == count and actual == dict(values=ids[:100], total=count, hasMore=count > 100), actual)
        return dict(outcome="completion", count=count, returned=len(actual["values"]))
    if group == "discovery":
        kind = key.split("/")[-1]
        d = client.resource(key)
        routes = [r for r in state["routes"] if r["goal"] == kind]
        require(routes and d["providers"] == routes and d["kind"] == kind, (kind, "routes"))
        require(d["adapter"] == routes[0]["adapter"] and d["examples"].keys() == d["example_objectives"].keys(),
                (kind, "adapter or objective"))
        for r in routes:
            path = SOLVER / "examples" / r["family"] / (r["id"]+".json")
            if path.exists():
                require(encode(d["examples"][r["id"]]) == encode(read(path)), (kind, r["id"], "example"))
                require(d["example_objectives"][r["id"]] == dict(scope=r["scope"], allowed_assumptions=[],
                        conclusion=state["expected"][r["id"]]), (kind, r["id"], "objective"))
        if routes[0]["family"] == "calculus":
            ref = state["calculus"]["operations"][kind]
            require(d["schema"] == ref["schema"] and d["variants"] == ref["variants"], (kind, "schema"))
        return dict(outcome="provider_match", kind=kind, entries=len(routes), schema_sha256=digest(d.get("schema")))
    if group == "guide":
        d = client.call("engine_status", dict(guide=key))
        ident = key.split(":")[1]
    else:
        d = client.resource(key)
        ident = key.split("/")[-1]
    if ident.startswith("S"):
        ident = "J" + ident[1:]
    require(d["profile"] == client.profile and d["id"] == ident, (key, d["profile"], d["id"]))
    canonical = digest(d)
    require(state.setdefault(ident, canonical) == canonical, (ident, "alias, tool or URI differs"))
    if ident.startswith("J"):
        ref = BOOK["journeys"][ident]
        require(all(encode(d[k]) == encode(v) for k, v in ref.items()), (ident, "journey"))
        require(set(d["handoffs"]) == set(ref["guides"]), (ident, "handoffs"))
        if expected.startswith("navigation:"):
            require(expected.partition(":")[2] in d["guides"], (ident, "workflow"))
        return dict(outcome="journey", journey=ident, canonical_sha256=canonical)
    ref = BOOK["workflows"][ident]
    require(d["title"] == ref["title"] and d["links"] == ref["links"], (ident, "wrong task"))
    destination = d["handoff"]["profile"]
    if group == "guide":
        mode, target, *selector = expected.split()
        require(destination == target, (ident, expected, destination))
        require((destination == client.profile) == (mode != "handoff"), (ident, mode, destination))
        if mode == "offline":
            require(d["availability"] == "offline", ident)
        if selector:
            require(selector == [d["selector"]], (key, selector, d.get("selector")))
    elif expected.startswith("bound:"):
        require(d["links"]["compositions"][0] == expected.partition(":")[2], (key, "subject"))
    if destination != client.profile:
        require(d["tools"] == [] and d["availability"] == "other_profile", (key, "leaked tool"))
    else:
        require(set(d["tools"]) == set(ref["tools"]) <= client.tools.keys(), (key, "inactive tools"))
        if ident == "W68":
            require(d["entry"] == "linked:J07", d["entry"])
        elif ident.startswith("W") and int(ident[1:]) >= 71:
            require(d["entry"] == d["selector"], (key, d["entry"]))
    return dict(outcome="workflow", workflow=ident, destination=destination,
                availability=d["availability"], entry=d.get("entry"), canonical_sha256=canonical)


def invoke(client, row, state):
    group = row["group"]
    if group == "membership":
        return membership(client, row, state)
    if group in NAV:
        return navigation(client, row, state)
    from interface_calculus import dispatch
    return dispatch(client, row, state)


def batch(job, rows, out):
    profile, wire, version, reviewer = job
    label = "-".join((profile, wire, version, "replay" if reviewer else "enabled"))
    state = {"routes": read(SOLVER/"data/catalogue.json")["routes"], "expected": read(SOLVER/"data/expected.json"),
             "calculus": read(SOLVER/"data/calculus.json"), "out": out}
    ok = 0
    start = time.perf_counter()
    print("START", label, len(rows), flush=True)
    with (out / (label+".jsonl")).open("xb") as log, server(profile, WIRES[wire], version, reviewer=reviewer) as client:
        require(set(client.tools) == set(registry.advertised(profile)), (profile, "membership"))
        if reviewer:
            catalog = client.resource("encabulator://catalog")
            require(not catalog["native_configured"] and "goal_solve" not in catalog["available_tools"],
                    (profile, "active producer"))
        schemas = digest(client.tools)
        for i, row in enumerate(rows):
            client.events.clear()
            record = dict(row, producer_removed=reviewer, tools_sha256=schemas)
            try:
                outcome = invoke(client, row, state)
                record.update(outcome, passed=True)
                ok += 1
            except Exception as exc:
                record.update(passed=False, error=str(exc)[:480], exception=type(exc).__name__)
                if i + 1 - ok <= 6:
                    print("FAIL", label, row["planned_id"], row["fixture"], str(exc)[:280], flush=True)
                    if isinstance(exc, (ImportError, KeyError, TypeError)):
                        traceback.print_exc(limit=3)
            record.update(events=client.events)
            log.write(encode(record) + b"\n")
            log.flush()
            if (i+1) % 100 == 0:
                print("PROGRESS", label, ok, i+1, len(rows), flush=True)
    print("FINISH", label, ok, len(rows), round(time.perf_counter()-start, 1), flush=True)
    return len(rows) - ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--groups", nargs="+", choices=sorted(GROUPS), required=True)
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 5))
    parser.add_argument("--profile", nargs="+", choices=registry.PROFILES)
    parser.add_argument("--wire", choices=WIRES)
    parser.add_argument("--version", choices=(MODERN, LEGACY))
    parser.add_argument("--only", help="Comma-separated plan IDs or fixture names for a targeted replay")
    parser.add_argument("--retry", type=Path, help="Retry every unsuccessful row in this earlier log directory")
    parser.add_argument("--inputs", type=Path, help="Retained calculus fixtures for the producer-free transfer")
    opts = parser.parse_args()
    installed()
    groups = defaultdict(list)
    only = set(opts.only.split(",")) if opts.only else set()
    if opts.retry:
        failures = {d["planned_id"] for p in opts.retry.glob("*.jsonl")
                    for d in map(json.loads, p.read_bytes().splitlines()) if not d["passed"]}
        require(failures, "Prior audit has no failed rows")
        only |= failures
    with (QA/"interface-plan.csv").open(newline="", encoding="utf-8-sig") as src:
        plan = list(csv.DictReader(src))
    require(len(plan) == len({r["planned_id"] for r in plan}) == 18795, "frozen plan changed")
    for row in plan:
        if row["group"] not in opts.groups or (opts.profile and row["profile"] not in opts.profile):
            continue
        if opts.version and row["protocol"] != opts.version or opts.wire and row["transport"] != opts.wire:
            continue
        if only and not only.intersection((row["planned_id"], row["fixture"])):
            continue
        reviewer = row["group"] in {"case_transfer", "legacy_linked", "linked"} or (
            row["group"] == "composition" and row["operation"] == "composition_solve"
            and row["fixture"].startswith("check"))
        groups[row["profile"], row["transport"], row["protocol"], reviewer].append(row)
    require(groups, "empty selection")
    opts.out.mkdir(parents=True, exist_ok=False)
    (opts.out/"configuration.json").write_bytes(encode(dict(groups=opts.groups, rows=sum(map(len, groups.values())),
                                                          jobs=opts.jobs, plan_sha256=digest(plan),
                                                          retry=str(opts.retry.resolve()) if opts.retry else None,
                                                          inputs=str(opts.inputs.resolve()) if opts.inputs else None)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=opts.jobs) as pool:
        # A check-only process must receive the proof produced on this
        # transport and protocol in the earlier phase.
        failed = 0
        for reviewer in (False, True):
            futures = [pool.submit(batch, job, rows, opts.out)
                       for job, rows in sorted(groups.items(), key=lambda entry: -len(entry[1]))
                       if job[-1] is reviewer]
            failed += sum(f.result() for f in futures)
    print("TOTAL", sum(map(len, groups.values())), "failures", failed, flush=True)
    raise SystemExit(int(failed != 0))


if __name__ == "__main__":
    main()
