"""Recompute the follow-up totals. No wall-clock observation gates acceptance."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import unittest

PANEL = Path(__file__).with_name("measurements") / "2026-12-27-followup"


def read(name):
    return json.loads((PANEL / (name + ".json")).read_bytes())


class CheckedPerformance(unittest.TestCase):
    def test_ordered_words(self):
        rows = read("span")
        for group, row in rows.items():
            prior, current = [row["totals"][p] for p in ("quotient-auto", "quotient-span")]
            self.assertEqual((row["losses"], row["lost"]), (0, []))
            self.assertEqual(row["gains"], current["verified"] - prior["verified"])
            for arm in (prior, current):
                self.assertEqual(arm["aggregate_work"], arm["work"] + arm["auxiliary_work"]
                                 + arm["fresh_admission_work"])
                if group == "cancellation" or group.endswith("/100000"):
                    self.assertEqual(arm["verified"], row["cases"])
        self.assertEqual([rows[group]["gains"] for group in
                          ("development/600", "heldout/600", "additional")], [72, 216, 89])

    def test_recurrence(self):
        result = read("recurrence")
        self.assertEqual(result["fresh"], {"distinct_laws": 400, "laws_seen_before": 0})
        for name, count, hits in [("primary", 1000, 909), ("fresh_a", 200, 140), ("fresh_b", 200, 122)]:
            panel = result["panels"][name]
            self.assertEqual(panel["models"], count)
            for key, arm in panel["arms"].items():
                self.assertEqual(arm["verified"], hits if key == "screen_only" else count)
                self.assertEqual(arm["recovered"], count-hits if key == "screen_then_full" else 0)
                data = arm["by_rotation"]
                for clock, trials in data.items():
                    self.assertEqual(len(trials), 4)
                    self.assertEqual(median(trials), arm["median"][clock])
                for i, t in enumerate(data["total_ns"]):
                    self.assertEqual(t, sum(data[k][i] for k in data if k != "total_ns"))
        retries = read("planner_limits")
        self.assertEqual(retries["outcomes"]["degree+count+budget"], {"both": 240})
        self.assertEqual(retries["outcomes"]["restricted"]["both"] + retries["retries"]["retry/verified"]
                         + retries["retries"]["retry_wider/verified"], retries["models"])
        first, repeat = read("paired_route"), read("routes-repeat")
        for key in ("baseline", "cases_sha256", "per_scope", "sample_evidence_sha256"):
            self.assertEqual(first[key], repeat[key])
        self.assertEqual(first["cases_sha256"], read("route_selection20")["cases_sha256"])
        for trial in first, repeat:
            self.assertEqual(set(trial["timing"]), {"given_initial_state", "all_states", "samples"})
            for arm in trial["timing"].values():
                self.assertEqual(set(arm), {"baseline", "current"})
                for sample in arm.values():
                    self.assertEqual(len(sample["runs_ns"]), 6)
                    self.assertEqual(median(sample["runs_ns"]), sample["median_ns"])

    def test_batches(self):
        for run in read("checked_batches")["samples"]:
            self.assertEqual(median(run["ns"])/run["items"], run["median_ns_per_item"])
        for result in read("workers"):
            self.assertEqual((result["target_count"], result["work"]["portable_checks"]), (50, 50))
            self.assertEqual(result["work"]["source_checks"], 1)
            self.assertLessEqual(result["request_bytes"], 256*1024)
            self.assertLessEqual(result["response_bytes"], 512*1024)
        pairs = read("planner_pairs")
        for arm, totals in pairs["totals"].items():
            times = pairs["runs"][arm]
            self.assertEqual(totals["work"]["portable_checks"], 50)
            for sample in times:
                self.assertEqual(sample["total_ns"], sample["search_and_check_ns"] + sample["replay_ns"])
            for key, value in totals["median_ns"].items():
                self.assertEqual(value, median(t[key] for t in times))

    def test_analytic_scope(self):
        self.assertEqual(read("qualification")["samples"], {"conditional": 2, "established": 33})
        analytics = read("analytic_replay")
        self.assertEqual(analytics["rejections"], 6*len(analytics["samples_ns"]["cold"]))
        paired = analytics["paired"]
        self.assertEqual(paired["ratio_of_medians"],
                         median(paired["build_ns"]["before"])/median(paired["build_ns"]["after"]))
        report = read("filter")
        self.assertEqual((report["exactUnchanged"], report["tightened"], report["totalCases"]), (40, 23, 63))
        intervals = {row["case"]: row for row in report["cases"]}
        self.assertEqual(len(intervals), 23)
        self.assertEqual(report["maxRelativeGap"],
                         [max(r[k] for r in intervals.values()) for k in ("control", "refined")])
        exclusions = read("separation")
        self.assertEqual(exclusions["portableDigits"], 256)
        self.assertEqual(exclusions["cases"].keys(), intervals.keys())
        packets = read("filter-consumers")
        self.assertEqual(len(packets), 63)
        consumers = {item["id"]: item for item in packets}
        self.assertEqual(len(consumers), 63)
        self.assertEqual(len({item["goalSha256"] for item in packets}), 63)
        for key, data in exclusions["cases"].items():
            packet = consumers["panel-" + key]
            self.assertEqual(packet["proofSha256"], data["proofSha256"])
            self.assertEqual(packet["work"], intervals[key]["work"][1])
            self.assertLess(0, intervals[key]["refined"])
            self.assertLess(intervals[key]["refined"], intervals[key]["control"])
            left, right = map(Fraction, data["neighbours"])
            self.assertEqual(right.numerator*left.denominator - left.numerator*right.denominator, 1)
            self.assertGreaterEqual(left.denominator + right.denominator, 10**256)

    def test_proof_scope(self):
        for route, row in read("parallel")["byRoute"].items():
            self.assertEqual((row["attempted"], row["wrongAccepts"], row["unexpectedFailures"]), (6, 0, 0))
            self.assertEqual((row["established"], row["rejected"], row["resourceLimited"]),
                             (4, 2, 0) if route == "direct" else (3, 2, 1))
        self.assertEqual(Counter(r["status"] for r in read("lie").values()),
                         {"proved": 2, "impossible_in_class": 4})
        predictions = read("sequences")
        self.assertEqual(predictions["universal_claims"], 0)
        self.assertEqual(Counter(r["status"] for r in predictions["rows"]),
                         {"matched_48": 39, "mismatch": 6, "abstained": 1})

    def test_rust_and_affine(self):
        native = read("native")
        for k, count in native["calls_per_trial"].items():
            self.assertEqual(native["median_ns_per_call"][k], median(t[k] for t in native["elapsed_ns"])/count)
        reduction = native["reduction"]
        for name, ratio in reduction["paired_speedup"].items():
            arms = [reduction["batch_ns"][a][name] for a in ("base", "candidate")]
            self.assertEqual(len(arms[0]), 32)
            self.assertEqual(ratio, median(x/y for x, y in zip(*arms, strict=True)))
        first, repeat = read("affine"), read("affine-repeat")
        self.assertEqual(first["checker_sha256"], repeat["checker_sha256"])
        self.assertEqual(sum(len(row["rejections"]) for row in first["results"]), 35)
        for a, b in zip(first["results"], repeat["results"], strict=True):
            for key in ("n", "shape", "certificate_sha256", "rejections"):
                self.assertEqual(a[key], b[key])
            for result in a, b:
                for mode in ("warm", "cold"):
                    row = result[mode]
                    clocks = row["wall_ns"]
                    ratios = [x/y for x, y in zip(clocks["base"], clocks["candidate"], strict=True)]
                    self.assertEqual(len(ratios), 16 if mode == "warm" else 8)
                    self.assertEqual(row["wall_ns_paired_speedup"], median(ratios))
                    self.assertEqual(row["wall_ns_wins"], sum(r > 1 for r in ratios))
        routed = read("d1-routed")
        self.assertEqual(len(routed["cases"]), 6)
        for case in routed["cases"].values():
            order, _, rhs = case["shape"]
            self.assertEqual(case["selected"], "packed" if order < 10 and rhs > 1 else "dixon")
            for lane in case["lanes"].values():
                for key in ("checked_solve_ns", "common_recheck_ns"):
                    times = sorted(-(-s[key]//s["iterations"]) for s in lane["samples"])
                    self.assertEqual(len(times), 12)
                    self.assertEqual(lane["latency_summary"][key+"_per_iteration"]["p50"], times[5])


if __name__ == "__main__":
    unittest.main()
