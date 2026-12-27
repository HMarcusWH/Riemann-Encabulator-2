"""Recalculate the release tables from recorded samples with Python 3.11+."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
HEAD = "d759423e5f203a8b166a502aa424c5d31929ac73"
TREE = "8c41f39f0e36364c75f502b971d6ae7eae6ca0d2"


def read(name):
    return json.loads((HERE / "samples" / (name + ".json")).read_bytes())


def check(ok, label):
    if not ok:
        raise ValueError(f"Inconsistent alpha.9 measurement: {label}")


def table(header, rows):
    print()
    print("| " + " | ".join(header) + " |")
    print("| --- |" + " ---: |" * (len(header) - 1))
    for row in rows:
        check(len(row) == len(header), header[0])
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def rust():
    print("## Rust calls")
    print()
    print("Each comparison uses 16 alternating pairs. Each time is the median in ns per call. "
          "The change is the median of the paired percentage changes. A negative change means a shorter time.")
    summary = []
    calls = []
    for base in ("alpha8", "alpha3", "alpha1", "pre"):
        values = []
        for suite, size in (("core", 19), ("profiles", 29)):
            data = read(base + "-" + suite)
            rounds = data["rounds_ns"]
            check(data["commits"]["candidate"] == HEAD and data["trees"]["candidate"] == TREE, base)
            check(len(rounds) == 16 and len(data["summary"]) == size, suite)
            check(data["first_in_pair"] == ["base", "candidate"] * 8, suite)
            for name, row in data["summary"].items():
                n = data["calls_per_sample"][name]
                a, b = ([median(r[arm][name]) / n for r in rounds] for arm in ("base", "candidate"))
                change = round(100 * (median(y / x for x, y in zip(a, b, strict=True)) - 1), 2)
                check((median(a), median(b), change) == (row["base_ns"], row["candidate_ns"],
                                                        row["paired_change_pct"]), name)
                if base == "alpha8":
                    calls.append((f"`{name}`", f"{median(a):,.2f}", f"{median(b):,.2f}",
                                  f"{change:+.2f}%", row["candidate_faster_pairs"]))
            values.append(f"{median(r['paired_change_pct'] for r in data['summary'].values()):+.2f}%")
        summary.append((f"`{data['commits']['base'][:7]}`", *values))
    table(["Original revision", "19 core", "29 profiles"], summary)
    table(["Workload", "Alpha.8 ns", "Alpha.9 ns", "Paired change", "Faster pairs"], calls)
    print("### Fixed integer-lattice workloads")
    print()
    print("Each compiler ran a smoke pass and 15 batches of 1,000 calls per operation. "
          "Three fixtures exercise expected refusals. Each cell gives the median ns per call.")
    a, b = (read("lattice-" + compiler) for compiler in ("1.85.1", "1.100.1"))
    check(len(a) == 24 and a.keys() == b.keys(), "lattice inventory")
    rows = []
    for name in sorted(a):
        left, right = a[name], b[name]
        for k in ("accepted", "expected"):
            check(left[k] == right[k], name)
        check(len(left["elapsed_ns"]) == len(right["elapsed_ns"]) == 15, name)
        rows.append((f"`{name}`", "accepted" if left["accepted"] else "refused",
                     *(f"{median(x['elapsed_ns']) / 1000:,.2f}" for x in (left, right))))
    table(["Workload", "Expected", "Rust 1.85.1", "Rust 1.100.1"], rows)
    print("### Capacity and native API probes")
    fixed = read("fixed")
    for run in fixed.values():
        check(run["commit"] == HEAD, "fixed source")
        check([sum(row[key] for row in run["rows"]) for key in ("accepted", "rejected")] ==
              [27000, 3000], "fixed decisions")
    ops = fixed["p24-math"]["p24"]["operations"]
    table(["P24 operation", "Median ms over five trials"],
          [(f"`{k}`", f"{median(v['samples_ns']) / 1e6:,.3f}") for k, v in ops.items()])
    api = [read("native"), read("native2")]
    for run in api:
        check(run["inputs"]["head"] == HEAD and run["trials"] == len(run["elapsed_ns"]) == 6, "API")
        check(run["reduction"]["pairs"] == 32, "sparse pairs")
    print("Both runs report six trials per API. The second run followed the first under a different host load.")
    table(["API input", "First run µs", "Repeat µs"],
          [(f"`{key}`", *(f"{v['median_ns_per_call'][key] / 1000:,.3f}" for v in api))
           for key in api[0]["median_ns_per_call"]])
    print("### Sparse replay against PR 58")
    print()
    print("Each factor is the median of 32 paired baseline times divided by candidate times. "
          "A value above one means faster replay. The spread between runs matters for short calls.")
    rows = []
    for key in api[0]["reduction"]["paired_speedup"]:
        values = []
        for v in api:
            panel = v["reduction"]
            times = panel["batch_ns"]
            ratio = median(x / y for x, y in zip(times["base"][key], times["candidate"][key], strict=True))
            check(len(times["base"][key]) == 32 and ratio == panel["paired_speedup"][key], key)
            values.append(f"{ratio:.2f}×")
        rows.append((f"`{key}`", *values))
    table(["Shape", "Run 1", "Repeat"], rows)


def d1():
    print("## Exact solves")
    print()
    print("Each column reports the checked solve median in µs. The routed driver has its own "
          "packed and Dixon controls, measured in the same process. Its choice is fixed by shape.")
    for key, lanes in (("timing", ["fixed", "strided", "packed", "dixon"]),
                       ("routed", ["packed", "dixon", "routed"])):
        panel = read(key)
        check(panel["commit"] == HEAD and panel["measured"], key)
        rows = []
        for name, item in panel["cases"].items():
            values = [item["lanes"][k]["latency_summary"]["checked_solve_ns_per_iteration"]["p50"]
                      for k in lanes]
            rows.append((f"`{name}`", *(f"{v / 1000:,.2f}" for v in values)))
        table(["System", *lanes], rows)
    table(["H13 residual", "Checked i128 µs", "Fixed limbs µs"],
          [(f"`{name}`", *(f"{v['residual_ns_per_iteration']['median'] / 1000:,.2f}"
                            for v in case["lanes"].values()))
           for name, case in read("scalar_timing")["cases"].items()])


def discovery():
    print("## Coverage and proof outcomes")
    sample = read("discovery")
    rows = []
    for k, v in sample["span"].items():
        if "/" in k:
            a, b = (v["totals"][method] for method in ("quotient-auto", "quotient-span"))
            check(b["verified"] - a["verified"] == v["gains"] - v["losses"], k)
            rows.append((k, v["cases"], a["verified"], b["verified"], v["losses"],
                         a["aggregate_work"], b["aggregate_work"]))
    table(["Split / budget", "Cases", "Auto", "Span", "Lost", "Auto work", "Span work"], rows)
    data = read("identity")
    check(data["revision"] == HEAD and data["tree"] == TREE, "source")
    check(data["examples"] == 154 and not data["unavailable"], "MCP tools")
    table(["LP solve cap", "Full columns", "PR 58 reduced", "Alpha.9 reduced"],
          [(cap, v["direct"], data["lp"]["before"][cap]["reduced"], v["reduced"])
           for cap, v in data["lp"]["current"].items()])
    proof = read("proof")["proof-construction"]
    check(proof["attempts"] == len(proof["rows"]) == 24, "proof inventory")
    labels = ["established", "rejected", "resourceLimited", "unresolved", "wrongAccepts"]
    table(["Route", "Proved", "Rejected", "Budget stop", "Open", "Wrong accepts"],
          [(k, *(v[x] for x in labels)) for k, v in proof["byRoute"].items()])
    later = read("later")
    check(Counter(x["status"] for x in later["lie"].values()) ==
          {"proved": 2, "impossible_in_class": 4}, "ODE")
    check(later["sequence"]["outcomes"] == {"abstained": 1, "matched_48": 39, "mismatch": 6}, "forecasts")


def workflows():
    print("## Recurrence and request timing")
    print()
    print("Four rotations used the same 1,400 models. Each panel time is the median total in "
          "seconds, including construction, verification and state updates where applicable.")
    recurrence = read("recurrence")
    rows = []
    for arm in ("wide", "BM", "screen_only", "screen_then_full"):
        counts = []
        times = []
        for i in range(4):
            run = recurrence[f"fresh-{i}"]
            panels = [run["panels"][k]["arms"][arm] for k in ("primary", "fresh_a", "fresh_b")]
            check(sum(p["models"] for p in panels) == 1400, arm)
            counts.append(sum(p["verified"] for p in panels))
            times.append([p["total_ns"] for p in panels])
        check(len(set(counts)) == 1, arm)
        rows.append((f"`{arm}`", counts[0], *(f"{median(t)/1e9:.3f}" for t in zip(*times, strict=True))))
    table(["Method", "Verified", "Original 1,000", "Fresh A (200)", "Fresh B (200)"], rows)
    data = read("mcp")
    table(["50 targets", "Search and check ms", "With external replay ms"],
          [(f"`{k}`", *(f"{v['median_ns'][x] / 1e6:,.2f}" for x in ("search_and_check_ns", "total_ns")))
           for k, v in data["recurrence-batch"]["totals"].items()])
    table(["Tool", "Items", "Median ms per item"],
          [(f"`{v['tool']}`", v["items"], f"{median(v['ns']) / v['items'] / 1e6:,.3f}")
           for v in data["batches"]["samples"]])
    print("## Workflow comparisons")
    print()
    print("Wall time medians in ms. The two comparisons use eight and sixteen alternating "
          "pairs against `71b0f1b`. The planner uses 50 targets.")
    flow = read("workflow")
    table(["Task", "Before (8)", "Alpha.9 (8)", "Before (16)", "Alpha.9 (16)"],
          [(k, *(f"{t:,.3f}" for run in ("audit", "replication") for t in flow[run]["medians_ms"][k]))
           for k in flow["audit"]["medians_ms"]])
    print("The affine checker used the same certificates as PR 58. Each cell is the median paired speedup.")
    table(["Rank", "Warm", "Fresh process", "Warm repeat", "Fresh repeat"],
          [(row["n"], *(f"{flow[key]['results'][i][mode]['wall_ns_paired_speedup']:.2f}×"
                        for key in ("paired-affine", "repeat-affine") for mode in ("warm", "cold")))
           for i, row in enumerate(flow["paired-affine"]["results"])])
    print("Each scope has 20 tasks. The paired route timings include six batches per arm.")
    table(["Scope", "PR 58 ms", "Alpha.9 ms", "PR 58 repeat ms", "Alpha.9 repeat ms"],
          [(scope, *(f"{flow[key]['timing'][scope][label]['median_ns'] / 1e6:,.2f}"
                     for key in ("paired-routes", "repeat-routes") for label in ("baseline", "current")))
           for scope in flow["paired-routes"]["timing"]])


if __name__ == "__main__":
    print("# Alpha.9 measurements")
    print()
    print("[Protocol and source revisions](README.md) · [Recorded inputs to these tables](samples) · [Recalculate](report.py)")
    print()
    rust()
    d1()
    discovery()
    workflows()
    print("[Return to the study index](README.md)")
