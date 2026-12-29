"""Finite projective Taylor lift. Return a 'bands' input for a sequence of nodes."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from math import comb
from model import Q, fields, integer, levels, columns, need, rational, bands, read, canonical
from review import rank


def validate_source(g):
    fields(g, "order dimension nodes")
    n = integer(g["dimension"], 1, 12)
    e = integer(g["order"], 1, 12 // n)
    need(type(g["nodes"]) is list and 1 <= len(g["nodes"]) <= 12, "node count")
    frames = []
    for node in g["nodes"]:
        fields(node, "at basis levels")
        s = None if node["at"] == "infinity" else rational(node["at"])
        U = columns(node["basis"], n, n)
        a = levels(node["levels"], n, 0)
        need(rank(U, n) == n and max(a) + e - 1 <= 16, "invalid lift")
        frames.append((s, U, a))
    return n, e, frames


def compile_jets(g):
    n, e, frames = validate_source(g)
    states = []
    for s, U, a in frames:
        B, weights = [], []
        for j in range(e):
            # Inverse Taylor basis (X-s)^j at a finite node, reversal at infinity.
            c = [
                (
                    Q(k == e - 1 - j)
                    if s is None
                    else (comb(j, k) * (-s) ** (j - k) if k <= j else Q())
                )
                for k in range(e)
            ]
            for v, w in zip(U, a):
                B.append([str(h * x) for h in c for x in v])
                weights.append(w + j)
        states.append(dict(levels=weights, basis=B))
    # Integer cuts encode presentation order only. They are not node coordinates.
    out = dict(kind="bands", n=n * e, cuts=list(map(str, range(1, len(states) + 2))), states=states)
    bands(out)
    return out


def verify_lift(g, out):
    # Recover Taylor coefficients by repeated synthetic division, independently
    # of the binomial expansion used for construction.
    n, e, _ = validate_source(g)
    N, c, states = bands(out)
    need(N == n * e and c == list(range(1, len(g["nodes"]) + 2)), "cut mismatch")
    for h, (w, B) in zip(g["nodes"], states[1:-1], strict=True):
        M = columns(h["basis"], n, n)
        need(rank(M, n) == n, "singular coefficient frame")
        for index, col in enumerate(B):
            j, k = divmod(index, n)
            need(w[index] == h["levels"][k] + j, "grade mismatch")
            V = [col[t : t + n] for t in range(0, n * e, n)]
            if h["at"] == "infinity":
                jets = V[::-1]
            else:
                s = rational(h["at"])
                jets = []
                while V:
                    for t in reversed(range(1, len(V))):
                        V[t - 1] = [x + s * y for x, y in zip(V[t - 1], V[t])]
                    jets.append(V.pop(0))
            need(jets == [M[k] if t == j else [Q()] * n for t in range(e)], "Taylor mismatch")


if __name__ == "__main__":
    g = read(sys.argv[1])
    out = compile_jets(g)
    verify_lift(g, out)
    print(canonical(out))
