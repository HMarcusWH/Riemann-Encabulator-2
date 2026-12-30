"""Join independent execution logs to the frozen plan. Recheck a retained archive without the SDK."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "qa/calculus/interface-plan.csv"
PLAN_HASH = "05eb61309d8ca8518d8fee9d13cd8ec6cbce4d7eb07da6856522be63d42d66f5"
OFFLINE = {"handoff", "registry", "offline_journey", "journey_step"}


def raw(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def pin(value):
    return sha256(raw(value)).hexdigest()


def need(test, message):
    if not test:
        raise ValueError(str(message)[:300])


def digest(value):
    need(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}",value), "missing digest")
    return value


def unique(entries):
    mapping = dict(entries)
    need(len(entries) == len(mapping), "duplicate JSON field")
    return mapping


def plan():
    with PLAN.open(encoding="utf-8-sig", newline="") as src:
        items = list(csv.DictReader(src))
    known = {row["planned_id"]:row for row in items}
    need(pin(items) == PLAN_HASH and len(known) == len(items) == 18795, "frozen plan changed")
    return known


def wire(r, same):
    key, group, fixture = r["planned_id"], r["group"], r["fixture"]
    same("schema", r["profile"], digest(r["tools_sha256"]))
    replay = (group in ("case_transfer","linked","legacy_linked") or
              (group == "composition" and fixture.startswith("check")))
    need(r["producer_removed"] is replay, (key, "producer access"))
    events = r["events"]
    need(events, (key,"empty RPC trace"))
    for event in events:
        need(type(event["id"]) is int and min(event["request_bytes"],event["response_bytes"]) > 0
             and event["elapsed_ms"] >= 0 and event["rpc"] is None, (key,"protocol"))
        need(event["http"] == (200 if r["transport"] == "http-loopback" else None), (key,"transport"))
        digest(event["request_sha256"])
        if event["method"] == "tools/call":
            digest(event["result_sha256"])
    tools = [e for e in events if e["method"] == "tools/call"]
    outcome = r["outcome"]
    if group in ("guide","resource"):
        kind = "journey" if fixture.startswith(("journey:","sequence:")) or "/J" in fixture else "workflow"
        need(outcome == kind, (key,kind))
        same("navigation", (r["profile"],r[kind]), digest(r["canonical_sha256"]))
        if kind == "workflow" and group == "guide":
            mode, target, *selector = r["expectation"].split()
            need(r["destination"] == target and (mode == "handoff") == (r["availability"] == "other_profile"), key)
            if mode != "handoff" and selector:
                need(selector == [r["entry"]], key)
    elif group == "discovery":
        need(outcome == "provider_match" and events[-1]["method"] == "resources/read", key)
    elif group == "completion":
        need(outcome == "completion" and str(r["count"]) == r["expectation"].split()[0].split("=")[1]
             and r["returned"] == min(r["count"],100), key)
    elif group == "membership":
        need(outcome == ("example_matched" if fixture == "advertised_example" else "server_reject_schema"), key)
        need(len(tools) == 1 and tools[0]["tool"] == r["operation"], key)
    else:
        need(outcome == r["expectation"], key)
        need(tools and tools[-1]["tool"] == r["operation"], key)
    refusals = {"invalid_input_offline_only":{"INVALID_INPUT"}, "invalid_input":{"INVALID_INPUT"},
                "server_reject_schema":{"INVALID_INPUT"}, "refuse":{"INVALID_INPUT","CERTIFICATE_REJECTED"},
                "resource_limit":{"RESOURCE_LIMIT"}}
    if group == "composition":
        refusals["reject_evidence"] = {"CERTIFICATE_REJECTED"}
    if outcome in refusals:
        need(tools and tools[-1]["isError"] is True and tools[-1]["code"] in refusals[outcome], (key, outcome))
        tools = tools[:-1]
    need(all(event["isError"] is False for event in tools), (key, "unexpected tool failure"))
    if group in ("inline","case_transfer"):
        for field in ("goal_sha256","proof_sha256","conclusion_sha256"):
            same("variant_"+field, fixture[:-1], digest(r[field]))
        need(type(r["replay_work"]) is int and r["replay_work"] > 0, key)
        if group == "case_transfer":
            need(r["node_status"] == ("rejected" if fixture.endswith("C") else "replayed"), key)
    if group == "composition" and "kind" in r and not fixture.startswith("review:"):
        same("composition", r["kind"], digest(r["request_sha256"]))
        if outcome in ("retained_objective","replay_without_producer"):
            same("review", r["kind"], (digest(r["proof_sha256"]), digest(r["verification_sha256"])))
    if group == "linked" and "receipt_sha256" in r:
        same("linked", fixture, digest(r["receipt_sha256"]))


def local(r, same, book):
    key, group, fixture = r["planned_id"],r["group"],r["fixture"]
    digest(r["request_sha256"])
    digest(r["result_sha256"])
    if group == "offline_journey":
        action = r["operation"]
        expected = ("rejected" if action == "changed_parent" else
                    "stopped" if action == "ordered_prefix" or fixture == "J05" else "replayed")
        need(r["outcome"] == expected, key)
        same("offline_request", fixture, r["request_sha256"])
        if action in ("resume","complete"):
            same("offline_resume", fixture, r["result_sha256"])
        return
    need(r["expectation"] == r["outcome"], key)
    if group == "handoff":
        same("handoff", fixture, digest(r.get("original_request_sha256",r["request_sha256"])))
        if r["operation"] == "valid_objective_change":
            need(r["original_request_sha256"] != r["request_sha256"], key)
            same("handoff_proof", fixture, digest(r["evidence_sha256"]))
        elif r["operation"] == "proof_mutation":
            need(digest(r["mutation_sha256"]) != r["original_evidence_sha256"], key)
            same("handoff_proof", fixture, digest(r["original_evidence_sha256"]))
        else:
            same("handoff_goal", fixture, digest(r["goal_sha256"]))
            same("handoff_expected", fixture, digest(r["original_expectation_sha256"]))
        if r["operation"] in ("relocate_producer_free","proof_mutation"):
            need(r["producer_removed"] is True, key)
    elif group == "registry":
        digest(r["contract_sha256"])
        digest(r["proof_sha256"])
    else:
        calls = r["calls"]
        trace = r["trace"]
        need(calls and sha256(raw(calls)+b"\n").hexdigest() == r["result_sha256"], key)
        digests = [digest(c["arguments_sha256"]) for c in calls]
        need(sha256(raw(digests)+b"\n").hexdigest() == r["request_sha256"], key)
        guide = book["workflows"][fixture]
        if r["outcome"] == "offline_route":
            need(trace["availability"] == "offline" and not trace["stages"] and len(calls) == 1, key)
            need(trace["entry"] == "companions/boardman/lean/GradedAdapter.lean", key)
            need(trace["source_sha256"] == sha256((ROOT/trace["entry"]).read_bytes()).hexdigest(), key)
        else:
            need(set(guide["stages"]) == set(trace["stages"]), key)
            need(len(trace["branches"]) == len(guide.get("branches",[])), key)
            for stage, record in trace["stages"].items():
                available = [c["tool"] for c in calls if c["profile"] == record["profile"] and not c["error"]]
                required = Counter(book["protocols"][stage]["calls"])
                if stage == "case":  # supplied evidence and a goal producer are also valid
                    required.pop("case_propose")
                need(not required - Counter(available), (key, stage, required-Counter(available)))
            if fixture == "W68":
                need(trace["entry"] == "linked:J07" and sum(c["tool"] == "linked_review" for c in calls) >= 3, key)
            if r["outcome"].startswith("typed_review:"):
                need(trace["entry"] == "composition:"+r["outcome"].split(":")[1], key)


def validate(observations):
    required = plan()
    book = json.loads((ROOT/"companions/mcp/src/encabulator_mcp/workflows.json").read_bytes())
    indexed, joins = {}, defaultdict(dict)
    counts, outcomes, errors, calls = Counter(), defaultdict(Counter), Counter(), Counter()

    def same(tag, name, value):
        need(joins[tag].setdefault(name,value) == value, ("inconsistent evidence",tag,name))

    for r in observations:
        key, group = r["planned_id"], r["group"]
        need(key not in indexed and key in required, ("duplicate or foreign observation", key))
        need(all(r[k] == v for k,v in required[key].items()), ("plan mismatch",key))
        need(r["passed"] is True and "error" not in r and "exception" not in r, ("unresolved attempt", key))
        if group in OFFLINE:
            local(r, same, book)
        else:
            wire(r, same)
            calls[r["transport"]+" "+r["protocol"]] += len(r["events"])
            errors.update(e["code"] for e in r["events"] if e.get("isError"))
        indexed[key] = r
        counts[group] += 1
        outcomes[group][r["outcome"]] += 1
    need(required.keys() == indexed.keys(), ("missing observations",sorted(required.keys()-indexed.keys())[:14]))
    sizes = {k:len(v) for k,v in joins.items()}
    for k,n in dict(handoff=70, schema=7, navigation=749, composition=42, review=42,
                    variant_proof_sha256=62, offline_resume=8).items():
        need(sizes[k] == n, (k,sizes[k],n))
    result = b"".join(raw(indexed[k])+b"\n" for k in sorted(indexed))
    report = dict(plan_sha256=PLAN_HASH, observed_sha256=sha256(result).hexdigest(),
                  total=len(indexed), by_group=counts, by_outcome=outcomes, checked_joins=sizes,
                  tools_sha256=joins["schema"], typed_failures=errors, wire_exchanges=calls)
    return result, report


def stream(path):
    if path.is_file():
        source = gzip.open if path.suffix == ".gz" else open
        with source(path,"rb") as file:
            for line in file:
                yield json.loads(line, object_pairs_hook=unique)
        return
    config = json.loads((path/"configuration.json").read_bytes(), object_pairs_hook=unique)
    need(config["plan_sha256"] == PLAN_HASH, path.name)
    files = sorted(path.glob("*.jsonl"))
    emitted = 0
    for name in files:
        for record in stream(name):
            need(record["group"] in config["groups"], (path.name, record["group"]))
            emitted += 1
            yield record
    need(emitted == config["rows"], ("partial batch",path.name,emitted))


def collect(paths):
    rows, attempts = {}, []
    for path in paths:
        for row in stream(path):
            key = row["planned_id"]
            if key in rows:
                previous = rows[key]
                need(previous["passed"] is False, ("duplicate success", key))
                need(all(row[s] == previous[s] for s in ("fixture","group","operation","expectation",
                                                          "transport","protocol","profile")), ("foreign retry",key))
                attempts.append(previous)
            rows[key] = row
    return rows.values(), attempts


def archive(name, body):
    with name.open("xb") as file:
        with gzip.GzipFile(fileobj=file, filename="", mode="wb", mtime=0) as sink:
            sink.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path, help="Wire directories and offline JSONL, or recorded .jsonl.gz")
    parser.add_argument("--out", type=Path, help="Write a fresh archive and summary in a new directory")
    parser.add_argument("--verify", type=Path, help="Compare the archive to a recorded summary")
    args = parser.parse_args()
    rows, failures = collect(args.logs)
    body, result = validate(rows)
    if args.verify:
        need(result == json.loads(args.verify.read_bytes(), object_pairs_hook=unique), "receipt changed")
    if args.out:
        args.out.mkdir()
        archive(args.out/"observations.jsonl.gz",body)
        if failures:
            archive(args.out/"superseded.jsonl.gz",b"".join(raw(r)+b"\n" for r in failures))
        (args.out/"summary.json").write_bytes(json.dumps(result, indent=2, sort_keys=True).encode()+b"\n")
    print("Validated",result["total"],"distinct observations,",len(failures),"prior unsuccessful attempts",
          result["observed_sha256"])


if __name__ == "__main__":
    main()
