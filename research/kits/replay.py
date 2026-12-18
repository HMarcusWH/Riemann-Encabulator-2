"""Run the research kits in isolated Python processes from a source checkout."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STANDARD = ("archive", "overlap", "graphs", "spectral")
ALL = STANDARD + ("finite", "stability")


def digests():
    """Fingerprint the scripts, fixtures and original study inputs used here."""
    paths = {p for p in HERE.rglob("*")
             if p.suffix in {".json", ".jsonl", ".py", ".txt"}}
    paths.update(ROOT / p for p in json.loads((HERE / "archive/inputs.json").read_bytes()))
    paths.update(ROOT / "companions/discovery" / name
                 for name in ("discover.py", "verify.py", "analysis/minrank.py"))
    paths.update(ROOT / "research/accumulation/ca" / name
                 for name in ("discover.py", "verify.py", "SEARCH.sha256", "certificates.json"))
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stdlib", action="store_true", help="four kits without NumPy or SciPy")
    mode.add_argument("--full", action="store_true", help="add law discovery and direct ring tests")
    parser.add_argument("--out", type=Path, help="write JSON after success to a new file")
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("choose a new path for the receipt")
    plan = STANDARD if args.stdlib else ALL
    extra = {"overlap": ["--discover"], "stability": ["--direct"]} if args.full else {}
    receipt = {"python": sys.version, "sha256": digests(), "checks": []}
    if not args.stdlib:
        receipt["packages"] = {p: version(p) for p in ("numpy", "scipy")}
    for name in plan:
        cmd = ["-IB", f"research/kits/{name}/replay.py", *extra.get(name, [])]
        print(f"\n[{name}]", flush=True)
        result = subprocess.run([sys.executable, *cmd], cwd=ROOT, check=True,
                                env=dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"),
                                stdout=subprocess.PIPE, text=True)
        print(result.stdout, end="", flush=True)
        receipt["checks"].append({"args": cmd, "stdout": result.stdout})
    if args.out:
        with args.out.open("x", encoding="utf-8") as file:
            json.dump(receipt, file, indent=2)
            file.write("\n")
    print(f"\n{len(plan)} kits passed")


if __name__ == "__main__":
    main()
