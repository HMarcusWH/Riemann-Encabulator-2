"""Generate and independently audit scalar laws from the two-clock experiment."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "companions/discovery"))
import discover
import verify


PAIRS = [(5, 7), (7, 7), (5, 5), (7, 31), (7, 21), (5, 31), (7, 27), (7, 107)]
CLOCKS = [(1, 1), (1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2),
          (1, 5), (5, 1), (1, 7), (1, 4)]
GOALS = [(p, q, i, j) for p, q in PAIRS for i, j in CLOCKS]
GOALS.extend((5, 5, 1, (1 << r) - 1) for r in range(4, 8))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def product(a, b):
    """Polynomial multiplication modulo two using exponent sets."""
    out = set()
    for x in a:
        out.symmetric_difference_update(x + y for y in b)
    return out


def centered(mask, steps):
    support = {i - mask.bit_length() // 2 for i in range(mask.bit_length()) if mask >> i & 1}
    out = {0}
    for _ in range(steps):
        out = product(out, support)
    return out


def system(p, q, i, j):
    """Build the summed digit transition as a sparse multigraph."""
    a, b = centered(p, i), centered(q, j)
    left = min(a | b)
    a, b = ({x - left for x in s} for s in (a, b))
    start = (frozenset({0}), frozenset({0}))
    labels, states = {start: 0}, [start]
    edges = []
    for u, v in states:
        row = []
        for x, y in ((u, v), (product(u, a), product(v, b))):
            for parity in (0, 1):
                r, s = ({t // 2 for t in values if t % 2 == parity} for values in (x, y))
                if not r or not s:
                    continue
                shift = min(r | s)
                pair = tuple(frozenset(t - shift for t in values) for values in (r, s))
                if pair not in labels:
                    require(len(states) < 512, "state budget")
                    labels[pair] = len(states)
                    states.append(pair)
                row.append(labels[pair])
        edges.append(row)
    return edges, [len(a & b) for a, b in states]


def terms(edges, column, count):
    for _ in range(count):
        yield column[0]
        column = [sum(column[j] for j in row) for row in edges]


def close(output, matrix):
    """Bounded companion discovery and verifier, including a changed action."""
    n = len(matrix)
    raw = dict(kind="quotient", dimension=n, outputs=[list(map(str, output))],
               operators=[[list(map(str, row)) for row in matrix]])
    proof = discover.quotient([output], [matrix], n, discover.Work(10**7, 4096), [])
    evidence = discover.pack(raw, proof)
    require(verify.verify(raw, evidence)["status"] == "accepted", "rejected quotient")
    bad = deepcopy(evidence)
    row = bad["certificate"]["actions"][0][0]
    row[0] = str(Fraction(row[0]) + 1)
    try:
        verify.verify(raw, bad)
    except verify.VerificationError:
        return proof
    raise ValueError("altered quotient accepted")


def law(edges, column):
    n = len(edges)
    if n <= 24:
        matrix = [[Fraction(row.count(j)) for j in range(n)] for row in edges]
        q = close([Fraction(i == 0) for i in range(n)], matrix)
        vals = [sum(x * y for x, y in zip(v, column, strict=True)) for v in q["basis"]]
        dual = close(vals, list(map(list, zip(*q["actions"][0]))))
        coeff = dual["actions"][0][-1]
    else:
        sequence = list(map(Fraction, terms(edges, column, 2*n)))
        space = discover.Span(n, discover.Work(10**8, 100000))
        for j in range(n + 1):
            independent, coeff = space.insert_with_coordinates(sequence[j:j+n])
            if not independent:
                break
        else:
            raise ValueError("no dependence")
    require(all(x.denominator == 1 for x in coeff), "nonintegral dependence")
    return [int(x) for x in coeff]


def nonsingular(matrix, prime):
    a = [[x % prime for x in row] for row in matrix]
    for i in range(len(a)):
        k = next((k for k in range(i, len(a)) if a[k][i]), None)
        if k is None:
            return False
        a[i], a[k] = a[k], a[i]
        inv = pow(a[i][i], -1, prime)
        for k in range(i + 1, len(a)):
            c = inv * a[k][i] % prime
            for j in range(i, len(a)):
                a[k][j] = (a[k][j] - c * a[i][j]) % prime
    return True


def tick(x, mask):
    out = 0
    while mask:
        low = mask & -mask
        out ^= x << (low.bit_length() - 1)
        mask -= low
    return out


def simulate(p, q, i, j):
    """Direct XOR evolution, without the section model or fitted law."""
    x = y = 1
    total = 0
    delta = (i * (p.bit_length()-1) - j * (q.bit_length()-1)) // 2
    for t in range(4096):
        total += ((x << max(0, -t*delta)) & (y << max(0, t*delta))).bit_count()
        if t & (t+1) == 0:
            yield total
        for _ in range(i):
            x = tick(x, p)
        for _ in range(j):
            y = tick(y, q)


def replay(regenerate=False):
    records = [json.loads(line) for line in (HERE/"laws.jsonl").read_text().splitlines()]
    require(len(records) == len(GOALS) == 92, "missing or extra record")
    distinct = set()
    changes = residuals = 0
    for idx, (goal, record) in enumerate(zip(GOALS, records, strict=True)):
        require(tuple(record["inputs"]) == goal, "wrong case or order")
        edges, col = system(*goal)
        c = record["law"]
        r, n = len(c), len(edges)
        require(n == record["states"] and 1 <= r <= n, "invalid dimensions")
        require(all(type(x) is int for x in c + record["initial"]), "noninteger data")
        seq = list(terms(edges, col, n + r + 32))
        require(seq[:r] == record["initial"], "initial state")
        if idx < 88:
            distinct.add((tuple(c), tuple(seq[:r])))
        else:
            require(r == idx-84 and c == [2]+[0]*(r-2)+[1], "Mersenne prediction")
        if regenerate or n <= 24:
            require(law(edges, col) == c, "discovery mismatch")
        if regenerate and idx < 88:
            require(list(simulate(*goal)) == seq[:13], "direct XOR mismatch")

        def valid(candidate):
            return all(seq[t+r] == sum(a*b for a, b in zip(candidate, seq[t:t+r], strict=True))
                       for t in range(n+32))

        require(valid(c), "nonzero residual")
        residuals += n+32
        for j in range(r):
            bad = c.copy()
            bad[j] += 1
            require(not valid(bad), "altered coefficient accepted")
            changes += 1
        minor = [seq[t:t+r] for t in range(r)]
        require(any(nonsingular(minor, p) for p in (1000000007, 1000000009, 998244353)),
                "minimality not established")
    require((len(distinct), residuals, changes) == (64, 6813, 1320), "panel drift")
    print("88 models, 64 distinct sequences, 4 follow-ups, 6813 residuals, 1320 mutations rejected")
