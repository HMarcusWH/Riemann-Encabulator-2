"""Integer interval audit of the literal event sum.

The producer marks composite positions in fixed blocks and restores powers.
Here a prime generator and an independently sorted list of higher powers are
merged. The logarithm has a different reduction, the harmonic sum is exact,
and the two directed primitives are evaluated in factored form.
"""
from copy import deepcopy
from fractions import Fraction as Q
from functools import lru_cache
from heapq import merge
from itertools import chain
from math import isqrt

P = 192
T = 1 << P
EPS = 16384
D = 10**15
DEPTH = 18


def require(ok):
    if not ok:
        raise ValueError("invalid literal window or inconsistent energy interval")


def series(a, b, terms):
    num = (a-b)*T // (a+b)
    square = num*num // T
    y = 0
    for j in range(1, terms*2, 2):
        y += num // j
        num = num*square // T
    return 2*y


@lru_cache(maxsize=1025)
def table(i):
    return series(i, 1024, 64)


def ln(x, shift=0):
    k = x.bit_length()-1-shift
    require(0 <= k < 26)
    a, b = 1024*x, 1 << (shift+k)
    i = a//b
    return k*table(2048)+table(i)+series(a, b*i, 9)


@lru_cache(maxsize=1)
def gamma():
    n = 1024
    h = sum(Q(1,j) for j in range(1,n+1))-Q(1,2*n)
    for k, b in enumerate((Q(1,6), Q(-1,30), Q(1,42), Q(-1,30), Q(5,66),
                           Q(-691,2730), Q(7,6), Q(-3617,510), Q(43867,798)),1):
        h += b/(2*k*n**(2*k))
    require(T*Q(174611,330*20*n**20) < 1)
    return int(T*h)-ln(n)-EPS-1


def primes(n):
    base = []
    for p in range(2, isqrt(n)+1):
        if all(p % q for q in base if q*q <= p):
            base.append(p)
    span = 1 << 18
    for a in range(2,n+1,span):
        b = min(a+span,n+1)
        flags = bytearray(b"\x01")*(b-a)
        for p in base:
            start = max(p*p,(a+p-1)//p*p)
            if start < b:
                flags[start-a::p] = bytes(1+(b-1-start)//p)
        i = flags.find(b"\x01")
        while i != -1:
            yield a+i
            i = flags.find(b"\x01",i+1)


def events(n):
    higher = []
    for p in primes(isqrt(n)):
        power = p*p
        while power <= n:
            higher.append((power, p))
            power *= p
    yield from merge(((p,p) for p in primes(n)), sorted(higher))


def endpoint(x, shift, lx, c, b, ch, bh):
    low, high = c-lx-EPS, ch-lx
    require(low > 0)

    def primitive(d, small, large):
        # x (d+1)^2 + x + B d^2 - B^2/x. Combine the two positive
        # terms before rounding, then round the negative one outwards.
        num = x*T*(d*d + 2*T*(d+T)) + ((small*d*d) << shift)
        return (num >> (2*P+shift)) - ((large*large << shift)//(x*T))

    return (primitive(low,b,bh)-1, primitive(high,bh,b)+1,
            low-(bh<<shift)//x-1, high-(b<<shift)//x)


def cell(u, v, lu, lv, state, ledger, shift=0):
    f, g, a, b = endpoint(u,shift,lu,*state)
    h, k, c, d = endpoint(v,shift,lv,*state)
    lo, hi = max(0,h-g), k-f
    require(lo <= hi)
    if a >= 0 and c >= 0:
        return lo,hi,lo,hi,lo,hi,0,0,0
    if 8*u*u*max(b,d) + (v-u)**2*T <= 0:
        return lo,hi,0,0,0,0,1,0,0
    if shift == DEPTH:
        return lo,hi,0,hi,0,hi,0,1,0
    ledger.charge(32)
    mid = u+v
    lm = ln(mid,shift+1)
    left = cell(2*u,mid,lu,lm,state,ledger,shift+1)
    right = cell(mid,2*v,lm,lv,state,ledger,shift+1)
    lower, upper = left[4]+right[4], min(hi, left[5]+right[5])
    require(lower <= upper)
    return lo,hi,0,hi,lower,upper,0,1,1+left[8]+right[8]


def integrate(window, ledger):
    r = window["level"]
    require(type(r) is int and 2 <= r <= 400 and ledger.bits >= 768)
    y, x = r*r, r**3
    require(window == dict(level=r, Y=y, X=x))
    return integrate_on(y,x,ledger)


# One independently computed integral can feed several same-window
# receivers. No producer data or verification decisions enter this cache.
# A hit still pays every event and subdivision on the caller's ledger.
_last_integral = None


def integrate_on(y,x,ledger):
    global _last_integral
    require(type(y) is type(x) is int and 1<=y<x<2**26 and ledger.bits>=768)
    prior = _last_integral
    if prior is not None and prior[:2]==(y,x):
        ledger.charge(prior[2])
        return deepcopy(prior[3])
    start = ledger.used
    value = _integrate(y,x,ledger)
    _last_integral = y,x,ledger.used-start,deepcopy(value)
    return value


def _integrate(y,x,ledger):
    ledger.charge(x+2048)
    c, b, count, first, cells = T+gamma(), 0, 0, 0, 0
    last, lu = y, ln(y)
    total = [0]*9
    terminal = False
    for n, p in chain(events(x), [(x+1,0)]):
        ledger.charge(20)
        end = min(n,x)
        lv = ln(end)
        if end > last:
            state = (c,b,c+EPS+3+count*(EPS+1),b+count*EPS)
            z = cell(last,end,lu,lv,state,ledger)
            for i, t in enumerate(z):
                total[i] += t
            cells += 1
            last, lu = end, lv
        if p:
            logp = lv if p == n else ln(p)
            c += logp//n
            b += logp
            count += 1
            first += n <= y
            terminal = n == x
    require(last == x and count-first+1-int(terminal) == cells)
    f,g,a,b,u,v,neg,amb,splits = total
    require(0 <= f <= g and 0 <= a <= u <= v <= b <= g)

    def project(i,j):
        return [str(Q((i*D)//T,D)),str(Q(-((-j*D)//T),D))]

    full, positive = project(f,g), project(u,v)
    error = max(Q(j)-Q(i) for i,j in (full,positive))
    counts = dict(cells=cells, nonpositive=neg, unresolved=amb, nonnegative=cells-neg-amb)
    w = dict(through_Y=first, through_X=count, event_at_X=terminal, coarse_positive=project(a,b),
             subdivisions=splits, grid_bits=P, max_depth=DEPTH)
    return dict(full=full, positive=positive, cell_counts=counts, error=str(error)), w


def evaluate(g, ledger):
    require(g["formula"] == "literalG-v1" and 1 <= g["precision_bits"] <= P)
    c, w = integrate(g["window"], ledger)
    if g["op"] != "both":
        del c["positive" if g["op"] == "full" else "full"]
    return c, w, "enclosed"
