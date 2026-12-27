"""Recalculate the December 27 comparisons without imposing a speed threshold."""
import json
from pathlib import Path
from statistics import median
import unittest

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "verification/measurements/2026-12-27"
INTEGRATION = ROOT / "qa/integration"


def read(path):
    return json.loads(path.read_bytes())


class MeasuredMain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = (PANEL / "README.md").read_text(encoding="utf-8").splitlines()

    def test_combined_rust_report(self):
        data = read(PANEL / "combined.json")
        self.assertEqual(data["commit"], "f06c98d7b2813cbad73c7bd9422d1fc2ac329d91")
        capacity = data["p24"]
        self.assertEqual(data["rustc"], capacity["rustc"])
        self.assertTrue(data["rustc"].startswith("rustc 1.100.1 "))
        rows = data["rows"]
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({(r["case"], r["batch"]) for r in rows}), 30)
        self.assertEqual(sum(r["accepted"] for r in rows), 27000)
        self.assertEqual(sum(r["rejected"] for r in rows), 3000)
        self.assertEqual({r["case"] for r in rows if r["rejected"]}, {"rational_reject"})
        self.assertEqual(capacity["trials"], 5)
        self.assertEqual(len(capacity["operations"]), 5)
        for row in capacity["operations"].values():
            samples = row["samples_ns"]
            self.assertEqual(len(samples), 5)
            self.assertEqual([min(samples), median(samples), max(samples)],
                             [row["minimum_ns"], row["middle_ns"], row["maximum_ns"]])

    def test_rust_suite_changes(self):
        results = read(PANEL / "rust/results.json")
        for suite, size in (("core", 19), ("profiles", 29)):
            data = read(PANEL / f"rust/paired-{suite}.json")
            self.assertEqual(data["candidate"], results["candidate"])
            self.assertEqual(set(data["reports"]), {"alpha1", "alpha3", "alpha8", "audit"})
            for version, report in data["reports"].items():
                a, b = report["A_ns"], report["B_ns"]
                self.assertEqual(a.keys(), b.keys())
                self.assertEqual(a.keys(), data["calls_per_batch"].keys())
                self.assertEqual(len(a), size)
                changes = []
                for key in a:
                    self.assertEqual((len(a[key]), len(b[key])), (16, 16))
                    ratios = [median(y) / median(x) for x, y in zip(a[key], b[key])]
                    changes.append(round(100 * (median(ratios) - 1), 2))
                self.assertEqual(median(changes), report["median_paired_change_pct"])
                self.assertEqual(median(changes), results["comparisons"][version][suite])

    def test_candidate_layout_controls(self):
        data = read(PANEL / "rust/paired-profiles.json")
        report = data["reports"]["alpha1"]
        counts = report["additional_calls_per_batch"]
        controls = report["additional_controls"]
        self.assertEqual(len(controls), 5)
        self.assertEqual(controls.keys(), counts.keys())
        self.assertEqual(controls.keys(), report["additional_B_ns"].keys())
        changes = {}
        for variant, ordinary in controls.items():
            self.assertEqual(counts[variant], data["calls_per_batch"][ordinary])
            # Both layouts ran on B. A is a different executable on another revision.
            a, b = report["B_ns"][ordinary], report["additional_B_ns"][variant]
            self.assertEqual((len(a), len(b)), (16, 16))
            self.assertTrue(all(len(row) == 1 and row[0] > 0 for row in a + b))
            ratios = [y[0] / x[0] for x, y in zip(a, b)]
            changes[variant] = round(100 * (median(ratios) - 1), 2)
        self.assertEqual(changes, report["within_candidate_paired_change_pct"])
        self.assertEqual(changes, read(PANEL / "rust/results.json")["layout_changes_pct"])

    def test_fixed_rust_samples(self):
        data = read(PANEL / "rust/fixed.json")
        results = read(PANEL / "rust/results.json")
        self.assertEqual(data["candidate"], results["candidate"])
        cases = data["cases"]
        self.assertEqual(len(cases), 10)
        for case, meta in cases.items():
            counts = (0, 1000) if case == "rational_reject" else (1000, 0)
            self.assertEqual((meta["accepted"], meta["rejected"]), counts)
        for label, version in (("current", "1.100.1"), ("p24", "1.85.1")):
            run = data["reports"][label]
            self.assertTrue(run["rustc"].startswith(f"rustc {version} "))
            self.assertEqual((run["batches"], run["iterations_per_batch"]), (3, 1000))
            self.assertEqual(run["elapsed_ns"].keys(), cases.keys())
            times = {}
            for case, samples in run["elapsed_ns"].items():
                self.assertEqual(len(samples), 3)
                self.assertGreater(min(samples), 0)
                times[case] = median(samples) / run["iterations_per_batch"]
            self.assertEqual(times, results[label])
        capacity = data["reports"]["p24"]
        self.assertEqual(capacity["p24_exact"], read(PANEL / "combined.json")["p24"]["exact"])
        raw = capacity["p24_elapsed_ns"]
        self.assertEqual(len(raw), 5)
        self.assertTrue(all(len(row) == 5 and min(row) > 0 for row in raw.values()))
        self.assertEqual({k: median(v) for k, v in raw.items()}, results["p24_median_ns"])

    def test_d1_checked_solves_and_residuals(self):
        results = read(PANEL / "rust/results.json")
        for name, count, lanes in (
            ("d1", 6, ["fixed", "strided", "packed", "dixon"]),
            ("d1-scalar", 3, ["checked-i128", "fixed-limbs"]),
        ):
            run = read(PANEL / f"rust/{name}.json")
            self.assertEqual(run["candidate"], results["candidate"])
            self.assertEqual((run["warmups"], run["trials"]), (4, 12))
            self.assertEqual(run["lanes"], lanes)
            self.assertEqual(len(run["workloads"]), count)
            table = {}
            for case, record in run["workloads"].items():
                table[case] = {}
                n = record["iterations_per_trial"]
                self.assertGreater(n, 0)
                self.assertEqual(set(record["samples"]), set(lanes))
                for lane, samples in record["samples"].items():
                    self.assertTrue(all(len(v) == 12 and min(v) > 0 for v in samples.values()))
                    if name == "d1":
                        self.assertEqual(set(samples), {"checked_solve_ns", "common_recheck_ns"})
                        # Nearest-rank P50 after rounding each per-solve cost up to ns.
                        averages = sorted((t + n - 1) // n for t in samples["checked_solve_ns"])
                        table[case][lane] = averages[5]
                    else:
                        self.assertEqual(n, 16)
                        table[case][lane] = median(samples["residual_ns"]) / n
            self.assertEqual(table, results[name.replace("-", "_")])

    def test_pivot_capacity_accounting(self):
        data = read(PANEL / "rust/pivot.json")
        results = read(PANEL / "rust/results.json")
        self.assertEqual(data["candidate"], results["candidate"])
        self.assertEqual(data["rust_first_row_checks"], results["pivot_checks"])
        for label, count in (("small", 21246), ("stress", 133)):
            panel = data[label]
            self.assertEqual(set(panel), {"first", "width", "fill"})
            for row in panel.values():
                self.assertEqual(row["cases"], count)
                self.assertGreater(row["elapsed_ns"], 0)
                for width in ("i128", "magnitude2048"):
                    outcomes = row["capacity"][width]
                    self.assertEqual(sum(outcomes.values()), count)
                    original = panel["first"]["capacity"][width]["completed"]
                    self.assertEqual(outcomes["completed"],
                                     original + row[width + "_rescued"] - row[width + "_lost"])
        self.assertEqual(data["rust_first_row_checks"], data["small"]["first"]["cases"])

    def test_fixed_profile_runs(self):
        data = read(PANEL / "rust/fixed-modular.json")
        self.assertEqual(data["candidate"], read(PANEL / "rust/results.json")["candidate"])
        self.assertEqual(set(data["runs"]), {"1.85.1", "1.100.1"})
        self.assertEqual(len(data["cases"]), 24)
        self.assertEqual(sum(r["accepted"] for r in data["cases"].values()), 21)
        for version, run in data["runs"].items():
            self.assertTrue(run["compiler"].startswith("rustc " + version + " "))
            self.assertEqual(run["elapsed_ns"].keys(), data["cases"].keys())
            for name, times in run["elapsed_ns"].items():
                self.assertEqual(len(times), 5)
                self.assertTrue(all(len(batch) == 3 and min(batch) > 0 for batch in times))
                self.assertEqual(median(map(median, times)) / 1000, run["median_ns_per_call"][name])

    def test_discovery_coverage(self):
        campaign = read(PANEL / "proof/observable.json")
        checked = verified = unresolved = 0
        run = replay = 0.0
        for partition in ("sentinel", "development", "heldout"):
            row = campaign[partition]
            receipt = row["independent_replay"]
            self.assertEqual(receipt["checked"], 12 * row["groups"])
            self.assertEqual(receipt["checked"], receipt["verified"] + sum(receipt["open"].values()))
            for field in ("retries", "failed", "lost"):
                self.assertEqual(receipt[field], 0)
            checked += receipt["checked"]
            verified += receipt["verified"]
            unresolved += sum(receipt["open"].values())
            run += row["run_elapsed_s"]
            replay += receipt["elapsed_s"]
        self.assertEqual((checked, verified, unresolved), (55440, 38545, 16895))
        self.assertIn(f"**{checked:,} attempts** across its three public partitions in {run:.1f} seconds. "
                      f"Independent replay took {replay:.1f} seconds.", "\n".join(self.rows))
        delta = campaign["heldout"]["paired_at_600"]["qualified → quotient-auto / 600"]
        self.assertEqual((delta["pairs"], delta["gained"], delta["lost"]), (3456, 321, 0))

    def test_routing_coverage(self):
        lp = read(PANEL / "proof/construction.json")["dependent_lp"]
        self.assertEqual({r["systems"]: r["completed"] for r in lp["results"] if r["reduceColumns"]},
                         {2: [0, 24], 256: [16, 24]})
        planner = read(PANEL / "research/mcp.json")["planner"]
        self.assertEqual(planner["comparison"], dict(both=50, both_open=0, direct_only=0, planner_only=0))
        direct, supported = [planner["totals"][arm]["total_with_replay_ns"] / 1e9
                             for arm in ("direct", "planner")]
        self.assertIn(f"Direct fitting took {direct:.2f} s against {supported:.2f} s", "\n".join(self.rows))

    def test_two_independent_batches(self):
        old = read(PANEL.parent / "research-audit.json")
        titles = {"pack_32": "Pack a 32-goal case", "replay_32": "Replay the case",
                  "tradeoff": "Exhaustive replay, two thresholds",
                  "last_scenario": "Exhaustive replay, last of 12 scenarios fails",
                  "planner_50": "Both recurrence routes on 50 models"}
        summary = {k: [v] for k, v in titles.items()}
        wins = dict.fromkeys(titles, 0)
        for filename, count in (("audit.json", 8), ("replication.json", 16)):
            data = read(PANEL / filename)
            self.assertEqual(data["trees"], [old["trees"][0], "9bc7f9fe179a43a17bc4931429a83abaa8337a6c"])
            for key in ("order", "effort", "manifest_without_checker_pins_sha256", "planner_reports_sha256"):
                self.assertEqual(data[key], old[key], key)
            self.assertEqual(data["samples_ns"].keys(), old["samples_ns"].keys())
            for name, samples in data["samples_ns"].items():
                with self.subTest(filename=filename, name=name):
                    self.assertEqual(len(samples), count)
                    self.assertTrue(all(len(row) == 2 and min(row) > 0 for row in samples))
                    self.assertEqual([round(median(series) / 1e6, 3) for series in zip(*samples)],
                                     data["medians_ms"][name])
                    ratio = median(a / b for a, b in samples)
                    a, b = data["medians_ms"][name]
                    summary[name].extend([f"{a:,.3f} → {b:,.3f}", f"{ratio:.2f}×"])
                    wins[name] += sum(a > b for a, b in samples)
        for name, cells in summary.items():
            self.assertIn("| " + " | ".join(cells) + f" | {wins[name]}/24 |", self.rows)

    def test_method_replay(self):
        observed = read(PANEL / "oracle.json")
        self.assertEqual(observed, dict(seed=50126, models=240, trials=480,
                         outcomes={"full": {"both": 240}, "restricted": {"both": 75, "both_open": 165}}))
        data = read(PANEL / "tensor.json")
        earlier = read(INTEGRATION / "tensor-transfer/paired.json")
        for arm in ("base", "candidate"):
            self.assertEqual(data[arm]["values"], earlier[arm]["values"])
        for name, key in (("paired_speedup", "times_ns"), ("paired_cpu_speedup", "cpu_ns")):
            before, after = data["base"][key], data["candidate"][key]
            self.assertEqual((len(before), len(after)), (16, 16))
            self.assertGreater(min(before + after), 0)
            self.assertAlmostEqual(median(a / b for a, b in zip(before, after)), data[name])

    def test_linear_certificates(self):
        data = read(PANEL / "linear.json")
        earlier = read(INTEGRATION / "beilinson-soule/reduction/benchmarks/linear-pairs.json")
        self.assertEqual(len(data["results"]), 7)
        for row, original in zip(data["results"], earlier["results"], strict=True):
            with self.subTest(case=row["case"]):
                self.assertEqual(row["case"], original["case"])
                self.assertEqual(row["summary"], original["summary"])
                for key in ("baseline_ms", "candidate_ms", "baseline_cpu_ms", "candidate_cpu_ms"):
                    self.assertEqual(len(row[key]), 6)
                    self.assertGreater(min(row[key]), 0)
                self.assertAlmostEqual(median(row["baseline_ms"]) / median(row["candidate_ms"]),
                                       row["median_ratio"])
                a, b, ac, bc = (median(row[field]) for field in
                                ("baseline_ms", "candidate_ms", "baseline_cpu_ms", "candidate_cpu_ms"))
                self.assertIn(f"| {row['case']} | {a:,.2f} | {b:,.2f} | {a/b:.2f}× | "
                              f"{ac:,.2f} | {bc:,.2f} |", self.rows)

    def test_public_forward_results(self):
        data = read(PANEL / "forward.json")
        earlier = read(PANEL.parent / "alpha4/forward.json")
        rows, previous = data.pop("pairs"), earlier.pop("pairs")
        self.assertEqual(data, earlier)
        for row, original in zip(rows, previous, strict=True):
            if row["a"].endswith("_ops"):
                self.assertEqual(row, original)
            else:
                for key in ("family", "cases", "a", "b"):
                    self.assertEqual(row[key], original[key])
                self.assertTrue(0 <= row["wins"] <= row["cases"])
                self.assertGreater(row["geometric_mean"], 0)


if __name__ == "__main__":
    unittest.main()
