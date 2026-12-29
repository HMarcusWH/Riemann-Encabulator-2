"""Small input language. Matrices and adapted bases are lists of columns."""

from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path


def need(test, why):
    if not test:
        raise ValueError(why)


def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def bind(g):
    return hashlib.sha256(canonical(g).encode()).hexdigest()


def read(path):
    def unique(kv):
        need(len(dict(kv)) == len(kv), "duplicate JSON key")
        return dict(kv)

    path = Path(path)
    need(path.stat().st_size <= 2**22, "4 MiB limit")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def fields(x, keys):
    need(type(x) is dict and x.keys() == set(keys.split()), "expected fields " + keys)


def integer(x, lo, hi):
    need(type(x) is int and lo <= x <= hi, "integer out of bounds")
    return x


def array(x, n):
    need(type(x) is list and len(x) == n, "unexpected length")
    return x


def rational(x, bits=96):
    need(type(x) is str and 0 < len(x) <= bits + 2, "use strings for exact scalars")
    q = Q(x)
    need(
        str(q) == x and max(q.numerator.bit_length(), q.denominator.bit_length()) <= bits,
        "noncanonical or large rational",
    )
    return q


def columns(x, m, n):
    return [[rational(v) for v in array(col, m)] for col in array(x, n)]


def eye(n):
    return [[Q(i == j) for i in range(n)] for j in range(n)]


def levels(x, n, lo=-16):
    return [integer(v, lo, 16) for v in array(x, n)]


def bands(g):
    fields(g, "kind n cuts states")
    need(g["kind"] == "bands", "bands only")
    n = integer(g["n"], 1, 12)
    z = ([0] * n, eye(n))
    ll = integer(len(g["cuts"]), 0, 13)
    c = [rational(v, 32) for v in array(g["cuts"], ll)]
    need(all(x > 0 for x in c) and c == sorted(set(c)), "positive strict cuts")
    states = []
    for h in array(g["states"], max(ll - 1, 0)):
        fields(h, "levels basis")
        states.append((levels(h["levels"], n, 0), columns(h["basis"], n, n)))
    return n, c, [z] + states + ([z] if c else [])


def linear(g):
    """Outputs a,b,A,k,shift. k is the normalized source cochain degree or None."""
    if g["kind"] == "map":
        fields(g, "kind source target columns shift")
        n, m = [integer(len(g[x]), 1, 16) for x in ("source", "target")]
        return (
            levels(g["source"], n),
            levels(g["target"], m),
            columns(g["columns"], m, n),
            None,
            integer(g["shift"], -33, 33),
        )
    page = g["kind"] == "spectral.page"
    fields(g, "kind method format ring complex filtration" + (" page" if page else ""))
    need(
        (g["kind"], g["method"])
        in (("spectral.page", "filtered_lifts"), ("convergence.strong", "bounded_filtration"))
        and g["format"] == "encabulator/solver-goal-v1"
        and g["ring"] == "Q",
        "unsupported goal",
    )
    if page:
        integer(g["page"], 0, 64)
    h = g["complex"]
    fields(h, "grading degrees d")
    n = integer(len(h["degrees"]), 0, 12)
    need(h["grading"] in ("chain", "cochain"), "grading")
    sign = -1 if h["grading"] == "chain" else 1
    k = [sign * integer(x, -1024, 1024) for x in array(h["degrees"], n)]
    f = g["filtration"]
    if isinstance(f, dict):
        fields(f, "increasing")
        f = [-v for v in levels(f["increasing"], n)]
    a = levels(f, n)
    d = columns(h["d"], n, n)
    for x, col in enumerate(d):
        for y, v in enumerate(col):
            need(not v or (k[y] == k[x] + 1 and a[y] >= a[x]), "degree or filtration violation")
        need(all(sum(v * w for v, w in zip(col, row)) == 0 for row in zip(*d)), "nonzero d^2")
    return a, a, d, k, 0


def legs(g):
    """Limits imply all reachable heights are at most 16 with no height pruning."""
    fields(g, "kind n cuts types")
    need(g["kind"] == "legs", "leg specification")
    n = integer(g["n"], 1, 4)
    m = integer(len(g["cuts"]), 0, 8)
    c = [rational(v, 32) for v in array(g["cuts"], m)]
    need(all(x > 0 for x in c) and c == sorted(set(c)), "positive strict legs")
    for pos in array(g["types"], m):
        array(pos, n)
        need(any([integer(x, -2, 2) for x in pos]) and pos == sorted(pos), "sorted nonzero types")
    return n, g["types"]
