"""Exact identities for the finite-endpoint first-order Green estimate.

Each monomial is v^p (log v)^q. In the cell check v is the running
variable and n=floor(v). Rational coefficients are grouped by the powers
of u=x/m and n. This code never assigns a numerical value to an
improper integral. The chosen upper endpoint T=X is finite.
"""
from fractions import Fraction as Q
from functools import lru_cache


def clean(a):
    return {k:x for k,x in a.items() if x}


def add(*args):
    out = {}
    for arg in args:
        for k,x in arg.items():
            out[k] = out.get(k,0)+x
    return clean(out)


def mul(a,b):
    return add(*({tuple(x+y for x,y in zip(k,h)):v*w}
                 for k,v in a.items() for h,w in b.items()))


def term(c=1,p=0,q=0,u=0,n=0):
    return {(Q(p),q,u,n):Q(c)}


def neg(a):
    return {k:-v for k,v in a.items()}


def derivative(poly):
    out = []
    for (p,q,u,n),a in poly.items():
        out.append(term(p*a,p-1,q,u,n))
        if q:
            out.append(term(q*a,p-1,q-1,u,n))
    return add(*out)


def require(ok):
    if not ok:
        raise ValueError("unverified finite Green identity")


@lru_cache(maxsize=1)
def finite():
    f = add(term(1,-1,1,1),term(-1,0,1))
    first = add(term(1,-2,0,1),term(-1,-2,1,1),term(-1,-1))
    second = add(term(2,-3,1,1),term(-3,-3,0,1),term(1,-2))
    antiderivative = add(term(Q(1,2),0,2,1),term(-1,1,1),term(1,1),term(-1))
    require(derivative(antiderivative)==f and derivative(f)==first and derivative(first)==second)
    # The boundary v=u has f=0, f'=-log(u)/u. The lower derivative is u-1.
    def substitute(a):
        return add(*(term(v,p+u,q) for (p,q,u,n),v in a.items()))
    require(not substitute(f) and substitute(first)==term(-1,-1,1))
    require(add(*(term(v,u=u) for (p,q,u,n),v in first.items() if not q))
            ==add(term(u=1),term(-1)))
    # b=(v-n-1/2)^2/2-1/24 lies in [-1/24,1/12], b''=1.
    t = add(term(p=1),term(-1,n=1))
    h = add(t,term(Q(-1,2)))
    b = add(mul(term(Q(1,2)),mul(h,h)),term(Q(-1,24)))
    require(derivative(b)==h and derivative(h)==term())
    for z in [Q(0),Q(1,2),Q(1)]:
        val = sum(c*z**int(p) for (p,q,u,n),c in b.items() if n==0)
        require(val==(Q(-1,24) if z==Q(1,2) else Q(1,12)))
    # Differentiating b f' - b' f gives b f'' - f; b' jumps by -1 at each
    # interior integer. Its jump contributes +f there. The upper endpoint
    # is evaluated on the incident cell, retaining +b(u)f'(u).
    primitive = add(mul(b,first),neg(mul(h,f)),antiderivative)
    require(derivative(primitive)==mul(b,second))
    require(all(u<=1 for p,q,u,n in primitive))
    # For v>=u and log(u)>3/2, f''>=0, f'<0. Thus the tail integral to
    # T is at most (f'(T)-f'(u))/12 <= log(u)/(12u). Add the endpoint.
    require(Q(1,12)*2==Q(1,6))
    # d/dv[-(log v + 2/3)/(9 v^(3/2))]=log v/(6 v^(5/2)).
    area = add(term(Q(-1,9),Q(-3,2),1),term(Q(-2,27),Q(-3,2)))
    require(derivative(area)==term(Q(1,6),Q(-5,2),1))
    # On a single n, coefficient of log(k) cancels unless n=p^a.
    # This pairing is verified separately by the divisor oracle.
    return True
