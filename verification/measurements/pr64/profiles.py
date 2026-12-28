"""Exercise every installed profile with full workers, then with only base dependencies."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PROFILES = ("full", "formal", "laws", "linear", "analysis", "solver", "solver-composition")


def summarize(folder):
    result = {}
    for mode in ("clients", "base"):
        tables = {}
        for profile in PROFILES:
            data = json.loads((folder / mode / (profile + ".json")).read_bytes())
            items = [row for rows in data["groups"].values() for row in rows]
            names = {row["name"] for row in items}
            passed = [row["name"] for row in items if row["available"]]
            missing = names - set(passed)
            complete = data["ready"] is (not missing)
            if (data["profile"]["name"] != profile or len(names) != len(items) or len(names) != data["tools"]
                    or not complete or (mode == "clients" and missing) or set(data["unavailable"]) != missing
                    or sorted(passed) != sorted(data["available_tools"]) or sorted(passed) != sorted(data["passed"])):
                raise ValueError(f"{mode}/{profile} probes differ from the advertised capabilities")
            tables[profile] = dict(total=len(names), passed=len(passed), unavailable=len(missing), ready=data["ready"])
            if profile == "solver-composition":
                tools = {row["name"]: row for row in items}
                actions = tools["composition_solve"]["actions"]
                if actions != {"solve": mode == "clients", "check": True}:
                    raise ValueError("unexpected producer or checker availability")
                tables[profile]["actions"] = actions
        result[mode] = tables
    if result["base"]["full"]["ready"]:
        raise ValueError("expected an installation without optional dependencies")
    return result


def probe(base, out):
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as work:
        for mode, python in (("clients", sys.executable), ("base", base.absolute())):
            # Preserve the virtual environment path for symlinked interpreters.
            args = [str(python), "-IB", "-m", "encabulator_mcp"]
            target = out / mode
            target.mkdir()
            env = os.environ if mode == "clients" else dict(HOME=work, PATH=str(base.absolute().parent))
            flag = "--check-full" if mode == "clients" else "--check-available"
            for profile in PROFILES:
                report = subprocess.check_output(args + ["--profile", profile, flag], env=env, cwd=work)
                (target / (profile + ".json")).write_bytes(report)
        failed = subprocess.run(args + ["--check-full"], env=env, cwd=work, capture_output=True)
        if failed.returncode == 0 or b"Missing backends" not in failed.stderr:
            raise ValueError("full readiness did not diagnose missing backends")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--base-python", type=Path, help="run both installations into a fresh output directory")
    args = parser.parse_args()
    if args.base_python:
        probe(args.base_python, args.out)
    print(json.dumps(summarize(args.out), indent=2))
