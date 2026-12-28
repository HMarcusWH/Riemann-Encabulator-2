"""Summarize fresh alpha9/replay.sh structure and studies outputs for one checkout.

Pass both output directories and optionally --structure-log and --studies-log.
Missing sections appear in pending. This extracts observations, not exit status.
The theorem and accumulation replays retain the studies' frozen dependencies.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import re
from statistics import median


def require(ok, label):
    if not ok:
        raise ValueError(f"Inconsistent study data: {label}")


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def banks(root):
    cases = rows(root / "cases.csv")
    times = rows(root / "timings.csv")
    result = {}
    for bank in ("control", "science", "confirm-control", "confirm-science"):
        panel = [r for r in cases if r["bank"] == bank]
        eligible = {r["id"] for r in panel if r["rank_ok"] == r["raw_answers_ok"] == "1"}
        totals = {k: sum(int(r[k]) for r in panel)
                  for k in ("rank_ok", "raw_answers_ok", "compressed", "strict_success", "both_orders_ok")}
        medians = []
        for run in ("1", "2"):
            batch = [r for r in times if r["bank"] == bank and r["method"] == "portfolio"
                     and r["id"] in eligible and r["run"] == run]
            require(len(batch) == len(eligible) and {r["id"] for r in batch} == eligible, bank)
            medians.append(median(int(r["whole_ns"]) for r in batch))
        result[bank] = dict(n=len(panel), **totals, eligible=len(eligible), eligible_portfolio_median_ns=medians)
    return result


def structure(base, commit, tree):
    out = {}
    # Only use rebind.py destinations. Extracted source trees include archival evidence.
    for name in ("banks", "implicit", "wide", "dense"):
        root = base / name
        if not (root / "binding.json").exists():
            continue
        pin = read(root / "binding.json")
        require((pin["commit"], pin["tree"], pin["study"]) == (commit, tree, name), name)
        if name == "banks":
            out[name] = banks(root / "banks")
        elif name == "implicit":
            table = rows(root / "timings/comparison.csv")
            out[name] = dict(matched_both=len(table), wins_both=sum(int(r["both"]) for r in table),
                             median_enc_over_conventional=[median(float(r[k]) for r in table)
                                                           for k in ("ratio1", "ratio2")])
        elif name == "wide":
            out[name] = dict(read(root / "wide/summary.json"), rows_both_passes=len(rows(root / "wide/cases.csv")))
        else:
            report = read(root / "research/recurrence-benchmarks/dense/fresh/summary.json")
            out[name] = {k: dict(n=r["n"], verified=r["verified"], fallback=r["fallback"],
                                 total_median_batch_ms=r["total"]["median_batch_ms"])
                         for k, r in report["all"]["timing"].items()}

    root = base / "spectral"
    if (root / "orders2.csv").exists():
        cert = (root / "cert1.json").read_bytes()
        require(cert == (root / "cert2.json").read_bytes(), "spectral repeat")
        out["spectral"] = []
        for i in (1, 2):
            trials = [r for r in rows(root / f"raw{i}.csv") if r["m"] == "1024"]
            host = read(root / f"host{i}.json")
            timings = {k: median(int(r["ns"]) for r in trials if r["method"] == k)
                       for k in ("discovered", "analytic")}
            out["spectral"].append(dict(proof_bytes=len(cert), mutations_rejected=host["rejections"],
                                        check_ns=host["check_ns"], m1024_median_ns=timings))
    if (base / "ode/summary.json").exists():
        cases = read(base / "ode/summary.json")["cases"].values()
        verified = [r for r in cases if r.get("field_verified") and r["initial_verified"]]
        out["clue"] = dict(ranks=len(cases), fields_and_states=len(verified),
                           mutations_rejected=sum(r["mutations_rejected"] for r in verified),
                           median_total_ns=[median(r["medians_ns"][i]["total_ns"] for r in verified)
                                            for i in range(2)] if verified else [])
    return out


def coverage(root):
    """Compare reference laws to each actual pre-batch state, as in coverage.py."""
    with gzip.open(root / "fresh/methods.json.gz") as f:
        known = [{tuple(fact["v"]) for fact in state["facts"]} for state in json.load(f)]
    with gzip.open(root / "fresh/attempts.csv.gz", "rt") as f:
        attempts = {r["id"]: r for r in csv.DictReader(f) if r["arm"] == "retrained_default"}
    result = {}
    for panel, prefix in (("primary", ""), ("holdout", "holdout_"), ("confirmation", "confirmation_")):
        with gzip.open(root / "inputs" / (prefix + "models.json.gz")) as f:
            batches = json.load(f)
        unseen = []
        for i, batch in enumerate(batches):
            for x in batch:
                row = attempts[x["id"]]
                seen = tuple(x["reference"]) in known[20 if prefix else i]
                require(seen == (row["route"] == "lookup"), x["id"])
                if not seen:
                    unseen.append(row["verified"] == "1" and row["fallback"] == "0")
        result[panel] = dict(unseen=len(unseen), verified_before_fallback=sum(unseen))
    return result


def recurrence(root, commit):
    def fresh(file):
        data = read(root / file / "summary.json")
        require(data.get("revision", data.get("commit")) == commit, file)
        return data

    learning = fresh("learning/fresh")
    totals = {}
    for arm in ("history_screened", "history_default", "retrained_screened", "retrained_default", "wide", "BM"):
        runs = [learning["arms"][k][arm] for k in ("primary", "holdout", "confirmation")]
        totals[arm] = dict(n=sum(r["n"] for r in runs), verified=sum(r["verified"] for r in runs),
                           fallbacks=sum(r["fallbacks"] for r in runs),
                           total_s=round(sum(r["search_s"]+r["proof_s"]+r["update_s"] for r in runs), 6))
    poly = fresh("poly/fresh")
    short = fresh("short")
    a, b = fresh("universal/results"), fresh("universal/repeat")
    fields = ("pairs_same_signal_different_universal", "scalar_verified_on_one_orbit",
              "scalar_replay_accepted_for_all_states", "universal_verified_each_full_input_method")
    require(all(a[k] == b[k] for k in (*fields, "input_sha256")), "universal repeat")
    return dict(learning=dict(attempts=learning["attempts"], **learning["audit"], totals=totals,
                              retrained_laws=coverage(root / "learning")),
                polynomial_new=poly["groups"]["new"], polynomial_archive_retested=poly["groups"]["archive"],
                short=dict(targets=short["n"], ambiguous=short["ambiguous_prefixes"],
                           all_support=short["all"]["enc_support"], matching_support=short["matching"]["enc_support"]),
                universal=dict({k: a[k] for k in fields}, median_us=[x["all"]["median_us"] for x in (a, b)]))


def theorems(root):
    registry = read(root / "registry.json")
    groups = defaultdict(list)
    for r in rows(root / "endpoint.csv"):
        key = r["id"] + "/" + r["arm"]
        require(key in registry and int(r["elapsed"]) == int(r["search"]) + int(r["decision"]), key)
        groups[key].append(int(r["elapsed"]))
    arms = {}
    for arm in ("native", "sympy", "single", "plain", "hybrid"):
        cases = {k: r["status"] for k, r in registry.items() if r["arm"] == arm}
        require(all(len(groups[k]) == 3 for k in cases), arm)
        arms[arm] = dict(status=Counter(cases.values()), median_endpoint_ns=median(median(groups[k]) for k in cases))
    return dict(registry=len(registry), rejected=Counter(k for _, k in read(root / "mutations.json")), arms=arms)


def scale(root):
    def trials(file, field, target, methods):
        table = [r for r in rows(root / file) if r[field] == target]
        timings = {(r["method"], r["pass_id"]): int(r["ns"]) for r in table}
        return {k: [timings[k, p] for p in ("1", "2")] for k in methods}

    frozen = read(root / "frozen.json")
    return dict(rule_width_pairs=len(frozen), currents=sum(len(r["kernel"]) for r in frozen),
                explicit_p28_ns=trials("explicit.csv", "p", "28", ("scan", "reverse", "direct")),
                implicit_m15_ns=trials("implicit.csv", "m", "15", ("reuse", "sequential")))


def accumulation(root):
    scores = read(root / "scores.json")
    with gzip.open(root / "timing.json.gz") as f:
        # Empty item ID means the whole batch. Never add nested item times.
        times = {(key, phase): ns for key, item, phase, ns in json.load(f) if not item}
    return {k: dict(n=len(scores[k]), verified=sum(scores[k].values()),
                    propose_and_score_ns=times[k, "proposals"]+times[k, "scoring"])
            for k in ("f10-A", "f10-B", "f10-C", "f10-D", "wide", "BM", "mirror")}


def studies(base, commit):
    out = {}
    if (base / "sequence.json").is_file() and (base / "sequence.json").stat().st_size:
        seq = read(base / "sequence.json")
        out["sequence"] = {k: seq[k] for k in ("tasks", "scope", "prefix", "held_out", "outcomes", "claims")}
        out["lie"] = Counter(r["status"] for r in read(base / "lie.json").values())
    # The runner starts by copying the whole experiments tree, including old
    # summaries. Require fresh paths, the renamed original and revision pins.
    exp = base / "experiments"
    if (exp / "universal/old-rep").is_dir() and (exp / "universal/repeat/summary.json").is_file():
        out["recurrence"] = recurrence(exp, commit)
    if (base / "generated/endpoint.csv").exists():
        out["theorems"] = theorems(base / "generated")
    if (base / "scale/build.json").exists():
        out["scale"] = scale(base / "scale")
    if (base / "primary/timing.json.gz").exists():
        out["accumulation"] = accumulation(base / "primary")
    return out


def events(log, patterns):
    # Extract only fresh stage messages. Archive audits print other counts and timings.
    lines = log.read_text(encoding="utf-8").splitlines()
    return [s for s in lines if re.fullmatch(patterns, s)]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("structure", "studies"):
        parser.add_argument(name, type=Path)
        parser.add_argument(f"--{name}-log", type=Path)
    args = parser.parse_args()
    commit, tree = (args.structure / "revision").read_text().split()
    require((args.studies / "revision").read_text().split() == [commit, tree], "suite revisions")
    report = dict(revision=commit, tree=tree, structure=structure(args.structure, commit, tree),
                  studies=studies(args.studies, commit))
    sections = dict(structure="banks implicit wide dense spectral clue",
                    studies="sequence lie recurrence theorems scale accumulation")
    report["pending"] = [k for suite, keys in sections.items() for k in keys.split() if k not in report[suite]]
    if args.structure_log:
        report["structure_log"] = events(args.structure_log,
            r"\d+ explicit .* tensors and \d+ refusals passed|\d+ cases correct, \d+ mutants rejected|"
            r"Replay matches both original prediction sets and all structural summaries\.")
    if args.studies_log:
        report["studies_log"] = events(args.studies_log,
            r"\d+ kits passed|Registry replay verified .*|All exact outputs regenerated\..*|FULL REPLAY PASS|"
            r"Matched \d+ deterministic output files\.|All interventions replayed\.|PASS \d+ Lean files and \d+ axiom audits|"
            r"replay PASS \d+ filters \d+ power-sum cases \d+ mutations rejected|gated \d+ / \d+ native outputs .*")
    print(json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False))
