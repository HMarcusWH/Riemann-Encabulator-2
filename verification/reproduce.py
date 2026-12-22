"""Reproduce the successor checks and replay the exact imported legacy epoch."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

import check_epoch
import check_graph as g
import qualification_support as q
import reconcile_evidence as replay


EPOCH_PROPOSAL_COMMIT = "2abc4cb05ca82cec7621f644cd261b7247639b0f"
CHECKS = ["api", "graph", "source", "package", "library", "doctests", "scope", "legacy"]


def replay_legacy(root, env):
    check_epoch.validate(q.ROOT, check_epoch.LEGACY_COMMIT, EPOCH_PROPOSAL_COMMIT)
    worktree = root / "legacy"
    git = ["git", "--no-replace-objects", "worktree"]
    q.command([*git, "add", "--detach", str(worktree), check_epoch.LEGACY_COMMIT], env=env)
    try:
        identity = check_epoch.git(worktree, "rev-parse", "HEAD", "HEAD^{tree}").stdout.decode("ascii").splitlines()
        q.require(identity == [check_epoch.LEGACY_COMMIT, check_epoch.LEGACY_TREE],
                  "legacy replay checkout mismatch")
        for flags in ([], ["-O"]):
            python = [sys.executable, "-B", "-E", *flags]
            q.command([*python, "verification/reference.py"], cwd=worktree, env=env)
            q.command([*python, "verification/check_api.py"], cwd=worktree, env=env)
            q.command([*python, "verification/check_graph.py", "validate"], cwd=worktree, env=env)
            q.command([*python, "verification/check_docs.py"], cwd=worktree, env=env)
            q.command([*python, "verification/reconcile_evidence.py", "scope"], cwd=worktree, env=env)
    finally:
        q.command([*git, "remove", "--force", str(worktree)], env=env)


def reproduce(co, plan, expected_graph):
    cases, controls, targets = plan
    env = q.local_env()
    rustc = q.command(["rustc", "+1.100.1", "-vV"], env=env).stdout
    replay.validate_toolchain(rustc, "linux-debug")
    steps = []
    with tempfile.TemporaryDirectory(prefix="encabulator-reproduce-") as directory:
        root = Path(directory)
        q.require(not root.is_relative_to(q.ROOT), "reproduction inside source tree")
        env.update(CARGO_TARGET_DIR=str(root / "target"), CARGO_HOME=str(root / "cargo-home"))
        replay_legacy(root, env)
        for profile in ("debug", "release"):
            flags = ["--release"] if profile == "release" else []
            q.command(["cargo", "+1.100.1", "test", "--offline", "--locked", *flags, "--all-targets"], env=env)
            tests = set()
            for path, names in sorted(targets.items()):
                p = q.command(["cargo", "+1.100.1", "test", "--offline", "--locked", *flags, "--test",
                               Path(path).stem, "--", "--nocapture", "--test-threads=1"], env=env)
                tests.update((path, name) for name in replay.parse_rust(p.stdout, names))
            q.require(set(controls.values()) <= tests, "missing reproduced control tests")
            steps.append({"profile": profile, "cases": sorted(cases), "controls": sorted(controls),
                          "tests": [list(x) for x in sorted(tests)]})
        for flags in ([], ["-O"]):
            p = q.command([sys.executable, "-B", "-E", *flags, "verification/reference.py"], env=env)
            replay.parse_reference(p.stdout, cases)
            q.command([sys.executable, "-B", "-E", *flags, "verification/check_api.py"], env=env)
            q.command([sys.executable, "-B", "-E", *flags, "verification/check_graph.py", "validate"], env=env)
            q.command([sys.executable, "-B", "-E", *flags, "verification/generate_scope.py", "check"], env=env)
        q.command([sys.executable, "-B", "verification/check_policy.py", "source"], env=env)
        q.command([sys.executable, "-B", "verification/check_policy.py", "package"], env=env)
        q.command(["cargo", "+1.100.1", "check", "--offline", "--locked", "--lib"], env=env)
        q.command(["cargo", "+1.100.1", "test", "--offline", "--locked", "--doc"], env=env)
        # Reconstruct the canonical graph again from the exact clean checkout.
        current = g.digest(g.canonical(g.Registry(co).graph))
        q.require(current == expected_graph, "reproduction graph mismatch")
    q.require(co.identity() == co.source, "checkout changed during reproduction")
    return {"rustc": rustc, "profiles": steps, "reference_modes": ["normal", "optimized"],
            "graph_sha256": current, "checks": CHECKS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="Run on Linux without writing hosted evidence")
    args = parser.parse_args()
    q.require(sys.platform == "linux", "wrong reproduction host")
    if args.local:
        co, _, (_, graph), plan = replay.load_context()
        reproduce(co, plan, graph)
        print("LOCAL_REPRODUCTION_OK: successor qualification and pinned legacy replay")
        return

    co, _, plan, ctx = q.context()
    q.require(os.environ["RUNNER_OS"] == "Linux", "wrong reproduction runner")
    q.require(ctx["graph_sha256"] == os.environ["REKG_EXPECTED_GRAPH"], "traceability graph mismatch")
    q.save(co, ctx, "reproduction", reproduce(co, plan, ctx["graph_sha256"]))


if __name__ == "__main__":
    main()
