"""Read the proof and discovery outputs of alpha9/replay.sh. Do not copy previous timings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median


def load(path):
    return json.loads(path.read_bytes())


def require(condition, label):
    if not condition:
        raise ValueError(label)


def proof(path, log):
    rows = [json.loads(line) for line in log.splitlines() if line.startswith("{") and line.endswith("}")]
    bounds = [r for r in rows if "excludedPortableEquality" in r]
    require(len(bounds) == 2 and bounds[0] == bounds[1], "generate and independently verify separation")
    (delivery,) = [r for r in rows if "panelReplay" in r]
    refined = load(path / "refined/filter-panels.json")
    count = len(refined["scales"])
    require(bounds[0]["matrices"] == count and
            bounds[0]["excludedPortableEquality"] == len(load(path / "separation.json")["cases"]),
            "separation count")
    pairs = load(path / "filters.json")
    expected = pairs[0]["candidate"]["outcomes"]
    require(len(pairs) == 3 and all(p[arm]["outcomes"] == expected for p in pairs
                                   for arm in ("candidate", "baseline")), "filter controls")
    seconds = {arm: {k: median(p[arm]["cpu_seconds"][k] for p in pairs)
                     for k in pairs[0][arm]["cpu_seconds"]} for arm in ("candidate", "baseline")}
    routes = load(path / "research-routes.json")
    trials = routes["observations"]
    require(len(trials) == 6 and all(len(r["pairs"]) == 16 for r in trials), "route pairs")
    construction = load(path / "construction.json")
    require(all(v["wrongAccepts"] == v["unexpectedFailures"] == 0
                for v in construction["byRoute"].values()), "construction failures")
    js = {}
    for control in ("1", "alpha3", "pre"):
        result = load(path / f"node-{control}.json")
        js[control] = {r["fixture"] + "/" + r["stage"]: r["medianMs"] for r in result["results"]}
    lp = [json.loads(line) for line in (path / "lp.jsonl").read_text().splitlines()]
    elliptic = re.findall(r"^(\S+) \d+ \d+ construction_seconds ([\d.e+-]+) nontrivial_faces (\d+)", log, re.M)
    require(len(elliptic) == 3, "missing elliptic controls")
    return dict(construction=construction["byRoute"], node_ms=js,
                lp=[{k: v for k, v in obs.items() if k != "sample"} for obs in lp],
                gram=load(path / "gram/receipt.json"), separation=bounds[0], filters=expected,
                paired_filter_cpu_seconds=seconds, reference=refined["lpReference"],
                refinement=refined["refinement"], small=refined["small"],
                delivery={k: v for k, v in delivery.items() if type(v) is int or k in ("panelReplay", "backends")},
                research=dict(protected=routes["protected"]["cases"], promotion=routes["promotion"],
                              median_ns={r["id"]: r["median_total_ns"] for r in trials}),
                sparse=[r for r in rows if "python_peak" in r],
                indexed_ms=re.findall(r"^\| (.+?) \| ([\d.]+) \| ([\d.]+) \|$", log, re.M),
                flags_ns=re.findall(r"^(\d+) (\w+_sign) (\d+) ns/face", log, re.M),
                affine=[r for r in rows if "affine_cli_seconds" in r],
                elliptic={name: dict(seconds=float(seconds), faces=int(faces)) for name, seconds, faces in elliptic})


def discovery(path):
    campaigns = {}
    for split in ("sentinel", "development", "heldout"):
        data = load(path / (split + ".txt"))
        progress = load(path / "campaign" / split / "progress.json")
        require(progress["complete"] and progress["mode"] == "replay" and
                progress["lost"] == progress["failed"] == 0 and
                progress["checked"] == progress["planned"] == data["attempts"] and
                progress["verified"] == data["verified"] and sum(progress["open"].values()) == data["open"],
                split)
        campaigns[split] = dict(data, reasons=progress["open"], goals=progress["goals"], receipts=progress["receipts"])
    span = load(path / "span.json")
    summary = {k: dict(cases=v["cases"], gains=v["gains"], losses=v["losses"],
                       verified={name: a["verified"] for name, a in v["totals"].items()})
               for k, v in span.items()}
    dots = {key: {k: v["median_wall_ns"] for k, v in load(path / (key + ".json"))["summary"].items()}
            for key in ("dots", "native-dots")}
    ablation = load(path / "ablation/results.json")
    qualification = load(path / "qualification/summary.json")
    timing = load(path / "timing.json")
    synthetic = path / "synthetic/evidence.json"
    baseline = Path(__file__).resolve().parents[3] / "qa/analysis/synthetic-width-v2.evidence.json"
    require(synthetic.read_bytes() == baseline.read_bytes(), "synthetic evidence mismatch")
    routes = load(path / "synthetic/timings.json")
    products = load(path / "products.json")["cases"]
    motifs = load(path / "motifs.json")["cases"]
    return dict(campaigns=campaigns, span=summary, order=load(path / "order.json")["verified"],
                qualification=qualification["samples"], rank=qualification["rank"], dots_ns=dots,
                ablation={k: ablation[k]["counts"] for k in ("development", "heldout")},
                products=[dict(length=r["length"], median_ns=r["median_ns"]) for r in products],
                motifs=[dict(family=r["family"], proposed_ns=r["proposed"]["median_ns"],
                             balanced_ns=r["balanced"]["median_ns"]) for r in motifs],
                synthetic=dict(cases=len(load(synthetic)["cases"]), routes=len(routes),
                               sha256=sha256(synthetic.read_bytes()).hexdigest()),
                timing=dict(rotation=timing["rotation"]["summary"],
                            batches=[{k: row[k] for k in ("case", "first_paying_size", "setup_ns")}
                                     for row in timing["batches"]]))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--proof-log", type=Path)
    args = parser.parse_args()
    revision, tree = (args.out / "revision").read_text().split()
    if args.proof_log:
        result = proof(args.out, args.proof_log.read_text(encoding="utf-8"))
    else:
        result = discovery(args.out)
    print(json.dumps(dict(revision=revision, tree=tree, **result), separators=(",", ":"), allow_nan=False))
