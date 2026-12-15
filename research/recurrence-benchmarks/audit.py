"""Recheck the comparison records without overwriting them or timing a solver."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(folder, script, *args):
    subprocess.run([sys.executable, "-IB", script, *args], cwd=HERE / folder, check=True)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    run("poly", "audit.py", ROOT)
    run("short", "audit.py")
    run("universal", "audit.py")
    run("learning", "audit.py", ROOT, "results")
    # Rebuild the dense tables from the raw rows. Never update tracked evidence in CI.
    with tempfile.TemporaryDirectory() as work:
        original = HERE / "dense/results"
        for name in ("predictions.json.gz", "times.csv.gz"):
            shutil.copyfile(original / name, Path(work) / name)
        run("dense", "summarize.py", work)
        for name in ("summary.json", "diagnostics.json"):
            if (Path(work) / name).read_bytes() != (original / name).read_bytes():
                raise ValueError(f"Dense replay differs from {name}")
    # Recompute the sparsity and one-error examples with the actual worker.
    subprocess.run(
        ["bash", HERE / "controls/run.sh", ROOT],
        env={**os.environ, "PYTHON": sys.executable},
        check=True,
    )
    print("All six recurrence comparisons checked. No speed thresholds were applied.")


if __name__ == "__main__":
    main()
