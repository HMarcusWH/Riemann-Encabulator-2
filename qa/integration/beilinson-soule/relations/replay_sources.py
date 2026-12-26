"""Reproduce the upstream controls from pinned Git blobs in a fresh directory.

Use a trusted local BS Git repository and Python with python-flint and SymPy.
No working-tree code, upstream certificate output or network access is needed.
The upstream programs depend on assert and are separate from RE2 verification.
"""

import argparse
import ast
import subprocess
import sys
import tempfile
from pathlib import Path

BS = "e639d12716cb8626b615a9c94b430b1246593dbd"
SIX = "e0cca2bf8e2d964a9b51d17b89c60e6c12268f7f"
RUN = {
    "w3_obstruction": ([], "256 C4 tuples, witness = 8"),
    "w3_finite": ([], "OK: formal rows"),
    "w3_split": ([], "full R3 including constants"),
    "w3_cubic": (["--full"], "OK: split cubic move"),
    "w3_pairs": ([], "OK: two-pair relations"),
    "w3_quartic": ([], "all three leading terms"),
    "horner": ([], "walk lengths [9, 12, 4]"),
    "w3_six": ([], "OK"),
}
SUPPORT = ("w3torus", "w3local", "w3_rank", "w3ring", "w3_unit", "w3_skew", "w3_wedge")


def replay(repo):
    if not __debug__:
        raise SystemExit("Pinned programs require Python assertions. Remove -O and -OO.")
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        for name in (*RUN, *SUPPORT, "pilot"):
            path = "campaign22/pilot/pilot.py" if name == "pilot" else f"roadmap/{name}.py"
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            pin = SIX if name == "w3_six" else BS
            data = subprocess.check_output(
                ["git", "--no-replace-objects", "-C", str(repo), "show", f"{pin}:{path}"]
            )
            dest.write_bytes(data)
        for name, (args, success) in RUN.items():
            task = subprocess.run(
                [sys.executable, "-B", f"roadmap/{name}.py", *args],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=300,
            )
            if task.returncode or success not in task.stdout:
                raise RuntimeError(f"{name} failed: {task.stdout} {task.stderr}")
            if name == "w3_cubic":
                rows = {
                    int(line.split()[0]): ast.literal_eval(line.split(" ", 1)[1]).get("normalized", 0)
                    for line in task.stdout.splitlines()
                    if line and line[0].isdigit()
                }
                if rows != {2: 0, 3: 1, 5: 16, 7: 119, 8: 252, 9: 478, 11: 1357, 13: 3116}:
                    raise ValueError(f"normalized cubic counts {rows}")
            print(task.stdout, end="", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    replay(parser.parse_args().repo)
