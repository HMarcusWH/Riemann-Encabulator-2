"""Build the portable solver record from solver.sh outputs, without re-running timers."""
from collections import Counter
import json
from pathlib import Path
import runpy
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
campaign = runpy.run_path(str(ROOT / "companions/solver/tests/new_problem_campaign.py"))
need, digest = campaign["need"], campaign["digest"]


def read(path):
    return json.loads(path.read_bytes())


def check_rust(rust):
    def clock(value, reported):
        samples = sorted(value["samples_ns"])
        need(len(samples) == rust["trials"] == 32 and samples[0] > 0, "Rust trials")
        need(value["median_ns"] == reported == int(median(samples)) and
             value["iqr_ns"] == samples[24] - samples[8], "Rust timer")

    def result(row):
        clock(row["solve"], row["solve_with_replay_ns"])
        clock(row["check"], row["recheck_ns"])

    expected = {("diagonal", n) for n in (8, 64, 256)}
    expected.update((s, 64) for s in ("coupled_pairs", "deficient", "connected"))
    for pair in rust["components"]:
        expected.remove((pair["shape"], pair["size"]))
        result(pair["direct"])
        result(pair["auto"])
        answer = pair["auto"]["conclusion"]
        need(answer == pair["direct"]["conclusion"] and answer["decided"] and
             answer["member"] is (pair["shape"] != "deficient"), "component decision")
    need(not expected, "missing component")
    result(rust["batch"])
    clock(rust["separate"], rust["separate_ns"])
    need(rust["batch"]["conclusion"]["members"] == [True] * 12, "shared reduction")


def check_decisions(baseline, report):
    """Keep inputs and oracles fixed across versions, but let proof digests change."""
    need(baseline["seed"] == report["seed"] and baseline["corpus_sha256"] == report["corpus_sha256"],
         "changed benchmark inputs")
    for before, after in zip(baseline["cases"], report["cases"], strict=True):
        name = before["name"]
        for key in ("name", "kind", "objective", "request_sha256", "oracle"):
            need(campaign["wire"](before[key]) == campaign["wire"](after[key]), (name, key))
        expected = "certified" if before["oracle"]["answer"] else "obstructed"
        need(after["status"] == after["conclusion"]["status"] == expected, (name, expected))
    need(not report["diagnostics"]["cases"], "diagnostic rewrite in closed panel")


def check(report):
    check_rust(report["rust"])
    methods = report["methods"]
    # The original and closure records predate the two flag methods.
    # Select the inventory by revision, never by the length of the supplied panel.
    solver = ROOT / "companions/solver"
    frozen = read(solver / "tests/composition_baselines/4d2b484/inventory.json")
    original = {m["id"] for m in frozen["solver"]}
    flags = original | {"flag_joint", "filtered_page_ranks"}
    current = set(read(solver / "data/expected.json"))
    catalogue = read(solver / "data/catalogue.json")
    routes = catalogue["routes"]
    calculus = {r["id"] for r in routes if r["family"] == "calculus" and r["phase"] == "A13"}
    need(len(original) == 52 and len(flags) == 54 and len(calculus) == 16 and
         len(current) == len(routes) == catalogue["route_count"] == 70 and
         current == {r["id"] for r in routes} == flags | calculus, "method inventory")
    revision = report["composition"]["environment"]["revision"]
    historical = revision in {
        "218f24fc949f421376c631931d7b3d8cd486a3a7",
        "694bffb8a6d5a306c66a2c114a19982b545a2e49",
    }
    # The unversioned post-flag format covers 54 routes. A fresh report
    # commits to the whole catalogue. A truncated current panel must fail.
    expected = original if historical else flags
    if "method_catalogue_sha256" in report:
        need(not historical and report["method_catalogue_sha256"] == digest(catalogue),
             "method catalogue identity")
        expected = current
    need(len(methods) == len(expected) and {r["route"] for r in methods} == expected, "methods")
    for item in methods:
        need(all(item[key] > 0 for key in ("answer_bytes", "replay_bytes", "solve_ms", "cli_ms", "replay_ms")),
             item["route"])
    paired = report["composition"]
    need(set(paired["totals"]) == {"direct", "hand", "automatic", "history"}, "campaign arms")
    goals = paired["results"]
    need(set(goals) == {"grid", "grid_obstruction", "panels", "panels_conflict"}, "paired questions")
    for name, result in goals.items():
        need(result["arms"].keys() == paired["totals"].keys(), name)
        need(result["expected"] is (name in {"grid", "panels"}), name)
        for arm in result["arms"].values():
            need(arm["deterministic"] and arm["replay"]["objective_met"] is result["expected"], name)
    for name, result in paired["totals"].items():
        need(result["closed"] == result["positive_cases"] == result["negative_cases"] ==
             result["correct_refusals"] == 2 and result["false_closures"] == 0, name)
    seen = set()
    for tag in ("primary", "control"):
        panel, wire = report[tag], report[tag + "_transport"]
        need(panel["solver_sha256"] == paired["environment"]["solver_sha256"], "solver changed")
        need(panel["alpha9"]["revision"] == campaign["ALPHA9"] and panel["alpha9"]["matching_certificates"] == 8,
             "missing Smith control")
        seeds = (campaign["interacting"], campaign["quotients"], campaign["towers"])
        batch = [case for generate in seeds for case in generate(panel["seed"])]
        requests = [campaign["request"](s) for _, s, _ in batch]
        need(panel["corpus_sha256"] == wire["corpus_sha256"] == digest(requests), "changed corpus")
        counts = Counter(certified=0, obstructed=0, unknown=0)
        open_cases = {}
        matched = 0
        for case, route, (name, subject, oracle), q in zip(panel["cases"], wire["cases"], batch, requests, strict=True):
            need(case["name"] == route["name"] == name and case["kind"] == subject["kind"], name)
            need(case["request_sha256"] == digest(q) and digest(q) not in seen, name)
            seen.add(digest(q))
            for key in ("request_sha256", "proof_sha256", "receipt_sha256"):
                need(route[key] == case[key], name + " " + key)
            status = case["conclusion"]["status"]
            need(status in counts and status == case["status"] and case["oracle"] == oracle, name)
            need(len(case["solve_ns"]) == panel["samples"] and
                 median(case["solve_ns"]) == case["solve_median_ns"], name)
            if subject["kind"] == "presented_map":
                need(case["manual_smith"]["answer"] is oracle["answer"] and
                     case["manual_smith"]["certificate_sha256"] == case["alpha9_smith_sha256"], name)
                matched += 1
            if status == "unknown":
                open_cases[name] = "certified" if oracle["answer"] else "obstructed"
            else:
                need(oracle["answer"] is (status == "certified"), name)
            counts[status] += 1
        stats = panel["totals"]
        need(matched == stats["manual_smith_matches"] == 8, "Smith control")
        need(stats["proof_bytes"] == sum(c["proof_bytes"] for c in panel["cases"]), "proof volume")
        need(stats["solve_median_ns"] == median(t for c in panel["cases"] for t in c["solve_ns"]) and
             stats["replay_median_ns"] == median(c["replay_ns"] for c in panel["cases"]), "campaign clocks")
        for key in ("plan_ns", "solve_ns", "check_ns"):
            times = [r[key] for r in wire["cases"]]
            need(min(times) > 0 and median(times) == wire["median_ns"][key], key)
        need(stats["incorrect_decisions"] == 0 and stats["correct_decisions"] == 24 - counts["unknown"], tag)
        need(sum(counts.values()) == 24 and all(stats[k] == v for k, v in counts.items()), tag)
        need(stats["independent_replays"] == wire["equal_receipts"] == 24, "replay counts")
        for key in ("rejected_mutations", "rejected_substitutions"):
            need(stats[key] == wire[key] == 24, key)
        diagnostics = panel["diagnostics"]["cases"]
        need(len(diagnostics) == len(open_cases) and
             {r["name"]: r["status"] for r in diagnostics} == open_cases and
             all(r["status"] == r["conclusion"]["status"] for r in diagnostics), "diagnostic scope")
        need(all(r["request_sha256"] not in seen for r in diagnostics), "duplicate objective")
    need(len(seen) == 48, "repeated challenge")
    return report


def collect(folder):
    data = {k: read(folder / (k + ".json")) for k in ("primary", "control", "rust", "methods", "composition")}
    data["method_catalogue_sha256"] = digest(read(ROOT / "companions/solver/data/catalogue.json"))
    data["primary_transport"] = read(folder / "wire.json")
    data["control_transport"] = read(folder / "wire-b.json")
    baseline = read(HERE / "results/solver.json")
    for tag in ("primary", "control"):
        check_decisions(baseline[tag], data[tag])
    return check(data)


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1])), separators=(",", ":"), sort_keys=True))
