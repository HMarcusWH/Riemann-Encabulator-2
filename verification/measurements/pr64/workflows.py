"""Summarize one complete alpha9/replay.sh workflows directory. No benchmark is rerun."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median


def need(ok, section):
    if not ok:
        raise ValueError(f"Inconsistent or incomplete workflow records: {section}")


def read(root, name):
    try:
        return json.loads((root / name).read_bytes())
    except json.JSONDecodeError as error:
        raise ValueError(f"{name}: {error}") from error


def ms(ns):
    return round(ns / 1e6, 3)


def audits(root, tree):
    runs = [read(root, f"audit-{n}.json") for n in (8, 16)]
    for key in ("trees", "manifest_without_checker_pins_sha256", "planner_reports_sha256", "effort"):
        need(runs[0][key] == runs[1][key], key)
    times = {}
    for run, n in zip(runs, (8, 16)):
        need(run["trees"][1] == tree and run["order"] == ["baseline", "candidate"], "audit identity")
        for task, rows in run["samples_ns"].items():
            need(len(rows) == n and [ms(median(r)) for r in zip(*rows, strict=True)] == run["medians_ms"][task],
                 f"audit {task}/{n}")
            times.setdefault(task, []).append(run["medians_ms"][task][1])
    need(times and all(len(v) == len(runs) for v in times.values()), "audit tasks")
    return dict(candidate_ms_by_pairs_8_16=times,
                candidate_effort={k: runs[-1]["effort"][1][k] for k in ("trials", "visits", "proposal")})


def tensor(run):
    a, b = run["base"], run["candidate"]
    for field in ("coefficient_laws", "proof_result_meter_sha256"):
        need(a["values"][field] == b["values"][field], field)
    need(len(a["times_ns"]) == len(b["times_ns"]) == len(b["cpu_ns"]), "tensor samples")
    return dict(pairs=len(b["times_ns"]), laws=len(b["values"]["coefficient_laws"]),
                median_ms=ms(median(b["times_ns"])), paired_speedup=round(run["paired_speedup"], 3),
                paired_cpu_speedup=round(run["paired_cpu_speedup"], 3))


def linear(rows):
    need(len({r["case"] for r in rows}) == len(rows) == 6, "linear workloads")
    for r in rows:
        need(r["summary"]["checked"] is True and len(r["candidate_ms"]) == len(r["baseline_ms"]) == 6, r["case"])
    return dict(checked=len(rows), median_ms={r["case"]: round(median(r["candidate_ms"]), 3) for r in rows},
                control_over_candidate={r["case"]: round(r["median_ratio"], 3) for r in rows})


def analytical(run):
    samples = run["samples_ns"]
    count = len(samples["cold"])
    need(count == len(samples["warm"]) and count * 6 == run["rejections"] and count, "analytical replay")
    return dict(replays=2 * count, rejected=run["rejections"],
                median_ms={mode: ms(median(rows)) for mode, rows in samples.items()},
                rebuild_ms=ms(median(run["paired"]["build_ns"]["after"])))


def paired(root):
    affine, routes = [], []
    for i in (1, 2):
        rows = read(root, f"affine-{i}.json")["results"]
        need(rows and all(r["rejections"] for r in rows), "affine rejection controls")
        affine.append(dict(shapes=len(rows), rejected=sum(len(r["rejections"]) for r in rows),
                           **{mode + "_paired_speedup": {r["n"]: round(r[mode]["wall_ns_paired_speedup"], 3)
                                                         for r in rows} for mode in ("cold", "warm")}))
        run = read(root, f"routes-{i}.json")
        need(run["cases_sha256"] == read(root, f"selection-{run['per_scope']}.json")["cases_sha256"], "route inputs")
        routes.append(dict(per_scope=run["per_scope"], checked=run["per_scope"] * len(run["timing"]),
                           median_ms={k: ms(median(v["current"]["runs_ns"])) for k, v in run["timing"].items()}))
    return dict(affine=affine, routes=routes)


def listing(root):
    guide = {}
    for line in (root / "guide.txt").read_text().splitlines():
        _, profile, count, base, _, _ = (cell.strip() for cell in line.split("|"))
        need(0 <= int(base) <= int(count), profile)
        guide[profile.strip("`")] = int(count)
    summary = {}
    for mode in ("typed", "unconstrained"):
        obj = read(root, mode + ".txt")
        need(obj.pop("mode") == mode, mode)
        build = obj.pop("build_ms")
        need(guide and {k: v["tools"] for k, v in obj.items()} == guide, "profile counts")
        summary[mode] = dict(build_ms=build, full_bytes=obj["full"]["bytes"],
                             solver_composition_bytes=obj["solver-composition"]["bytes"])
    return dict(tools=guide, **summary)


def mcp(root):
    workers = read(root, "benchmark.json")
    stages = read(root, "stage_benchmark.json")
    batches = read(root, "benchmark_checked_batches.json")
    calls = [x for times in workers["samples_ms"].values() for x in times]
    need(median(calls) == workers["median_ms"], "worker timing")
    items, largest = 0, {}
    for row in batches["samples"]:
        n, tool = row["items"], row["tool"]
        need(len(row["ns"]) == batches["repeats"] and median(row["ns"]) / n == row["median_ns_per_item"], tool)
        items += n * len(row["ns"])
        if tool.endswith("_batch") and n > largest.get(tool, {}).get("items", 0):
            largest[tool] = dict(items=n, ms_per_item=ms(row["median_ns_per_item"]))
    return dict(timed_checked_calls=len(calls), median_ms=workers["median_ms"], cold_ms=stages["service_cold"]["ms"],
                lp={r["n"]: dict(proof=r["proof"], worker_ms=r["worker_total"]) for r in stages["linear_program"]},
                checked_items_including_singles=items, largest_batches=largest, listing=listing(root))


def recurrence(root):
    run, batch = (read(root, name) for name in ("recurrence_benchmark.json", "batch.json"))
    for key in ("panel_sha256", "source_sha256", "budget"):
        need(run[key] == batch[key], key)
    need(sum(run["comparison"].values()) == batch["targets"], "recurrence targets")
    for arm, result in batch["totals"].items():
        need(result["work"]["portable_checks"] == batch["targets"] == sum(result["routes"].values()), arm)
        need(result["median_ns"]["total_ns"] == median(r["total_ns"] for r in batch["runs"][arm]), arm)
    audit, limits = (read(root, f"{key}.json") for key in ("audit_recurrence", "limits"))
    for panel in (audit, limits):
        counts = [sum(v.values()) for v in panel["outcomes"].values()]
        need(set(counts) == {panel["models"]} and sum(counts) == panel["trials"], "recurrence audit")
    need(audit["outcomes"]["restricted"] == limits["outcomes"]["restricted"], "restricted panel")
    return dict(comparison=run["comparison"], targets_per_batch=batch["targets"],
                total_ms={k: ms(v["total_with_replay_ns"]) for k, v in run["totals"].items()},
                batch_median_ms={k: ms(v["median_ns"]["total_ns"]) for k, v in batch["totals"].items()},
                audit=audit["outcomes"], limit_trials=limits["trials"], retries=limits["retries"],
                screen_median_ms=[{k: round(median(v), 3) for k, v in read(root, f"screen-{i}.json").items()}
                                  for i in (1, 2)],
                planner_paired_speedup=round(read(root, "planner.json")["median_paired_earlier_over_current"], 3))


def selection(run, n):
    arms = run["arms"]
    need(run["cases_per_scope"] == n and all(r["checked"] + r["refused"] == n for r in arms.values()),
         "route selection")
    auto = {k.split("/")[0]: v for k, v in arms.items() if k.endswith("/auto")}
    need(set(auto) == {"all_states", "given_initial_state", "samples"}, "auto scopes")
    return dict(auto_checked={k: v["checked"] for k, v in auto.items()},
                auto_p50_ms={k: ms(v["p50_ns"]) for k, v in auto.items()},
                auto_p95_ms={k: ms(v["p95_ns"]) for k, v in auto.items()},
                auto_continuations_48=auto["samples"]["continuations_48"],
                false_promotions_all_arms=sum(v["false_promotions"] for v in arms.values()))


def fresh(root):
    # Rotations rerun the same models. Count each proof once, take medians of whole-panel times.
    runs = [read(root, f"fresh-{i}.json") for i in range(4)]
    for i, run in enumerate(runs):
        need(run["rotation"] == i and all(run[k] == runs[0][k] for k in ("seed", "worker_sha256", "fresh")),
             f"rotation {i}")
    panels = {}
    for name in ("primary", "fresh_a", "fresh_b"):
        rows = [r["panels"][name] for r in runs]
        first = rows[0]
        need(all(set(row["arms"]) == {"BM", "wide", "screen_only", "screen_then_full"} for row in rows), name)
        for k in ("models", "models_sha256", "predictions_sha256", "proofs_sha256", "rejected_mutations"):
            need(all(r[k] == first[k] for r in rows), name + "/" + k)
        arms = {}
        for arm in first["arms"]:
            cells = [r["arms"][arm] for r in rows]
            need(all(c["models"] == first["models"] for c in cells), arm)
            counts = {k: cells[0][k] for k in ("verified", "recovered")}
            need(all(c[k] == v for c in cells for k, v in counts.items()), arm)
            arms[arm] = dict(**counts, median_ms=ms(median(c["total_ns"] for c in cells)))
        recovery = arms["screen_then_full"]
        need(recovery["verified"] == arms["screen_only"]["verified"] + recovery["recovered"], name + " recovery")
        panels[name] = dict(models=first["models"], rejected_mutations=first["rejected_mutations"], arms=arms)
    return dict(rotations=len(runs), **runs[0]["fresh"], panels=panels)


def summarize(root):
    commit, tree = (root / "revision").read_text().splitlines()
    return dict(commit=commit, tree=tree, audit=audits(root, tree), tensor=tensor(read(root, "tensor.json")),
                linear=linear(read(root, "six.json")["results"]), analytical=analytical(read(root, "analytical.json")),
                paired=paired(root), mcp=mcp(root), recurrence=recurrence(root),
                selection={n: selection(read(root, f"selection-{n}.json"), n) for n in (6, 20)}, fresh=fresh(root))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    try:
        print(json.dumps(summarize(parser.parse_args().directory), separators=(",", ":"), allow_nan=False))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
