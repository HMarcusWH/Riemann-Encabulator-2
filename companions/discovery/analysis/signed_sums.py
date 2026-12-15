"""Exact finite enclosures. External assumptions are never certified here."""
from collections import deque
from fractions import Fraction


def _integer(value):
    if type(value) is not int or value.bit_length() > 4096:
        raise ValueError("expected an integer with at most 4096 bits")
    return value


def _exact(value):
    if type(value) not in (int, Fraction):
        raise ValueError("exact values required")
    if _integer(value.denominator) <= 0:
        raise ValueError("invalid denominator")
    return Fraction(_integer(value.numerator), value.denominator)


def enclose_sum(weights, values, *, radii, tail=None, bias=0):
    """Bound a signed sum with componentwise absolute errors on the weights.

    Omitting a tail requests only the finite part. An explicit tail is a
    caller-supplied absolute bound, including when its value is zero.
    """
    if not 0 < len(weights) == len(values) == len(radii) <= 65536:
        raise ValueError("one weight and radius per value required")
    bias = _exact(bias)
    if bias < 0:
        raise ValueError("negative bias radius")
    center = rounding = Fraction()
    for w, v, r in zip(weights, values, radii):
        w, v, r = map(_exact, (w, v, r))
        if r < 0:
            raise ValueError("negative weight radius")
        center = _exact(center + w * v)
        rounding = _exact(rounding + r * abs(v))
    result = dict(center=center, rounding=rounding, bias=bias,
                  finite=(center-rounding-bias, center+rounding+bias))
    if tail is not None:
        tail = _exact(tail)
        if tail < 0:
            raise ValueError("negative tail radius")
        lo, hi = result["finite"]
        result.update(assumed_tail=tail, conditional_total=(lo-tail, hi+tail))
    return result


def separated_pairs(rows, gap, *, scale=1, max_rows=1_100_000, max_window=65536):
    """Sum u0*v2 + u2*v0 - 2*u1*v1 over ordered positions y-x > gap.

    Each row is (position, three integer interval pairs) with implicit
    denominator scale. The input can be a single-pass iterable.
    """
    if (_integer(gap) < 0 or _integer(scale) <= 0 or
            not 1 <= _integer(max_rows) <= 1_100_000 or
            not 1 <= _integer(max_window) <= 65536):
        raise ValueError("invalid separation, scale or budget")
    past = [(0, 0)] * 3
    pending = deque()
    previous = None
    count = pairs = lower = upper = 0
    for pos, moments in rows:
        count += 1
        if count > max_rows:
            raise ValueError("row budget exceeded")
        pos = _integer(pos)
        if previous is not None and pos <= previous:
            raise ValueError("positions must strictly increase")
        previous = pos
        if len(moments) != 3:
            raise ValueError("expected three moments")
        current = []
        for a, b in moments:
            if _integer(a) > _integer(b):
                raise ValueError("inverted interval")
            current.append((a, b))
        while pending and pos - pending[0][0] > gap:
            _, leaving = pending.popleft()
            past = [(a+c, b+d) for (a, b), (c, d) in zip(past, leaving)]
        pairs += count - 1 - len(pending)
        for i, factor in enumerate((1, -2, 1)):
            a, b = past[i]
            c, d = current[2-i]
            terms = (a*c, a*d, b*c, b*d)
            lo, hi = min(terms), max(terms)
            lower += factor * (hi if factor < 0 else lo)
            upper += factor * (lo if factor < 0 else hi)
        if len(pending) >= max_window:
            raise ValueError("window budget exceeded")
        pending.append((pos, current))
    return dict(rows=count, pairs=pairs, lower=Fraction(lower, scale**2),
                upper=Fraction(upper, scale**2))


def gaussian_weights(knots, decay, *, bits=128):
    """Enclose integrals of exp(-a*x*x) between successive interval knots.

    Both knots and decay use closed rational endpoint pairs. Return dyadic
    midpoints and validated absolute errors. Domain [-1,1], 0 <= a <= 40.
    """
    if not 2 <= len(knots) <= 1024 or not 1 <= _integer(bits) <= 400:
        raise ValueError("invalid Gaussian grid size or output precision")
    scale = 10**150
    denominator = 1 << bits

    def floor(x):
        return (x*scale).__floor__()

    def ceil(x):
        return (x*scale).__ceil__()

    a, b = map(_exact, decay)
    if not 0 <= a <= b <= 40:
        raise ValueError("decay outside [0,40]")
    amin, amax = floor(a), ceil(b)
    unit = scale**3

    def integral(lo, hi):
        # Integrate the degree-360 Taylor polynomial of exp(-u), u=a*x^2.
        # The Lagrange error is <= 40^361/361! < 10^-150 throughout.
        low, high = floor(lo), ceil(hi)
        squares = (low*low, high*high)
        minimum = 0 if low <= 0 <= high else min(squares)
        ratio = (-amax*max(squares), -amin*minimum)
        left, right = low, high
        for j in range(1, 361):
            products = [t*u for t in (low, high) for u in ratio]
            low = min(products)//(j*unit)
            high = -((-max(products))//(j*unit))
            left += low//(2*j+1)
            right -= (-high)//(2*j+1)
        return left-1, right+1

    weights, radii = [], []
    previous = None
    last = -1
    for interval in knots:
        lo, hi = map(_exact, interval)
        if not last <= lo <= hi <= 1:
            raise ValueError("knots must be ordered in [-1,1]")
        last = hi
        current = integral(lo, hi)
        if previous is not None:
            lower = max(0, current[0]-previous[1])
            upper = current[1]-previous[0]
            target = ((lower+upper)*denominator+scale)//(2*scale)
            radius = max(target*scale-lower*denominator, upper*denominator-target*scale)
            weights.append(Fraction(target, denominator))
            radii.append(Fraction(-((-radius)//scale), denominator))
        previous = current
    return weights, radii
