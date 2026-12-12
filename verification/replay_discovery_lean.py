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
)
IMPORT = re.compile(r"^[ \t]*(?:(?:public|private|meta)\s+)*import\s+([^\n]+)", re.MULTILINE)
MODULE = re.compile(r"Mathlib(?:\.[A-Za-z][A-Za-z0-9_]*)+\Z")


def mathlib_imports():
    directories = {ROOT / path for path in (Path(driver).parent for _, driver, _ in GROUPS)}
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


def changed_groups(base):
    if not re.fullmatch(r"[a-f0-9]{40}", base):
        raise ValueError("the discovery replay base must be an exact Git commit")
    changed = {
        Path(path) for path in subprocess.check_output(
            ["git", "diff", "--name-only", "-z", base, "HEAD"], cwd=CHECKOUT,
        ).decode("utf-8").split("\0") if path
    }
    if changed & {Path("verification/replay_discovery_lean.py"),
                  Path(".github/workflows/lean-kernel.yml")}:
        return GROUPS
    discovery = ROOT.relative_to(CHECKOUT)
    return tuple(group for group in GROUPS
                 if any(path.is_relative_to(discovery / Path(group[1]).parent) for path in changed))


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
    commands.add_parser("imports")
    commands.add_parser("audit")
    run = commands.add_parser("run")
    for item in ("lean", "packages", "output"):
        run.add_argument(item, type=Path)
    run.add_argument("--since", help="on a pull request, replay the proof groups changed since this base commit")
    args = parser.parse_args()
    if args.mode == "imports":
        print("\n".join(sorted(set(mathlib_imports()))))
    elif args.mode == "run":
        groups = changed_groups(args.since) if args.since else GROUPS
        replay("run", args.lean.resolve(strict=True), args.packages.resolve(strict=True),
               args.output.resolve(), groups)
    else:
        replay("audit")
