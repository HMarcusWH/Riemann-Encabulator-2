"""Replay the source-only absolute shtuka kit with exact, independent reviewers."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(script, result, *args):
    command = [sys.executable, "-IBS", str(HERE / script), *map(str, args)]
    actual = subprocess.check_output(command, cwd=HERE)
    expected = (HERE / result).read_bytes()
    def normalize(data):
        return json.dumps(json.loads(data), sort_keys=True, allow_nan=False)
    if normalize(actual) != normalize(expected):
        raise ValueError(f"{script} changed its checked result")
    print(f"PASS {script}", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--re2", type=Path, help="trusted RE2 checkout")
    options = parser.parse_args()
    run("replay.py", "receipts/standalone.json")
    for test in ("moves", "incidence", "rees", "division", "trace", "cells"):
        if test == "cells" and not options.re2:
            continue
        args = [] if test in ("trace", "division") else ["--kit", HERE]
        if test == "incidence":
            args.append("--strict")
        if options.re2 and test in ("rees", "cells"):
            args.extend(["--re2", options.re2.resolve()])
        run(f"checks/check_{test}.py", f"results/{test}.json", *args)
