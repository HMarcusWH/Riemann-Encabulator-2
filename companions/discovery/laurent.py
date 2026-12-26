"""Propose sparse Laurent products and exact quotients, and build the PR 9 goals (issue #52, B2).

    python3 -B companions/discovery/laurent.py prove GOAL.json --out EVIDENCE.json
    python3 -B companions/discovery/laurent.py elliptic --out DIR

`prove` expands the factors, or divides the dividend by their product, and writes evidence
that verification/check_laurent.py replays by multiplying back. It does not factor: the
factors are supplied. `elliptic` is the data-only adapter `elliptic_sums_laurent` version 1:
it writes the goals for SUMS equations (2)-(4) of Beilinson-Soule PR 9 in the variable order
[T, X1, X2, X3], with P = X1 X2 X3 and X_I the product over I:

    D = P^2 T^-4 prod_I (T - X_I^-1),     F = D det(X_i^j - X_i^-j),
    F = T^-4 P^-5 prod_I (T X_I - 1) prod_i (X_i^2 - 1) prod_{i<j} (X_j - X_i)(X_i X_j - 1).

The determinant form is expanded by six signed permutations and the choice of positive or
negative powers, independently of the product form that the checker multiplies.
"""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations, product
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
VARIABLES = ["T", "X1", "X2", "X3"]
MASKS = list(product((0, 1), repeat=3))
CHECKS_F = [["dividend", "expected_support"], ["dividend", "alternating_swaps"], ["dividend", "reflections"],
            ["dividend", "joint_inversion"], ["dividend", "zero_substitutions"]]


def checker():
    spec = importlib.util.spec_from_file_location("_laurent_checker", ROOT / "verification" / "check_laurent.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def table(terms, variables=VARIABLES):
    clean = {tuple(e): Fraction(c) for e, c in terms.items() if c}
    return {"variables": list(variables), "terms": [[list(e), _text(c)] for e, c in sorted(clean.items())]}


def _text(q):
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def unpack(doc):
    return {tuple(e): Fraction(c) for e, c in doc["terms"]}


def sign(seq):
    return (-1) ** sum(x > y for x, y in combinations(seq, 2))


def monomial(e, c=1):
    return table({tuple(e): c})


def d_factors():
    """P^2 T^-4 and T - X_I^-1 for all eight masks, the empty one included."""
    out = [{"table": monomial((-4, 2, 2, 2)), "multiplicity": 1}]
    for mask in MASKS:
        out.append({"table": table({(1, 0, 0, 0): 1, (0, *(-m for m in mask)): -1}), "multiplicity": 1})
    return out


def f_product_factors():
    unit = [(0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
    out = [{"table": monomial((-4, -5, -5, -5)), "multiplicity": 1}]
    for mask in MASKS:
        out.append({"table": table({(1, *mask): 1, (0, 0, 0, 0): -1}), "multiplicity": 1})
    for x in unit:
        out.append({"table": table({tuple(2 * a for a in x): 1, (0, 0, 0, 0): -1}), "multiplicity": 1})
    for i, j in combinations(range(3), 2):
        out.append({"table": table({unit[j]: 1, unit[i]: -1}), "multiplicity": 1})
        out.append({"table": table({tuple(a + b for a, b in zip(unit[i], unit[j])): 1, (0, 0, 0, 0): -1}),
                    "multiplicity": 1})
    return out


def determinant():
    """det(X_i^j - X_i^-j) by six signed permutations and the signs of the powers."""
    det = Counter()
    for perm in permutations((1, 2, 3)):
        for signs in product((-1, 1), repeat=3):
            det[(0, *(signs[i] * perm[i] for i in range(3)))] += sign(perm) * signs[0] * signs[1] * signs[2]
    return {k: v for k, v in det.items() if v}


def expand_d():
    d = Counter({(-4, 2, 2, 2): 1})
    for mask in MASKS:
        nxt = Counter()
        for (t, *x), v in d.items():
            nxt[(t + 1, *x)] += v
            nxt[(t, *(xi - m for xi, m in zip(x, mask)))] -= v
        d = Counter({k: v for k, v in nxt.items() if v})
    return dict(d)


def times(a, b):
    out = Counter()
    for e1, c1 in a.items():
        for e2, c2 in b.items():
            out[tuple(x + y for x, y in zip(e1, e2))] += c1 * c2
    return {k: v for k, v in out.items() if v}


def goal(operation, dividend, factors, checks, expected=None, variables=VARIABLES):
    doc = {"format": "encabulator/laurent-goal-v1", "field": "Q", "group": "integer", "variables": list(variables),
           "operation": operation, "dividend": dividend, "factors": factors, "requested_checks": checks}
    if expected is not None:
        doc["expected_support"] = expected
    return doc


def elliptic_goals():
    """The fixed PR 9 goals: D, F from its product form, F / D, and a translated scaled seed."""
    d, h = expand_d(), determinant()
    f = times(d, h)
    box_f = [[-4, 4], [-5, 5], [-5, 5], [-5, 5]]
    goals = {
        "D": goal("expand", table(d), d_factors(), [["dividend", "expected_support"]],
                  {"terms": len(d), "extrema": [[-4, 4], [-2, 2], [-2, 2], [-2, 2]]}),
        "F-product": goal("expand", table(f), f_product_factors(), CHECKS_F, {"terms": 1680, "extrema": box_f}),
        "F-over-D": goal("exact_division", table(f), d_factors(),
                         CHECKS_F + [["quotient", "alternating_swaps"], ["quotient", "reflections"]],
                         {"terms": 1680, "extrema": box_f}),
    }
    # A second seed: labels a -> a + 1 and sums s -> s + 2, scaled by 3/7. Not odd about zero.
    scale = Fraction(3, 7)
    moved = {(e[0] + 2, *(x + 1 for x in e[1:])): scale * c for e, c in f.items()}
    goals["F-translated-over-D"] = goal(
        "exact_division", table(moved), d_factors(),
        [["dividend", "alternating_swaps"], ["dividend", "reflections"], ["dividend", "zero_substitutions"],
         ["quotient", "alternating_swaps"], ["quotient", "reflections"]])
    # Outside the research rule: (X^-2 - 1)(X^2 + 1) = X^-2 - X^2, with the interior exponent 0 missing.
    goals["outside-rule"] = goal("expand", table({(-2,): 1, (2,): -1}, ["X"]),
                                 [{"table": table({(-2,): 1, (0,): -1}, ["X"]), "multiplicity": 1},
                                  {"table": table({(2,): 1, (0,): 1}, ["X"]), "multiplicity": 1}],
                                 [["dividend", "expected_support"]], {"terms": 2, "extrema": [[-2, 2]]}, ["X"])
    return goals


def prove(goal_doc, work=None):
    """Evidence for a goal: the quotient of a division, the shifts, the boxes and the digest."""
    c = checker()
    variables, dividend, factors, checks = c.read_goal(goal_doc)
    ring = c.polynomial.Ring(["v%d" % i for i in range(len(variables))], work=work or c.WORK)
    divisor, shift = c.product_of(ring, factors)
    quotient = None
    if goal_doc["operation"] == "expand":
        product_table = divisor
    else:
        nd, ld = c.shifted(dividend)
        nv, lv = c.shifted(divisor)
        q = ring.divide(nd, nv)
        if q is None:
            raise c.Rejected("the factor product does not divide the dividend")
        quotient = c.restore(q, [a - b for a, b in zip(ld, lv)])
        product_table = c.multiply(ring, quotient, divisor)
    boxes = [c.box(t) for t, _ in factors]
    divisor_box = [[sum(m * b[i][0] for (_, m), b in zip(factors, boxes)),
                    sum(m * b[i][1] for (_, m), b in zip(factors, boxes))] for i in range(len(variables))]
    extrema = {"divisor": divisor_box, "dividend": c.box(dividend)}
    if quotient is not None:
        extrema["quotient"] = c.box(quotient)
    results = {}
    for target, name in checks:
        try:
            results[f"{target}:{name}"] = c.rule(name, dividend if target == "dividend" else quotient,
                                                 goal_doc, len(variables))
        except c.Rejected as error:
            raise c.Rejected(f"{target}: {error}") from None
    return {"format": c.EVIDENCE, "goal_sha256": c.digest(goal_doc),
            "quotient_or_null": None if quotient is None else c.write_table(quotient, variables),
            "normalization_offsets": {"factors": [c.shifted(t)[1] for t, _ in factors], "divisor": shift},
            "extrema": extrema, "product_digest": c.digest(c.write_table(product_table, variables)),
            "checks": results}


def blocks_to_table(blocks, values):
    """Re-expand block coefficients over all endpoint choices and all six signed permutations.

    A block is (s, ((a1, b1), (a2, b2), (a3, b3))) with a_i + b_i = s; its value sits at
    (s, a1, a2, a3). Choosing b_i flips the sign; permuting labels multiplies by the sign.
    """
    out = Counter()
    for (s, triple), value in zip(blocks, values):
        if not value:
            continue
        for perm in permutations(range(3)):
            for bits in product((0, 1), repeat=3):
                x = tuple(triple[perm[k]][bits[k]] for k in range(3))
                out[(s, *x)] += sign(perm) * (-1) ** sum(bits) * value
    return {k: v for k, v in out.items() if v}


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prove")
    p.add_argument("goal", type=Path)
    p.add_argument("--out", type=Path, required=True)
    e = sub.add_parser("elliptic")
    e.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    c = checker()
    if a.command == "prove":
        doc = c.strict_load(a.goal.read_bytes())
        evidence = prove(doc)
        result = c.check(doc, evidence)
        with a.out.open("xb") as stream:
            stream.write(canonical(evidence))
        print(json.dumps(result, sort_keys=True))
        return 0
    a.out.mkdir()
    for name, doc in elliptic_goals().items():
        (a.out / f"{name}.goal.json").write_bytes(canonical(doc))
        evidence = prove(doc)
        c.check(doc, evidence)
        (a.out / f"{name}.evidence.json").write_bytes(canonical(evidence))
    return 0


if __name__ == "__main__":
    sys.exit(main())
