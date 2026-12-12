"""Offline integer Bareiss policy experiment. The Rust kernel keeps its original order."""
import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
from time import perf_counter_ns
import tracemalloc

from p20a import oracle

POLICIES = ("first", "width", "fill")
MIN_I128, MAX_I128 = -(1 << 127), (1 << 127) - 1
MAX_DIMENSION = 12


@dataclass(frozen=True)
class Result:
    # Triples of original row, pivot column, signed bordered minor.
    pivots: tuple
    determinant: int | None
    swaps: int
    divisions: int
    fill: int
    scored: int
    peak_bits: int
    i128: str | None
    magnitude2048: str | None


def score(a, rank, col, candidate, policy):
    """Bound product widths without speculative arithmetic on the entries."""
    pivot = a[candidate]
    bits = pivot[col].bit_length()
    peak = fill = 0
    for i in range(rank, len(a)):
        if i == candidate:
            continue
        row = a[i]
        factor = row[col].bit_length()
        for j in range(col + 1, len(row)):
            left = bits + row[j].bit_length() if row[j] else 0
            right = factor + pivot[j].bit_length() if factor and pivot[j] else 0
            peak = max(peak, max(left, right) + int(bool(left and right)))
            fill += int(not left and bool(right))
    key = (peak, fill) if policy == "width" else (fill, peak)
    return (*key, bits, candidate)


def bareiss(matrix, width, policy):
    """Finish in integers even after a simulated capacity failure to check the trace."""
    if (policy not in POLICIES or type(width) is not int or not 0 <= width <= MAX_DIMENSION
            or len(matrix) > MAX_DIMENSION or any(len(row) != width for row in matrix)
            or any(type(x) is not int or not MIN_I128 <= x <= MAX_I128 for row in matrix for x in row)):
        raise ValueError("expected bounded rectangular i128 input and known policy")
    a = [list(row) for row in matrix]
    order = list(range(len(a)))
    previous = 1
    trace = []
    swaps = divisions = fill = scored = 0
    peak = max((x.bit_length() for row in a for x in row), default=0)
    native = fixed = None

    def observe(value, stage):
        nonlocal peak, native, fixed
        bits = value.bit_length()
        peak = max(peak, bits)
        if native is None and not MIN_I128 <= value <= MAX_I128:
            native = stage
        if fixed is None and bits > 2048:
            fixed = stage
        return value

    for col in range(width):
        rank = len(trace)
        if rank == len(a):
            break
        candidates = (i for i in range(rank, len(a)) if a[i][col])
        if policy == "first":
            choice = next(candidates, None)
        else:
            rows = list(candidates)
            scored += len(rows)
            choice = min(rows, key=lambda i: score(a, rank, col, i, policy), default=None)
        if choice is None:
            continue
        if rank != choice:
            a[rank], a[choice] = a[choice], a[rank]
            order[rank], order[choice] = order[choice], order[rank]
            swaps += 1
        pivot = a[rank][col]
        trace.append((order[rank], col, pivot))
        for i in range(rank + 1, len(a)):
            factor = a[i][col]
            # A zero factor does not remove the required change of scale.
            for j in range(col + 1, width):
                left = observe(pivot * a[i][j], "EliminationProduct")
                right = observe(factor * a[rank][j], "EliminationProduct")
                diff = observe(left - right, "EliminationDifference")
                value, rem = divmod(diff, previous)
                if rem:
                    raise ArithmeticError("nonexact Bareiss division")
                divisions += 1
                fill += int(a[i][j] == 0 and value != 0)
                a[i][j] = observe(value, "EliminationQuotient")
            a[i][col] = 0
        previous = pivot

    determinant = None
    if len(a) == width:
        determinant = 0 if len(trace) < width else previous
        if swaps % 2:
            determinant = observe(-determinant, "DeterminantRecovery")
    return Result(tuple(trace), determinant, swaps, divisions, fill, scored, peak, native, fixed)


def gaussian(matrix, width, witness=None):
    """Independent ordinary rational elimination, optionally replaying the pivot path."""
    a = [list(map(Fraction, row)) for row in matrix]
    order = list(range(len(a)))
    rank = swaps = 0
    minor = Fraction(1)
    for col in range(width):
        rows = [i for i in range(rank, len(a)) if a[i][col]]
        if not rows:
            continue
        if witness is None:
            chosen = rows[-1]
        else:
            if rank >= len(witness.pivots):
                raise ValueError("missing pivot")
            row, column, value = witness.pivots[rank]
            if (any(type(x) is not int for x in (row, column, value)) or column != col
                    or row not in order or order.index(row) not in rows):
                raise ValueError("wrong or repeated pivot coordinates")
            chosen = order.index(row)
        if chosen != rank:
            a[rank], a[chosen] = a[chosen], a[rank]
            order[rank], order[chosen] = order[chosen], order[rank]
            swaps += 1
        minor *= a[rank][col]
        if witness is not None and value != minor:
            raise ValueError("wrong signed minor")
        for i in range(rank + 1, len(a)):
            ratio = a[i][col] / a[rank][col]
            if ratio:
                for j in range(col, width):
                    a[i][j] -= ratio * a[rank][j]
        rank += 1
    determinant = None
    if len(a) == width:
        determinant = minor * (-1)**swaps if rank == width else Fraction(0)
    if witness is not None and (len(witness.pivots) != rank or witness.swaps != swaps
                                or witness.determinant != determinant):
        raise ValueError("pivot count, swaps or determinant disagree")
    return rank, determinant


def small_cases():
    yield "empty", 0, ()
    yield "no-rows", 3, ()
    yield "no-columns", 0, ((), (), ())
    yield from oracle.exhaustive_matrices()
    for i, entries in enumerate(product((-1, 0, 1), repeat=9)):
        yield f"ternary-{i}", 3, [entries[j:j+3] for j in range(0, 9, 3)]


def stress_cases():
    yield "product", 2, ((MAX_I128, MAX_I128), (2, 2))
    yield "difference", 2, ((1, -1), (1, MAX_I128))
    yield "sign", 2, ((0, 1), (MIN_I128, 0))
    yield "sparse", 4, ((0, 1, 2, 1), (0, 2, 4, 0), (0, -1, -2, 3))
    rng = Random(17017)
    for n in (3, 5, 8, 12):
        for bits in (16, 40, 64, 124):
            for k in range(8):
                # Alternating dense and sparse matrices with mixed row scales.
                a = []
                for i in range(n):
                    size = bits if i % 2 == k // 4 else 3
                    a.append([0 if k % 2 and rng.randrange(3) else rng.randrange(-(1 << size), 1 << size)
                              for _ in range(n)])
                if k % 4 == 2:
                    a[-1] = a[0][:]
                yield f"stress-{n}-{bits}-{k}", n, a
    yield "wide-diagonal", 12, [[MAX_I128 if i == j else 0 for j in range(12)] for i in range(12)]


def check_case(width, matrix):
    target = gaussian(matrix, width)
    if len(matrix) == width <= 3 and target[1] != oracle.leibniz(matrix):
        raise ValueError("Leibniz determinant differs from rational elimination")
    results = {}
    for policy in POLICIES:
        start = perf_counter_ns()
        witness = bareiss(matrix, width, policy)
        elapsed = perf_counter_ns() - start
        if gaussian(matrix, width, witness) != target:
            raise ValueError("independent oracle mismatch")
        results[policy] = witness, elapsed
    return results


def check_native(probe):
    """Compare small first-row witnesses to the existing public Rust API probe."""
    requests, expected = [], []
    for name, width, a in small_cases():
        values = ",".join(str(x) for row in a for x in row) or "-"
        requests.append(f"{name}\t{len(a)}\t{width}\t{values}\n")
        expected.append((name, bareiss(a, width, "first")))
    run = subprocess.run([probe.resolve()], input="".join(requests).encode("ascii"),
                         stdout=subprocess.PIPE, timeout=120, check=True)
    for line, (name, witness) in zip(run.stdout.decode("ascii").splitlines(), expected, strict=True):
        identity, det, rank, rows, columns, _ = line.split("\t")
        indices = tuple(zip(oracle.parse_csv(rows, int), oracle.parse_csv(columns, int), strict=True))
        if (identity != name or int(rank) != len(witness.pivots)
                or indices != tuple(item[:2] for item in witness.pivots)
                or det != ("-" if witness.determinant is None else str(witness.determinant))):
            raise ValueError(f"{name}: Rust determinant or rank witness differs")
    return len(expected)


def compare(cases, measure_memory):
    totals = {p: Counter() for p in POLICIES}
    failures = {p: {"i128": Counter(), "magnitude2048": Counter()} for p in POLICIES}
    for _, width, a in cases:
        results = check_case(width, a)
        first = results["first"][0]
        for policy, (w, elapsed) in results.items():
            row = totals[policy]
            row.update(cases=1, elapsed_ns=elapsed, divisions=w.divisions, swaps=w.swaps,
                       fill=w.fill, scored=w.scored, changed_trace=int(w.pivots != first.pivots),
                       narrower=int(w.peak_bits < first.peak_bits), wider=int(w.peak_bits > first.peak_bits))
            row["peak_bits"] = max(row["peak_bits"], w.peak_bits)
            for capacity in failures[policy]:
                stage = getattr(w, capacity)
                failures[policy][capacity][stage or "completed"] += 1
                baseline = getattr(first, capacity)
                row[capacity + "_rescued"] += int(baseline is not None and stage is None)
                row[capacity + "_lost"] += int(baseline is None and stage is not None)
            if measure_memory:
                tracemalloc.start()
                try:
                    repeated = bareiss(a, width, policy)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                if repeated != w:
                    raise ValueError("memory run changed the pivot trace")
                row["peak_traced_bytes"] = max(row["peak_traced_bytes"], peak)
    return {p: dict(totals[p], capacity=failures[p]) for p in POLICIES}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rust-probe", type=Path, help="trusted compiled p20a/production_probe.rs")
    args = parser.parse_args()
    report = {"format": "encabulator/pivot-comparison/1",
              "small": compare(small_cases(), False), "stress": compare(stress_cases(), True)}
    if args.rust_probe:
        report["rust_first_row_checks"] = check_native(args.rust_probe)
    print(json.dumps(report, indent=2, sort_keys=True))
