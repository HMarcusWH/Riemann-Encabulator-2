"""Replay the three seam classifications in exact arithmetic, offline."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import product
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "companions" / "discovery"))
import discover
import verify
from census import bits, model, obstruction, orbit_data, require, search, step


def prove(start, matrices, group):
    """Close the same row space under all generators, six at a time."""
    dim = len(start)
    basis = [list(map(Fraction, start))]
    proofs = 0
    while True:
        before = len(basis)
        for k in range(0, len(group), 6):
            batch = group[k:k + 6]
            ops = [[list(map(Fraction, row)) for row in matrices[s]] for s in batch]
            goal = dict(kind="quotient", dimension=dim, outputs=[list(map(str, r)) for r in basis],
                        operators=[[list(map(str, r)) for r in m] for m in ops])
            q = discover.quotient(basis, ops, dim, discover.Work(10**7, 4096), None)
            cert = discover.pack(goal, q)
            require(verify.verify(goal, cert)["status"] == "accepted", "quotient rejected")
            if not proofs:
                altered = deepcopy(cert)
                altered["certificate"]["actions"][0][0][0] = "999999"
                try:
                    verify.verify(goal, altered)
                except verify.VerificationError:
                    pass
                else:
                    raise ValueError("altered intertwining accepted")
            proofs += 1
            basis = q["basis"]
            for row in basis:
                require(sum(row) == 1, "basis sum changed")
                for seam in batch:
                    require(sum(step(row, matrices[seam])) == 1, "generator changed the sum")
        if len(basis) == before:
            return len(basis), proofs


def raw_counter(n):
    """Direct dynamic programming on actual independent subsets, with no quotient."""
    states = []
    for a in range(1 << n):
        chosen = set(bits(a, n))
        if all((i + 1) % n not in chosen for i in chosen):
            states.append(chosen)
    signs = [(-1) ** len(b) for b in states]

    @lru_cache(None)
    def compatible(s):
        return [[i for i, a in enumerate(states) if a.isdisjoint(blocked)]
                for blocked in ({(j - t) % n for j in b for t in bits(s, n)} for b in states)]

    @lru_cache(None)
    def vector(word):
        if not word:
            return signs
        prev = vector(word[:-1])
        return [v * sum(prev[j] for j in options)
                for v, options in zip(signs, compatible(word[-1]), strict=True)]

    return lambda word: sum(vector(word))


def vertex_count(n, word):
    """Independent vertex deletion for short witnesses."""
    size = n * (len(word) + 1)
    adj = [0] * size
    for v in range(size):
        layer, i = divmod(v, n)
        targets = [n * layer + (i + 1) % n]
        if layer < len(word):
            targets.extend(n * (layer + 1) + (i + j) % n for j in bits(word[layer], n))
        for u in targets:
            adj[v] |= 1 << u
            adj[u] |= 1 << v

    @lru_cache(None)
    def count(mask):
        if not mask:
            return 1
        v = mask.bit_length() - 1
        rest = mask ^ (1 << v)
        return count(rest) - count(rest & ~adj[v])

    return count((1 << size) - 1)


def check_coverage(matrices, families, failed):
    """Prove exhaustiveness a second way, without the clique search."""
    good = [frozenset(g) for g in families]
    require(all(not any(g < h for h in good) for g in good), "nonmaximal family")
    allowed = frozenset(x for x in matrices if (x,) not in failed)
    banned = {x: set() for x in allowed}
    triples = {x: [] for x in allowed}
    for group in failed:
        if len(group) == 2:
            x, y = group
            banned[x].add(y)
            banned[y].add(x)
        if len(group) == 3:
            for x in group:
                triples[x].append(frozenset(group) - {x})

    def visit(chosen, remaining):
        if any(chosen | remaining <= g for g in good):
            return
        require(remaining, "unclassified alphabet")
        x = max(remaining, key=lambda a: len(remaining & banned[a]))
        rest = remaining - {x}
        visit(chosen, rest)
        if not any(t <= chosen for t in triples[x]):
            visit(chosen | {x}, rest - banned[x])

    visit(frozenset(), allowed)


def check_bound(n, matrices):
    """Check the signature formula and self-adjointness including chiral orbits."""
    canonical, _, reps, start = orbit_data(n)
    index = {x: j for j, x in enumerate(reps)}
    reflection = [index[canonical[sum(1 << (-i % n) for i in bits(x, n))]] for x in reps]
    signature = sum(1 if w > 0 else -1 for i, w in enumerate(start) if reflection[i] == i)
    a, b = 0, 1
    for _ in range((n - 3) // 2):
        a, b = b, a + b
    require(signature == a, "signature disagreement")
    for mat in matrices.values():
        for i, u in enumerate(reflection):
            for j, v in enumerate(reflection):
                require(start[i] * mat[i][v] == start[j] * mat[j][u],
                        "self-adjointness disagreement")
    return 1 + min(len(reps), len(reps) - a + 2)


def classify(n):
    start, matrices, labels = model(n)
    bound = check_bound(n, matrices)
    families, failed, cliques = search(start, matrices)
    sizes = Counter(labels)
    proof_count = 0
    positive = []
    for group in families:
        rank, proofs = prove(start, matrices, group)
        proof_count += proofs
        positive.append({"masks": list(group), "rank": rank, "raw": sum(sizes[s] for s in group)})

    raw = raw_counter(n)
    records = []
    for g, (word, z) in sorted(failed.items()):
        require(set(word) == set(g) and raw(word) == z != 1, "wrong failing word")
        if n <= 7:
            require(vertex_count(n, word) == z, "vertex deletion disagreement")
        for s in g:
            require(any(set(g) - {s} <= set(h) for h in families), "nonminimal obstruction")
        records.append([g, word, z])

    check_coverage(matrices, families, failed)
    hardest = {5: (3,), 7: (1, 11, 1), 11: (365,) + (77,) * 7 + (365,)}[n]
    require(len(hardest) + 1 <= bound, "dimension bound violated")
    require(len(hardest) == max(len(w) for w, z in failed.values()), "cutoff changed")
    for length in range(len(hardest)):
        for w in product(sorted(set(hardest)), repeat=length):
            require(raw(w) == 1, "earlier failure")
    require(raw(hardest) != 1, "sharp example passed")
    if n == 11:
        require(raw((199, 5, 341, 199)) == 23 and (5, 199, 341) in failed,
                "three-pattern example disagreement")
    blob = json.dumps(records, separators=(",", ":")).encode()
    report = dict(width=n, dimension=len(start), classes=len(matrices),
                  maximal_pair_cliques=cliques,
                  minimal_failures=[sum(len(g) == k for g in failed) for k in (1, 2, 3)],
                  bound=bound, cutoff=len(hardest) + 1, sharp=[list(hardest), raw(hardest)],
                  families=positive, quotient_checks=proof_count,
                  negative_sha256=sha256(blob).hexdigest())
    return report, records


def query(n, masks):
    """Return a verified all-length answer or a witness in the caller's masks."""
    require(n in (5, 7, 11), "width must be 5, 7 or 11")
    require(all(0 <= s < 2 ** n for s in masks), "mask outside width")
    start, matrices, labels = model(n)
    original = {labels[s]: s for s in masks}
    group = tuple(sorted(original))
    failure = obstruction(start, matrices, group)
    if failure:
        word, value = failure
        witness = tuple(original[x] for x in word)
        require(raw_counter(n)(witness) == value != 1, "raw witness mismatch")
        return {"all_heights": False, "word": witness, "Z": value}
    rank, count = prove(start, matrices, group)
    return {"all_heights": True, "rank": rank, "quotient_checks": count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--emit", choices=("summary", "failures"))
    mode.add_argument("--alphabet", type=int, nargs="+", help="width then raw seam masks")
    args = parser.parse_args()
    if args.alphabet:
        print(json.dumps(query(args.alphabet[0], args.alphabet[1:])))
        return
    summaries = []
    witnesses = {}
    require(check_bound(13, {}) == 39, "width 13 dimension bound changed")
    for n in (5, 7, 11):
        summary, records = classify(n)
        summaries.append(summary)
        witnesses[n] = records
    if args.emit == "summary":
        print(json.dumps(summaries, indent=2))
    elif args.emit == "failures":
        print(json.dumps(witnesses, separators=(",", ":")))
    else:
        expected = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
        require(summaries == expected, "mismatch with archived graph results")
        for row in summaries:
            print("width", row["width"], "families", len(row["families"]),
                  "cutoff", row["cutoff"], "failures", row["minimal_failures"],
                  "quotients", row["quotient_checks"])


if __name__ == "__main__":
    main()
