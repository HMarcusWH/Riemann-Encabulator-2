"""Rebuild one-pair columns from the triangle definition (BS e639d12, w3_one)."""

from collections import Counter
from itertools import combinations, combinations_with_replacement
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import direct16 as d

ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "verification"))
import check_linear as linear

EXPECTED = {
    3: (8, 20, 40),
    5: (72, 657, 1938),
    7: (328, 6588, 22008),
    11: (2748, 132480, 481920),
    13: (6118, 390915, 1448790),
}


def generate(p):
    """IDs use lexicographic oriented triples, then sign-normalized columns."""
    group, cubics = d.prime_cubics(p)
    cubics.sort()
    ids = {(u, v): i for i, (u, v, _) in enumerate(cubics)}
    labels = range(p + 1)
    pairs = list(combinations_with_replacement(labels, 2))
    symbols = {}
    seen = set()
    for x, y in combinations(pairs, 2):
        a, b = group.add(*x), group.add(*y)
        if a == b or not set(x).isdisjoint(y):
            continue
        for t in labels:
            if t in x or t in y:
                continue
            u = tuple(sorted((*x, group.sub(b, t))))
            v = tuple(sorted((*y, group.sub(a, t))))
            i = ids[min(u, v), max(u, v)]
            seen.add(i)
            sign = 1 if u < v else -1
            symbols[x, y, t] = i, sign
            symbols[y, x, t] = i, -sign
    d.need(len(seen) == len(cubics), "independent triple enumeration")
    relations = {}
    for (x, y, t), (i, sign) in symbols.items():
        if x > y:
            continue
        z = tuple(sorted((t, cubics[i][2])))
        for s in labels:
            col = Counter({i: sign})
            for a, b in ((x, y), (y, z), (z, x)):
                hit = symbols.get((a, b, s))
                if hit:
                    j, c = hit
                    col[j] -= c
            row = tuple(sorted((j, c) for j, c in col.items() if c))
            if row:
                flip = 1 if row[0][1] > 0 else -1
                relations.setdefault(tuple((j, c * flip) for j, c in row), (x, y, t, s, flip))
    moments = [d.odd_moment(group, c) for c in cubics]
    for i, (u, v, z) in enumerate(cubics):
        for a in labels:
            for direction in (1, -1):

                def move(q):
                    return group.add(a, q) if direction == 1 else group.sub(a, q)

                left, right = [tuple(sorted(map(move, t))) for t in (u, v)]
                j = ids[min(left, right), max(left, right)]
                parity = direction if left < right else -direction
                d.need(
                    cubics[j][2] == move(z) and moments[j] == {k: parity * v for k, v in moments[i].items()},
                    "translation/reflection sign",
                )
    order = sorted(relations)
    M = dict(
        rows=p + 1,
        columns=len(ids),
        entries=sorted([i, j, str(c)] for j, col in enumerate(moments) for i, c in col.items()),
    )
    S = dict(
        rows=len(ids),
        columns=len(order),
        entries=sorted([i, j, str(c)] for j, col in enumerate(order) for i, c in col),
    )
    d.need((len(ids), len(order), len(S["entries"])) == EXPECTED[p], "one-pair counts")
    return M, S, cubics, [relations[k] for k in order]


def run(p, dest):
    m, s, labels, data = generate(p)
    dest.mkdir()
    for name, value in [("M", m), ("S", s), ("cubics", labels), ("triangles", data)]:
        (dest / (name + ".json")).write_text(json.dumps(value, separators=(",", ":")) + "\n")
    del labels, data
    binary = os.environ.get("ENCABULATOR_LINEAR", "encabulator-linear")
    paths = [dest / "M.json", dest / "S.json"]
    proof = dest / "exactness.json"
    subprocess.run([binary, "exactness", *paths, "--out", proof], check=True, capture_output=True)
    subprocess.run([binary, "check", proof, *paths], check=True, capture_output=True)
    result = linear.check(json.loads(proof.read_bytes()), m, s)
    d.need(result["rank_M"] == (p - 1) // 2, "odd dimension")
    print(p, EXPECTED[p], result, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        if args.out:
            args.out.mkdir()
        for prime in EXPECTED if args.full else (3, 5, 7):
            run(prime, (args.out or Path(tmp)) / str(prime))
