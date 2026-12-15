"""Rebuild the finite LPs from Zeta-23 #340 and cross-check each portable proof.

See docs/ZETA23_CASE_STUDY.md for the pinned filter runner and analytic boundary.
All goals are fixed before the planner sees any input. No external checkout needed.
"""

import argparse
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from math import isqrt
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "companions/proof-runtime/cli.mjs"
PYTHON = ROOT / "verification/check_proof_v1.py"
CELLS, BLOCK, SCALE = 2048, 24, 10**14
PADDED_LENGTH = Q("5.98")
CAP = Q("22.351106")
# SHA-256 of concatenated canonical files in wide, long, ascending row order
# from zeta-23-lean fbd709b5 filter/run.py with Encabulator e4eb5166.
GOALS = "6b6fac56de3b2ae8d2f633c8e11ab1f28e15c9d6d049c558479a47a8761daf7b"
PROOFS = "bb9e04e150f8747923d6eee052f5059b2ef1f66ea15de6d62d7cff6f8b192e44"
BUDGETS = {
    # upper support length, B, lower bound, minimum surplus after reserve
    "wide": (16, 20_000, Q("4.54"), Q("0.5038")),
    "long": (40, 1_500_000_000, Q("15.77"), Q("0.6758")),
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def encode(data):
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def goal(objective, rows, rhs, point, minimum):
    model = {"objective": list(map(str, objective)), "constraints": rows, "rhs": rhs}
    return {"type": "linearProgramOptimal", "problem": model,
            "point": list(map(str, point)), "value": str(minimum)}


def endpoint(length, bound):
    """Enclose exp(L/2) by 150 Taylor terms plus the geometric tail."""
    x = Q(length, 2)
    lower = term = Q(1)
    for k in range(1, 151):
        term *= x / k
        lower += term
    upper = lower + term * x / (151 * (1 - x / 152))
    t = bound - Q(1, 2)
    base = length / lower
    correction = upper * (2 * length / t + 1 / t**2)

    def outward(value):
        return Q(-(-value * 10**8 // 1), 10**8)

    prices = [outward((r + s) * base + r * correction / d)
              for d, r, s in [(1, 1, 0), (2, 1, 1), (6, 2, 2), (30, 8, 3)]]
    return prices, outward((12 + 4 * upper) / t)


def budget(length, bound, floor, threshold):
    left, a = endpoint(4, bound)
    right, b = endpoint(length, bound)
    lines = list(zip(left, right))
    # With x in [0,1] the largest feasible y is the lower envelope of
    # four affine prices. Test endpoints and intersections independently.
    candidates = {Q(0), Q(1)}
    for (u, v), (s, t) in combinations(lines, 2):
        slope = (v - u) - (t - s)
        if slope and 0 < (s - u) / slope < 1:
            candidates.add((s - u) / slope)

    def vertex(x):
        prices = [(1 - x) * u + x * v for u, v in lines]
        y = min(prices)
        return a * (1 - x) + b * x + 2 * y, [1 - x, x, y] + [p - y for p in prices]

    cost, point = max(map(vertex, candidates))
    require(floor - cost - Q(1, 10000) > threshold, "insufficient budget surplus")
    rows = [["1", "1"] + ["0"] * 5]
    for i, (u, v) in enumerate(lines):
        rows.append([str(-u), str(-v), "1"] + [str(int(i == j)) for j in range(4)])
    return goal([-a, -b, -2, 0, 0, 0, 0], rows, ["1"] + ["0"] * 4, point, -cost)


def log_series(x):
    """Enclose 2 atanh(x) after range reduction to 0 <= x <= 1/3."""
    require(0 <= x <= Q(1, 3), "logarithm outside reduced range")
    power, total = x, Q(0)
    for odd in range(1, 64, 2):
        total += 2 * power / odd
        power *= x * x
    return total, total + 2 * power / (65 * (1 - x * x))


@cache
def log_interval(n):
    k = n.bit_length() - 1
    base = 1 << k
    reduced = log_series(Q(n - base, n + base))
    return tuple(x + k * y for x, y in zip(reduced, log_series(Q(1, 3))))


def shifts(cells=CELLS, length=PADDED_LENGTH):
    require(log_interval(513)[0] > length, "prime-power table too short")
    for p in range(2, 513):
        if any(p % d == 0 for d in range(2, isqrt(p) + 1)):
            continue
        n = p
        while n <= 512:
            low, high = log_interval(n)
            if low >= length:
                break
            offset = cells * low // length
            require(cells * high < (offset + 1) * length, "ambiguous cell")
            # Round log(p) up, sqrt(n) down, then round the weight up.
            weight = -(-SCALE**2 * log_interval(p)[1] // isqrt(n * SCALE**2))
            yield offset, weight
            n *= p


def schur_ratios(cells=CELLS, length=PADDED_LENGTH, count=96):
    moves = list(shifts(cells, length))
    require(len(moves) == count, "unexpected shift count")
    weights = [SCALE] * cells
    for step in range(25):
        # A non-integral shift can land in either adjacent cell.
        forward = list(map(max, weights, weights[1:] + [0]))
        backward = list(map(max, weights, [0] + weights[:-1]))
        totals = [0] * cells
        for offset, factor in moves:
            for i in range(cells - offset):
                totals[i] += factor * forward[i + offset]
                totals[i + offset] += factor * backward[i]
        if step < 24:
            weights = [w + total // (20 * SCALE) for w, total in zip(weights, totals)]
    require(min(weights) > 0, "nonpositive Schur weight")
    return [Q(t, w * SCALE) for t, w in zip(totals, weights)]


def blocks(ratios, cells=CELLS, cap=CAP):
    require(len(ratios) == cells and max(ratios) <= cap, "incomplete or excessive Schur rows")
    for start in range(0, cells, BLOCK):
        values = ratios[start:start + BLOCK]
        # The maximum over a simplex occurs at the largest coordinate.
        point = [0] * len(values)
        point[values.index(max(values))] = 1
        yield f"schur/{start:04d}", goal([-v for v in values], [["1"] * len(values)],
                                          ["1"], point, -max(values))


def changed(expected):
    return {**expected, "value": str(Q(expected["value"]) - Q(1, 10**9))}


def run(*args, expected_exit=0):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, timeout=60)
    if result.returncode != expected_exit:
        raise RuntimeError(f"{args} returned {result.returncode}: "
                           f"{(result.stderr or result.stdout)[:400]!r}")
    return result


def check_receipt(data, expected, proof, target, policy=None):
    require(data["status"] == "established" and data["statement"] == expected,
            f"{proof}: incorrect conclusion")
    if policy is not None:
        require(data["usedAssumptions"] == [], "unexpected Rust assumptions")
        for label, path in [("goal", target), ("proof", proof), ("policy", policy)]:
            require(data[label + "Sha256"] == sha256(path.read_bytes()).hexdigest(),
                    f"{proof}: mismatched {label} hash")


def replay(directory, expected, native, policy):
    directory.mkdir(parents=True)
    source, target, wrong, proof = [directory / f"lp.{key}.json"
                                    for key in ("input", "goal", "changed", "proof")]
    source.write_bytes(encode(expected["problem"]))
    target.write_bytes(encode(expected))
    wrong.write_bytes(encode(changed(expected)))
    wire = run("node", CLI, "plan", "linear-program", source).stdout
    require(json.loads(wire)["statement"] == expected, f"{directory}: planner disagreement")
    proof.write_bytes(wire)
    node = ["node", CLI, "admit", proof]
    receipt = json.loads(run(*node, target).stdout)
    check_receipt(receipt, expected, proof, target)
    (directory / "admission.json").write_bytes(encode(receipt))
    failure = json.loads(run(*node, wrong, expected_exit=1).stdout)
    require((failure["status"], failure["phase"], failure["code"]) ==
            ("rejected", "replay", "TARGET_MISMATCH"), f"{directory}: wrong Node rejection")
    for flags in ([], ["-O"]):
        python = [sys.executable, "-B", *flags, PYTHON, proof]
        verified = run(*python, target).stdout.replace(b"\r\n", b"\n")
        require(verified == target.read_bytes(), f"{directory}: Python disagreement")
        failure = run(*python, wrong, expected_exit=1).stderr.strip()
        require(failure == b"proof-v1 replay failed: independently supplied goal differs "
                b"from the exact conclusion", f"{directory}: wrong Python rejection")
    if native:
        rust = [native, "verify", proof]
        receipt = json.loads(run(*rust, target, policy).stdout)
        check_receipt(receipt, expected, proof, target, policy)
        (directory / "rust.json").write_bytes(encode(receipt))
        failure = json.loads(run(*rust, wrong, policy, expected_exit=1).stdout)
        require(failure == {"message": "independent target mismatch", "phase": "replay",
                            "status": "rejected"}, f"{directory}: wrong native rejection")
    return wire


def exercise(out, native):
    require(not out.exists() or not any(out.iterdir()), "choose a new or empty output directory")
    out.mkdir(parents=True, exist_ok=True)
    cases = {name: budget(*params) for name, params in BUDGETS.items()}
    ratios = schur_ratios()
    cases.update(blocks(ratios))
    goals = sha256(b"".join(map(encode, cases.values()))).hexdigest()
    require(len(cases) == 88 and goals == GOALS, "goals differ from the research run")
    policy = out / "policy.json"
    if native:
        policy.write_bytes(run(native, "policy").stdout)
    proofs = sha256()
    for name, expected in cases.items():
        proofs.update(replay(out / name, expected, native, policy))
    require(proofs.hexdigest() == PROOFS, "portable proof bytes differ from the research run")
    counts = {"accepted": len(cases), "changedGoalsRejected": len(cases)}
    modes = ["node", "python", "python-O"] + (["rust"] if native else [])
    result = {"scope": "finite rational linear programs only", "programs": len(cases),
              "rows": len(ratios), "blocks": len(cases) - len(BUDGETS),
              "maxRatio": str(max(ratios)), "upperBound": str(CAP),
              "costs": {name: str(-Q(cases[name]["value"])) for name in BUDGETS},
              "goalsSha256": goals, "proofsSha256": proofs.hexdigest(),
              "replays": {mode: counts for mode in modes}}
    (out / "summary.json").write_bytes(encode(result))
    print(encode(result).decode(), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="keep records in a new or empty directory")
    parser.add_argument("--native", type=Path, help="also replay with this Rust verifier")
    args = parser.parse_args()
    native = args.native.resolve() if args.native else None
    if args.out:
        exercise(args.out.resolve(), native)
    else:
        with tempfile.TemporaryDirectory() as temp:
            exercise(Path(temp), native)


if __name__ == "__main__":
    main()
