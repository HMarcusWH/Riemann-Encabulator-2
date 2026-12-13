"""Pinned inputs for legacy verifier regression tests, never release evidence.

The successor retains the original validators alongside the production-scope
validator. Exercise their historical contracts against the inherited snapshot;
current additive registries intentionally exceed that older scope.
"""

from contextlib import contextmanager
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
COMMIT = "f9c3d7afac9c94215509c7768f016b300a28c037"
TREE = "80ada07cf022557ec0629cdd10e317ea905893cb"


def git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(
            "Legacy regression fixtures require the full repository history "
            f"including {COMMIT}: " + result.stderr.decode("utf-8", "replace")
        )
    return result.stdout


@contextmanager
def checkout():
    """Provide an isolated checkout of the exact inherited commit and tree."""
    actual = git(ROOT, "rev-parse", "--verify", COMMIT + "^{tree}").decode().strip()
    if actual != TREE:
        raise RuntimeError("Wrong inherited regression fixture tree")
    with tempfile.TemporaryDirectory(prefix="encabulator-legacy-test-") as directory:
        root = Path(directory) / "checkout"
        git(ROOT, "clone", "--quiet", "--shared", "--no-checkout", str(ROOT), str(root))
        git(root, "-c", "core.autocrlf=false", "checkout", "--quiet", "--detach", COMMIT)
        if git(root, "rev-parse", "HEAD").decode().strip() != COMMIT:
            raise RuntimeError("Wrong inherited regression fixture commit")
        yield root
