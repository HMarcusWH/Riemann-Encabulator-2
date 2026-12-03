"""Exact P23a oracle by enumerating the paths of a fixed five-node tree."""

from fractions import Fraction
from pathlib import Path
import sys


FIXTURE = "tests/fixtures/p23a.tsv"
ROUTES = ((0, 1, 3), (0, 1, 4), (0, 2))
MIN_I128 = -(1 << 127)
MAX_I128 = (1 << 127) - 1
OBSERVATIONS = (
    (4, 8, 2, 7, 9, 0, 3),
    (4, 8, 9, 7, 8, 0, 3),
    (3, 5, 6, 8, 2, 0, 3),
    (3, 5, 6, 8, 2, 1, 5),
    (3, 5, 6, 8, 2, 2, 6),
    (3, 5, 6, 8, 2, 10, 8),
    (7, 4, 4, 6, 8, 0, 3),
    (7, 4, 6, 6, 6, 1, 5),
    (5, 4, 7, 1, 4, 1, 4),
    (-3, -2, -3, -4, -1, 1, -3),
    (Fraction(3, 2), 2, Fraction(2, 3), 1, 4, 0, Fraction(3, 2)),
    (Fraction(3, 2), 2, Fraction(2, 3), 1, 4, 0, Fraction(7, 5)),
)
CHARGES = (
    (2, 3, -4, 1, 0),
    (2, 3, 7, 12, 0),
    (-2, -4, -5, -12, 0),
    (-2, -4, -5, -10, 0),
    (0, 0, 0, 0, 0),
    (-2, 9, 7, 28, 1),
    (MIN_I128, 0, 0, MIN_I128, 0),
    (MAX_I128, 1, MIN_I128, 0, 0),
    (MAX_I128, 0, 1, 0, 0),
    (1, -2, 3, MAX_I128, (1 << 32) - 1),
    (-1, 0, -2, MIN_I128, (1 << 32) - 1),
)


def eligible(route, delay):
    return tuple(index for depth, index in enumerate(route)
                 if depth >= delay or depth == len(route) - 1)


def stopping_cover(costs, delay, limit):
    first_stops = []
    for route in ROUTES:
        stop = next((index for index in eligible(route, delay) if costs[index] <= limit), None)
        if stop is None:
            return "absent"
        first_stops.append(stop)
    return encode(sorted(set(first_stops)))


def high_path(costs, delay, limit):
    candidates = [(route, eligible(route, delay)) for route in ROUTES]
    if max(min(costs[i] for i in stops) for _, stops in candidates) <= limit:
        return "absent"
    # Rank children by the best suffix bottleneck along enumerated paths.
    # Dictionary insertion order keeps the left child first on equal values.
    path = [0]
    while len(candidates[0][0]) > len(path):
        depth = len(path)
        scores = {}
        for route, stops in candidates:
            child = route[depth]
            score = min(costs[i] for i in stops if i in route[depth:])
            scores[child] = max(score, scores.get(child, score))
        child = max(scores, key=scores.__getitem__)
        path.append(child)
        candidates = [(route, stops) for route, stops in candidates if route[depth] == child]
    return encode(path)


def scaled_at_least(total, threshold, exponent):
    if exponent > 128:
        return total > 0 or (total == 0 and threshold <= 0)
    return total * (1 << exponent) >= threshold


def charge_path(first, second, third, threshold, exponent):
    # Independently sum every subtree using Python's unbounded integers.
    branch = first + second
    root = first + second + third
    if not all(MIN_I128 <= total <= MAX_I128 for total in (branch, root)):
        return "overflow"
    if not scaled_at_least(root, threshold, exponent):
        return "initial-premise"
    route = (0, 1, 3 if first >= second else 4) if branch >= third else (0, 2)
    totals = (root, branch, third, first, second)
    if not all(scaled_at_least(totals[index], threshold, exponent + depth)
               for depth, index in enumerate(route)):
        raise ArithmeticError("independent P23a branch witness failed")
    return encode(route)


def encode(items):
    return ",".join(map(str, items))


def rows():
    for index, data in enumerate(OBSERVATIONS, 1):
        costs, delay, limit = data[:5], data[5], data[6]
        for family, oracle in (("COVER", stopping_cover), ("PATH", high_path)):
            yield f"REF-P23A-{family}-{index:03}", family, encode(data), oracle(costs, delay, limit)
    for index, data in enumerate(CHARGES, 1):
        yield f"REF-P23A-CHARGE-{index:03}", "CHARGE", encode(data), charge_path(*data)


def run(root, write=False):
    records = list(rows())
    expected = "".join("|".join(row) + "\n" for row in records).encode()
    fixture = root / FIXTURE
    if write:
        fixture.write_bytes(expected)
    if fixture.read_bytes() != expected:
        raise ArithmeticError("P23a fixtures differ from independent path enumeration")
    for case, *_ in records:
        print(f"REFERENCE_CASE {case}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: p23a_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
