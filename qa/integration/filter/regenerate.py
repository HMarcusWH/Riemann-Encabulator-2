"""Reconstruct the original arithmetic rows independently of the optimizer."""
from fractions import Fraction
from hashlib import sha256
from itertools import accumulate
import json
from math import isqrt
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'companions/discovery/analysis'))
import positive_real


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def interval_ratio(height, numerator, denominator):
    if (type(height) is not int or not 4 <= height <= 4096 or height & (height - 1)):
        raise ValueError("height must be a power of two from 4 to 4096")
    if (type(numerator) is not int or type(denominator) is not int
            or not 1 <= denominator < numerator <= 10**9 or 4*numerator > 5*denominator):
        raise ValueError("need 1 < numerator/denominator <= 5/4 with integer terms <= 10^9")
    return Fraction(numerator, denominator)


def cells(height, numerator=9, denominator=8):
    """Build strict square-cell sums using direct prime marking and prefix differences."""
    key = (numerator, denominator)
    return cell_tables(height, [key])[key]


def _mobius(end):
    """Return signed Möbius values for every integer from 0 through end."""
    prime = bytearray(b'\1')*(end+1)
    for p in range(2, isqrt(end)+1):
        if prime[p]:
            prime[p*p::p] = bytes((end-p*p)//p+1)
    # Each prime negates its multiples. Apply that sign flip to a byte slice
    # at once, leaving zeros from earlier square factors unchanged.
    mu = bytearray(b'\x01')*(end+1)
    negate = bytes.maketrans(b'\x01\xff', b'\xff\x01')
    for p, flag in enumerate(prime):
        if p >= 2 and flag:
            mu[p::p] = mu[p::p].translate(negate)
            if p*p <= end:
                mu[p*p::p*p] = bytes(end//(p*p))
    del prime
    mu[0] = 0
    return memoryview(mu).cast('b')  # 0xff represents -1


def cell_tables(height, ratios):
    """Reuse one Möbius sieve and retain prefix sums only at cell endpoints."""
    requests = {(u, v): interval_ratio(height, u, v) for u, v in ratios}
    if not requests:
        raise ValueError("at least one ratio required")
    squares = [k*k for k in range(1, height)]
    cuts = set(squares)
    tables = {}
    for key, ratio in requests.items():
        numerator, denominator = ratio.numerator, ratio.denominator
        table = [0]
        for square in squares:
            right = (numerator*square-1)//denominator
            check(denominator*right < numerator*square <= denominator*(right+1), 'strict upper endpoint')
            cuts.add(right)
            table.append(right)
        tables[key] = table

    # Disjoint signed slices visit each Möbius value once. A repeated cut
    # (including an empty cell) needs only one exact inclusive prefix sum.
    mu = _mobius(max(cuts))
    prefix = {}
    first = total = 0
    for last in sorted(cuts):
        total += sum(mu[first:last+1])
        prefix[last] = total
        first = last+1
    for table in tables.values():
        for k, square in enumerate(squares, 1):
            right = table[k]
            table[k] = prefix[right]-prefix[square]
            if k < 128 or k == height-1:
                check(table[k] == sum(mu[square+1:right+1]), 'open endpoints')
    return tables


def coefficients(table, n):
    height = 1 << n
    cols = []
    for j in range(n-1):
        first = 1 << ((n-j)//2)
        prefix = [0]*first+list(accumulate(table[first:height >> j]))
        cols.append([4**j*prefix[i >> j] for i in range(height)])
    return list(map(list, zip(*cols, strict=True)))


def problem(matrix):
    return dict(kind="positiveRealHingeV1", rows=len(matrix), columns=len(matrix[0]),
                rowMajor=[str(x) for row in matrix for x in row], signs=["-1", "1"])


def checked(matrix, proposal):
    original = problem(matrix)
    claim = positive_real.verify(original, proposal)
    return dict(witness=proposal, goal=claim)


def envelope(p, w, goal):
    return dict(format='riemann-encabulator/proof-v1', conclusion='Q', statement=goal, steps=[
        dict(id='P', rule='positiveRealFilterProblem', premises=[], witness=p),
        dict(id='Q', rule='positiveRealFilterOptimum', premises=['P'], witness=w)])


def replay(directory, full=True, host=None):
    cases = json.loads((HERE/'expected.json').read_bytes())
    check(set(cases) == set(map(str, range(4, 13))), 'filter inventory')
    height = 4096 if full else 64
    source = cells(height)
    if host:
        cmd = [host, '--signed-prefix-v1', str(height)]
        raw = subprocess.check_output(cmd+['1200000000', '20000000'])
        meta = json.loads(raw)
        check(meta['cells'] == source and meta['endpoint'] == (9*(height-1)**2-1)//8, 'host values')
        for w, b in [(meta['workBound']-1, meta['payloadBytes']), (meta['workBound'], meta['payloadBytes']-1)]:
            run = subprocess.run(cmd+[str(w), str(b)], capture_output=True)
            check(run.returncode and not run.stdout and b'budget exceeded' in run.stderr, 'host cap')
        print('independent source', sha256(raw).hexdigest(), meta['workBound'], meta['payloadBytes'])
    (directory/'source.json').write_bytes(wire(source))
    values = []
    for n in range(4, height.bit_length()):
        m = coefficients(source, n)
        record = cases[str(n)]
        p = problem(m)
        goal, w = record['goal'], record['witness']
        check(positive_real.verify(p, w) == goal, 'reference optimum mismatch')
        check(sha256(wire(p)).hexdigest() == goal['problemSha256'], 'source identity')
        for j in range(2):
            bad = json.loads(wire(w))
            bad['lower'][j]['box'] = []
            try:
                positive_real.verify(p, bad)
            except ValueError:
                continue
            raise ValueError('empty dual accepted')
        proof = wire(envelope(p, w, goal))
        check(len(proof) <= 1_048_576, 'wire cap')
        (directory/f'{1<<n}.proof.json').write_bytes(proof)
        (directory/f'{1<<n}.goal.json').write_bytes(wire(goal))
        values.append(goal['value'])
    return values


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=Path)
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    check(not any(args.out.iterdir()), 'expected empty output directory')
    print(replay(args.out, not args.quick, args.host))
