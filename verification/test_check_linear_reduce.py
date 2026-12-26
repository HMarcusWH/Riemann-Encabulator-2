"""Batch reductions (issue #52, R1): small fixtures, a rank oracle and mutations.

Standard library only. A reference proposer in this file solves once per target
with its own Gaussian elimination and normalizes each inconsistency witness, as
in the plan. The rank oracle shares no code with check_linear.py. Every valid
certificate must pass, including different valid pivots and witnesses, and
every mutation must be rejected, also in optimized mode and on the command line.

    python3 -B verification/test_check_linear_reduce.py
"""
from fractions import Fraction
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_linear as checker  # noqa: E402


# ------------------------------------------------------------ oracle and proposer
def rank(columns, rows):
    """Rank of the matrix with these dense columns, by its own elimination."""
    a = [[Fraction(c[i]) for c in columns] for i in range(rows)]
    r = 0
    for j in range(len(columns)):
        p = next((i for i in range(r, rows) if a[i][j]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        for i in range(rows):
            if i != r and a[i][j]:
                f = a[i][j] / a[r][j]
                a[i] = [x - f * y for x, y in zip(a[i], a[r])]
        r += 1
    return r


def solve(columns, rows, b):
    """("solution", x) with A x = b, or ("witness", y) with y A = 0 and y b != 0."""
    n = len(columns)
    a = [[Fraction(c[i]) for c in columns] + [Fraction(b[i])] + [Fraction(int(i == k)) for k in range(rows)]
         for i in range(rows)]
    pivots, r = [], 0
    for j in range(n):
        p = next((i for i in range(r, rows) if a[i][j]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        a[r] = [x / a[r][j] for x in a[r]]
        for i in range(rows):
            if i != r and a[i][j]:
                f = a[i][j]
                a[i] = [x - f * y for x, y in zip(a[i], a[r])]
        pivots.append(j)
        r += 1
    for i in range(r, rows):
        if a[i][n]:
            return "witness", a[i][n + 1:]
    x = [Fraction(0)] * n
    for i, j in enumerate(pivots):
        x[j] = a[i][n]
    return "solution", x


def propose(S, T, rows):
    """The plan's reference proposer on dense columns. Returns a certificate body."""
    s, t = len(S), len(T)
    selected, A, Y = [], list(S), []
    X = [[Fraction(0)] * t for _ in range(s)]
    C = {}  # (representative, target) -> value
    for j, b in enumerate(T):
        verdict, z = solve(A, rows, b)
        if verdict == "solution":
            for k in range(s):
                X[k][j] = z[k]
            for l in range(len(selected)):
                if z[s + l]:
                    C[l, j] = z[s + l]
            continue
        pairing = sum(u * v for u, v in zip(z, b))
        assert pairing != 0
        y = [u / pairing for u in z]
        Y = [[u - sum(p * q for p, q in zip(old, b)) * v for u, v in zip(old, y)] for old in Y] + [y]
        C[len(selected), j] = Fraction(1)
        selected.append(j)
        A = A + [b]
    g = len(selected)
    return {
        "field": "Q", "I": selected,
        "X": sparse_doc([[X[k][j] for k in range(s)] for j in range(t)], s),
        "C": {"rows": g, "columns": t, "entries": [[l, j, checker.text(C[l, j])] for l, j in sorted(C)]},
        "Y": {"rows": g, "columns": rows,
              "entries": [[r, i, checker.text(v)] for r, row in enumerate(Y) for i, v in enumerate(row) if v]},
    }


def sparse_doc(columns, rows):
    """A sparse-matrix-v1 document from dense columns."""
    entries = [[i, j, checker.text(Fraction(c[i]))] for j, c in enumerate(columns) for i in range(rows) if c[i]]
    entries.sort(key=lambda e: (e[0], e[1]))
    return {"rows": rows, "columns": len(columns), "entries": entries}


def document(S, T, body):
    return {"format": checker.CERTIFICATE_FORMAT, "kind": "reduce",
            "S_sha256": checker.Matrix(S).digest(), "T_sha256": checker.Matrix(T).digest(), "certificate": body}


def replay(S, T, body):
    return checker.check(document(S, T, body), matrix=S, second=T)


def case(S, T, rows):
    Sd, Td = sparse_doc(S, rows), sparse_doc(T, rows)
    return Sd, Td, propose(S, T, rows)


class Fixtures(unittest.TestCase):
    """The committed small examples of the plan, with their exact answers."""

    def test_exterior_row(self):
        S, T, body = case([[1, 1]], [[1, 0]], 2)
        self.assertEqual(replay(S, T, body)["residual_dimension"], 1)
        hand = {"I": [0], "X": {"rows": 1, "columns": 1, "entries": []},
                "C": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]},
                "Y": {"rows": 1, "columns": 2, "entries": [[0, 0, "1"], [0, 1, "-1"]]}}
        self.assertEqual(replay(S, T, hand)["reducible_targets"], [])
        cropped = json.loads(json.dumps(hand))
        cropped["Y"]["entries"] = [[0, 0, "1"]]
        with self.assertRaisesRegex(checker.Rejected, "Y S is nonzero"):
            replay(S, T, cropped)
        # Appending (0,1) gives g = 0 with coefficients (1,-1); the old separator fails.
        S2, _, body2 = case([[1, 1], [0, 1]], [[1, 0]], 2)
        self.assertEqual(replay(S2, T, body2)["residual_dimension"], 0)
        self.assertEqual(body2["X"]["entries"], [[0, 0, "1"], [1, 0, "-1"]])
        stale = dict(hand, X={"rows": 2, "columns": 1, "entries": []})
        with self.assertRaises(checker.Rejected):
            replay(S2, T, stale)

    def test_prime_multiple(self):
        p = 2147483647
        S, T, body = case([[1, p]], [[1, 0]], 2)
        self.assertEqual(replay(S, T, body)["residual_dimension"], 1)
        false_zero = {"I": [], "X": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]},
                      "C": {"rows": 0, "columns": 1, "entries": []}, "Y": {"rows": 0, "columns": 2, "entries": []}}
        with self.assertRaisesRegex(checker.Rejected, "row 1"):
            replay(S, T, false_zero)

    def test_earlier_dual_rows_are_updated(self):
        S, T, body = case([], [[1, 0], [1, 1], [3, 1]], 2)
        out = replay(S, T, body)
        self.assertEqual((out["residual_dimension"], out["representatives"]), (2, [0, 1]))
        self.assertEqual([e for e in body["C"]["entries"] if e[1] == 2], [[0, 2, "2"], [1, 2, "1"]])
        # Without the outer-product update the first dual row still pairs with the second target.
        broken = json.loads(json.dumps(body))
        broken["Y"] = {"rows": 2, "columns": 2, "entries": [[0, 0, "1"], [1, 0, "-1"], [1, 1, "1"]]}
        with self.assertRaisesRegex(checker.Rejected, "identity"):
            replay(S, T, broken)

    def test_square_with_diagonal(self):
        # Edges 12, 23, 34, 41, 13. Incidence times each cycle is zero.
        incidence = [[-1, 0, 0, 1, -1], [1, -1, 0, 0, 0], [0, 1, -1, 0, 1], [0, 0, 1, -1, 0]]
        triangles = [[1, 1, 0, 0, -1], [0, 0, 1, 1, 1]]
        perimeter = [1, 1, 1, 1, 0]
        for cycle in triangles + [perimeter]:
            self.assertEqual([sum(a * b for a, b in zip(row, cycle)) for row in incidence], [0] * 4)
        S, T, body = case(triangles, [perimeter], 5)
        self.assertEqual(replay(S, T, body)["reducible_targets"], [0])
        self.assertEqual(body["X"]["entries"], [[0, 0, "1"], [1, 0, "1"]])
        S1, _, body1 = case(triangles[:1], [perimeter], 5)
        self.assertEqual(replay(S1, T, body1)["residual_dimension"], 1)

    def test_empty_and_degenerate_shapes(self):
        for S, T, rows, g in [([], [], 0, 0), ([], [[]], 0, 0), ([[1, 0]], [], 2, 0), ([], [[0, 0]], 2, 0),
                              ([[1, 0]], [[0, 1], [0, 1], [0, 2]], 2, 1), ([[1, 0]], [[0, 1], [1, 1]], 2, 1)]:
            with self.subTest(S=S, T=T):
                Sd, Td, body = case(S, T, rows)
                self.assertEqual(replay(Sd, Td, body)["residual_dimension"], g)
        # Two individually unreachable targets whose difference reduces.
        Sd, Td, body = case([[1, 0]], [[0, 1], [1, 1]], 2)
        self.assertEqual(replay(Sd, Td, body)["reducible_targets"], [])
        self.assertEqual(checker.reduction_combination(body, [-1, 1]), [Fraction(1)])
        self.assertIsNone(checker.reduction_combination(body, [1, 0]))


class Differential(unittest.TestCase):
    """g against rank [S T] - rank S, and combinations against the rank oracle."""

    def test_seed_52(self):
        rng = random.Random(52)
        values = [Fraction(v) for v in (-2, -1, 0, 0, 0, 1, 2)] + [Fraction(1, 2), Fraction(-2, 3)]
        for number in range(120):
            rows, s, t = rng.randint(0, 5), rng.randint(0, 4), rng.randint(0, 4)
            S = [[rng.choice(values) for _ in range(rows)] for _ in range(s)]
            T = [[rng.choice(values) for _ in range(rows)] for _ in range(t)]
            if t > 1 and number % 4 == 0:
                T[1] = list(T[0])  # repeated target
            if t > 2 and s and number % 4 == 1:
                T[2] = [a - b for a, b in zip(T[0], S[0])]  # differs from a target by a relation
            Sd, Td, body = case(S, T, rows)
            out = replay(Sd, Td, body)
            expected = rank(S + T, rows) - rank(S, rows)
            self.assertEqual(out["residual_dimension"], expected, number)
            for _ in range(3):
                a = [rng.choice(values) for _ in range(t)]
                Ta = [sum(x * col[i] for x, col in zip(a, T)) for i in range(rows)]
                witness = checker.reduction_combination(body, a)
                self.assertEqual(witness is not None, rank(S + [Ta], rows) == rank(S, rows), number)
                if witness is not None:
                    self.assertEqual([sum(w * col[i] for w, col in zip(witness, S)) for i in range(rows)], Ta)

    def test_other_valid_witnesses_pass(self):
        # Reversed target order picks different representatives; both certificates replay.
        S = [[1, 1, 0], [0, 1, 1]]
        T = [[1, 0, 0], [0, 0, 1], [1, 0, 1]]
        Sd, Td, body = case(S, T, 3)
        other = propose(S, list(reversed(T)), 3)
        self.assertEqual(replay(Sd, Td, body)["residual_dimension"], 1)
        flipped = {"I": [2 - j for j in other["I"]], "X": flip(other["X"]), "C": flip(other["C"]), "Y": other["Y"]}
        self.assertEqual(replay(Sd, Td, flipped)["residual_dimension"], 1)


def flip(doc):
    t = doc["columns"]
    entries = sorted([i, t - 1 - j, v] for i, j, v in doc["entries"])
    return dict(doc, entries=entries)


class Mutations(unittest.TestCase):
    S, T = None, None

    @classmethod
    def setUpClass(cls):
        S = [[1, 1, 0, 0], [0, 1, 1, 0]]
        T = [[1, 0, 0, 0], [0, 0, 0, 1], [2, 2, 0, 0], [1, 0, -1, 0], [Fraction(1, 2), 0, 0, 3]]
        cls.S, cls.T, cls.body = case(S, T, 4)

    def mutants(self):
        b = self.body
        yield "repeat_I", dict(b, I=[b["I"][0]] * len(b["I"]))
        yield "out_of_range_I", dict(b, I=b["I"][:-1] + [self.T["columns"]])
        yield "boolean_I", dict(b, I=[False] + b["I"][1:]) if b["I"][0] == 0 else dict(b, I=[True] + b["I"][1:])
        yield "short_I", dict(b, I=b["I"][:-1])
        yield "Y_shape", dict(b, Y=dict(b["Y"], columns=b["Y"]["columns"] + 1))
        yield "X_shape", dict(b, X=dict(b["X"], rows=b["X"]["rows"] + 1))
        yield "huge_X", dict(b, X=dict(b["X"], rows=10 ** 15))
        yield "C_entry", dict(b, C=dict(b["C"], entries=b["C"]["entries"][1:]))
        yield "X_entry", dict(b, X=dict(b["X"], entries=b["X"]["entries"][1:]))
        yield "Y_value", dict(b, Y=dict(b["Y"], entries=[[r, i, "7"] if k == 0 else [r, i, v]
                                                          for k, (r, i, v) in enumerate(b["Y"]["entries"])]))
        yield "unreduced", dict(b, Y=dict(b["Y"], entries=[[r, i, "2/4"] if k == 0 else [r, i, v]
                                                            for k, (r, i, v) in enumerate(b["Y"]["entries"])]))
        yield "zero_entry", dict(b, X=dict(b["X"], entries=[[i, j, "0"] if k == 0 else [i, j, v]
                                                            for k, (i, j, v) in enumerate(b["X"]["entries"])]))
        yield "halved", dict(b, Y=dict(b["Y"], entries=[[r, i, checker.text(Fraction(v) / 2)]
                                                         for r, i, v in b["Y"]["entries"]]))
        yield "unsorted", dict(b, C=dict(b["C"], entries=list(reversed(b["C"]["entries"]))))
        yield "field", dict(b, field="F_2")
        yield "extra", dict(b, note="trust me")
        yield "missing", {k: v for k, v in b.items() if k != "Y"}

    def test_every_mutant_is_rejected(self):
        self.assertEqual(replay(self.S, self.T, self.body)["residual_dimension"], 2)
        count = 0
        for name, bad in self.mutants():
            with self.subTest(name=name), self.assertRaises((checker.Rejected, KeyError, TypeError)):
                replay(self.S, self.T, bad)
            count += 1
        self.assertGreaterEqual(count, 16)

    def test_changed_problem_with_fresh_digests(self):
        # Mutate an exterior coordinate of a target and rebuild the hashes: the certificate fails.
        T = json.loads(json.dumps(self.T))
        T["entries"] = [e for e in T["entries"] if e[0] != 3] + [[3, 1, "5"]]
        T["entries"].sort(key=lambda e: (e[0], e[1]))
        with self.assertRaises(checker.Rejected):
            replay(self.S, T, self.body)
        # Swapping S and T is a different problem.
        with self.assertRaises(checker.Rejected):
            checker.check(document(self.S, self.T, self.body), matrix=self.T, second=self.S)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            files = {"S": self.S, "T": self.T, "good": document(self.S, self.T, self.body),
                     "bad": document(self.S, self.T, dict(self.body, I=list(reversed(self.body["I"]))))}
            for name, doc in files.items():
                (tmp / f"{name}.json").write_text(json.dumps(doc))
            for flags in (["-I"], ["-I", "-O"]):
                run = lambda name: subprocess.run(  # noqa: E731
                    [sys.executable, "-B", *flags, str(HERE / "check_linear.py"), str(tmp / f"{name}.json"),
                     str(tmp / "S.json"), str(tmp / "T.json")], capture_output=True, text=True, timeout=120)
                good, bad = run("good"), run("bad")
                self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
                self.assertEqual(json.loads(good.stdout)["replay"]["residual_dimension"], 2)
                self.assertEqual(bad.returncode, 1, bad.stdout)
                self.assertEqual(json.loads(bad.stdout)["kind"], "certificate_rejected")


if __name__ == "__main__":
    unittest.main()
