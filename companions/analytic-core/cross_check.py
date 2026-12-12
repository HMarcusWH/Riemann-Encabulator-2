"""Cross-check the bounded Rust CLI against independent rational arithmetic."""

import argparse
import importlib.util
from fractions import Fraction
from pathlib import Path
import random
import subprocess
from time import perf_counter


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


def reference_cases(profile):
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
        yield ("trace-rank", *(cert[k] for k in fields)), result["rank_lower"], goal
    for _ in range(48):
        eps = Fraction(rng.randint(1, 14), rng.randint(1, 8))
        eta = eps * Fraction(rng.randint(0, 99), 100)
        gamma = eps * Fraction(rng.randint(0, 800), 100)
        expected = gamma >= 2 * eps or (2 * eps - gamma)**2 <= 4 * (eps**2 - eta**2)
        yield ("psd-budget", eps, eta, gamma), int(expected), (eps, eta, gamma)


def check_batch(binary, cases):
    # Repeat the first valid request after malformed and arithmetic refusals.
    # This also checks that a refusal cannot affect the following decision.
    refusals = [
        (("unrecognized",), "invalid-input", "unknown command"),
        (("trace-rank", 2**127 - 1, 0, 1, 0, 1), "arithmetic-limit", "fraction width"),
        (("psd-budget", 1, 1, 1), "invalid-input", "invalid premises"),
    ]
    requests = [*cases, *refusals, cases[0]]
    payload = "".join(" ".join(map(str, values)) + "\n" for values, _, _ in requests)
    started = perf_counter()
    result = subprocess.run(
        [str(binary), "batch"], input=payload, capture_output=True, text=True, timeout=10,
    )
    elapsed = perf_counter() - started
    lines = result.stdout.splitlines()
    if result.returncode or result.stderr or len(lines) != len(requests):
        raise RuntimeError(f"unexpected batch result: {result}")
    for actual, (_, expected, context) in zip(lines, requests, strict=True):
        if actual != str(expected):
            raise RuntimeError(f"mismatched batch receipt for {context}: {actual} != {expected}")
    return elapsed


def wide_budget_cases():
    # At gamma = 2 epsilon the result depends only on the strict eta
    # comparison. Fraction would also allow unbounded *arithmetic*, which
    # the Rust profile deliberately rejects in the other branch.
    for denominator in (10**20, 2**127 - 2, 2**127 - 1):
        for numerator in (1, 7, 2**126 - 1):
            epsilon = Fraction(numerator, denominator)
            for other in (denominator - 1, denominator, min(denominator + 1, 2**127 - 1)):
                eta = Fraction(numerator, other)
                expected = 1 if eta < epsilon else "invalid-input"
                yield ("psd-budget", epsilon, eta, 2 * epsilon), expected, (epsilon, eta)


def check_individual(binary, cases):
    for values, expected, context in cases:
        actual = run(binary, *values)
        if actual != expected:
            raise RuntimeError(f"mismatched individual receipt for {context}: {actual} != {expected}")


def decision_cases(analysis):
    # Replay every positive polynomial and every negative obstruction.
    comb = load_profile(analysis, "comb")
    for m in (4, 8):
        for gap in range(m, m * m // 2 + 1):
            goal = {"kind": "signed-comb", "query": "feasibility/1", "spacing_inverse": m,
                    "gap_steps": gap}
            result = comb.verify(goal, comb.propose(goal))
            yield ("signed-comb", m, gap), int(result["feasible"]), goal
    # Compare Rust's binary search with the Python primal/dual certificates.
    hidden = load_profile(analysis, "minrank")
    rng = random.Random(2179)
    for index in range(90):
        n = rng.randint(1, 16)
        p = (0, n, rng.randrange(n + 1))[index % 3]
        a = Fraction(rng.randrange(16), rng.randint(1, 5))
        total = Fraction(rng.randint(-1, 24), rng.randint(1, 4))
        energy = Fraction(rng.randrange(100), rng.randint(1, 8))
        goal = {"kind": "hidden-rank", "n": n, "p": p, "a": str(a),
                "T": str(total), "F": str(energy)}
        result = hidden.verify(goal, hidden.propose(goal))
        expected = result["minimum_rank"] if result["feasible"] else -1
        yield ("hidden-rank", n, p, a, total, energy), expected, goal


def load_profile(directory, name):
    spec = importlib.util.spec_from_file_location(name, directory / (name + ".py"))
    profile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profile)
    return profile


def check(binary, analysis, compare_individual=False):
    profile = load_profile(analysis, "rankbound")
    decisions = list(decision_cases(analysis))
    check_batch(binary, decisions)
    print("PASS 30 signed-comb decisions and 90 hidden-rank decisions")
    cases = list(reference_cases(profile))
    batch_elapsed = check_batch(binary, cases)
    wide = list(wide_budget_cases())
    check_batch(binary, wide)

    started = perf_counter()
    check_individual(binary, [cases[0], cases[-1]])
    invalid = (2, "invalid-input")
    run(binary, "trace-rank", 0, 0, 0, 0, "1/3", error=invalid)
    run(binary, "trace-rank", 2**127 - 1, 0, 1, 0, 1, error=(3, "arithmetic-limit"))
    run(binary, "psd-budget", 1, 1, 1, error=invalid)
    run(binary, "signed-comb", 8, 33, error=invalid)
    run(binary, "hidden-rank", 1, 2, 0, 0, 0, error=invalid)
    run(binary, "hidden-rank", 1, 0, 2**127 - 1, 2**127 - 1, 1, error=(3, "arithmetic-limit"))
    smoke_elapsed = perf_counter() - started
    print("PASS 48 trace-rank, 48 psd-budget, 6 typed refusals; batch refusal and reset checks")
    print(f"PASS {len(wide)} wide PSD comparisons against Fraction")
    print(f"Batch subprocess {batch_elapsed:.3f}s; eight individual smoke subprocesses {smoke_elapsed:.3f}s")

    if compare_individual:
        started = perf_counter()
        cases.extend(decisions)
        check_individual(binary, cases)
        print(f"PASS all {len(cases)} individual receipts match the batch ({perf_counter() - started:.3f}s)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("analysis_directory", type=Path)
    parser.add_argument(
        "--compare-individual", action="store_true", help="also replay all seeded cases as single commands",
    )
    args = parser.parse_args()
    check(args.executable.resolve(), args.analysis_directory.resolve(), args.compare_individual)
