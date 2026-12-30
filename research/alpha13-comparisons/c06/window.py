"""Two real-ball enclosures of the literal energies for small r."""
from flint import arb, ctx
from sympy import primerange, factorint

GRID = 10**12


def endpoints(ball):
    z = ball * GRID
    return [int(z.lower().floor().unique_fmpz()), int(z.upper().ceil().unique_fmpz())]


def _events(x):
    for p in primerange(2, x+1):
        m = p
        while m <= x:
            yield m, p
            m *= p


def _positive(l, h, c, b, integrate, depth, peak):
    """Use the full cell if positive, discard it if negative, else bisect."""
    gl, gh = c-l.log()-b/l, c-h.log()-b/h
    if gl >= 0 and gh >= 0:
        return integrate(l, h)
    if peak:
        # G/x increases up to B and then decreases.
        if (b <= l and gl <= 0) or (b >= h and gh <= 0) or (
                b > 0 and c - b.log() - 1 <= 0):
            return arb(0)
    elif gl + (h-l)**2/(8*l*l) < 0 and gh + (h-l)**2/(8*l*l) < 0:
        # G'' = -1/x. Divide the chord error by x >= l.
        return arb(0)
    if depth == 0:
        return arb(0).union(integrate(l, h))
    m = (l+h)/2
    return sum(_positive(u,v,c,b,integrate,depth-1,peak) for u,v in [(l,m),(m,h)])


def measure(r):
    with ctx.workprec(176):
        y, x = r*r, r**3
        c, b = 1+arb.const_euler(), arb(0)
        e = pos = arb(0)
        events = dict(_events(x))
        l = arb(y)
        for n in sorted(set(events) | {x}):
            if n > y:
                def F(z):
                    d = c - z.log()
                    return z*((d+1)**2+1) + b*d*d - b*b/z
                h = arb(n)
                e += F(h)-F(l)
                pos += _positive(l,h,c,b,lambda u,v:F(v)-F(u),22,False)
                l = h
            if n in events:
                logp = arb(events[n]).log()
                c += logp/n
                b += logp
        return dict(level=r, events=len(events), initial=sum(n<=y for n in events),
                    at_X=x in events, grid=GRID, full=endpoints(e), positive=endpoints(pos))


def remeasure(r):
    """Recover the log-coordinate moment from integer cells and factorizations."""
    with ctx.workprec(224):
        c, b = 1+arb.const_euler(), arb(0)
        full = pos = arb(0)
        y, x = r*r, r**3
        count = head = 0
        for n in range(2, x+1):
            factors = factorint(n)
            event = len(factors)==1
            if event:
                logp = arb(next(iter(factors))).log()
                c += logp/n
                b += logp
                count += 1
                head += int(n<=y)
            if n < y or n == x:
                continue
            def H(z):
                t = z.log()
                return z*(c*c-2*c*(t-1)+t*t-2*t+2)-b*(2*c*t-t*t)-b*b/z
            lo,hi = arb(n),arb(n+1)
            full += H(hi)-H(lo)
            pos += _positive(lo,hi,c,b,lambda u,v:H(v)-H(u),26,True)
        return dict(level=r, events=count, initial=head, at_X=event, grid=GRID,
                    full=endpoints(full), positive=endpoints(pos))
