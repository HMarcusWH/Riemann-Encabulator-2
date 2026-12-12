"""Repeated compression in a positive diagonal metric, scalar ordered shells."""
from fractions import Fraction as Q
import re


def _read(s):
    if type(s) is not str or not re.fullmatch(r"-?[0-9]{1,18}(/[1-9][0-9]{0,17})?", s):
        raise ValueError("small rational string required")
    x = Q(s)
    if str(x) != s:
        raise ValueError("noncanonical rational")
    return x


def _parse(goal):
    if (type(goal) is not dict or set(goal) != {"kind", "metric", "operator", "probe"}
            or goal["kind"] != "nested-compression"):
        raise ValueError("invalid compression source")
    g = goal["metric"]
    if type(g) is not list or not 2 <= len(g) <= 24:
        raise ValueError("dimension must be 2..24")
    n = len(g)

    def row(values):
        if type(values) is not list or len(values) != n:
            raise ValueError("wrong dimension")
        return list(map(_read, values))

    g = row(g)
    if min(g) <= 0:
        raise ValueError("nonpositive diagonal metric")
    if type(goal["operator"]) is not list or len(goal["operator"]) != n:
        raise ValueError("operator shape")
    a = [row(r) for r in goal["operator"]]
    if any(g[i] * a[i][j] != g[j] * a[j][i] for i in range(n) for j in range(i)):
        raise ValueError("metric adjoint differs from source")
    x = row(goal["probe"])
    if not any(x):
        raise ValueError("zero test direction")
    return g, a, x


def propose(goal):
    g, a, _ = _parse(goal)
    # Coordinate zero is retained. Shell j sees only 0,j,j+1,...,n-1.
    rows = [g[j] * (a[j][0] ** 2 / g[0] + sum(
        a[j][i] ** 2 / g[i] for i in range(j, len(g)))) for j in range(1, len(g))]
    return {"successive_norms_sq": list(map(str, rows))}


def verify(goal, cert):
    g, a, x = _parse(goal)
    if type(cert) is not dict or set(cert) != {"successive_norms_sq"}:
        raise ValueError("wrong residual certificate")
    k = len(g) - 1
    # By self-adjointness the dual row norm is a restricted column norm.
    energies = []
    for j in range(1, k + 1):
        retained = [i for i in range(k + 1) if i == 0 or i >= j]
        energies.append(sum(g[i] * a[i][j] ** 2 for i in retained) / g[j])
    if cert["successive_norms_sq"] != list(map(str, energies)):
        raise ValueError("successive shell residual mismatch")
    upper_sq = Q(4 * k, 2 * k + 1) * sum(energies)
    rayleigh = sum(g[i] * x[i] * q * x[j] for i, row in enumerate(a)
                   for j, q in enumerate(row) if i or j)
    norm_sq = sum(w * value**2 for w, value in zip(g, x, strict=True))
    lower_sq = (rayleigh / norm_sq) ** 2
    if lower_sq > upper_sq:
        raise ValueError("inconsistent compression enclosure")
    return {"status": "established", "scope": "squared operator norm of H-PHP",
            "shells": k, "lower_sq": str(lower_sq), "upper_sq": str(upper_sq),
            "attained": lower_sq == upper_sq}


def extremizer(k):
    g = [Q(1, 2 * k + 1)] + [Q(2, 2 * k + 1)] * k
    matrix = [[str(2 * w if i != j else w if i else 0) for j, w in enumerate(g)]
              for i in range(k + 1)]
    return {"kind": "nested-compression", "metric": list(map(str, g)),
            "operator": matrix, "probe": ["1"] * (k + 1)}


def samples():
    return [extremizer(3), extremizer(12)]
