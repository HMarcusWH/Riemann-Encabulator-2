"""Rebuild finite Schur and raw-window LPs, including the original 88 byte-pinned cases."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from math import comb, isqrt
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'verification'))
import check_proof_v1 as oracle
import replay_zeta23 as z


def centered_window(bounds, n, width, recursive):
    """Enclose each finite difference via doubled midpoints and absolute radii."""
    def energy(start):
        samples = bounds[start-1:start+width]
        z.require(len(samples) == width+1 and all(lo <= hi for lo, hi in samples), 'invalid window')
        centers = [lo+hi for lo, hi in samples]
        radii = [hi-lo for lo, hi in samples]
        lower = upper = 0
        for degree in range(width+1):
            if recursive:
                midpoint, radius = centers[0], radii[0]
                centers = [x-y for x, y in zip(centers, centers[1:])]
                radii = [x+y for x, y in zip(radii, radii[1:])]
            else:
                midpoint = sum((-1)**j*comb(degree, j)*centers[j] for j in range(degree+1))
                radius = sum(comb(degree, j)*radii[j] for j in range(degree+1))
            lower += comb(width, degree)*max(0, abs(midpoint)-radius)**2
            upper += comb(width, degree)*(abs(midpoint)+radius)**2
        z.require(lower % 4 == upper % 4 == 0, 'nonintegral squared endpoint')
        return lower//4, upper//4

    left, right = energy(n), energy(n+1)
    lo = (width+1)*left[0] - width*right[1]
    hi = (width+1)*left[1] - width*right[0]
    return [n, width, 'pass' if lo >= 0 else 'fail' if hi < 0 else 'unknown', lo, hi]


def windows():
    folder = ROOT / 'research/theorems/spectral'
    data = (folder / 'bounds.json').read_bytes()
    z.require(sha256(data).hexdigest() == 'b1400f0eff6a3ef29e540d232f37f68cc6b5b04d1fc3f5ae22ff218691aad92a',
              'changed spectral input')
    bounds = json.loads(data)['bounds']
    # The pinned research script imports Unix resource at module scope.
    # Preserve it byte-for-byte. Unix runs both formulations of both methods.
    actual = runpy.run_path(str(folder / 'run.py'))['actual'] if sys.platform != 'win32' else None
    rows = []
    raw = []
    for n in range(1, 241):
        width = isqrt(n)
        row = centered_window(bounds, n, width, False)
        z.require(row == centered_window(bounds, n, width, True), 'midpoint and radius differences disagree')
        if actual is not None:
            z.require(row == actual(bounds, n, width, True) == actual(bounds, n, width, False),
                      'centered and endpoint differences disagree')
        rows.append(row)
        # An alternative finite statistic. It does not repair negative width tests.
        v = bounds[n-1:n+width+1]
        z.require(len(v) == width + 2, 'missing window endpoint')
        raw.append(Q(sum(max(x*x, y*y) for x, y in v), len(v)*10**180))
    z.require(rows == json.loads((folder / 'evidence/cert.json').read_bytes())['real'], 'width regression')
    z.require(Counter(r[2] for r in rows) == {'pass': 164, 'fail': 76}, 'width coverage')
    return list(z.blocks(raw, 240, Q('0.01')))


def digest(values):
    return sha256(b''.join(map(z.encode, values))).hexdigest()


def replay(consumer):
    goals = [z.budget(*x) for x in z.BUDGETS.values()]
    for size, length, moves, cap, count in [
            (2048, '5.98', 96, '22.351106', 86),
            (8192, '5.980', 96, '22.300673', 342),
            (16384, '5.987', 97, '22.367473', 683)]:
        ratios = z.schur_ratios(size, Q(length), moves)
        blocks = list(z.blocks(ratios, size, Q(cap)))
        z.require(len(blocks) == count, 'Schur partition')
        goals.extend(g for _, g in blocks)
    z.require(len(goals) == 1113 and digest(goals[:88]) == z.GOALS, 'compact inventory')
    goals.extend(g for _, g in windows())
    z.require(len(goals) == 1123, 'raw partition')
    with tempfile.TemporaryDirectory() as name:
        d = Path(name)
        (d / 'goals.json').write_bytes(z.encode(goals))
        subprocess.run(['node', consumer, 'lp', d], check=True)
        proofs = json.loads((d / 'proofs.json').read_bytes())
    z.require(digest(proofs[:88]) == z.PROOFS, 'legacy proofs')
    for g, p in zip(goals, proofs, strict=True):
        z.require(oracle.replay(p, g) == g, 'LP replay')
        for bad, wrong in ((False, z.changed(g)), (True, g)):
            if bad:
                p = json.loads(z.encode(p))
                p['steps'][-1]['witness']['primal'][0] = '2'
            try:
                oracle.replay(p, wrong)
            except oracle.ReplayError:
                continue
            raise ValueError('accepted invalid LP')
    print(json.dumps(dict(widthPass=164, widthFail=76, compact=1113, raw=10,
                          goalsSha256=digest(goals), proofsSha256=digest(proofs))))


if __name__ == '__main__':
    replay(Path(sys.argv[1]).resolve())
