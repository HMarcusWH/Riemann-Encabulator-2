"""Check push and pull request filters against the inputs consumed by the package and guide runners."""

from pathlib import Path
import re
import subprocess
import tomllib
import unittest

from replay_documentation_examples import CORE_ARCHIVE_INPUTS, GUIDE, ROOT


def filters(workflow, event):
    # These two workflows deliberately use only a list of literals and directory/**.
    # Fail on a syntax change rather than guessing how GitHub interprets a new glob.
    source = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
    block = source.split(f"\n  {event}:\n", 1)[1].split("\n    paths:\n", 1)[1]
    result = set()
    for line in block.splitlines():
        if not line.startswith("      "):
            break
        match = re.fullmatch(r"      - '([\w./-]+(?:/\*\*)?)'", line)
        if not match:
            raise ValueError(f"unsupported paths filter in {workflow}: {line}")
        result.add(match[1])
    return result


def matches(path, patterns):
    return any(path.startswith(pat[:-2]) if pat.endswith("/**") else path == pat for pat in patterns)


class WorkflowCoverage(unittest.TestCase):
    def assert_filters(self, workflow, inputs, unrelated):
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
        selected = {path for path in tracked if matches(path, inputs)}
        self.assertTrue(selected)
        for event in ("pull_request", "push"):
            with self.subTest(event=event, workflow=workflow):
                paths = filters(workflow, event)
                self.assertEqual(sorted(path for path in selected if not matches(path, paths)), [])
                # Cover newly added files in each directory, even before Git tracks them.
                for pattern in inputs:
                    self.assertTrue(matches(pattern.replace("**", "new/nested-file"), paths), pattern)
                self.assertFalse(matches(unrelated, paths))

    def test_root_package_includes(self):
        manifest = tomllib.loads((ROOT / "Cargo.toml").read_text(encoding="utf-8"))
        inputs = {path.removeprefix("/") for path in manifest["package"]["include"]}
        self.assert_filters("profile-packages.yml", inputs, "companions/discovery/README.md")

    def test_mathematical_companions(self):
        self.assert_filters("profile-packages.yml", {
            "companions/discovery/rust/**", "companions/theorems/**", "companions/accumulation/**",
            "verification/mathematical_consumer.rs", "verification/replay_mathematical_companions.py",
            "verification/test_mathematical_companions.py", "docs/MATHEMATICAL_COMPANIONS.md",
            "research/accumulation/bank/BANK.sha256",
            *(f"research/accumulation/bank/data/{i}.json" for i in ("07", "08", "final")),
        }, "research/accumulation/engine/src/main.rs")

    def test_publisher_inputs(self):
        self.assert_filters("profile-packages.yml", {
            "verification/publish_crates.py", "verification/test_publish_crates.py",
            ".github/workflows/publish-crates.yml", "verification/production_hosted.py",
            "verification/rehearse_alpha2.py", "verification/release-packages-alpha3.json",
        }, "companions/discovery/README.md")

    def test_guide_inputs(self):
        # Both replay the shared proof setup in step 2 before testing a delivery.
        shared = {
            GUIDE.relative_to(ROOT).as_posix(), "companions/proof-runtime/**",
            "companions/proof-verifier/**", "verification/replay_documentation_examples.py",
            "verification/replay_rust_proof_verifier.py", "verification/check_proof_v1.py",
            "verification/test_workflow_paths.py", "rust-toolchain.toml",
        }
        self.assert_filters("proof-wasi.yml", shared | {
            "verification/replay_zeta23.py", "verification/check_zeta23_wasi.mjs",
            "docs/ZETA23_CASE_STUDY.md",
        }, "companions/python-sdk/README.md")
        inputs = {path + "/**" if (ROOT / path).is_dir() else path for path in CORE_ARCHIVE_INPUTS}
        inputs.update(shared)
        inputs.update({"companions/python-sdk/**", "verification/test_documentation_examples.py",
                       "companions/discovery/analysis/analysis_cli.py", "companions/discovery/analysis/comb.py"})
        self.assertIn("examples/rational_arithmetic.rs", inputs)
        self.assert_filters("proof-verifier.yml", inputs, "examples/math_benchmark.rs")


if __name__ == "__main__":
    unittest.main()
