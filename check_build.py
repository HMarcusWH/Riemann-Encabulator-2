"""Audit the distributed analytical build, offline, using Python 3.12+."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DISCOVERY = ROOT / "companions/discovery"
ANALYSIS = DISCOVERY / "analysis"
SAMPLES = ROOT / "qa/analysis/samples"
sys.path.insert(0, str(ANALYSIS))
import analysis_cli as api


def run(directory, *args):
    subprocess.run([sys.executable, "-B", *args], cwd=directory, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", action="store_true", help="include domain and strategy regression tests")
    parser.add_argument("--native", type=Path, metavar="EXECUTABLE",
                        help="also test a built analytical Rust checker")
    args = parser.parse_args()
    manifest = ROOT / "MANIFEST.sha256"
    if manifest.exists():
        entries = manifest.read_text(encoding="utf-8").splitlines()
        for line in entries:
            sha, name = line.split("  ", 1)
            file = (ROOT / name).resolve()
            if not file.is_relative_to(ROOT) or hashlib.sha256(file.read_bytes()).hexdigest() != sha:
                raise ValueError("file mismatch in " + name)
        print("Verified", len(entries), "file hashes", flush=True)
    goals = sorted(SAMPLES.glob("*.goal.json"))
    if len(goals) != 31:
        raise ValueError("incomplete sample inventory")
    for path in goals:
        proof = path.with_name(path.name.replace(".goal.", ".proof."))
        result = path.with_name(path.name.replace(".goal.", ".result."))
        goal = api.read(path, api.GOAL_BYTES)
        evidence = api.read(proof, api.EVIDENCE_BYTES)
        if api.wire(api.replay(goal, evidence)) != result.read_bytes():
            raise ValueError("unexpected claim for " + path.name)
    print("Replayed all 31 analytical receipts against independent goal files", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "fresh.proof.json"
        source = SAMPLES / "29-hidden-rank.goal.json"
        for action in ("prove", "verify"):
            run(ANALYSIS, "analysis_cli.py", action, source, output)
        bad = json.loads(output.read_bytes())
        bad["target"] = "0" * 64
        output.write_bytes(api.wire(bad))
        rejection = subprocess.run([sys.executable, "-B", "analysis_cli.py", "verify",
                                    source, output], cwd=ANALYSIS, capture_output=True)
        if rejection.returncode != 2 or json.loads(rejection.stdout)["status"] != "rejected":
            raise ValueError("target substitution was accepted")
    for folder in ("formal", "optimality-lean", "optimality-lean/dual", "composition-lean",
                   "composition-lean/source-transfer"):
        run(ANALYSIS / folder, "replay.py", "audit")
    if args.tests:
        run(ANALYSIS, "-m", "unittest", "discover")
        run(DISCOVERY, "-m", "unittest", "test_integration", "test_verify", "strategy.test_poly",
            "strategy.test_product", "strategy.test_displacement", "strategy.test_blocks",
            "strategy.test_strategy", "strategy.test_refinement")
        run(DISCOVERY, "strategy/formal/replay.py", "audit")
        run(DISCOVERY, "strategy/formal/coefficient_replay.py", "audit")
    if args.native:
        run(ROOT, "companions/analytic-core/cross_check.py",
            str(args.native.resolve()), str(ANALYSIS))
    print("Build checks passed")


if __name__ == "__main__":
    main()
