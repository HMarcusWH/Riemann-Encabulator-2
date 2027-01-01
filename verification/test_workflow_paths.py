"""Check push and pull request filters against the inputs consumed by the package and guide runners."""

import csv
from fnmatch import fnmatchcase
from pathlib import Path
import re
import subprocess
import tomllib
import unittest

from release_identity import MANIFEST
from replay_documentation_examples import CORE_ARCHIVE_INPUTS, GUIDE, ROOT


VALIDATION = {
    "analytical-integration", "lean-kernel", "mcp", "native-analytic-reference",
    "native-analytic-source", "production-preview", "production-rehearsal",
    "production-scope-draft", "profile-packages", "proof-verifier", "proof-wasi",
    "research-integration", "solver",
}
PR_RECEIPT = "pr-evidence.yml"
WORKFLOWS = ROOT / ".github/workflows"


def branches(source, event):
    """Allow only the reviewed, unfiltered main event syntax."""
    block = source.split(f"\n  {event}:\n", 1)[1]
    lines = []
    for line in block.splitlines():
        if not line.startswith("    "):
            break
        lines.append(line)
    tail = ["    types: [opened, synchronize, reopened, ready_for_review]"] if event == "pull_request" else []
    if not lines or lines[1:] != tail or not re.fullmatch(r"    branches: \[main(?:, [a-z0-9'*./-]+)*\]", lines[0]):
        raise ValueError(f"{event} selector may hide a required check")
    return [s.strip("'") for s in lines[0].split("[")[1][:-1].split(", ")]


def selected(event, branch, action, changes):
    if event == "pull_request" and action not in ("opened", "synchronize", "reopened", "ready_for_review"):
        return set()
    if not changes:
        raise ValueError("the simulation needs a change")
    return {path.name for path in WORKFLOWS.glob("*.yml")
            if f"\n  {event}:\n" in (source := path.read_text(encoding="utf-8"))
            and any(fnmatchcase(branch, pattern) for pattern in branches(source, event))}


def matches(path, patterns):
    return any(path.startswith(pat[:-2]) if pat.endswith("/**") else path == pat for pat in patterns)


class WorkflowCoverage(unittest.TestCase):
    def assert_filters(self, workflow, inputs, unrelated):
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
        fixtures = {path for path in tracked if matches(path, inputs)}
        self.assertTrue(fixtures)
        fixtures.update(pattern.replace("**", "new/nested-file") for pattern in inputs)
        for event, action in (("pull_request", "synchronize"), ("push", "")):
            with self.subTest(event=event, workflow=workflow):
                self.assertIn(workflow, selected(event, "main", action, fixtures))
                self.assertIn(workflow, selected(event, "main", action, {unrelated}))

    def test_apple_compatibility_is_separate(self):
        for name in VALIDATION | {"production-qualification", "synthetic-campaign", "publish-crates"}:
            source = (WORKFLOWS / f"{name}.yml").read_text(encoding="utf-8")
            self.assertNotRegex(source, r"(?im)^[^#\n]*\bmacos(?:-[\w.]+|\s*$)", name)
        apple = (WORKFLOWS / "macos-compatibility.yml").read_text(encoding="utf-8")
        self.assertEqual(apple.split("\non:\n", 1)[1].split("\n\n", 1)[0], "  workflow_dispatch:")
        self.assertIn("runs-on: macos-15", apple)
        self.assertIn("aarch64-apple-darwin", apple)
        for action in re.findall(r"^\s+(?:- )?uses: (\S+)", apple, re.M):
            self.assertRegex(action, r"@[a-f0-9]{40}$")

    def test_expanded_event_inventory(self):
        path = ROOT / "verification/measurements/alpha13/trigger-probes.csv"
        with path.open(encoding="utf-8") as handle:
            probes = list(csv.DictReader(handle))
        self.assertEqual(len(probes), 87)
        for row in probes:
            with self.subTest(row=row):
                actual = selected(row["event"], row["branch"], row["action"], [row["changed_path_or_case"]])
                # Preserve the frozen 13-workflow probe inventory. The PR receipt
                # consumes those reports and must never wait for itself.
                retain = row["event"] == "pull_request" and row["branch"] == "main" and bool(row["matches"])
                self.assertEqual(PR_RECEIPT in actual, retain)
                actual.discard(PR_RECEIPT)
                self.assertEqual(sorted(actual), row["matches"].split(" | ") if row["matches"] else [])
                self.assertEqual(len(actual), int(row["workflows"]))
                if row["branch"] == "main":
                    self.assertEqual(actual, {name + ".yml" for name in VALIDATION})

    def test_stable_summaries_and_action_pins(self):
        for wf in VALIDATION:
            source = (WORKFLOWS / f"{wf}.yml").read_text(encoding="utf-8")
            self.assertIn("\n  workflow_dispatch:", source)
            summary = "summary" if wf == "research-integration" else "accepted"
            self.assertIn("    if: always()", source.split(f"\n  {summary}:\n")[1])
            for action in re.findall(r"^\s+(?:- )?uses: (\S+)", source, re.M):
                self.assertRegex(action, r"@[a-f0-9]{40}$")

    def test_rename_and_beyond_host_window(self):
        for changes in (["old/name", "companions/solver/new-checker.rs"],
                        [f"docs/{i}.md" for i in range(330)] + [MANIFEST]):
            self.assertEqual(selected("pull_request", "main", "synchronize", changes),
                             {name + ".yml" for name in VALIDATION} | {PR_RECEIPT})

    def test_receipt_is_read_only_and_separate(self):
        source = (WORKFLOWS / PR_RECEIPT).read_text(encoding="utf-8")
        self.assertNotIn("pull_request_target", source)
        self.assertNotIn(": write", source)
        self.assertIn('verification/ci_acceptance.py --event pull_request', source)
        self.assertIn('--pr "$PR" --head "$HEAD_SHA" --sha "$GITHUB_SHA" --wait', source)
        self.assertIn("if-no-files-found: error", source)
        self.assertIn("accepted-pr-", source)
        for action in re.findall(r"^\s+(?:- )?uses: (\S+)", source, re.M):
            self.assertRegex(action, r"@[a-f0-9]{40}$")

    def test_reject_outer_filters(self):
        template = "on:\n  push:\n    branches: [main]\n"
        for edit in ("    paths: ['src/**']", "    paths-ignore: ['docs/**']", "    tags: ['v*']"):
            with self.assertRaises(ValueError):
                branches(template + edit, "push")

    def test_integration_replay_inputs(self):
        self.assert_filters("analytical-integration.yml", {
            "qa/integration/**", "verification/compare_research_routes.py", "check_build.py",
            "profiles/finite-combinatorics/src/**", "profiles/finite-combinatorics/Cargo.toml",
            "profiles/finite-combinatorics/Cargo.lock",
        }, "profiles/finite-combinatorics/README.md")

    def test_root_package_includes(self):
        manifest = tomllib.loads((ROOT / "Cargo.toml").read_text(encoding="utf-8"))
        inputs = {path.removeprefix("/") for path in manifest["package"]["include"]}
        self.assert_filters("profile-packages.yml", inputs, "companions/discovery/README.md")

    def test_mathematical_companions(self):
        self.assert_filters("profile-packages.yml", {
            "companions/discovery/rust/**", "companions/theorems/**", "companions/accumulation/**",
            "verification/mathematical_consumer.rs", "verification/replay_mathematical_companions.py",
            "verification/test_mathematical_companions.py", "docs/MATHEMATICAL_COMPANIONS.md",
            "research/accumulation/bank/BANK.sha256", "companions/discovery/native/Cargo.toml",
            "research/recurrence-benchmarks/poly/results/inputs.json.gz",
            *(f"research/accumulation/bank/data/{i}.json" for i in ("07", "08", "final")),
        }, "research/accumulation/engine/src/main.rs")

    def test_publisher_inputs(self):
        self.assert_filters("profile-packages.yml", {
            "verification/publish_crates.py", "verification/test_publish_crates.py",
            ".github/workflows/publish-crates.yml", "verification/production_hosted.py",
            "verification/rehearse_alpha2.py", MANIFEST,
            "verification/review_bundle.py", "verification/qualification_support.py",
            "verification/native_analytic_reference/Cargo.lock", "companions/discovery/native/Cargo.lock",
            "companions/solver/Cargo.lock", "companions/mcp/native/Cargo.lock",
            "verification/release_scope.json", "verification/epochs/production-selection.json",
            "verification/replay_integration.py", "verification/test_integration.py",
            "verification/research/**", "qa/integration/**", ".github/workflows/research-integration.yml",
        }, "companions/discovery/README.md")

    def test_guide_inputs(self):
        # Both replay the shared proof setup in step 2 before testing a delivery.
        shared = {
            GUIDE.relative_to(ROOT).as_posix(), "companions/proof-runtime/**",
            "companions/proof-verifier/**", "verification/replay_documentation_examples.py",
            "verification/replay_rust_proof_verifier.py", "verification/check_proof_v1.py",
            "verification/check_proof_v1_batch.py", "verification/check_rust_proof_verifier.mjs",
            "verification/check_conditional_proof.py", "verification/test_check_conditional_proof.py",
            "verification/test_check_proof_v1.py",
            "verification/test_workflow_paths.py", "rust-toolchain.toml",
        }
        self.assert_filters("proof-wasi.yml", shared | {
            "verification/replay_zeta23.py", "verification/check_zeta23_wasi.mjs",
            "docs/ZETA23_CASE_STUDY.md", "verification/check_conditional_wasi.mjs",
            "verification/check_sparse_linear.py", "verification/test_sparse_linear.py",
            "companions/python-sdk/src/**", "qa/integration/beilinson-soule/obstruction-d5/**",
        }, "companions/python-sdk/README.md")
        inputs = {path + "/**" if (ROOT / path).is_dir() else path for path in CORE_ARCHIVE_INPUTS}
        inputs.update(shared)
        inputs.update({"companions/python-sdk/**", "verification/test_documentation_examples.py",
                       "companions/discovery/analysis/analysis_cli.py", "companions/discovery/analysis/comb.py",
                       "verification/replay_python_wheel.py", "verification/check_python_proof_sdk.py",
                       "verification/compare_proof_construction.mjs", "verification/preview_preflight.py"})
        self.assertIn("examples/rational_arithmetic.rs", inputs)
        self.assert_filters("proof-verifier.yml", inputs, "examples/math_benchmark.rs")


if __name__ == "__main__":
    unittest.main()
