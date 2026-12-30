"""Check the frozen strategy table against the current registry without changing the archive."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
BUILDER = Path("verification/measurements/alpha11/coverage.py")
REGISTRY = Path("companions/solver/data/composition.json")
DOC = Path("docs/ALPHA11-COVERAGE.md")


def render():
    frozen = (ROOT / REGISTRY).with_name("composition-alpha12.json")
    before = json.loads(frozen.read_bytes())
    live = json.loads((ROOT / REGISTRY).read_bytes())
    if (len(before["contracts"]) != 24 or len(before["rules"]) != 31
            or len(live["contracts"]) != 42 or len(live["rules"]) != 49
            or not all(live["contracts"].get(k) == v for k, v in before["contracts"].items())
            or not all(live["rules"].count(r) == 1 for r in before["rules"])):
        raise ValueError("the current catalogue changed a pre-calculus contract or strategy")
    with tempfile.TemporaryDirectory() as temp:
        staging = Path(temp)
        for path in (BUILDER, REGISTRY, DOC):
            (staging / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / BUILDER, staging / BUILDER)
        shutil.copyfile(frozen, staging / REGISTRY)
        subprocess.run([sys.executable, "-IBS", str(staging / BUILDER)], cwd=temp, check=True)
        heading, rows = (staging / DOC).read_bytes().decode().split("\n\n", 1)
    note = ("These 24 subjects and 31 strategies predate Alpha 13. See the [complete composition guide]"
            "(SOLVER_COMPOSITION.md) for all 42 subjects and 49 strategies, including the new calculus routes.")
    return (heading + "\n\n" + note + "\n\n" + rows.replace(
        BUILDER.as_posix(), "verification/measurements/alpha13/legacy_coverage.py")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = render()
    if args.check:
        if expected != (ROOT / DOC).read_bytes():
            raise SystemExit("legacy strategy table is stale")
    else:
        (ROOT / DOC).write_bytes(expected)
