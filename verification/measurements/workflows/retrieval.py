"""Score deterministic discovery separately from real agent behavior."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from encabulator_mcp import guidance, registry, workflow_search, workflows
from encabulator_mcp.contracts import engine_status

HERE = Path(__file__).resolve().parent


def wire(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def score(split):
    path = HERE / (split + ".json")
    data = path.read_bytes()
    rows = json.loads(data)
    checks = []
    for i, row in enumerate(rows, 1):
        query = row["question"]
        answer = engine_status(guide="find", query=query)
        candidates = answer["candidates"]
        if len(candidates) > 3 or len(wire(answer)) > 2048:
            raise ValueError(f"{split} {i} search envelope")
        accepted = row["acceptable"]
        ids = [r["id"] for r in candidates]
        for x in candidates:
            entry = guidance.lookup(x["profile"], x["guide"])
            if not set(entry["tools"]) <= set(registry.advertised(x["profile"])):
                raise ValueError("unadvertised invocation")
        stop = None if accepted else row["decision"]
        checks.append(dict(index=i, ids=ids, expected=accepted, status=answer["status"],
                           first=bool(set(accepted).intersection(ids[:1])),
                           top3=bool(set(accepted).intersection(ids)),
                           stop=not ids and answer["status"]==stop, search_bytes=len(wire(answer))))
    routed = [r for r in checks if r["expected"]]
    controls = [r for r in checks if not r["expected"]]
    return dict(sha256=sha256(data).hexdigest(), routable=len(routed), controls=len(controls),
                first=sum(r["first"] for r in routed), top3=sum(r["top3"] for r in routed),
                abstained=sum(not r["ids"] for r in controls), stops=sum(r["stop"] for r in controls),
                search_max_bytes=max(r["search_bytes"] for r in checks), rows=checks)


def measure():
    sizes = [len(wire(guidance.lookup(row["profiles"][0],"workflow:"+key)))
             for key,row in workflows.catalogue()["workflows"].items()]
    results = {key:score(key) for key in ("development","held-out","alpha11")}
    new = results["alpha11"]
    if new["routable"] != 7 or new["top3"] != 7:
        raise ValueError("alpha.11 workflows missing from discovery")
    d = results["development"]
    if d["routable"] != 28 or d["first"] < 24 or d["top3"] < 27 or d["stops"] != 4:
        raise ValueError("development regression")
    extra = results["held-out"]
    if (extra["routable"],extra["top3"],extra["stops"]) != (71,71,10) or extra["first"] < 68:
        raise ValueError("second panel regression")
    return dict(format="encabulator/discovery-evaluation-v1", method="deterministic_no_model",
                search_source_sha256=sha256(Path(workflow_search.__file__).read_bytes()).hexdigest(),
                registry_sha256=sha256(Path(workflows.__file__).with_suffix(".json").read_bytes()).hexdigest(),
                guide_bytes=dict(max=max(sizes),median=median(sizes)), splits=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out",type=Path)
    mode.add_argument("--check", action="store_true", help="compare installed source and rankings with the recorded panel")
    args = parser.parse_args()
    report = measure()
    if args.check:
        recorded = json.loads((HERE / "current.json").read_bytes())
        for field in ("format", "method", "search_source_sha256", "registry_sha256"):
            if report[field] != recorded[field]:
                raise ValueError(f"stale discovery record: {field}")
        for name, result in report["splits"].items():
            saved = recorded["splits"][name]
            if result["sha256"] != saved["sha256"]:
                raise ValueError(f"changed question panel: {name}")
            # Availability and byte counts can vary with the installed providers.
            for now, old in zip(result["rows"], saved["rows"], strict=True):
                if any(now[k] != old[k] for k in ("index", "ids", "expected", "status")):
                    raise ValueError(f"changed routing: {name} item {now['index']}")
    if args.out:
        with args.out.open("x", encoding="utf-8") as file:
            json.dump(report, file, indent=2)
            file.write("\n")
    for value in report["splits"].values():
        del value["rows"]
    print(json.dumps(report,indent=2))
