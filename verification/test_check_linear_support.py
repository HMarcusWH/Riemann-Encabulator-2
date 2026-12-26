"""Minimum-support certificates (issue #52 U1): an independent oracle and a mutation corpus.

Standard library only. The oracle shares no code with check_linear.py: it finds the
minimum by rank over Q. A subset T carries a gain, a vector v on T with D_T v = 0 and
z.v != 0, exactly when appending the row z_T raises the rank of D_T. A reference
proposer in this file writes honest exhaustion records. Every forged or mutated
record must be rejected, including in optimized mode and through the command line.

    python3 -B verification/test_check_linear_support.py
"""
from fractions import Fraction
from itertools import combinations, product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import check_linear as checker  # noqa: E402


# ---------------------------------------------------------------- the oracle
def rank(rows):
    """Rank of a list of Fraction rows by its own Gaussian elimination."""
    a = [list(r) for r in rows if any(r)]
    r = 0
    width = len(a[0]) if a else 0
    for c in range(width):
        p = next((i for i in range(r, len(a)) if a[i][c]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        for i in range(len(a)):
            if i != r and a[i][c]:
                f = a[i][c] / a[r][c]
                a[i] = [x - f * y for x, y in zip(a[i], a[r])]
        r += 1
    return r


def oracle_minimum(D, z):
    """Least |T| over all columns with a gain on T, or None. D is a list of dense rows."""
    m, n = len(D), len(z)
    for size in range(1, n + 1):
        for T in combinations(range(n), size):
            sub = [[Fraction(D[i][j]) for j in T] for i in range(m)]
            if rank(sub + [[Fraction(z[j]) for j in T]]) > rank(sub):
                return size
    return None


# ------------------------------------------------------ the reference proposer
def solve(A, b):
    """x with A x = b over Q, or None. A is a list of Fraction rows."""
    rows, cols = len(A), len(A[0]) if A else 0
    a = [list(A[i]) + [b[i]] for i in range(rows)]
    pivots, r = [], 0
    for c in range(cols):
        p = next((i for i in range(r, rows) if a[i][c]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        inv = 1 / a[r][c]
        a[r] = [x * inv for x in a[r]]
        for i in range(rows):
            if i != r and a[i][c]:
                f = a[i][c]
                a[i] = [x - f * y for x, y in zip(a[i], a[r])]
        pivots.append(c)
        r += 1
    if any(a[i][-1] for i in range(r, rows)):
        return None
    x = [Fraction(0)] * cols
    for i, c in enumerate(pivots):
        x[c] = a[i][-1]
    return x


def kernel(A, cols):
    """A basis of {v : A v = 0}."""
    rows = len(A)
    a = [list(r) for r in A]
    pivots, r = [], 0
    for c in range(cols):
        p = next((i for i in range(r, rows) if a[i][c]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        inv = 1 / a[r][c]
        a[r] = [x * inv for x in a[r]]
        for i in range(rows):
            if i != r and a[i][c]:
                f = a[i][c]
                a[i] = [x - f * y for x, y in zip(a[i], a[r])]
        pivots.append(c)
        r += 1
    basis = []
    for f in (c for c in range(cols) if c not in pivots):
        v = [Fraction(0)] * cols
        v[f] = Fraction(1)
        for i, c in enumerate(pivots):
            v[c] = -a[i][f]
        basis.append(v)
    return basis


def lonely(cols, subset):
    seen, twice = set(), set()
    for j in subset:
        twice |= seen & cols[j]
        seen |= cols[j]
    rest = seen - twice
    return min(rest) if rest else None


def honest(D, z, stop=None):
    """(support, weights, records, counts) of a true minimum, or None.

    With stop, return the records up to (and excluding) the first subset of that
    size that carries a gain: the place where a forger needs a record.
    """
    m, n = len(D), len(z)
    cols = [{i for i in range(m) if D[i][j]} for j in range(n)]
    dead = [j for j in range(n) if not cols[j] and z[j]]
    if dead:
        return [dead[0]], {dead[0]: Fraction(1)}, [], []
    live = [j for j in range(n) if cols[j]]
    records, counts = [], []
    for size in range(1, len(live) + 1):
        tested, level = 0, []
        for S in combinations(live, size):
            if not any(z[j] for j in S):
                continue
            tested += 1
            row = lonely(cols, S)
            if row is not None:
                level.append(["single", row])
                continue
            met = sorted(set().union(*(cols[j] for j in S)))
            Mt = [[Fraction(D[i][j]) for i in met] for j in S]  # (D restricted)^T
            y = solve(Mt, [Fraction(z[j]) for j in S])
            if y is not None:
                level.append(["span", [[met[k], checker.text(q)] for k, q in enumerate(y) if q]])
                continue
            if stop is not None:
                return records + level, counts, S
            M = [[Fraction(D[i][j]) for j in S] for i in met]
            v = next(v for v in kernel(M, len(S)) if sum(Fraction(z[j]) * x for j, x in zip(S, v)))
            weights = {j: x for j, x in zip(S, v) if x}
            # A minimal gain subset carries a vector of full support.
            assert len(weights) == len(S)
            return sorted(weights), weights, records, counts
        records += level
        counts.append(tested)
    return None


def matrix_doc(D):
    m = len(D)
    n = len(D[0]) if D else 0
    entries = [[i, j, checker.text(Fraction(D[i][j]))] for i in range(m) for j in range(n) if D[i][j]]
    return {"rows": m, "columns": n, "entries": entries}


def certificate(D, z, support, weights, records, counts):
    m = checker.Matrix(matrix_doc(D))
    zz = [Fraction(x) for x in z]
    return {"format": checker.CERTIFICATE_FORMAT, "kind": "support", "matrix_sha256": m.digest(),
            "target_sha256": checker.sha256(checker.sparse_text(zz)),
            "certificate": {"support": support, "weights": [[j, checker.text(weights[j])] for j in support],
                            "exhaustion": records, "counts": counts}}


def accepts(cert, D, z):
    try:
        checker.check(cert, matrix=matrix_doc(D), target=[checker.text(Fraction(x)) for x in z])
    except (checker.Rejected, KeyError, TypeError, ValueError):
        return False
    return True


def forge(D, z, size, record):
    """Records and counts for every level below size: honest where a proof exists, else record.

    Only the records at subsets that actually carry a gain are wrong, so a checker that
    rejects the forgery must reject that record itself.
    """
    m, n = len(D), len(z)
    cols = [{i for i in range(m) if D[i][j]} for j in range(n)]
    live = [j for j in range(n) if cols[j]]
    records, counts, forged = [], [], 0
    for k in range(1, size):
        tested = 0
        for S in combinations(live, k):
            if not any(z[j] for j in S):
                continue
            tested += 1
            row = lonely(cols, S)
            if row is not None:
                records.append(["single", row])
                continue
            met = sorted(set().union(*(cols[j] for j in S)))
            y = solve([[Fraction(D[i][j]) for i in met] for j in S], [Fraction(z[j]) for j in S])
            if y is not None:
                records.append(["span", [[met[q], checker.text(v)] for q, v in enumerate(y) if v]])
            else:
                records.append(record)
                forged += 1
        counts.append(tested)
    return records, counts, forged


def full_support_vector(D, z, T):
    """A vector on T with full support, D_T v = 0 and z.v != 0, found by small combinations."""
    M = [[Fraction(D[i][j]) for j in T] for i in range(len(D))]
    basis = kernel(M, len(T))
    for coefficients in product(range(-2, 3), repeat=len(basis)):
        v = [sum((c * b[k] for c, b in zip(coefficients, basis)), Fraction(0)) for k in range(len(T))]
        if all(v) and sum(Fraction(z[j]) * x for j, x in zip(T, v)):
            return dict(zip(T, v))
    return None


FORGERIES = (["single", None], ["single", False], ["single", True], ["single", "0"], ["single", -1],
             ["single", 0.0], ["span", []], ["span", None], ["lonely", 0], [], ["single"], "single", None)


class U0Case(unittest.TestCase):
    """D = [[1, 1, 1]] and z = (1, 0, 0): the minimum is two."""

    D, z = [[1, 1, 1]], [1, 0, 0]

    def test_true_minimum_two_is_accepted(self):
        support, weights, records, counts = honest(self.D, self.z)
        self.assertEqual(len(support), oracle_minimum(self.D, self.z))
        self.assertEqual(len(support), 2)
        self.assertTrue(accepts(certificate(self.D, self.z, support, weights, records, counts), self.D, self.z))

    def test_forged_minimum_three_is_rejected(self):
        weights = {0: Fraction(2), 1: Fraction(-1), 2: Fraction(-1)}
        forged = certificate(self.D, self.z, [0, 1, 2], weights,
                             [["single", 0], ["single", None], ["single", None]], [1, 2])
        self.assertFalse(accepts(forged, self.D, self.z))
        for record in FORGERIES:
            cert = certificate(self.D, self.z, [0, 1, 2], weights, [["single", 0], record, record], [1, 2])
            self.assertFalse(accepts(cert, self.D, self.z), record)

    def test_boolean_row_trailing_null_and_boolean_counts(self):
        support, weights, records, counts = honest(self.D, self.z)
        good = certificate(self.D, self.z, support, weights, records, counts)
        self.assertEqual(good["certificate"]["exhaustion"], [["single", 0]])
        for change in ("bool_row", "trailing_null", "bool_count"):
            bad = json.loads(json.dumps(good))
            body = bad["certificate"]
            if change == "bool_row":
                body["exhaustion"][0][1] = False
            elif change == "trailing_null":
                body["exhaustion"].append(None)
            else:
                body["counts"] = [True]
            self.assertFalse(accepts(bad, self.D, self.z), change)


class Oracle(unittest.TestCase):
    """Exhaustive tiny matrices and seeded samples against the rank oracle."""

    def assert_case(self, D, z):
        want = oracle_minimum(D, z)
        found = honest(D, z)
        if want is None:
            self.assertIsNone(found)
            return 0
        support, weights, records, counts = found
        self.assertEqual(len(support), want, (D, z))
        cert = certificate(D, z, support, weights, records, counts)
        self.assertTrue(accepts(cert, D, z), (D, z))
        forged = 0
        # Claim every larger gain subset with a full-support vector as the minimum.
        n = len(z)
        for size in range(want + 1, n + 1):
            for T in combinations(range(n), size):
                v = full_support_vector(D, z, T)
                if v is None:
                    continue
                for record in FORGERIES + (["single", 0],):
                    records, counts, wrong = forge(D, z, size, record)
                    if not wrong:
                        continue  # a dead column meeting z: covered by the size-one check
                    claim = certificate(D, z, list(T), v, records, counts)
                    self.assertFalse(accepts(claim, D, z), (D, z, T, record))
                    forged += 1
        return forged

    def test_all_small_matrices(self):
        forged = cases = 0
        for m, n in ((1, 1), (1, 2), (2, 2), (1, 3), (2, 3)):
            for values in product((-1, 0, 1), repeat=m * n):
                D = [list(values[i * n:(i + 1) * n]) for i in range(m)]
                for z in product((0, 1), repeat=n):
                    forged += self.assert_case(D, list(z))
                    cases += 1
        self.assertEqual(cases, 3 * 2 + 9 * 4 + 81 * 4 + 27 * 8 + 729 * 8)
        self.assertGreater(forged, 1000)

    def test_seeded_larger_samples(self):
        rng = random.Random(52)
        for _ in range(150):
            m, n = rng.randint(1, 4), rng.randint(1, 6)
            D = [[rng.choice((0, 0, 0, 1, -1, 2, Fraction(1, 2))) for _ in range(n)] for _ in range(m)]
            z = [rng.choice((0, 0, 1, -3, Fraction(2, 3))) for _ in range(n)]
            self.assert_case(D, z)

    def test_edge_cases(self):
        # No columns, zero target, zero rows, repeated columns, a live target on a zero column.
        self.assertIsNone(honest([[]], []))
        self.assertIsNone(honest([[1, 1]], [0, 0]))
        self.assertEqual(oracle_minimum([[0, 0]], [0, 1]), 1)
        support, *_ = honest([[0, 0]], [0, 1])
        self.assertEqual(support, [1])
        repeated = [[1, 1, 2]]
        self.assertEqual(self.assert_case(repeated, [1, 0, 0]) >= 0, True)
        self.assertEqual(oracle_minimum(repeated, [1, 0, 0]), 2)
        zero_rows = [[0, 0, 0], [0, 0, 0]]
        self.assertEqual(oracle_minimum(zero_rows, [0, 0, 1]), 1)
        # A zero column meeting z makes size one, so a larger claim must fail.
        D, z = [[1, 1, 0]], [1, 0, 1]
        support, weights, records, counts = honest(D, z)
        self.assertEqual(support, [2])
        larger = certificate(D, z, [0, 1], {0: Fraction(1), 1: Fraction(-1)}, [["single", 0]], [1])
        self.assertFalse(accepts(larger, D, z))
        # Without columns no support can be claimed.
        empty = certificate([[]], [], [0], {0: Fraction(1)}, [], [])
        self.assertFalse(accepts(empty, [[]], []))


class Mutations(unittest.TestCase):
    """Every kind of change to a valid record with both single and span exclusions."""

    D = [[1, 1, 0, 1], [0, 0, 1, 1]]
    z = [1, 1, 1, 0]

    def setUp(self):
        support, weights, records, counts = honest(self.D, self.z)
        self.assertEqual(support, [0, 2, 3])
        self.good = certificate(self.D, self.z, support, weights, records, counts)
        self.assertIn(["span", [[0, "1"]]], records)
        self.assertTrue(any(r[0] == "single" for r in records))
        self.assertTrue(accepts(self.good, self.D, self.z))

    def mutate(self, change):
        bad = json.loads(json.dumps(self.good))
        body = bad["certificate"]
        ex = body["exhaustion"]
        single = next(k for k, r in enumerate(ex) if r[0] == "single")
        span = next(k for k, r in enumerate(ex) if r[0] == "span")
        if change == "row":
            ex[single][1] += 1
        elif change == "row_out_of_range":
            ex[single][1] = len(self.D)
        elif change == "bool_row":
            ex[single][1] = bool(ex[single][1]) if ex[single][1] in (0, 1) else False
        elif change == "count":
            body["counts"][-1] += 1
        elif change == "bool_count":
            body["counts"] = [True] + body["counts"][1:]
        elif change == "count_shape":
            body["counts"] = body["counts"] + [0]
        elif change == "tag":
            ex[single][0] = "lonely"
        elif change == "span_value":
            ex[span][1] = [[0, "2"]]
        elif change == "terminal_null":
            ex.append(None)
        elif change == "order":
            k = next(k for k, r in enumerate(ex) if r != ex[0])
            ex[0], ex[k] = ex[k], ex[0]
        elif change == "duplicate":
            ex.insert(0, ex[0])
        elif change == "missing":
            ex.pop()
        elif change == "trailing":
            ex.append(["single", 0])
        elif change == "weight":
            body["weights"][0][1] = "2"
        elif change == "weight_index":
            body["weights"][0][0] = True
        elif change == "support_bool":
            body["support"][0] = False
        elif change == "extra_field":
            body["minimum"] = True
        elif change == "exhaustion_shape":
            body["exhaustion"] = {"0": ex[0]}
        elif change == "stale_target":
            return bad, [1, 1, 1, 1]
        elif change == "fresh_target":
            z = [1, 1, 1, 1]
            bad["target_sha256"] = checker.sha256(checker.sparse_text([Fraction(x) for x in z]))
            return bad, z
        else:
            raise AssertionError(change)
        return bad, self.z

    CHANGES = ("row", "row_out_of_range", "bool_row", "count", "bool_count", "count_shape", "tag", "span_value",
               "terminal_null", "order", "duplicate", "missing", "trailing", "weight", "weight_index",
               "support_bool", "extra_field", "exhaustion_shape", "stale_target", "fresh_target")

    def test_each_mutation_is_rejected(self):
        for change in self.CHANGES:
            bad, z = self.mutate(change)
            with self.subTest(change=change):
                # Compare text: in Python False == 0, which is the very confusion under test.
                self.assertTrue(json.dumps(bad) != json.dumps(self.good) or z != self.z)
                self.assertFalse(accepts(bad, self.D, z))

    def test_command_line_in_ordinary_and_optimized_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "D.json").write_text(json.dumps(matrix_doc(self.D)))
            (tmp / "z.json").write_text(json.dumps(self.z))
            for name, doc in (("good", self.good), ("bad", self.mutate("row")[0]),
                              ("null", self.mutate("terminal_null")[0])):
                (tmp / f"{name}.json").write_text(json.dumps(doc))
            for flags in (["-I"], ["-I", "-O"]):
                run = lambda name: subprocess.run(  # noqa: E731
                    [sys.executable, "-B", *flags, str(HERE / "check_linear.py"), str(tmp / f"{name}.json"),
                     str(tmp / "D.json"), str(tmp / "z.json")], capture_output=True, text=True)
                self.assertEqual(run("good").returncode, 0, flags)
                for name in ("bad", "null"):
                    out = run(name)
                    self.assertEqual(out.returncode, 1, (flags, name))
                    self.assertEqual(json.loads(out.stdout)["kind"], "certificate_rejected")


class Campaign22(unittest.TestCase):
    """The retained positive control: support [54, 56, 78, 86] after all 12,550 exclusions."""

    def test_campaign22_support(self):
        root = ROOT / "qa/integration/beilinson-soule"
        meta = json.loads((root / "campaign22-support.json").read_bytes())
        doc = json.loads((root / meta["matrix"]["file"]).read_bytes())
        z = json.loads((root / meta["target"]).read_bytes())
        m = checker.Matrix(doc)
        self.assertEqual(m.digest(), meta["matrix"]["sha256"])
        D = [[Fraction(0)] * m.columns for _ in range(m.rows)]
        for i, j, v in m.entries:
            D[i][j] = v
        support, weights, records, counts = honest(D, checker.vector(z, m.columns))
        self.assertEqual(support, [54, 56, 78, 86])
        self.assertEqual(counts, [10, 495, 12045])
        cert = certificate(D, checker.vector(z, m.columns), support, weights, records, counts)
        replay = checker.check(cert, matrix=doc, target=z)
        self.assertEqual((replay["support"], replay["subsets_checked"]), ([54, 56, 78, 86], 12550))
        # A null row anywhere in the 12,550 records breaks the proof.
        bad = json.loads(json.dumps(cert))
        bad["certificate"]["exhaustion"][-1][1] = None
        with self.assertRaises(checker.Rejected):
            checker.check(bad, matrix=doc, target=z)


if __name__ == "__main__":
    unittest.main()
