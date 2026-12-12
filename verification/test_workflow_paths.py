"""Check both event filters against the inputs the Cargo and guide runners actually consume."""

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

    def test_guide_inputs(self):
        inputs = {path + "/**" if (ROOT / path).is_dir() else path for path in CORE_ARCHIVE_INPUTS}
        inputs.add(GUIDE.relative_to(ROOT).as_posix())
        inputs.update({"companions/proof-runtime/**", "verification/replay_documentation_examples.py",
                       "verification/test_documentation_examples.py"})
        self.assertIn("examples/rational_arithmetic.rs", inputs)
        self.assert_filters("proof-verifier.yml", inputs, "examples/math_benchmark.rs")


if __name__ == "__main__":
    unittest.main()
