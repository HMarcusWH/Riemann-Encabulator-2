"""Finite S5 test, order one. No asymptotic or Euler–Maclaurin assumption."""
from fractions import Fraction

from flint import arb, arb_mat, arb_poly, ctx
from sympy import factorint, mobius

GRID = 10**12
BASIS = [(s, k) for s in (1, -1) for k in range(3)]


def _need(cond, why):
    if not cond:
        raise ValueError(why)


def _upper(z):
    return int((z * GRID).upper().ceil().unique_fmpz())


def _scale(r, full):
    _need(type(r) is int and 5 <= r <= 28, "requires 5 <= r <= 28")
    _need(type(full) is Fraction and 0 < full <= 1, "full energy upper")
    X = r**3
    A = X / arb(X).log()**2
    low = int(A.floor().unique_fmpz())
    M = int((A**3).sqrt().sqrt().floor().unique_fmpz())
    _need(arb(X).log() >= 4 and 2 <= A < r*r, "wrong horizon")
    _need(low < A < low+1 and M**4 <= A**3 < (M+1)**4, "ambiguous split")
    return X, A, low, M


def _gram(l, h):
    """Integrals of pairwise basis products on log [l,h]."""
    u, v = l.log(), h.log()
    moments = {}
    for s in (1, -1, 0):
        for k in range(5):
            if s == 0:
                value = (v**(k+1) - u**(k+1)) / (k+1)
            else:
                value = s * (h**s * v**k - l**s * u**k)
                if k:
                    value -= k * s * moments[s, k-1]
            moments[s, k] = value
    return arb_mat([[moments[(s+t)//2, i+j] for s, i in BASIS] for t, j in BASIS])


def _trace(r, full, low, M):
    return dict(order=1, level=r, full=str(full), floor_A=low, cutoff=M,
                support="A < mk <= x", long="local - short",
                background="B_local - B_short", grid=GRID)


def produce(r, full_upper):
    """Build the short field by a forward sieve. Fit once over the whole horizon."""
    with ctx.workprec(176):
        X, A, low, M = _scale(r, full_upper)
        logs = [arb(0)] + [arb(i).log() for i in range(1, X+1)]
        short = [arb(0)] * (X+1)
        local = short.copy()
        for m in range(1, X+1):
            mu = int(mobius(m))
            for n in range(m, X+1, m):
                delta = mu * logs[n//m]
                local[n] += delta
                if m <= M:
                    short[n] += delta

        normal = _gram(A, arb(X))
        rhs, norm, extra = arb_mat(6, 1), arb(0), arb(0)
        c, b = 1 + arb.const_euler(), arb(0)
        a = d = arb(0)
        for n in range(1, X):
            if n < r*r:
                c += local[n]/n
                b -= local[n]
            if n < low:
                continue
            if n > low:
                a += short[n]/n
                d -= short[n]
            G = _gram(A if n == low else arb(n), arb(n+1))
            p = arb_mat([[a], [0], [0], [d], [0], [0]])
            rhs += G*p
            norm += (p.transpose()*G*p)[0, 0]
            if n < r*r:
                f = arb_mat([[c], [-1], [0], [b], [0], [0]])
                extra += (f.transpose()*G*f)[0, 0]
        fit = [_upper(x) for x in normal.solve(rhs).entries()]
        bkg = arb_mat([[arb(x)/GRID] for x in fit])
        cost = norm + (bkg.transpose() * (normal*bkg - 2*rhs))[0, 0]
        proof = _trace(r, full_upper, low, M)
        proof.update(fit=fit, extra=_upper(extra), short_squared=_upper(cost))
        proof["q"] = _upper(_bound(X, A, full_upper, proof))
        return proof


def _bound(X, A, full, proof):
    span = (X/A).log()
    energy = arb(full.numerator)/full.denominator + arb(proof["extra"])/GRID
    return (span*energy).sqrt() + (span*proof["short_squared"]/GRID).sqrt()


def _primitive(p, q, x):
    """Antiderivative of the squared field in log coordinates."""
    t = x.log()
    def exp_term(poly, s):
        # Solve R' + s R = poly by a finite derivative series for s = +/-1.
        acc = arb_poly([])
        while poly.length():
            acc += s * poly
            poly = -s * poly.derivative()
        return x**s * acc(t)
    return exp_term(p*p, 1) + (2*p*q).integral()(t) + exp_term(q*q, -1)


def _split(n, M):
    """Compare coefficients of formal log-primes, including zero and endpoint terms."""
    local = factorint(n)
    # Enumerate square-free divisors from the factorization. Others have mu=0.
    terms = [(1, 1)]
    for p in local:
        terms += [(m*p, -sign) for m, sign in terms]
    short = {}
    for p in local:
        short[p] = long = 0
        for m, sign in terms:
            power = sign * (local[p] - int(m % p == 0))
            if m <= M:
                short[p] += power
            else:
                long += power
        _need(short[p] + long == int(len(local) == 1), "divisor identity")
    L = arb(next(iter(local))).log() if len(local) == 1 else arb(0)
    S = sum((arb(p).log()*e for p, e in short.items()), arb(0))
    return L, S


def review(r, full_upper, proof):
    """No fit, sieve or Gram solve. Rebuild the split and integrate every residual."""
    with ctx.workprec(224):
        X, A, low, M = _scale(r, full_upper)
        fixed = _trace(r, full_upper, low, M)
        _need(type(proof) is dict and proof.keys() == fixed.keys() |
              {"fit", "extra", "short_squared", "q"}, "unknown or missing key")
        _need(all(type(proof[k]) is type(v) and proof[k] == v for k, v in fixed.items()),
              "wrong Green source or convention")
        fit = proof["fit"]
        _need(type(fit) is list and len(fit) == 6 and
              all(type(x) is int and abs(x) < 10**30 for x in fit), "fit")
        _need(all(type(proof[k]) is int and 0 < proof[k] < 10**30
                  for k in ("extra", "short_squared", "q")), "upper units")
        p, q = (arb_poly([-arb(x)/GRID for x in row]) for row in (fit[:3], fit[3:]))
        c = arb_poly([1+arb.const_euler(), -1])
        d = arb_poly([0])
        extra = window = residual = arb(0)
        for n in range(1, X+1):
            L, S = _split(n, M)
            c += arb_poly([L/n])
            d -= arb_poly([L])
            if n < low or n == X:
                continue
            if n > low:
                p += arb_poly([S/n])
                q -= arb_poly([S])
            l, h = (A if n == low else arb(n)), arb(n+1)
            residual += _primitive(p, q, h) - _primitive(p, q, l)
            e = _primitive(c, d, h) - _primitive(c, d, l)
            if n < r*r:
                extra += e
            else:
                window += e
        _need(window * full_upper.denominator <= full_upper.numerator, "underpaid full energy")
        _need(extra * GRID <= proof["extra"], "uncovered lower interval")
        _need(residual * GRID <= proof["short_squared"], "short residual")
        _need(_bound(X, A, full_upper, proof) * GRID <= proof["q"], "long quotient")
        return Fraction(proof["q"], GRID)
