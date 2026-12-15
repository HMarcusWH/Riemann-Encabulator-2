"""Audit the distributed analytical build, offline, using Python 3.12+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DISCOVERY = ROOT / "companions/discovery"
ANALYSIS = DISCOVERY / "analysis"
SAMPLES = ROOT / "qa/analysis/samples"
COVERAGE = SAMPLES.parent / "coverage.json"
sys.path.insert(0, str(ANALYSIS))
import analysis_cli as api


def run(directory, *args, **environment):
    subprocess.run([sys.executable, "-B", *args], cwd=directory, check=True,
                   env={**os.environ, **environment})


def reject_adverse(goal, evidence):
    key = api.digest(goal)
    if set(evidence["proofs"]) != {key}:
        raise ValueError(f"{goal['kind']} fixture lacks a unique proof for its goal")
    malformed = {**evidence, "proofs": {key: None}}
    for changed in ({**evidence, "target": "0" * 64}, malformed):
        try:
            api.replay(goal, changed)
        except (ValueError, TypeError, IndexError, KeyError, AttributeError):
            continue
        raise ValueError(f"{goal['kind']} accepted a substituted goal or malformed proof")


def audit_analytical_coverage():
    coverage = api.read(COVERAGE, api.GOAL_BYTES)
    archived = coverage["archived"]
    dynamic = coverage["dynamic"]
    parts = ("goal", "proof", "result")
    if coverage["format"] != "encabulator-analytical-coverage-v1" or len(archived) != 31:
        raise ValueError("incomplete historical analytical coverage manifest")
    expected = {f"{fixture}.{part}.json" for fixture in archived for part in parts}
    if {path.name for path in SAMPLES.glob("*.json")} != expected:
        raise ValueError("missing or unexpected historical fixture")
    covered = set()
    for fixture, identities in archived.items():
        if not re.fullmatch(r"[0-9]{2}-[a-z-]+", fixture) or set(identities) != set(parts):
            raise ValueError(f"invalid historical fixture on the coverage manifest {fixture}")
        files = {part: SAMPLES / f"{fixture}.{part}.json" for part in parts}
        for part, file in files.items():
            with file.open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != identities[part]:
                    raise ValueError(f"historical fixture digest differs {file.name}")
        goal = api.read(files["goal"], api.GOAL_BYTES)
        if goal["kind"] != fixture[3:]:
            raise ValueError(f"historical fixture kind differs {fixture}")
        evidence = api.read(files["proof"], api.EVIDENCE_BYTES)
        if api.wire(api.replay(goal, evidence)) != files["result"].read_bytes():
            raise ValueError(f"unexpected historical claim {fixture}")
        reject_adverse(goal, evidence)
        covered.add(goal["kind"])
    if covered & dynamic.keys() or covered | dynamic.keys() != api.PROFILES.keys():
        raise ValueError("coverage manifest differs from the analytical dispatch")
    for kind, row in dynamic.items():
        goal = row["goal"]
        if goal["kind"] != kind or api.digest(goal) != row["goalSha256"]:
            raise ValueError(f"dynamic goal identity differs {kind}")
        evidence = api.construct(goal)
        result = api.replay(goal, evidence)
        if api.digest(result) != row["resultSha256"]:
            raise ValueError(f"dynamic result identity differs {kind}")
        reject_adverse(goal, evidence)
    print(f"Replayed {len(archived)} historical receipts and {len(dynamic)} current dynamic goals "
          f"covering {len(api.PROFILES)} analytical kinds, with adverse controls", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", action="store_true", help="include domain and strategy regression tests")
    parser.add_argument("--native", type=Path, metavar="EXECUTABLE",
                        help="also test a built analytical Rust checker")
    parser.add_argument("--native-delivery", type=Path, metavar="DIRECTORY",
                        help="also replay the proof guides with a staged verifier and Python SDK wheel")
    args = parser.parse_args()
    if args.native_delivery:
        delivery = args.native_delivery.resolve()
        if not all((delivery / name).is_dir() for name in ("staged", "python-sdk")):
            parser.error("--native-delivery requires a verifier evidence directory with staged/ and python-sdk/")
        print("Proof runtime and installed SDK documentation", flush=True)
        run(ROOT, "verification/test_documentation_examples.py")
        run(ROOT, "verification/replay_documentation_examples.py", "--native-delivery", str(delivery),
            CARGO_NET_OFFLINE="true")
    manifest = ROOT / "MANIFEST.sha256"
    if manifest.exists():
        entries = manifest.read_text(encoding="utf-8").splitlines()
        for line in entries:
            sha, name = line.split("  ", 1)
            file = (ROOT / name).resolve()
            if not file.is_relative_to(ROOT) or hashlib.sha256(file.read_bytes()).hexdigest() != sha:
                raise ValueError("file mismatch in " + name)
        print("Verified", len(entries), "file hashes", flush=True)
    audit_analytical_coverage()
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
    run(ROOT, "verification/replay_discovery_lean.py", "audit")
    if args.tests:
        print("Analytical regression tests", flush=True)
        run(ANALYSIS, "-m", "unittest", "discover")
        print("Discovery and strategy regression tests", flush=True)
        run(DISCOVERY, "-m", "unittest", "test_integration", "test_verify",
            "test_synthetic_fixtures", "test_synthetic_width_benchmark", "test_replay_synthetic_study",
            "test_campaign", "test_campaign_challenges", "test_study_report", "test_strategy_study",
            "test_study_products", "test_study_ablation",
            "strategy.test_research_routes", "strategy.test_research_budget",
            "strategy.test_positive_real_search", "strategy.test_commuting_words",
            "strategy.test_poly",
            "strategy.test_product", "strategy.test_displacement", "strategy.test_blocks",
            "strategy.test_strategy", "strategy.test_refinement", "strategy.test_scored_refinement")
        run(ROOT, "verification/test_pivot_policies.py")
        print("Fixed synthetic width qualification", flush=True)
        study = ROOT / "target/synthetic-width"
        run(DISCOVERY, "synthetic_width_benchmark.py", "--study", study, "--check-baseline")
        archived = ROOT / "qa/analysis/synthetic-width-v2.evidence.json"
        if (study / "evidence.json").read_bytes() != archived.read_bytes():
            raise ValueError("synthetic evidence differs from the archived study")
        run(DISCOVERY, "replay_synthetic_study.py", archived)
    if args.native:
        run(ROOT, "companions/analytic-core/cross_check.py",
            str(args.native.resolve()), str(ANALYSIS))
    print("Build checks passed")


if __name__ == "__main__":
    main()
