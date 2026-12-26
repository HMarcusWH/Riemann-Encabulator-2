"""Offline Track S audit. Uses python-flint 0.9 for exact chart arithmetic."""

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from flint import fmpq_mpoly_ctx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "verification"))
import check_linear as linear
from check_linear import require

DIGEST = "441a01af3bfb306b6685b10a2d2ac0f489479010e82b18faa4dfc6040d3023f4"
NAMES = ("a", "b", "c", "u", "v", "w")


class Rational:
    """Normalized fraction over Q[three free generators]."""

    def __init__(self, x, y):
        require(bool(y), "chart pole")
        g = x.gcd(y)
        c = (y / g).leading_coefficient()
        self.x, self.y = (x / g) / c, (y / g) / c

    def __add__(self, other):
        return Rational(self.x * other.y + other.x * self.y, self.y * other.y)

    def __neg__(self):
        return Rational(-self.x, self.y)

    def __mul__(self, other):
        return Rational(self.x * other.x, self.y * other.y)

    def __pow__(self, n):
        if n < 0:
            return Rational(self.y ** (-n), self.x ** (-n))
        return Rational(self.x**n, self.y**n)

    def key(self):
        return f"({self.x})/({self.y})"


def expression(text, env, one):
    """No executable expressions or dynamic attribute access."""

    def read(t):
        if isinstance(t, ast.Constant) and type(t.value) is int and abs(t.value) <= 1000:
            return Rational(one.x * t.value, one.y)
        if isinstance(t, ast.Name):
            return env[t.id]
        if isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.USub):
            return -read(t.operand)
        if isinstance(t, ast.BinOp):
            x = read(t.left)
            if isinstance(t.op, ast.Pow):
                require(
                    isinstance(t.right, ast.Constant)
                    and type(t.right.value) is int
                    and 0 <= t.right.value <= 12,
                    "polynomial exponent",
                )
                return x**t.right.value
            y = read(t.right)
            if isinstance(t.op, ast.Add):
                return x + y
            if isinstance(t.op, ast.Sub):
                return x + -y
            if isinstance(t.op, ast.Mult):
                return x * y
            if isinstance(t.op, ast.Div):
                return x * y**-1
        raise ValueError("unsupported polynomial syntax")

    return read(ast.parse(text.replace("^", "**"), mode="eval").body)


def replay(doc, rec, i):
    st, an, rg = rec["stratum"], rec["analysis"], rec["proof"]
    require(i == rec["id"] == an["index"] == rg["index"], "alignment")
    require(
        st["cone"] == an["cone"] == rg["cone"] and [doc["rays"][k] for k in st["cone"]] == st["rays"], "cone"
    )
    w = st["w"]

    def dot(e):
        return sum(a * b for a, b in zip(w, e, strict=True))

    zero = [j for j, (_, _, e) in enumerate(doc["arguments"]) if dot(e) == 0]
    require(w == an["w"] and zero == st["Z"] == an["Z"] == rg["Z"], "initial weights")
    (chart,) = an["components"]
    ctx = fmpq_mpoly_ctx.get(tuple(chart["free"]), "lex")
    unit = ctx.gens()[0] ** 0
    one = Rational(unit, unit)
    env = {k: Rational(g, unit) for k, g in zip(chart["free"], ctx.gens(), strict=True)}
    for k, v in chart["solution"].items():
        require(k not in env, "duplicate coordinate")
        env[k] = expression(v, env, one)
    require(set(env) == set(NAMES) and all(f.x for f in env.values()), "torus guard")
    for polynomial in st["initial"]:
        require(not expression(polynomial, dict(env, h=one), one).x, "initial form")
    for x, y, z in [("a", "c", "u"), ("b", "a", "v"), ("c", "b", "w")]:
        # Original ideal: z - xy + x - 1. Take the terms of least weight.
        weights = dict(zip(NAMES, w, strict=True))
        terms = [
            (weights[z], env[z]),
            (weights[x] + weights[y], -env[x] * env[y]),
            (weights[x], env[x]),
            (0, -one),
        ]
        low = min(t for t, _ in terms)
        value = sum((f for t, f in terms if t == low), one + -one)
        require(not value.x, "initial equation")
    target = Counter({one.key(): -3})
    symbols = {}
    for j in zero:
        c, sign, e = doc["arguments"][j]
        f = one if sign == 1 else -one
        for k, r in zip(NAMES, e, strict=True):
            f = f * env[k] ** r
        target[f.key()] += c
        symbols[f.key()] = f
    columns = []
    for text in rg["T3_arguments"] or []:
        z = expression(text, env, one)
        fs = (z, one + -z, one + -(z**-1))
        col = Counter(f.key() for f in fs)
        col[one.key()] -= 1
        columns.append(col)
        symbols.update((f.key(), f) for f in fs)
    if rg["kind"] == "R3":
        require(i == 0 and len(zero) == 22, "generic R3 premise")
        columns.append(target)
    for k, f in symbols.items():
        inverse = (f**-1).key()
        if inverse != k:
            columns.append({k: 1, inverse: -1})
    keys = sorted(set(target).union(*columns))
    pos = {k: j for j, k in enumerate(keys)}
    A = dict(
        format=linear.MATRIX_FORMAT,
        rows=len(keys),
        columns=len(columns),
        entries=sorted([pos[k], j, str(c)] for j, col in enumerate(columns) for k, c in col.items() if c),
    )
    b = [str(target[k]) for k in keys]
    require((keys, A, b) == (rec["symbols"], rec["A"], rec["b"]), "specialization mismatch")
    if any(target.values()):
        require(
            rec["solve"] and linear.check(rec["solve"], A, rhs=b) == {"verdict": "solution"},
            "missing solution",
        )
        return "solve"
    require(rec["solve"] is None, "unexpected solve")
    return "direct"


def check(doc):
    records = doc["records"]
    require(len(records) == 217 and len(doc["arguments"]) == 22, "incomplete manifest")
    result = Counter(replay(doc, r, i) for i, r in enumerate(records))
    require(result == {"solve": 98, "direct": 119}, "coverage")
    require(
        hashlib.sha256(json.dumps(doc, separators=(",", ":")).encode() + b"\n").hexdigest() == DIGEST,
        "source differs from pinned manifest",
    )
    return dict(result)


if __name__ == "__main__":
    print(check(json.loads((HERE / "track-s.json").read_bytes())))
