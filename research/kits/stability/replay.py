"""Check sharp stability constants for unrestricted critical-ring lengths."""

from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from functools import lru_cache
import importlib.util
import json
from math import lcm
from pathlib import Path


HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1] / "accumulation" / "ca"


def load(name):
    spec = importlib.util.spec_from_file_location("ca_" + name, ENGINE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


V = load("verify")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def mirror(k):
    def reverse(i):
        return (i >> 2) | (i & 2) | ((i & 1) << 2)
    return sum(((k >> reverse(i)) & 1) << i for i in range(8))


def classify(r):
    """Rank over all rings from Boolean Möbius inversion on local windows."""
    rules = {}
    for k in range(256):
        rank, preserves_runs = V.algebra(k, r)
        if preserves_runs:
            rules[k] = rank
    require(len(rules) == 34, "unexpected rule set")
    require(all(rules.get(mirror(k)) == v for k, v in rules.items()), "mirror rank")
    return [k for k, rank in rules.items() if rank == len(V.masks(r))]


def cases(r):
    yield "anchored"
    if r <= 4:
        yield "best"


@lru_cache(None)
def directions(r, mode):
    """Use the repository's explicit-word checker, not the discovery traversal."""
    return sorted(map(V.parse, V.directions(r, mode)))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def edges(k, r):
    """Vector of changes in all retained monomials at every input edge."""
    for x in V.words(r + 2):
        a = int(x[1:-1], 2)
        b = int(V.rule(k, x)[1:-1], 2)
        yield tuple(int(m & b == m) - int(m & a == m) for m in V.masks(r))


def column(item, k, r, changes):
    if isinstance(item, str):
        require(item and set(item) <= {"0", "1"} and 4 * V.S(item) == len(item),
                "invalid critical ring")
        return V.combine((1, V.fill(r, V.rule(k, item))), (-1, V.fill(r, item)))
    # Rational stationary edge flow with run mass 1/4.
    require(type(item) is dict, "unknown column type")
    f = {int(e): Q(t) for e, t in item.items()}
    require(len(f) == len(item) and all(0 <= e < len(changes) and q > 0
                                         for e, q in f.items()), "invalid flow")
    require(sum(f.values()) == 1, "wrong mass")
    require(sum(q for e, q in f.items() if e % 4 == 2) == Q(1, 4), "wrong sector")
    balance = Counter()
    for e, q in f.items():
        balance[e // 2] += q
        balance[e % (len(changes) // 2)] -= q
    require(not any(balance.values()), "unbalanced flow")
    return V.combine(*[(q, changes[e]) for e, q in f.items()])


def check_lower(proof, rows, changes, bound):
    c = list(map(Q, proof["score"]))
    i = proof["tight"]
    require(type(i) is int and 0 <= i < len(rows), "unknown direction")
    require(len(c) == len(rows[i]) and abs(dot(c, rows[i])) == bound, "not tight")
    require(len(proof["potentials"]) == 2, "missing sign")
    m = len(changes) // 2
    for s, plan in zip((-1, 1), proof["potentials"], strict=True):
        p = list(map(Q, plan))
        require(len(p) == m + 2 and p[-1] <= 1, "potential shape or scale")
        for e, g in enumerate(changes):
            rhs = p[e // 2] - p[e % m] + p[-2] * (4 * int(e % 4 == 2) - 1) + p[-1]
            require(s * dot(c, g) <= rhs, "positive reduced cost")


def check_upper(proof, rows, changes, bound):
    columns = [column(item, proof["rule"], proof["width"], changes)
               for item in proof["columns"]]
    require(len(rows) == len(proof["upper"]), "incomplete direction list")
    for row, packed in zip(rows, proof["upper"], strict=True):
        # Common denominator followed by alternating column IDs and numerators.
        require(len(packed) >= 3 and len(packed) % 2 == 1 and
                all(type(v) is int for v in packed) and packed[0] > 0, "row syntax")
        terms = []
        for j, a in zip(packed[1::2], packed[2::2], strict=True):
            require(0 <= j < len(columns), "column index")
            terms.append((Q(a, packed[0]), columns[j]))
        require(sum(abs(q) for q, _ in terms) <= bound, "dual weight exceeded")
        require(V.combine(*terms) == row, "dual identity")


def verify(proof, k, r, mode):
    require((proof["rule"], proof["width"], proof["mode"]) == (k, r, mode),
            "different problem")
    rows = directions(r, mode)
    changes = list(edges(k, r))
    bound = Q(proof["bound"])
    require(bound > 0, "invalid bound")
    check_lower(proof, rows, changes, bound)
    check_upper(proof, rows, changes, bound)
    return bound


def negative_controls(proof, k, r, mode):
    def corrupted():
        bad = deepcopy(proof)
        bad["potentials"][0][-1] = "2"
        yield bad
        bad = deepcopy(proof)
        bad["upper"].pop()
        yield bad
        bad = deepcopy(proof)
        bad["upper"][0][2] += 1
        yield bad
        bad = deepcopy(proof)
        bad["rule"] = 256
        yield bad
        bad = deepcopy(proof)
        bad["columns"][0] = {"0": "1"}
        yield bad

    for bad in corrupted():
        try:
            verify(bad, k, r, mode)
        except ValueError:
            continue
        raise ValueError("accepted corrupted certificate")
    return 5


def transport_checks():
    """Evaluate the equality examples on all small labelled rings."""
    count = 0
    for n in range(3, 13):
        maxima = {}
        for x in V.words(n):
            runs = V.S(x)
            if not 0 < 2 * runs < n:
                continue
            # A width n+1 score sees every pair, including the wraparound pair.
            def marked(z):
                return V.S(z) if "11" in z + z[0] else 0
            d14 = abs(V.rule(14, x).count("1") - x.count("1"))
            d43 = abs(V.rule(43, x).count("1") - x.count("1"))
            d140 = abs(marked(V.rule(140, x)) - marked(x))
            a, b, c = maxima.get(runs, (0, 0, 0))
            maxima[runs] = max(a, d14), max(b, d43), max(c, d140)
            count += 1
        expected = {s: (n - 2*s, n - 2*s - 1, s) for s in range(1, (n+1)//2)}
        require(maxima == expected, "transport equality examples")
    return count


def read_proofs():
    records = {}
    for path in sorted((HERE / "proofs").glob("*.json")):
        for proof in json.loads(path.read_text(encoding="utf-8")):
            key = proof["rule"], proof["width"], proof["mode"]
            require(key not in records, "duplicate proof")
            records[key] = proof
    return records


def compare_archive(constants):
    """Check each finite proof, then compare the constants for its two domains."""
    archived = V.read("certificates.json")
    expected = {(k, r, mode) for k, widths in [(14, (2, 3, 4)), (84, (2, 3)),
                                              (43, (2, 3))]
                for r in widths for mode in ("anchored", "best")}
    changed = {}
    for entry in archived:
        key = entry["rule"], entry["r"], entry["mode"]
        expected.remove(key)
        V.accept(entry)
        old, new = Q(entry["constant"]), constants[key]
        require(new <= old, "larger denominator increased optimal constant")
        if new < old:
            changed[key] = (old, new)
    require(not expected and changed == {
        (43, 2, "anchored"): (Q(72, 35), Q(2)),
        (43, 2, "best"): (Q(36, 35), Q(1)),
        (43, 3, "best"): (Q(256, 153), Q(5, 3)),
    }, "finite comparison changed")
    print(f"{len(archived)} finite certificates accepted, {len(changed)} strict decreases")


def direct_checks(saved):
    """Exhaust length 16 using integer scores, reflecting the observer as needed."""
    words = [x for x in V.words(16) if V.S(x) == 4]
    require(len(words) == 25740, "critical word count")
    checked = 0
    for (k, r, mode), proof in saved.items():
        if r != 5:
            continue
        scores = list(map(Q, proof["score"]))
        den = lcm(*(x.denominator for x in scores))
        score = [sum(int(c*den) for m, c in zip(V.masks(r), scores) if m & a == m)
                 for a in range(1 << r)]

        def total(x):
            bits = int(x + x[:r-1], 2)
            return sum(score[(bits >> j) & 31] for j in range(16))

        for b in sorted({k, mirror(k)}):
            peak = 0
            for x in words:
                y = V.rule(b, x)
                require(V.S(y) == 4, "run count changed")
                if b != k:
                    x, y = x[::-1], y[::-1]
                peak = max(peak, abs(total(x) - total(y)))
                checked += 1
            require(peak == 16*den, "unexpected length-16 defect")
    require(checked == 308880, "missing direct probes")
    print(f"{checked} length-16 direct probes, all 12 defects equal one")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--direct", action="store_true", help="also exhaust critical length 16")
    args = parser.parse_args()
    saved = read_proofs()
    if args.direct:
        direct_checks(saved)
    constants = {}
    proofs = rejections = finite = equations = 0
    for r in range(2, 6):
        rules = classify(r)
        require(len(rules) == {2: 31, 3: 24, 4: 12, 5: 12}[r], "unexpected rank")
        print(f"width {r}: {len(rules)} finite, {34-len(rules)} infinite")
        for mode in cases(r):
            cases_checked = {}
            for k in rules:
                if mirror(k) < k:
                    continue
                proof = saved.pop((k, r, mode))
                bound = verify(proof, k, r, mode)
                rejections += negative_controls(proof, k, r, mode)
                proofs += 1
                equations += len(proof["upper"])
                cases_checked[k] = cases_checked[mirror(k)] = bound
            require(sorted(cases_checked) == rules, "coverage")
            constants.update({(k, r, mode): v for k, v in cases_checked.items()})
            finite += len(cases_checked)
            print(mode, " ".join(f"{k}={cases_checked[k]}" for k in rules))
    require(not saved, "unexpected proof")
    compare_archive(constants)
    print(f"{proofs} proofs, {equations} exact dual identities, {finite} sharp values")
    print(f"{rejections} mutations rejected, {transport_checks()} transport checks")


if __name__ == "__main__":
    main()
