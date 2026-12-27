"""Repeat the planner panel with and without the support screen."""

import json
from pathlib import Path
import runpy
from unittest.mock import patch

from encabulator_mcp.backends import configure
from encabulator_mcp import recurrence_planner


def main():
    configure()
    benchmark = runpy.run_path(str(Path("companions/mcp/tests/recurrence_benchmark.py").resolve()))["benchmark"]
    times = dict(direct=[], screened=[], unscreened=[])
    for run in range(5):
        order = ["screened", "unscreened"]
        if run % 2:
            order.reverse()
        for kind in order:
            if kind == "unscreened":
                with patch.object(recurrence_planner, "_support_screen", lambda *_: (None, None)):
                    panel = benchmark()
            else:
                panel = benchmark()
            if panel["comparison"]["both"] != 50:
                raise ValueError("Both arms must establish every model before recording times")
            totals = panel["totals"]
            times[kind].append(totals["planner"]["total_with_replay_ns"] / 1e6)
            times["direct"].append(totals["direct"]["total_with_replay_ns"] / 1e6)
    print(json.dumps(times))


if __name__ == "__main__":
    main()
