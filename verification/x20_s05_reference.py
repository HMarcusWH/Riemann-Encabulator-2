"""Independent exact-coordinate fixtures for finite X20 and S05 budgets."""

import argparse
from fractions import Fraction as Q
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path('tests/fixtures/x20-s05.tsv')
DOMAIN = 'InvalidDomain'
SHAPE = 'DimensionMismatch'


def vector(text):
    return () if text == '-' else tuple(map(Q, text.split(',')))


def selected(value, mode):
    if mode == 'positive':
        return max(0, value)
    if mode == 'negative':
        return max(0, -value)
    if mode == 'nonnegative' and value >= 0:
        return value
    raise ValueError(DOMAIN)


def bound(value, upper):
    return value, upper, 0 <= value <= upper


def moments(operation, parts):
    weights, samples = map(vector, parts[:2])
    if len(weights) != len(samples):
        raise ValueError(SHAPE)
    if any(w < 0 for w in weights):
        raise ValueError(DOMAIN)
    if operation == 'jensen':
        mode, order = parts[2], int(parts[3])
        if order <= 0:
            raise ValueError(DOMAIN)
        terms = [selected(x, mode) for x in samples]
        mass, first = sum(weights), sum(w*x for w, x in zip(weights, terms))
        last = sum(w*x**order for w, x in zip(weights, terms))
        return mass, first, last, *bound(first**order, mass**(order-1)*last)
    p, r, q = map(int, parts[2].split(','))
    if not 0 < p < r < q or any(x < 0 for x in samples):
        raise ValueError(DOMAIN)
    low, middle, high = (sum(w*x**j for w, x in zip(weights, samples)) for j in (p, r, q))
    return low, middle, high, *bound(middle**(q-p), low**(q-r)*high**(r-p))


def young(parts):
    cap = int(parts[2])
    actual = []
    for component in parts[:2]:
        observation, mode, root, order, denominator = component.split(',')
        order, denominator = int(order), int(denominator)
        value, root = selected(Q(observation), mode), Q(root)
        if not 0 < denominator < order or root < 0:
            raise ValueError(DOMAIN)
        if order > cap:
            raise ValueError('Overflow')
        if root**denominator != value:
            raise ValueError(DOMAIN)
        actual.append((value, root**order, Q(denominator, order)))
    (a, ap, inv_p), (b, bp, inv_q) = actual
    if inv_p + inv_q != 1:
        raise ValueError(DOMAIN)
    return bound(a*b, inv_p*ap + inv_q*bp)


def bipolar(parts):
    positive = negative = discrepancy = removal = raw_energy = Q(0)
    for part in parts:
        if part == '-':
            continue
        n, removed, p, m, reference, raw, charge, height, weight = vector(part)
        if n != removed+p+m:
            raise ValueError('CountConservation')
        survivor = p-m
        if (abs(raw) > n or abs(charge) > removed or (n-raw) % 2
                or (removed-charge) % 2 or raw-charge != survivor):
            raise ValueError('ChargeConservation')
        if weight < 0:
            raise ValueError('NegativeWeight')
        if height < max(abs(raw), abs(survivor)):
            raise ValueError('Height')
        e, o = p-(reference-removed)/2, m-(reference-removed)/2
        positive += 4*weight*max(0, e)*max(0, -o)
        negative += 4*weight*max(0, o)*max(0, -e)
        discrepancy += weight*(n-reference)**2
        removal += 2*weight*height*abs(charge)
        raw_energy += weight*raw**2
    return positive, negative, discrepancy, removal, *bound(raw_energy, positive+negative+discrepancy+removal)


def metric(operation, parts):
    a, b, d = vector(parts[0])
    total, source, background = map(vector, parts[1:4])
    ell, upper = vector(parts[4])
    if any(len(x) != 2 for x in (total, source, background)):
        raise ValueError(SHAPE)
    if total != tuple(x+y for x, y in zip(source, background)):
        raise ValueError(DOMAIN)

    def square(vector):
        x, y = vector
        return a*x*x + 2*b*x*y + d*y*y

    source_squared = square(source)
    if upper < 0 or upper**2 < source_squared:
        raise ValueError(DOMAIN)
    signed = square(background)-ell
    total_squared = square(total)
    if operation == 'allocate':
        limit = 2*(source_squared + max(0, signed) + abs(ell))
        return *bound(total_squared, limit), max(0, (total_squared-2*abs(ell))/4)
    factor = (1+upper)**2*(1+abs(ell))
    total_shifted, offset_shifted = 1+total_squared, 1+max(0, signed)
    return (total_squared, source_squared, signed, factor,
            *bound(total_shifted, factor*offset_shifted), *bound(offset_shifted, factor*total_shifted))


def tradeoff(operation, parts):
    h, radius, amplitude, coeff, force, residual = vector(parts[0])
    p, m, d = map(int, parts[1].split(','))
    cap = int(parts[-1])
    if not (0 < h <= radius and min(amplitude, coeff) > 0 and min(force, residual) >= 0 and 0 < p < m and d > 0):
        raise ValueError(DOMAIN)
    if max(m, d) > cap:
        raise ValueError('Overflow')
    if operation == 'guard':
        return (2*coeff*force)**d*h**(m-p) <= amplitude**d,
    root = Q(parts[2])
    if root <= 0 or root**d != h:
        raise ValueError(DOMAIN)
    low, high = amplitude*root**p, coeff*force*root**m
    return (low/2,) if 2*high <= low <= residual+high else 'None'


def evaluate(operation, raw):
    parts = raw.split(';')
    try:
        if operation in ('jensen', 'interpolate'):
            return moments(operation, parts)
        if operation == 'young':
            return young(parts)
        if operation == 'disk':
            point, center, coefficient, radius2, plane = vector(raw)
            if radius2 < 0 or (point-center)**2 > radius2 or coefficient*point < plane:
                raise ValueError(DOMAIN)
            return bound(max(0, plane-coefficient*center)**2, coefficient**2*radius2)
        if operation == 'horizon':
            *src_id, src, rate = vector(parts[0])
            *dst_id, dst, dst_rate = vector(parts[1])
            if src_id != dst_id or rate != dst_rate or min(src, dst, rate) < 0:
                raise ValueError(DOMAIN)
            return dst <= src,
        if operation == 'bipolar':
            return bipolar(parts)
        if operation in ('ratio', 'allocate'):
            return metric(operation, parts)
        if operation in ('guard', 'tradeoff'):
            return tradeoff(operation, parts)
        if operation == 'terminal':
            barrier, memory, magnitude, length, energy = vector(raw)
            required = max(0, barrier-memory)
            if min(memory, magnitude, length, energy) < 0 or magnitude < required or magnitude**2 > length*energy:
                raise ValueError(DOMAIN)
            return bound(required**2, length*energy)
    except ValueError as error:
        if str(error) not in {DOMAIN, SHAPE, 'Overflow', 'CountConservation', 'ChargeConservation', 'Height', 'NegativeWeight'}:
            raise
        return str(error)
    raise ValueError(f'unknown energy budget operation {operation}')


CELLS = '8,2,5,1,6,6,2,6,1/2;6,2,1,3,5,-4,-2,4,3'
METRIC = '2,1,3;2,1;1,0;1,1;'
FRACTIONAL = '1/4,1,2,1,4,1/2;1,3,2'
CASES = (
    ('JENSEN-POS', 'jensen', '1/2,1/3,3;2,-2,1;positive;3'),
    ('JENSEN-NEG', 'jensen', '3,1/2;-2,1;negative;2'),
    ('JENSEN-ORDER-ONE', 'jensen', '2,1/3;5/2,1;nonnegative;1'),
    ('JENSEN-EMPTY', 'jensen', '-;-;nonnegative;4'),
    ('JENSEN-ZERO-MASS', 'jensen', '0,0;-4,1;positive;6'),
    ('JENSEN-BAD-WEIGHT', 'jensen', '-1;0;nonnegative;2'),
    ('JENSEN-SHAPE', 'jensen', '1,2;1;positive;2'),
    ('INTERPOLATE-FRACTION', 'interpolate', '2/3,3/2,4;1/2,2,0;1,2,4'),
    ('INTERPOLATE-EMPTY', 'interpolate', '-;-;2,3,4'),
    ('INTERPOLATE-BAD-ORDER', 'interpolate', '1;2;1,1,4'),
    ('YOUNG-MIXED', 'young', '-4,negative,2,3,2;2,positive,2,3,1;4'),
    ('YOUNG-CLIPPED', 'young', '-2,positive,0,2,1;2,nonnegative,2,2,1;2'),
    ('YOUNG-BAD-ROOT', 'young', '-4,negative,1,3,2;2,positive,2,3,1;4'),
    ('YOUNG-BAD-CONJUGACY', 'young', '4,positive,2,3,2;4,positive,2,3,2;4'),
    ('DISK-ACTIVE', 'disk', '2,1/2,2,9/4,4'),
    ('DISK-NEGATIVE-GAP', 'disk', '0,0,1,1,-2'),
    ('DISK-BAD-POINT', 'disk', '2,0,1,1,0'),
    ('DISK-ZERO-COEFFICIENT', 'disk', '0,0,0,1,0'),
    ('HORIZON-MATCH', 'horizon', '1,2,3,4,2,1/2;1,2,3,4,3/2,1/2'),
    ('HORIZON-ABOVE', 'horizon', '1,2,3,4,2,1/2;1,2,3,4,3,1/2'),
    ('HORIZON-WRONG-INDEX', 'horizon', '1,2,3,4,2,1/2;1,2,4,4,1,1/2'),
    ('BIPOLAR-SHARED', 'bipolar', CELLS),
    ('BIPOLAR-EMPTY', 'bipolar', '-'),
    ('BIPOLAR-WRONG-COUNT', 'bipolar', '8,1,5,1,6,6,2,6,1/2'),
    ('RATIO-SIGNED-OFFSET', 'ratio', METRIC+'8,2'),
    ('RATIO-NON-DIAGONAL', 'ratio', '3,1/2,2;3/2,0;1/2,1;1,-1;-1/2,2'),
    ('ALLOCATE-NEGATIVE-OFFSET', 'allocate', METRIC+'-1,2'),
    ('ALLOCATE-BAD-NORM', 'allocate', METRIC+'8,1'),
    ('GUARD-FRACTIONAL-EQUALITY', 'guard', FRACTIONAL+';3'),
    ('GUARD-LARGER-POINT', 'guard', '1/2,1,2,1,4,1/2;1,3,2;3'),
    ('TRADEOFF-FRACTIONAL', 'tradeoff', FRACTIONAL+';1/2;3'),
    ('TRADEOFF-MISSING-PREMISE', 'tradeoff', '1/4,1,2,1,4,0;1,3,2;1/2;3'),
    ('TRADEOFF-ZERO-FORCE', 'tradeoff', '1/3,1,6,1,0,2;1,2,1;1/3;3'),
    ('TRADEOFF-BAD-ROOT', 'tradeoff', FRACTIONAL+';1/4;3'),
    ('GUARD-CAP', 'guard', FRACTIONAL+';2'),
    ('TERMINAL-BARRIER', 'terminal', '5,2,3,2,9/2'),
    ('TERMINAL-ZERO-WINDOW', 'terminal', '2,3,0,0,5'),
    ('TERMINAL-UNVERIFIED-ENERGY', 'terminal', '5,2,3,1,8'),
)


def render(value):
    return value if isinstance(value, str) else ','.join(str(item).lower() for item in value)


def records():
    for identifier, operation, args in CASES:
        yield f'REF-X20-S05-{identifier}', operation, args, render(evaluate(operation, args))


def run(root=ROOT, *, write=False):
    rows = list(records())
    payload = ''.join('\t'.join(case)+'\n' for case in rows).encode('ascii')
    fixture = root / FIXTURE
    if write:
        fixture.write_bytes(payload)
    if fixture.read_bytes() != payload:
        raise ArithmeticError('the X20/S05 fixture differs from the direct Fraction model')
    for identifier, *_ in rows:
        print(f'REFERENCE_CASE {identifier}: PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    run(write=parser.parse_args().write)
