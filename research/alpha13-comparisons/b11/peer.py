"""B11. SymPy construction, Z3 + rational review. No RE2 dependency."""
from copy import deepcopy
from fractions import Fraction
import json


def request():
    return dict(problem="prefix_filtered_integer_product",
                diagonal=-1, divisor=2, slope=3, offset=1,
                input_base=16, weight_base=32, start=8, stop=64,
                objective="all_enveloped_inputs_absolute_weighted_tail")


def _read(q):
    """Fixed grammar. stop is the first index charged to the outer remainder."""
    ref = request()
    if type(q) is not dict or set(q) != set(ref):
        raise ValueError("unexpected stream or missing field")
    for k, item in ref.items():
        if type(item) is str and q[k] != item:
            raise ValueError("unexpected objective or space")
        if type(item) is int and type(q[k]) is not int:
            if k != "input_base" or q[k] is not None:
                raise ValueError("expected integer")
    d, k, a, b, B, W, N, H = (q[key] for key in
        ("diagonal", "divisor", "slope", "offset", "input_base", "weight_base", "start", "stop"))
    if abs(d) != 1 or not 2 <= k <= 64 or max(abs(a), abs(b)) >= 2**20:
        raise ValueError("requires an integral unit and a strictly earlier dependency")
    if not (0 <= N < H <= 256 and 2 <= W <= 1024 and (B is None or 2 <= B <= 1024)):
        raise ValueError("unsupported scales or cutoff")
    return d, k, a, b, B, W, N, H


def _open(B, W, peak):
    if B is None:
        return "missing_envelope"
    if peak >= B:
        return "insufficient_domination"
    if B >= W:
        return "no_geometric_decay"


def produce(q):
    """Solve the local inverse identity, majorant equation and geometric series."""
    import sympy as sp

    d, k, a, b, B, W, N, H = _read(q)
    x, y, z, t = sp.symbols("x y z t")
    local = sp.solve(d*x - z - y, x)[0]
    inv = [int(local.coeff(v)) for v in (y, z)]
    peak = 2*abs(a) + abs(b)
    why = _open(B, W, peak)
    p = dict(question=deepcopy(q), inverse=inv, open=why)
    if why:
        return p
    alpha = sp.Rational(peak, B)
    C = sp.solve(t - (1 + alpha*t), t)[0]
    r = sp.Rational(B, W)
    tail = lambda n: sp.summation(C*r**t, (t, n, sp.oo))

    # Each absolute row norm is attainable. Follow each ancestor chain directly.
    subtotal = 0
    for n in range(N, H):
        node, multiplier, height = n, 1, 0
        while True:
            height += multiplier * B**node
            if node == 0:
                break
            multiplier *= abs(a*node + b)
            node //= k
        subtotal += sp.Rational(height, W**n)
    p.update(alpha=str(alpha), gain=str(C), ratio=str(r), upper=str(tail(N)),
             worst_prefix=str(subtotal), refined_upper=str(subtotal + tail(H)))
    return p


def _prove_steps(k, a, b, B):
    """Exclude any positive index violating the required *linear* lemmas."""
    from z3bridge import check

    A, L = abs(a), abs(b)
    smt = f"""
    (set-logic QF_LIA)
    (declare-const n Int)
    (declare-const j Int)
    (define-fun p () Int (div n {k}))
    (define-fun h ((i Int)) Int (+ (* {2*A} i) {L}))
    (assert (or
        (and (>= n 1)
             (or (< p 0) (>= p n)
                 (> (+ (* {A} n) {L}) (h (- n p)))))
        (and (>= j 1) (> (h (+ j 1)) (* {B} (h j))))))
    """
    if check(smt) != "unsat":
        raise ValueError("unresolved index or majorant step")


def _same(got, wanted):
    encode = lambda x: json.dumps(x, sort_keys=True, allow_nan=False)
    if encode(got) != encode(wanted):
        raise ValueError("lag certificate or original question mismatch")


def review(q, proof):
    """Use a forward extremizer to recheck the separate ancestor calculation."""
    d, k, a, b, B, W, N, H = _read(q)
    peak = 2*abs(a) + abs(b)
    why = _open(B, W, peak)
    # With z the signed lag term, d*(d*y+d*z)-z = y and d*(d*x-z)+d*z = x.
    result = dict(question=q, inverse=[d, d], open=why)
    if why:
        _same(proof, result)
        return dict(status="open", reason=why, filtered_inverse=True)

    _prove_steps(k, a, b, B)
    alpha, ratio = Fraction(peak, B), Fraction(B, W)
    C = Fraction(B, B - peak)
    if not (C >= 1 and 1 + C*alpha == C and 0 < ratio < 1):
        raise ValueError("growth or series step failed")

    xs, total = [], Fraction(0)
    for n in range(H):
        z = (a*n + b)*xs[n//k] if n else 0
        y = B**n if z >= 0 else -(B**n)
        x = d*(y + z)
        if d*x - z != y or abs(x) != B**n + abs(z) or abs(x) > C*B**n:
            raise ValueError("non-extremal prefix or failed inverse")
        xs.append(x)
        if n >= N:
            total += Fraction(abs(x), W**n)
    upper = C*ratio**N / (1 - ratio)
    refined = total + C*ratio**H / (1 - ratio)
    if not 0 <= total <= refined <= upper:
        raise ValueError("inconsistent bounds")
    result.update(alpha=str(alpha), gain=str(C), ratio=str(ratio), upper=str(upper),
                  worst_prefix=str(total), refined_upper=str(refined))
    _same(proof, result)
    return dict(status="bounded", filtered_inverse=True, start=N, stop=H,
                upper=str(upper), worst_case_interval=[str(total), str(refined)])


def controls(q, proof):
    for key, value in (("diagonal", 1), ("divisor", 3), ("slope", 4),
                       ("offset", -1), ("start", 9), ("stop", 63),
                       ("input_base", None), ("weight_base", 16),
                       ("problem", "direct_sum"), ("diagonal", True)):
        yield f"change_{key}_to_{value}", {**q, key: value}, proof
    for key, value in (("inverse", [1, 1]), ("gain", "1"), ("alpha", "0"),
                       ("ratio", "1/3"), ("upper", "0"), ("worst_prefix", "0"),
                       ("refined_upper", proof["worst_prefix"]), ("open", "missing_envelope")):
        yield f"forge_{key}", q, {**proof, key: value}
    yield "erase_envelope", {k: v for k, v in q.items() if k != "input_base"}, proof
    yield "upgrade_claim", q, {**proof, "strong_convergence": True}
