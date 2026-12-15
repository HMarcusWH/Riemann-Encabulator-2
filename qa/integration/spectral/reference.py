"""Rebuild finite Schur and raw-window LPs, including the original 88 byte-pinned cases."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from math import isqrt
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


def windows():
    folder = ROOT / 'research/theorems/spectral'
    data = (folder / 'bounds.json').read_bytes()
    z.require(sha256(data).hexdigest() == 'b1400f0eff6a3ef29e540d232f37f68cc6b5b04d1fc3f5ae22ff218691aad92a',
              'changed spectral input')
    bounds = json.loads(data)['bounds']
    actual = runpy.run_path(str(folder / 'run.py'))['actual']
    rows = []
    raw = []
    for n in range(1, 241):
        width = isqrt(n)
        row = actual(bounds, n, width, True)
        z.require(row == actual(bounds, n, width, False), 'finite differences disagree')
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
