"""Independent exact calculation with public SymPy operations. No RE2 imports or fixture reads."""
import json
import sys
import sympy as sp

if not __debug__:
    raise RuntimeError("Run without -O so all mathematical checks execute.")

# The supplied problem. Only the six moments, support and series denominator are inputs.
M = tuple(map(sp.Integer, [4, 9, 25, 81, 289, 1089]))
left, right, base = map(sp.Integer, [0, 5, 8])
assert 0 <= left < right < base
x = sp.Symbol("x", real=True)
kernel = base / (base - x)

def measured_integral(expression):
    """Apply the data only to polynomials of degree at most five."""
    p = sp.Poly(expression, x)
    assert p.degree() < len(M)
    return sum(c * M[j] for (j,), c in p.terms())

def orthogonal_polynomial(d, weight):
    """Determine the monic polynomial from its d orthogonality equations."""
    c = sp.symbols(f"c0:{d}")
    p = x**d + sum(v * x**i for i, v in enumerate(c))
    equations = [measured_integral(weight * p * x**j) for j in range(d)]
    solution, = sp.solve(equations, c, dict=True)
    answer = p.subs(solution)
    assert answer.free_symbols == {x}
    assert all(measured_integral(weight * answer * x**j) == 0 for j in range(d))
    return answer

def extreme(lower):
    # A chosen quadrature strategy, not an automatic search for a proof method.
    anchors = [] if lower else [left, right]
    d = (len(M) - len(anchors)) // 2
    w = sp.prod(x - v for v in anchors)
    p = orthogonal_polynomial(d, w)
    interior = sp.solve(p, x)
    assert len(interior) == d and all(left < v < right for v in interior)
    nodes = sorted(anchors + interior)
    assert len(nodes) == len(set(nodes))
    k = len(nodes)
    vandermonde = sp.Matrix([[v**j for v in nodes] for j in range(k)])
    weights = [sp.simplify(v) for v in vandermonde.inv() * sp.Matrix(M[:k])]
    assert all(t > 0 for t in weights)
    assert all(not t.has(sp.Float) for t in nodes + weights)

    def evaluate(expr):
        return sp.simplify(sum(t * expr.subs(x, v) for v, t in zip(nodes, weights)))

    assert tuple(evaluate(x**j) for j in range(len(M))) == M
    value = evaluate(kernel)
    # The dual polynomial interpolates the kernel at the support of this witness.
    h = w * p**2
    hb = h.subs(x, base)
    assert sp.degree(h, x) == len(M) and hb > 0
    dual = sp.cancel(kernel * (1 - h / hb))
    assert measured_integral(dual) == value
    residual = sp.factor(kernel - dual)
    assert sp.cancel(residual - kernel * h / hb) == 0
    assert all(sp.simplify(residual.subs(x, v)) == 0 for v in nodes)
    # Denominator is positive everywhere. Search the entire interval for the wrong sign.
    assert sp.reduce_inequalities([x >= left, x <= right, base - x <= 0], x) is sp.false
    wrong = h < 0 if lower else h > 0
    assert sp.reduce_inequalities([x >= left, x <= right, wrong], x) is sp.false
    return value, {
        "orthogonal_polynomial": str(p),
        "nodes": [str(v) for v in nodes],
        "weights": [str(v) for v in weights],
        "next_moment": str(evaluate(x**len(M))),
        "kernel_integral": str(value),
        "dual_polynomial": str(dual),
        "kernel_minus_dual": str(residual),
        "wrong_sign_set_on_support": "empty",
    }

lo, low = extreme(True)
hi, high = extreme(False)
assert lo < hi and low["next_moment"] != high["next_moment"]
report = {
    "python": sys.version.split()[0], "sympy": sp.__version__,
    "problem": {"moments": list(map(int, M)), "support": [int(left), int(right)],
                "nonnegative_measure": True, "series_denominator_base": int(base)},
    "lower": low, "upper": high, "interval_width": str(hi - lo),
}
print(json.dumps(report, indent=2, sort_keys=True))
