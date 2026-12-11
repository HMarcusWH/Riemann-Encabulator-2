"""Cross-check the bounded Rust CLI against independent rational arithmetic."""

import argparse
import importlib.util
from pathlib import Path
import random
import subprocess
from fractions import Fraction


def run(binary, *values, error=None):
    invocation = [str(binary), *map(str, values)]
    result = subprocess.run(invocation, capture_output=True, text=True, timeout=10)
    if error is not None:
        if (result.returncode, result.stdout, result.stderr.strip()) != (error[0], "", error[1]):
            raise RuntimeError(f"unexpected refusal: {result}")
        return
    if result.returncode or result.stderr:
        raise RuntimeError(f"unexpected failure: {result}")
    return int(result.stdout)


def check(binary, profile):
    rng = random.Random(7045)
    for _ in range(48):
        n = rng.randint(1, 6)
        goal = {"kind": "trace-rank", "dimension": n}
        for key in ("signal", "plus", "minus"):
            goal[key] = [[str(Fraction(rng.randint(-5, 5), rng.randint(1, 4)))
                          for _ in range(n)] for _ in range(rng.randint(0, n))]
        cert = profile.propose(goal)
        result = profile.verify(goal, cert)
        fields = ("trace_signal", "trace_signed", "frobenius_squared",
                  "positive_index_cap", "relative_weight")
        actual = run(binary, "trace-rank", *(cert[k] for k in fields))
        if actual != result["rank_lower"]:
            raise RuntimeError(f"mismatched bound for {goal}")
    for _ in range(48):
        eps = Fraction(rng.randint(1, 14), rng.randint(1, 8))
        eta = eps * Fraction(rng.randint(0, 99), 100)
        gamma = eps * Fraction(rng.randint(0, 800), 100)
        expected = gamma >= 2 * eps or (2 * eps - gamma)**2 <= 4 * (eps**2 - eta**2)
        if run(binary, "psd-budget", eps, eta, gamma) != expected:
            raise RuntimeError(f"mismatched budget for {eps}, {eta}, {gamma}")
    invalid = (2, "invalid-input")
    run(binary, "trace-rank", 0, 0, 0, 0, "1/3", error=invalid)
    run(binary, "trace-rank", 2**127 - 1, 0, 1, 0, 1, error=(3, "arithmetic-limit"))
    run(binary, "psd-budget", 1, 1, 1, error=invalid)
    print("PASS 48 trace-rank, 48 psd-budget, 3 typed refusals")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("analysis_directory", type=Path)
    args = parser.parse_args()
    source = args.analysis_directory.resolve() / "rankbound.py"
    spec = importlib.util.spec_from_file_location("rankbound", source)
    profile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profile)
    check(args.executable.resolve(), profile)
