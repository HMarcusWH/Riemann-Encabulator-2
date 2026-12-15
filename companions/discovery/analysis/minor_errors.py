"""Exact source checks on a fixed rational minor and finite dyadic substitutions.

Only selected coordinates are included in the certified Frobenius and divisibility
tests. The returned rank lower bound applies to the whole matrix by restriction.
"""

import hashlib
import json
from fractions import Fraction as Q
from math import gcd, lcm, prod


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _literal(s):
    _check(type(s) is str and 0 < len(s) <= 80 and all(c in "-0123456789/" for c in s),
           "expected a short rational")
    try:
        value = Q(s)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("invalid scalar") from exc
    _check(str(value) == s and max(value.numerator.bit_length(), value.denominator.bit_length()) <= 128,
           "expected canonical scalar within the bit budget")
    return value


def _integer(x, lo, hi):
    _check(type(x) is int and lo <= x <= hi, "integer outside profile")
    return x


def _wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _eliminate(matrix):
    """Eliminate rational rows. Return rank and signed determinant."""
    rows = [list(r) for r in matrix]
    n = len(rows)
    determinant = Q(1)
    rank = 0
    for j in range(n):
        pos = next((i for i in range(rank, n) if rows[i][j]), None)
        if pos is None:
            continue
        if pos != rank:
            rows[pos], rows[rank] = rows[rank], rows[pos]
            determinant = -determinant
        pivot = rows[rank][j]
        determinant *= pivot
        for i in range(rank + 1, n):
            if rows[i][j]:
                ratio = rows[i][j] / pivot
                for c in range(j, n):
                    rows[i][c] -= ratio * rows[rank][c]
        rank += 1
    return rank, determinant if rank == n else Q(0)


def _spacing(denominators, modulus, norm2):
    # For rank <= r each surviving row expansion uses at most r rows
    # of Z. After clearing, all other rows contribute a factor M*d_i.
    n = len(denominators)
    divisors = [0] * (n + 1)
    for mask in range(1 << n):
        r = mask.bit_count()
        factor = prod(modulus*d for i, d in enumerate(denominators) if not mask & (1 << i))
        divisors[r] = gcd(divisors[r], factor)
    factor = prod(denominators)
    common = 0
    for r, divisor in enumerate(divisors):
        common = gcd(common, divisor)
        # Equality is allowed. Only a strict violation excludes rank <= r.
        if Q(common, factor)**2 <= (norm2/n)**n:
            return {"clearers": denominators, "factor": factor, "rankLower": r}
    raise ArithmeticError("nonzero determinant contradicts all spacings")


def _terms(z, g, rank, clearers, modulus, expected):
    terms = []
    for mask in range(1 << len(z)):
        chosen = [i for i in range(len(z)) if mask & (1 << i)]
        mixed = [row if i in chosen else g[i] for i, row in enumerate(z)]
        term = _eliminate(mixed)[1]
        _check(len(chosen) <= rank or term == 0, "dependent mixed rows")
        unit = Q(modulus**(len(z)-len(chosen)), prod(clearers[i] for i in chosen))
        _check((term/unit).denominator == 1, "wrong mixed divisibility")
        terms.append(term)
    _check(sum(terms) == expected, "mixed determinant did not reconstruct")
    return list(map(str, terms))


def analyze_cut(goal):
    """Analyze the fixed minor of Y = Z + G + E with B = Z + G nonsingular."""
    _check(type(goal) is dict and set(goal) == {
        "field", "Y", "Z", "G", "E", "rows", "columns", "modulus", "maxErrorSquared"
    } and goal["field"] == "Q", "expected a rational minor goal")
    modulus = _integer(goal["modulus"], 2, 2**64)
    cap = _literal(goal["maxErrorSquared"])
    y = goal["Y"]
    _check(type(y) is list and 1 <= len(y) <= 24 and type(y[0]) is list and 1 <= len(y[0]) <= 24,
           "matrix dimensions")
    r, c = goal["rows"], goal["columns"]
    for ids, limit in ((r, len(y)), (c, len(y[0]))):
        _check(type(ids) is list and 1 <= len(ids) <= 6 and
               all(type(i) is int and 0 <= i < limit for i in ids) and len(ids) == len(set(ids)),
               "invalid or repeated minor index")
    n = len(r)
    _check(n == len(c), "minor is not square")

    def restrict(matrix):
        _check(type(matrix) is list and len(matrix) == len(y) and
               all(type(v) is list and len(v) == len(y[0]) for v in matrix), "matrix mismatch")
        full = [[_literal(x) for x in row] for row in matrix]
        return [[full[i][j] for j in c] for i in r]

    target, z, g, e = (restrict(goal[name]) for name in ("Y", "Z", "G", "E"))
    b = [[z[i][j]+g[i][j] for j in range(n)] for i in range(n)]
    _check(all(b[i][j]+e[i][j] == target[i][j] for i in range(n) for j in range(n)),
           "minor reconstruction failed")
    _check(all((x/modulus).denominator == 1 for row in g for x in row), "not divisible over integers")
    error2 = sum(x*x for row in e for x in row)
    _check(error2 <= cap, "ordinary error budget exceeded")
    _, det = _eliminate(b)
    _check(det != 0, "selected perturbed minor is singular")
    rank, det_z = _eliminate(z)
    norm2 = sum(x*x for row in b for x in row)
    _check(det**2 <= (norm2/n)**n, "determinant upper bound")
    out = {"source": hashlib.sha256(_wire(goal)).hexdigest(), "detB": str(det), "detZ": str(det_z),
           "rankZ": rank, "errorSquared": str(error2), "normSquared": str(norm2)}
    for label, u, v in (("row", z, g), ("column", list(zip(*z)), list(zip(*g)))):
        ds = [lcm(*(x.denominator for x in row)) for row in u]
        out[label] = _spacing(ds, modulus, norm2)
        out[label]["mixed"] = _terms(u, v, rank, ds, modulus, det)
    uniform = lcm(*out["row"]["clearers"])
    _check(uniform.bit_length()*n <= 8192, "uniform denominator product exceeds bit budget")
    out["uniform"] = _spacing([uniform]*n, modulus, norm2)
    _check(max(out[k]["rankLower"] for k in ("row", "column", "uniform")) <= rank,
           "rank bound inconsistent with elimination")
    return out


def verify_cut(goal, witness):
    """A submitted report must agree on every mixed term and the exact source."""
    return _wire(analyze_cut(goal)) == _wire(witness)


def dyadic_window(*, z, b, units, low_cap, high_cap, terms):
    """Check one finite substitution after contraction, on a single output pin.

    Each term is an expanded scalar coefficient times 2**exponent. The caller
    supplies both correction multiplicities. Report the exact retained sum and
    check discarded terms against the two independent budgets. There is no
    inference about an unexpanded template or an untested output coordinate.
    """
    _integer(units, 1, 64)
    _integer(b, 1, 64)
    _integer(z, 1, b*units)
    _integer(low_cap, 0, b*units)
    _integer(high_cap, 0, b*units)
    _check(type(terms) is list and len(terms) <= 4096, "term limit")
    bottom = -z - (b+2)*units
    low = high = kept = magnitude = Q(0)
    classes, losses = [], []
    for row in terms:
        _check(type(row) is dict and set(row) == {"exponent", "coefficient", "low", "high"},
               "invalid scalar term")
        j = _integer(row["exponent"], -8192, 8192)
        a = _literal(row["coefficient"])
        _check(a.denominator & (a.denominator-1) == 0, "non-dyadic coefficient")
        losses.append(a.denominator.bit_length()-1)
        value = a*Q(2)**j
        l_count = _integer(row["low"], 0, b*units)
        h_count = _integer(row["high"], 0, b*units)
        if j < bottom or (j < z and l_count > low_cap):
            classes.append("low")
            magnitude += abs(value)
            low += value
        elif j >= z or h_count > high_cap:
            _check((value/(2**z)).denominator == 1, "lost divisibility after contraction")
            classes.append("high")
            high += value
        else:
            classes.append("kept")
            kept += value
    _check(magnitude <= Q(1, 2**z), "discarded low terms exceed absolute budget")
    return {"window": [bottom, z], "classes": classes, "denominatorBits": losses, "low": str(low),
            "absoluteLow": str(magnitude), "high": str(high), "kept": str(kept),
            "source": hashlib.sha256(_wire([z, b, units, low_cap, high_cap, terms])).hexdigest()}


def verify_window(goal, witness):
    """Bind the complete signed term stream to its independent precision ledger."""
    _check(type(goal) is dict and set(goal) == {
        "z", "b", "units", "low_cap", "high_cap", "terms"
    }, "expected an explicit substitution goal")
    return _wire(dyadic_window(**goal)) == _wire(witness)
