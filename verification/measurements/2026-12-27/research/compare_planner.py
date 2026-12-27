"""Rotate the earlier planner and the current planner on the same installed dependencies."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic_ns
from unittest.mock import patch

from encabulator_mcp.backends import configure
from encabulator_mcp import laws, recurrence_planner, registry

BASE = "bafe91a443ef0e69ce2871836dfccc3325273f4d"
MODULE = "companions/mcp/src/encabulator_mcp/recurrence_planner.py"
SOURCE = "9cdeeeb393ddcdd0a48b70b8"


def earlier_planner():
    body = subprocess.check_output(["git", "show", f"{BASE}:{MODULE}"])
    if sha256(body).hexdigest() != "d3fb61828780619cf57cb24a783cdd16eee670796a21882151582deb2ed6860e":
        raise RuntimeError("Unexpected baseline planner")
    with TemporaryDirectory() as work:
        script = Path(work) / "baseline.py"
        script.write_bytes(body)
        spec = spec_from_file_location("encabulator_mcp.baseline", script)
        module = module_from_spec(spec)
        # Importing another planner must not register the same MCP tool twice.
        with patch.object(registry, "tool", lambda fn: fn):
            spec.loader.exec_module(module)
        return module


def main():
    configure()
    arms = {"earlier": earlier_planner(), "current": recurrence_planner}
    models, laws08, _, _ = laws._generation("08", SOURCE)
    support = dict(id=SOURCE, model=models[SOURCE], taps=laws08[SOURCE], transform="support")
    targets, references, _, _ = laws._generation("final", None)
    if len(targets) != 50:
        raise RuntimeError("Expected the archived final panel")
    timings = {name: [] for name in arms}
    for run in range(7):
        reports = {}
        for name in (reversed(arms) if run % 2 else arms):
            planner = arms[name].native_plan_recurrence
            start = monotonic_ns()
            rows = {k: planner(v, 16, 32, source=support, fit_budget=32, compare=True) for k, v in targets.items()}
            elapsed = monotonic_ns() - start
            if run:
                timings[name].append(elapsed)
            for key, row in rows.items():
                if row["comparison"]["outcome"] != "both" or row["taps"] != references[key]:
                    raise RuntimeError("Unexpected result for " + key)
            reports[name] = rows
        if reports["earlier"] != reports["current"]:
            raise RuntimeError("Planner reports differ")
    ratio = median(x / y for x, y in zip(timings["earlier"], timings["current"], strict=True))
    print(json.dumps(dict(baseline_module_revision=BASE, batch_ns=timings, median_paired_earlier_over_current=ratio)))


if __name__ == "__main__":
    main()
