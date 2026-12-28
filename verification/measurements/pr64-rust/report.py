"""Check and render the PR 64 Rust observations. Python 3.11+, standard library."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import platform
from statistics import median

HERE = Path(__file__).resolve().parent
BASE = "d6bd63f748196c6728807f4a00d954a2ed86b5ff"
BASE_TREE = "f17a1bcdba0a41509fb032df4baf85d2b193797b"
COMPILERS = ("1.85.1", "1.100.1")
GRADED = {
    "degree": 250000, "tensor_index": 250000, "homogeneous": 2000, "preserves": 2000,
    "neighbors": 250000, "zero_composite": 50, "commutes": 24, "homotopy": 24,
    "koszul": 500000, "permutation_sign": 2000, "face_into": 50000, "complement_into": 20000,
}


def require(ok, label):
    if not ok:
        raise ValueError(f"Inconsistent benchmark data: {label}")


def old(name):
    return json.loads((HERE.parent / "alpha9" / "samples" / f"{name}.json").read_bytes())


def table(columns, rows, *, last=False):
    print()
    print("| " + " | ".join(columns) + " |")
    print("| --- |" + " ---: |" * (len(columns) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    if not last:
        print()


def checked(values, count, label):
    require(len(values) == count and all(type(v) is int and v > 0 for v in values), label)
    return values


def collect(out):
    data = {"revision": (out / "revision").read_text().splitlines(),
            "graded_sha256": sha256((HERE / "graded.rs").read_bytes()).hexdigest(),
            "python": platform.python_version()}
    for key in ("core", "profiles", "confirm", "layouts", "native-1", "native-2",
                "timing", "routed", "scalar_timing"):
        data[key] = json.loads((out / f"{key}.json").read_bytes())
    # Group paired samples by operation. Each sublist retains original batch order.
    for key in ("core", "profiles", "confirm"):
        panel = data[key]
        rounds = panel.pop("rounds_ns")
        panel["batches_ns"] = {name: {arm: [r[arm][name] for r in rounds] for arm in ("base", "candidate")}
                               for name in panel["calls_per_sample"]}
    for key in ("timing", "routed", "scalar_timing"):
        dry = json.loads((out / f"{key}-dry.json").read_bytes())
        data[key]["preflight"] = dry.get("dry_controls", dry.get("untimed_controls"))
    for tc in COMPILERS:
        key = f"fixed-{tc}"
        report = json.loads((out / f"{key}.json").read_bytes())
        report["host"].pop("node", None)
        data[key] = report
        key = f"lattice-{tc}"
        controls = old(key)
        data[key] = {case: [] for case in controls}
        for run in ("smoke", 1, 2, 3, 4, 5):
            n, m = (1, 1) if run == "smoke" else (1000, 3)
            lines = (out / f"{key}-{run}.tsv").read_text().splitlines()
            require(lines.pop() == f"SUMMARY\t24\t{21*n*m}\t{3*n*m}\t{m}", key)
            batches = {case: [] for case in controls}
            for line in lines:
                tag, name, _, batch, it, yes, no, _, ns, _, result = line.split("\t")
                c = controls[name]
                accepted = n if c["accepted"] else 0
                require(tag == "BENCHMARK" and result == c["expected"], name)
                require([int(v) for v in (batch, it, yes, no)] ==
                        [len(batches[name]), n, accepted, n - accepted], name)
                batches[name].append(int(ns))
            for name, values in batches.items():
                checked(values, m, name)
                if run != "smoke":
                    data[key][name].extend(values)
    data["graded"] = {name: [] for name in GRADED}
    for line in (out / "graded.tsv").read_text().splitlines():
        name, batch, count, ns = line.split("\t")
        durations = data["graded"][name]
        require(int(batch) == len(durations) + 1 and int(count) == GRADED[name], name)
        durations.append(int(ns))
    return data


def paired(name, panel, revision, count=16):
    head, tree = revision
    ref = old("alpha8-" + name)
    require(panel["commits"] == {"candidate": head, "base": BASE}, name)
    require(panel["trees"] == {"candidate": tree, "base": BASE_TREE}, name)
    for k in ("probe_sha256", "calls_per_sample", "rustc"):
        require(panel[k] == ref[k], k)
    require(panel["first_in_pair"] == ["base", "candidate"] * (count // 2), name)
    rows, changes = [], []
    for case, n in sorted(panel["calls_per_sample"].items()):
        batches = len(ref["rounds_ns"][0]["base"][case])
        times = panel["batches_ns"][case]
        a, b = ([median(checked(r, batches, case)) / n for r in times[arm]]
                for arm in ("base", "candidate"))
        require(len(a) == len(b) == count, case)
        pct = round(100 * (median(y / x for x, y in zip(a, b)) - 1), 2)
        wins = sum(y < x for x, y in zip(a, b))
        require(panel["summary"][case] == dict(base_ns=median(a), candidate_ns=median(b),
                                               paired_change_pct=pct, candidate_faster_pairs=wins), case)
        rows.append((f"`{case}`", f"{median(a):,.2f}", f"{median(b):,.2f}", f"{pct:+.2f}%", wins))
        changes.append(pct)
    suffix = " confirmation, 64 additional pairs" if count == 64 else ""
    print(f"### {name.title()}{suffix}")
    print(f"\nThe median paired change across {len(rows)} operations was {median(changes):+.2f}%.")
    table(["Workload", "Alpha.9 ns", "Candidate ns", "Paired change", "Faster pairs"], rows)


def fixed(data):
    print("## Fixed cases and lattice calls\n")
    print("Each cell gives the median ns per checked call across three fixed or 15 lattice batches "
          "of 1,000 calls. The lattice smoke pass is excluded.")
    rows = {}
    for tc, group in zip(COMPILERS, ("p24-math", "current-math")):
        ref, run = old("fixed")[group], data[f"fixed-{tc}"]
        require([run["commit"], run["tree"]] == data["revision"] and run["rustc"] == ref["rustc"], group)
        times = {}
        for a, b in zip(run["rows"], ref["rows"], strict=True):
            for k in ("case", "dimensions", "exact_expected_result", "accepted", "rejected", "batch", "iterations"):
                require(a[k] == b[k], k)
            times.setdefault((a["case"], a["accepted"] > 0), []).append(a["elapsed_ns"])
        for key, values in times.items():
            rows.setdefault(key, []).append(median(checked(values, 3, key)))
        key = f"lattice-{tc}"
        controls = old(key)
        require(data[key].keys() == controls.keys(), key)
        for case, c in sorted(controls.items()):
            rows.setdefault((case, c["accepted"]), []).append(median(checked(data[key][case], 15, case)))
    table(["Case", "Outcome", *COMPILERS],
          [(f"`{name}`", "accepted" if ok else "refused", *(f"{v/1000:,.2f}" for v in values))
           for (name, ok), values in rows.items()])
    p24 = data["fixed-1.85.1"]["p24"]
    reference = old("fixed")["p24-math"]["p24"]
    require(p24["exact"] == reference["exact"], "P24 decisions")
    require(p24["operations"].keys() == reference["operations"].keys(), "P24 inventory")
    table(["Capacity case", "Median ms over five trials on 1.85.1"],
          [(f"`{k}`", f"{median(checked(v['samples_ns'], 5, k))/1e6:,.3f}")
           for k, v in p24["operations"].items()])


def d1(data):
    print("## Exact systems on Rust 1.85.1\n")
    print("Times in µs use 12 trials per lane. Checked solves use the protocol’s nearest-rank p50, "
          "excluding the separate recheck. The H13 residuals use the arithmetic median. "
          "The routed run has its own packed and Dixon controls.")
    for key, lanes in (("timing", ["fixed", "strided", "packed", "dixon"]),
                       ("routed", ["packed", "dixon", "routed"]),
                       ("scalar_timing", ["checked-i128", "fixed-limbs"])):
        run, ref = data[key], old(key)
        for k in ("protocol_sha256", "implementation_sha256", "compiler", "measured"):
            require(run[k] == ref[k], k)
        scalar = key == "scalar_timing"
        expected = ["wrong_exact_residual", "duplicate_fixture"] if scalar else [
            "wrong_independent_solution", "duplicate_fixture"]
        if key == "routed":
            expected.append("wrong_solution_coordinate")
        require(run["preflight"] == expected, key)
        if not scalar:
            require([run["commit"], run["tree"]] == data["revision"], key)
        require(run["cases"].keys() == ref["cases"].keys(), key)
        rows = []
        for name, case in run["cases"].items():
            for k in ("fixture",) if scalar else ("fixture_sha256", "solution_sha256", "iterations"):
                require(case[k] == ref["cases"][name][k], name)
            n = case["fixture"]["iterations_per_trial"] if scalar else case["iterations"]
            row = [f"`{name}`"]
            if key == "routed":
                for k in ("selected", "capacity_controls"):
                    require(case[k] == ref["cases"][name][k], name)
                row.append(case["selected"])
            for lane in lanes:
                result = case["lanes"][lane]
                samples = result["samples"]
                require(all(s["iterations"] == n for s in samples), lane)
                clock = "residual_ns" if scalar else "checked_solve_ns"
                times = checked([s[clock] for s in samples], 12, name)
                if scalar:
                    value = median(times) / n
                    require(value == result["residual_ns_per_iteration"]["median"], name)
                else:
                    value = (sorted(times)[5] + n - 1) // n
                    require(value == result["latency_summary"][clock + "_per_iteration"]["p50"], name)
                row.append(f"{value / 1000:,.2f}")
            rows.append(row)
        table(["H13 residual" if scalar else "System"] + (["Choice"] if key == "routed" else []) + lanes, rows)


def native(data):
    print("## Native APIs on Rust 1.100.1\n")
    print("Each run used six trials per operation. The filter verified nine inputs, refused nine "
          "by default and rejected nine changed goals and 18 corruptions. The screen took the "
          "stored route 35 times, bounded 2, fallback 406 and no route 286.")
    ref = old("native")
    calls = ref["calls_per_trial"]
    counts = ref["reduction"]["calls_per_batch"]
    api, reduction = ({name: [] for name in suite} for suite in (calls, counts))
    for run in (data["native-1"], data["native-2"]):
        for k in ("rustc", "fixtures_sha256", "probes_sha256", "calls_per_trial",
                  "filter_controls", "screened_routes", "trials", "screen_order"):
            require(run[k] == ref[k], k)
        head = data["revision"][0]
        require(run["inputs"]["head"] == head and not run["inputs"]["modified"], "API suite")
        for name, n in calls.items():
            times = checked([r[name] for r in run["elapsed_ns"]], 6, name)
            require(median(times) / n == run["median_ns_per_call"][name], name)
            api[name].append(f"{median(times)/n/1000:,.3f}")
        pairs = run["reduction"]
        for k in ("order", "pairs", "calls_per_batch"):
            require(pairs[k] == ref["reduction"][k], k)
        for arm, commit in (("base", BASE), ("candidate", head)):
            identity = pairs["inputs"][arm]
            require(identity["head"] == commit and not identity["modified"], arm)
        for name in counts:
            a, b = (checked(pairs["batch_ns"][arm][name], 32, name) for arm in ("base", "candidate"))
            require(median(x / y for x, y in zip(a, b)) == pairs["paired_speedup"][name], name)
            pct = 100 * (median(y / x for x, y in zip(a, b)) - 1)
            reduction[name].append(f"{pct:+.2f}%")
    table(["API input", "First µs", "Repeat µs"], [(f"`{name}`", *v) for name, v in api.items()])
    print("Reduction compares 32 alternating pairs per run against the alpha.9 tag.")
    table(["Shape", "First paired change", "Repeat"], [(f"`{name}`", *v) for name, v in reduction.items()], last=True)


def render(data):
    head, tree = data["revision"]
    print(f"# Rust measurements for `{head[:7]}`\n")
    print(f"Candidate tree `{tree}`. Local observations on a shared host. "
          "See the [protocol and limitations](README.md) before comparing numbers.\n")
    print("## First measurements for the four new finite modules\n")
    print("Rust 1.100.1, one warm-up and 15 measured batches per API. Times include result checks.")
    require(data["graded_sha256"] == sha256((HERE / "graded.rs").read_bytes()).hexdigest(), "graded source")
    require(data["graded"].keys() == GRADED.keys(), "graded inventory")
    table(["Operation", "Calls per batch", "Median ns per call"],
          [(f"`{name}`", n, f"{median(checked(data['graded'][name], 15, name))/n:,.2f}")
           for name, n in GRADED.items()])
    print(f"## Matched calls against alpha.9 `{BASE[:7]}`\n")
    print("Rust 1.85.1, 16 alternating pairs followed by 64 additional pairs for the profiles. "
          "Each time is the median across pairs of the "
          "within-round median per call. Change is the median ratio of candidate to baseline "
          "minus one, in percent. Negative means faster.\n")
    for name in ("core", "profiles"):
        paired(name, data[name], data["revision"])
    paired("profiles", data["confirm"], data["revision"], 64)
    print("### Five layout controls\n")
    print("Separate candidate process with the ordinary operation first for each of 16 rounds. "
          "Each cell reports the median ns per call.")
    ref = old("alpha1-profiles")

    def duration(name):
        values = [checked(r[name], 1, name)[0] for r in data["layouts"]]
        return median(checked(values, 16, name)) / ref["calls_per_sample"][name]

    table(["Alternative", "Time", "Control", "Time"],
          [(f"`{case}`", f"{duration(case):,.2f}", f"`{control}`", f"{duration(control):,.2f}")
           for case, control in ref["candidate_only_controls"].items()])
    fixed(data)
    d1(data)
    native(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path, help="directory with fresh outputs from replay.sh")
    args = parser.parse_args()
    samples = collect(args.collect) if args.collect else json.loads((HERE / "samples.json").read_bytes())
    render(samples)
    if args.collect:
        (args.collect / "samples.json").write_text(json.dumps(samples, separators=(",", ":"), sort_keys=True) + "\n")
