"""Exact factor and Bernstein-tree certificates for the positive-real filter bounds rule."""
from fractions import Fraction as Q
from math import comb

if __package__:
    from .positive_real import Capacity, fields, need
else:
    from positive_real import Capacity, fields, need

MAX_NODES = 4095
MAX_DEPTH = 30


def _powers(a, op):
    """Expand sum a_j T_j by the Chebyshev recurrence, in ascending powers."""
    prev = [Q(1)]
    cur = [Q(0), Q(1)]
    coefficients = [a[0]] + [Q(0)] * (len(a)-1)
    for j in range(1, len(a)):
        for k, x in enumerate(cur):
            coefficients[k] = op(coefficients[k] + op(a[j]*x))
        if j+1 < len(a):
            twice = [Q(0)] + [op(2*x) for x in cur]
            for k, x in enumerate(prev):
                twice[k] = op(twice[k]-x)
            prev, cur = cur, twice
    return coefficients


def _product(a, b, op):
    out = [Q(0)] * (len(a)+len(b)-1)
    for j, x in enumerate(a):
        for k, y in enumerate(b):
            out[j+k] = op(out[j+k] + op(x*y))
    return out


def _controls(p, op):
    """Bernstein coefficients on [-1,1], after the substitution x = 2t-1."""
    n = len(p) - 1
    powers = [Q(0)]*(n+1)
    for k in range(n+1):
        for j in range(k, n+1):
            powers[k] = op(powers[k]+op(p[j]*(2**k * (-1)**(j-k) * comb(j, k))))
    result = []
    for i in range(n+1):
        v = Q(0)
        for k in range(i+1):
            v = op(v + op(powers[k]*Q(comb(i, k), comb(n, k))))
        result.append(v)
    return result


def _split(b, op):
    """Exact midpoint subdivision by de Casteljau's triangle."""
    left, right = [b[0]], [b[-1]]
    while len(b) > 1:
        b = [op(op(x+y)/2) for x, y in zip(b, b[1:])]
        left.append(b[0])
        right.append(b[-1])
    return left, right[::-1]


def verify(a, boundary, meter):
    fields(boundary, "kind", "left", "right", "square", "residual", "tree")
    l, r, square, residual, tree = (boundary[k] for k in ("left", "right", "square", "residual", "tree"))
    need(boundary["kind"] == "bernsteinV1" and a[0] == 1, "invalid Bernstein boundary")
    need(type(l) is int and type(r) is int and 0 <= l < len(a) and 0 <= r < len(a), "endpoint degree")
    need(type(square) is list and 1 <= len(square) <= len(a), "square size")
    n = len(a) - l - r - 2*(len(square)-1)
    need(type(residual) is list and len(residual) == n > 0, "residual size")
    need(type(tree) is str and 0 < len(tree) <= MAX_NODES and set(tree) <= set("01"), "tree encoding")
    s = [meter.parse(x) for x in square]
    p = [meter.parse(x) for x in residual]
    need(s[-1] != 0, "unreduced square")
    op = meter.observe
    expected = _product(_product(s, s, op), p, op)
    for t in range(l+r):
        expected = _product(expected, [Q(1), Q(1 if t < l else -1)], op)
    need(_powers(a, op) == expected, "factor identity")
    stack = [(_controls(p, op), 0)]
    for bit in tree:
        need(stack, "trailing interval")
        controls, depth = stack.pop()
        op(Q(depth))
        if bit == "0":
            need(min(controls) >= 0, "negative Bernstein control")
        else:
            need(depth < MAX_DEPTH, "subdivision depth")
            left, right = _split(controls, op)
            stack.extend([(right, depth+1), (left, depth+1)])
    need(not stack, "missing interval")


def _divide(p, x, op):
    """Attempt exact division by X-x, retaining leading zeros for degree padding."""
    if len(p) == 1:
        return None
    q = [p[-1]]
    for coeff in p[-2:0:-1]:
        q.append(op(coeff + op(x*q[-1])))
    return q[::-1] if op(p[0] + op(x*q[-1])) == 0 else None


def propose(a, roots, meter):
    """Remove endpoint factors and known interior double roots before subdivision."""
    op = meter.observe
    p = _powers(a, op)
    l = r = 0
    while (q := _divide(p, Q(-1), op)) is not None:
        p = q
        l += 1
    while (q := _divide(p, Q(1), op)) is not None:
        p = [-v for v in q]
        r += 1
    square = [Q(1)]
    for x in roots:
        if -1 < x < 1:
            while (q := _divide(p, x, op)) is not None:
                p = _divide(q, x, op)
                need(p is not None, "odd interior zero")
                square = _product(square, [-x, Q(1)], op)
    tree = []
    stack = [(_controls(p, op), 0)]
    while stack:
        b, depth = stack.pop()
        if len(tree) == MAX_NODES:
            raise Capacity("Bernstein node limit")
        if min(b) >= 0:
            tree.append("0")
        else:
            need(min(b[0], b[-1]) >= 0, "negative boundary value")
            if depth >= MAX_DEPTH:
                raise Capacity("Bernstein depth limit")
            tree.append("1")
            left, right = _split(b, op)
            stack.extend([(right, depth+1), (left, depth+1)])
    return dict(kind="bernsteinV1", left=l, right=r, square=list(map(str, square)),
                residual=list(map(str, p)), tree="".join(tree))
