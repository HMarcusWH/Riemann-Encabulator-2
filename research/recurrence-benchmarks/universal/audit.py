"""Audit recorded observations, laws and timing aggregates with Python's standard library."""

import json
from collections import defaultdict
from pathlib import Path
from statistics import median

if not __debug__:
    raise RuntimeError("Enable assertions by omitting -O")


def load(folder):
    folder = Path(__file__).parent / folder
    summary = json.loads((folder / "summary.json").read_text())
    digest = (folder / "input.sha256").read_text().strip()
    assert digest == summary["input_sha256"]
    pairs = defaultdict(list)
    rows = [json.loads(x) for x in (folder / "cases.jsonl").read_text().splitlines()]
    assert len(rows) == 200 and summary["rounds"] == 12
    for row in rows:
        n, d = row["n"], row["d"]
        assert n in (8, 12, 16, 24, 32) and 2 <= d < n and n % d == 0
        assert row["y"] == [int(i % d == 0) for i in range(2 * n)]
        assert row["scalar"] == [-1] + [0] * (d - 1) + [1]
        r = n if row["full"] else d
        assert row["universal"] == [-1] + [0] * (r - 1) + [1]
        assert row["fits_all"] == (r == d)
        assert len(row["times_ns"]) == 3
        assert all(len(x) == 12 and min(x) > 0 for x in row["times_ns"])
        pairs[row["pair"]].append(row)
    assert len(pairs) == 100
    for a, b in pairs.values():
        assert a["y"] == b["y"] and a["universal"] != b["universal"]
    for key in ["all", "reduced", "full"]:
        sub = [x for x in rows if key == "all" or x["full"] == (key == "full")]
        groups = summary[key]
        assert groups["n"] == len(sub)
        cols = [[median(x["times_ns"][k]) for x in sub] for k in range(3)]
        for col, method in zip(
            cols, ["discovery_and_replay", "probe_hankel_and_replay", "scalar_fit_only"]
        ):
            assert groups["median_us"][method] == median(col) / 1000
            assert groups["total_ms"][method] == sum(col) / 1e6
        ratios = [v / u for u, v in zip(*cols[:2])]
        assert median(ratios) == groups["median_paired_probe_over_direct"]
        assert sum(r > 1 for r in ratios) == groups["direct_faster"]
    for x in rows:
        del x["times_ns"]
    return digest, rows


assert load("results") == load("repeat")
print("Two runs, identical inputs and outcomes. Checked 100 pairs and all timing aggregates.")
