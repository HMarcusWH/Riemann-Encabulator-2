"""Audit or rebuild each independently specified discovery proof group."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


CHECKOUT = Path(__file__).resolve().parents[1]
ROOT = CHECKOUT / "companions/discovery"
GROUPS = (
    ("formal", "analysis/formal/replay.py", True),
    ("optimality", "analysis/optimality-lean/replay.py", True),
    ("dual", "analysis/optimality-lean/dual/replay.py", True),
    ("composition", "analysis/composition-lean/replay.py", False),
    ("source-transfer", "analysis/composition-lean/source-transfer/replay.py", True),
    ("strategy", "strategy/formal/replay.py", True),
    ("coefficients", "strategy/formal/coefficient_replay.py", True),
    ("slot-sum", "strategy/slot-sum-lean/replay.py", False),
    ("gain", "gain-lean/replay.py", False),
)
IMPORT = re.compile(r"^[ \t]*(?:(?:public|private|meta)\s+)*import\s+([^\n]+)", re.MULTILINE)
MODULE = re.compile(r"Mathlib(?:\.[A-Za-z][A-Za-z0-9_]*)+\Z")


def mathlib_imports(groups=GROUPS):
    directories = {ROOT / path for path in (Path(driver).parent for _, driver, _ in groups)}
    for directory in sorted(directories):
        sources = sorted((*directory.glob("*Targets.lean"), *directory.glob("*Proofs.txt")))
        if not sources:
            raise ValueError(f"No discovery Lean sources in {directory.relative_to(ROOT)}")
        for source in sources:
            for line in IMPORT.findall(source.read_text(encoding="utf-8")):
                for name in line.partition("--")[0].split():
                    if name == "Mathlib" or name.startswith("Mathlib."):
                        if not MODULE.fullmatch(name):
                            raise ValueError(f"Expected a selective Mathlib import in {source.name}")
                        yield name


WIDE_INSTANCE = Path("qa/integration/beilinson-soule/obstruction-d5")


def impact(paths):
    """Only known discovery-only changes can skip the portable kernel."""
    discovery = ROOT.relative_to(CHECKOUT)
    selected = set()
    for path in paths:
        if path.is_relative_to(WIDE_INSTANCE):
            # The wide linear-inconsistency kernel instance reads these bytes.
            return True, GROUPS
        if not path.is_relative_to(discovery):
            # Ordinary docs, test and package edits commonly accompany discovery
            # changes. Keep unknown, shared workflow and portable paths fail-closed.
            if path.parts[0] in {"docs", "qa", "tests", "profiles", "examples", "src"} or path.as_posix() in {
                    ".github/workflows/analytical-integration.yml", "check_build.py", "README.md",
                    "verification/profile_package_consumer.rs", "verification/reconcile_profile_packages.py",
                    "verification/replay_profile_packages.py", "verification/test_reconcile_profile_packages.py"}:
                continue
            return True, GROUPS
        item = path.relative_to(discovery)
        matches = {name for name, driver, _ in GROUPS if item.is_relative_to(Path(driver).parent)}
        if matches:
            selected.update(matches)
            # The dual proof reads the parent group's dependency lock.
            if item.as_posix() == "analysis/optimality-lean/dependencies.json":
                selected.add("dual")
        elif not (item.parent.as_posix() in {
                ".", "analysis", "strategy", "examples", "analysis/examples", "strategy/examples",
                "native", "native/src"} and item.suffix in {
                    ".md", ".py", ".mjs", ".json", ".csv", ".rs", ".toml", ".lock"}):
            return True, GROUPS
    if not paths:
        return True, GROUPS
    return False, tuple(group for group in GROUPS if group[0] in selected)


def plan(base):
    if not base:
        return True, GROUPS
    try:
        if not re.fullmatch(r"[a-f0-9]{40}", base):
            raise ValueError("the discovery replay base must be an exact Git commit")
        # Actions checks out the PR merge commit. Compare it to the event base,
        # retaining both the old and new names for moves across proof roots.
        diff = subprocess.check_output(
            ["git", "diff", "--no-renames", "--name-only", "-z", base, "HEAD"], cwd=CHECKOUT)
        paths = {Path(path) for path in diff.decode("utf-8").split("\0") if path}
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Cannot determine Lean inputs, running all groups: {error}", file=sys.stderr)
        return True, GROUPS
    return impact(paths)


def selection(names):
    if names is None:
        return GROUPS
    labels = names.split(",")
    groups = tuple(group for group in GROUPS if group[0] in labels)
    if len(groups) != len(labels):
        raise ValueError("invalid or duplicate Lean group")
    return groups


def replay(mode, lean=None, packages=None, output=None, groups=GROUPS):
    if not groups:
        print("No discovery proof inputs changed in this revision.")
    env = os.environ.copy()
    if mode == "run":
        env["PATH"] = os.pathsep.join((str(lean.parent), env.get("PATH", "")))
        for name in ("LEAN_PATH", "LEAN_SYSROOT", "LEAN_SRC_PATH"):
            env.pop(name, None)
    for label, script, needs_mathlib in groups:
        command = [sys.executable, "-B", ROOT / script, mode]
        if mode == "run":
            command.extend([lean, packages, output / label] if needs_mathlib else [lean, output / label])
        subprocess.run(command, cwd=ROOT, env=env, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("plan").add_argument("--since")
    commands.add_parser("imports").add_argument("--groups")
    commands.add_parser("audit")
    run = commands.add_parser("run")
    for item in ("lean", "packages", "output"):
        run.add_argument(item, type=Path)
    scope = run.add_mutually_exclusive_group()
    scope.add_argument("--groups")
    scope.add_argument("--since", help="on a pull request, replay the proof groups changed since this base commit")
    args = parser.parse_args()
    if args.mode == "plan":
        portable, groups = plan(args.since)
        print("portable=" + str(portable).lower())
        print("mathlib=" + str(portable or any(group[2] for group in groups)).lower())
        print("groups=" + ",".join(group[0] for group in groups))
    elif args.mode == "imports":
        print("\n".join(sorted(set(mathlib_imports(selection(args.groups))))))
    elif args.mode == "run":
        groups = plan(args.since)[1] if args.since else selection(args.groups)
        replay("run", args.lean.resolve(strict=True), args.packages.resolve(strict=True),
               args.output.resolve(), groups)
    else:
        replay("audit")
