"""Independent checks of the odd nine-sum fixtures from Beilinson-Soule PR 9 (issue #52, B0).

Standard library only: no FLINT, SymPy, research code or proposal code. Run from the
repository root, under ordinary and optimized Python:

    python3 -IB verification/test_bs9.py -v
    python3 -IBO verification/test_bs9.py -v

The oracle here builds the wedge columns by adding the reflected sorted row, and the
nine-sum witness from the Vandermonde product form of SUMS (4). The fixture builder
qa/integration/beilinson-soule/odd_sums.py instead subtracts the signed image of each
inverted block and expands the determinant form. The tests require both to agree with each
other, with the pinned research bytes and with the numbers typed into expected.json.

The BlockQuotient tests (B1) replay the stored block-quotient certificates of both sectors
with verification/check_linear.py, against operands rebuilt from labels. With
ENCABULATOR_LINEAR naming the encabulator-linear command they also recertify natively and
require the native and independent replays to agree.

Scope: slot coordinates modulo the supplied fixed-sum moves of SUMS.md. Nothing here
concerns arbitrary five-cubes, the remaining odd primitive image or elliptic vanishing.
"""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import importlib.util
from itertools import combinations, product
import json
from math import comb, gcd
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "qa/integration/beilinson-soule/odd-sums"
EXPECTED = json.loads((FOLDER / "expected.json").read_bytes())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_linear = load("check_linear", ROOT / "verification/check_linear.py")
odd_sums = load("odd_sums", ROOT / "qa/integration/beilinson-soule/odd_sums.py")


def rank(columns):
    """Rational rank of sparse integer columns by fraction-free elimination."""
    basis = {}
    for column in columns:
        v = {i: x for i, x in column.items() if x}
        while v:
            pivot = max(v)
            if pivot not in basis:
                basis[pivot] = v
                break
            u = basis[pivot]
            a, b = u[pivot], v[pivot]
            w = {}
            for i in u.keys() | v.keys():
                x = a * v.get(i, 0) - b * u.get(i, 0)
                if x:
                    w[i] = x
            g = 0
            for x in w.values():
                g = gcd(g, x)
            v = {i: x // g for i, x in w.items()} if g else {}
    return len(basis)


def oracle(points, sums, modulus=None, odd=False):
    """Rows, wedge columns W and block labels, reflecting rows for the odd sector."""
    rows = {r: i for i, r in enumerate(combinations(points, 3))}
    by_sum = {}
    for a, b in combinations(points, 2):
        by_sum.setdefault((a + b) % modulus if modulus else a + b, []).append((a, b))
    columns, labels = [], []
    for s in sums:
        if odd and s > 0:
            continue
        for triple in combinations(by_sum.get(s, []), 3):
            col = Counter()
            for q in product(*triple):
                sign = (-1) ** sum(x > y for x, y in combinations(q, 2))
                sign *= (-1) ** sum(x != pair[0] for x, pair in zip(q, triple))
                col[rows[tuple(sorted(q))]] += sign
                if odd and s != 0:
                    col[rows[tuple(sorted(-x for x in q))]] += sign
            columns.append({i: x for i, x in col.items() if x})
            labels.append((s, triple))
    return len(rows), columns, labels


def slots(w):
    """Three copies of each wedge and the two fixed-sum moves of each block."""
    j = [c for c in w for _ in range(3)]
    s = []
    for k in range(len(w)):
        s.append({3 * k: 2, 3 * k + 2: -2})
        s.append({3 * k: -2, 3 * k + 1: 2})
    return j, s


def apply(columns, x):
    out = Counter()
    for col, c in zip(columns, x):
        if c:
            for i, a in col.items():
                out[i] += c * a
    return {i: a for i, a in out.items() if a}


def times(f, shift, sign=1):
    """f * (monomial shift) * sign, as a new table."""
    return {tuple(a + b for a, b in zip(e, shift)): sign * v for e, v in f.items()}


def plus(*tables):
    out = Counter()
    for t in tables:
        for e, v in t.items():
            out[e] += v
    return {e: v for e, v in out.items() if v}


def laurent_product():
    """T^-4 P^-5 prod_I (T X_I - 1) prod_i (X_i^2 - 1) prod_{i<j} (X_j - X_i)(X_i X_j - 1)."""
    zero = (0, 0, 0, 0)
    unit = [(0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
    f = {(-4, -5, -5, -5): 1}
    for x in unit:
        f = plus(times(f, tuple(2 * a for a in x)), times(f, zero, -1))
    for i, j in combinations(range(3), 2):
        f = plus(times(f, unit[j]), times(f, unit[i], -1))
        f = plus(times(f, tuple(a + b for a, b in zip(unit[i], unit[j]))), times(f, zero, -1))
    for mask in product((0, 1), repeat=3):
        f = plus(times(f, (1, *mask)), times(f, zero, -1))
    return f


def table_case(row):
    lo, hi = row["points"]
    points = list(range(lo, hi + 1))
    lo, hi = row["sums"]
    return points, list(range(lo, hi + 1)), row["modulus"], row["sector"] == "odd"


class Provenance(unittest.TestCase):
    def test_raw_bytes_and_registry(self):
        for name, digest in EXPECTED["raw_sha256"].items():
            data = (FOLDER / name).read_bytes()
            self.assertEqual(sha256(data).hexdigest(), digest, name)
            self.assertTrue(data.endswith(b"\n") and not data.endswith(b"\n\n"))
        source = json.loads((FOLDER / "source.json").read_bytes())
        self.assertEqual(source["research_commit"], "f503121d714ab0901ba7d1a9022ce05ceb423492")
        self.assertEqual(source["generator"]["sha256"], EXPECTED["generator_sha256"])
        self.assertEqual(source["raw_sha256"], EXPECTED["raw_sha256"])
        self.assertEqual(source["registry"]["id"], "odd-sums")
        self.assertIn("No claim of survival modulo arbitrary five-cubes", source["registry"]["scope"])
        self.assertIn("assert", source["upstream"])

    def test_canonical_operands_and_semantic_replay(self):
        gap = json.loads((FOLDER / "gap.json").read_bytes())
        J = check_linear.Matrix(json.loads((FOLDER / "J.json").read_bytes()))
        S = check_linear.Matrix(json.loads((FOLDER / "S.json").read_bytes()))
        self.assertEqual(gap["J_sha256"], J.digest())
        self.assertEqual(gap["S_sha256"], S.digest())
        source = json.loads((FOLDER / "source.json").read_bytes())
        self.assertEqual(source["canonical_sha256"], {"J": J.digest(), "S": S.digest()})
        for flags in ("-IB", "-IBO"):
            out = subprocess.run([sys.executable, flags, str(ROOT / "verification/check_linear.py"),
                                  str(FOLDER / "gap.json"), str(FOLDER / "J.json"), str(FOLDER / "S.json")],
                                 capture_output=True, text=True, check=True)
            report = json.loads(out.stdout)
            self.assertTrue(report["checked"])
            self.assertEqual(report["certificate_sha256"], EXPECTED["certificate_sha256"])
            self.assertEqual(report["replay"], {"gap": 1})
        cert = json.loads((FOLDER / "gap.json").read_bytes())["certificate"]
        self.assertEqual((cert["J"]["rank"], cert["S"]["rank"], cert["gap"]), (28, 58, 1))

    def test_stale_certificate_is_rejected(self):
        gap = json.loads((FOLDER / "gap.json").read_bytes())
        S = json.loads((FOLDER / "S.json").read_bytes())
        S["entries"] = S["entries"][:-1]
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "S.json").write_text(json.dumps(S))
            (Path(tmp) / "gap.json").write_text(json.dumps(gap))
            for flags in ("-IB", "-IBO"):
                out = subprocess.run([sys.executable, flags, str(ROOT / "verification/check_linear.py"),
                                      str(Path(tmp) / "gap.json"), str(FOLDER / "J.json"),
                                      str(Path(tmp) / "S.json")], capture_output=True, text=True)
                self.assertNotEqual(out.returncode, 0)


class Reconstruction(unittest.TestCase):
    def test_archived_matrices_entry_by_entry(self):
        rows, w, _ = oracle(range(-5, 6), range(-4, 5), odd=True)
        j, s = slots(w)
        for name, cols, height in (("J", j, rows), ("S", s, len(j))):
            doc = json.loads((FOLDER / f"{name}.json").read_bytes())
            self.assertEqual((doc["rows"], doc["columns"]), (height, len(cols)))
            want = sorted([i, k, str(a)] for k, c in enumerate(cols) for i, a in c.items())
            self.assertEqual(sorted(doc["entries"]), want, name)

    def test_seven_table_rows_and_builder_agreement(self):
        for row in EXPECTED["table"]:
            points, sums, modulus, odd = table_case(row)
            n, w, labels = oracle(points, sums, modulus, odd)
            j, s = slots(w)
            rj, rs = rank(w), rank(s)
            self.assertEqual((n, len(j), rj, rs, len(j) - rj - rs),
                             (row["rows"], row["slots"], row["rank_J"], row["rank_S"], row["gap"]), row["case"])
            self.assertEqual(rs, len(s), "the moves are independent")
            for col in s:
                self.assertEqual(apply(j, [col.get(i, 0) for i in range(len(j))]), {})
            goal = {"dictionary": odd_sums.DICTIONARY, "group": "cyclic" if modulus else "integer",
                    "modulus": modulus, "points": points, "sums": sums,
                    "sector": row["sector"], "orientation": "first-minus-second", "field": "Q"}
            built = odd_sums.system(goal)
            index = {r: i for i, r in enumerate(built["rows"])}
            self.assertEqual([{index[r]: v for r, v in c.items()} for c in built["W"]], w, row["case"])
            self.assertEqual([(b[0], b[1]) for b in built["blocks"]], labels)
            self.assertEqual(built["S"], s)
            self.assertEqual(len(built["slot_map"]), len(j))

    def test_slot_map_rotations_and_lifts(self):
        built = odd_sums.system(odd_sums.ODD_GOAL)
        for k, entry in enumerate(built["slot_map"]):
            block = built["blocks"][entry["block"]]
            r = entry["slot"]
            self.assertEqual(r, k % 3)
            self.assertEqual(entry["pairs"], [list(p) for p in block[1][r:] + block[1][:r]])
            if entry["sum"] == 0:
                self.assertEqual(entry["lift"], {"image": "self", "sign": -1})
            else:
                self.assertEqual(entry["lift"]["image"][0], -entry["sum"])


class Witness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = laurent_product()

    def test_laurent_identity(self):
        f = self.f
        self.assertEqual(len(f), EXPECTED["witness"]["laurent_terms"])
        self.assertEqual({e[0] for e in f}, set(range(-4, 5)))
        self.assertTrue(all(-5 <= x <= 5 for e in f for x in e[1:]))
        self.assertTrue(all(f.get(tuple(-x for x in e)) == -v for e, v in f.items()))
        at_one = Counter()
        for (_, *x), v in f.items():
            at_one[tuple(x)] += v
        self.assertFalse(any(at_one.values()), "F(1; X) = 0")
        self.assertEqual(f, odd_sums.laurent_determinant(), "product and determinant forms")

    def test_block_quotients_and_minimum_supports(self):
        active = EXPECTED["witness"]["active_blocks_by_sum"]
        for odd, key in ((False, "full"), (True, "odd")):
            want = EXPECTED["block_quotient"][key]
            n, w, labels = oracle(range(-5, 6), range(-4, 5), odd=odd)
            totals = [self.f.get((s, *(p[0] for p in t)), 0) for s, t in labels]
            self.assertEqual((n, len(w), rank(w)), (want["W_rows"], want["W_columns"], want["rank_W"]))
            self.assertEqual(len(w) - rank(w), want["kernel_W"])
            self.assertEqual(apply(w, totals), {}, "W w = 0")
            count = Counter(s for (s, _), t in zip(labels, totals) if t)
            self.assertEqual({str(s): c for s, c in count.items()},
                             {s: c for s, c in active.items() if not odd or int(s) <= 0})
            self.assertEqual(sum(1 for t in totals if t), want["minimum_nonzero_support"])
            j, s = slots(w)
            v = [x for t in totals for x in (t, 0, 0)]
            self.assertEqual(apply(j, v), {})
            self.assertEqual(rank(s + [{i: x for i, x in enumerate(v) if x}]), len(s) + 1,
                             "the witness is outside the span of the moves")

    def test_stored_representative_and_separator(self):
        _, w, labels = oracle(range(-5, 6), range(-4, 5), odd=True)
        vector = [x for s, t in labels for x in (self.f.get((s, *(p[0] for p in t)), 0), 0, 0)]
        rep = json.loads((FOLDER / "representative.json").read_bytes())
        self.assertEqual(rep["length"], len(vector))
        self.assertEqual([[i, str(x)] for i, x in enumerate(vector) if x], rep["entries"])
        cert = json.loads((FOLDER / "gap.json").read_bytes())["certificate"]
        stored = {i: Fraction(x) for i, x in cert["total"]["representatives"][0]}
        ratio = EXPECTED["witness"]["odd_vector_over_stored_representative"]
        self.assertTrue(all(Fraction(vector[i]) == ratio * stored.get(i, 0) for i in range(len(vector))))
        y = {i: Fraction(x) for i, x in cert["total"]["functionals"][0]}
        self.assertEqual(cert["total"]["functionals"][0], EXPECTED["witness"]["separator"])
        _, s = slots(w)
        self.assertTrue(all(sum(y.get(i, 0) * a for i, a in col.items()) == 0 for col in s))
        self.assertEqual(sum(y.get(i, 0) * x for i, x in enumerate(vector)), EXPECTED["witness"]["separator_value"])
        blocks = json.loads((FOLDER / "blocks.json").read_bytes())
        self.assertEqual(blocks, {"format": "encabulator/block-partition-v1", "count": 29,
                                  "block_of": [k // 3 for k in range(87)], "weights": ["1"] * 87})


class Deletions(unittest.TestCase):
    def test_each_omitted_sum_has_gap_zero(self):
        want = EXPECTED["deletions"]
        counts = []
        for omit in want["omitted_sums"]:
            _, w, _ = oracle(range(-5, 6), [s for s in range(-4, 5) if s != omit])
            counts.append(len(w))
            self.assertEqual(rank(w), len(w), f"W has full column rank without sum {omit}")
            j, s = slots(w)
            self.assertEqual(len(j) - rank(w) - rank(s), want["gap"])
        self.assertEqual(counts, want["remaining_blocks"])

    def test_cyclic_order_eight_is_not_separated(self):
        _, w, _ = oracle(range(8), range(8), modulus=8)
        self.assertEqual(len(w) - rank(w), 2)


class Windows(unittest.TestCase):
    @staticmethod
    def prediction(L, R, odd):
        if R < 4:
            return 0
        A, t = L - 2, R - 4
        m = lambda s: max(0, (2 * A + 1 - abs(s)) // 2)
        return sum(comb(m(s), 3) for s in range(0 if odd else -t, t + 1))

    def test_ninety_six_exact_windows(self):
        count = 0
        for L in range(3, 9):
            for R in range(2, min(2 * L, 10) + 1):
                for odd in (False, True):
                    _, w, _ = oracle(range(-L, L + 1), range(-R, R + 1), odd=odd)
                    self.assertEqual(len(w) - rank(w), self.prediction(L, R, odd), (L, R, odd))
                    count += 1
        self.assertEqual(count, EXPECTED["windows"]["exact_matrix_checks"])
        for v in EXPECTED["windows"]["values"][:4]:
            self.assertEqual((self.prediction(v["L"], v["R"], False), self.prediction(v["L"], v["R"], True)),
                             (v["full"], v["odd"]))


class BuilderControls(unittest.TestCase):
    def goal(self, **change):
        return dict(odd_sums.ODD_GOAL, **change)

    def test_malformed_goals_are_rejected(self):
        bad = [
            self.goal(points=[-5, -5, 0, 5]),
            self.goal(points=[5, 0, -5]),
            self.goal(points=[-5, 0, 4]),
            self.goal(sums=[-4, 0]),
            self.goal(points=[True, 0, 1]),
            self.goal(group="cyclic", modulus=8, points=[0, 1, 2], sums=[0, 1]),
            self.goal(group="cyclic", modulus=None, sector="full"),
            self.goal(dictionary="other"),
            self.goal(field="F2"),
            dict(self.goal(), generator="lambda: 0"),
        ]
        for goal in bad:
            with self.assertRaises(odd_sums.GoalRejected, msg=str(goal)):
                odd_sums.system(goal)

    def test_fixed_points_and_repeated_marks(self):
        goal = self.goal(sector="full", points=[0, 1, 2, 3, 4], sums=[4])
        self.assertEqual(odd_sums.pairs(goal, 4), [(0, 4), (1, 3)])
        with self.assertRaises(odd_sums.GoalRejected):
            odd_sums.wedge(((0, 4), (1, 3), (0, 2)))

    def test_mutated_fixtures_fail_the_check(self):
        mutations = {
            "representative.json": lambda d: d["entries"][0].__setitem__(1, "2"),
            "blocks.json": lambda d: d["block_of"].__setitem__(3, 0),
            "source.json": lambda d: d["slot_map"][4].__setitem__("slot", 0),
        }
        for name, mutate in mutations.items():
            with tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp) / "odd-sums"
                shutil.copytree(FOLDER, copy)
                doc = json.loads((copy / name).read_bytes())
                mutate(doc)
                (copy / name).write_text(json.dumps(doc))
                with self.assertRaises(odd_sums.GoalRejected, msg=name):
                    odd_sums.check(copy)

    def test_sign_error_after_inversion_and_exterior_term(self):
        built = odd_sums.system(odd_sums.ODD_GOAL)
        good = odd_sums.raw(odd_sums.documents(built)[0])
        flipped = dict(built, J=[dict(c) for c in built["J"]])
        col = flipped["J"][0]
        reflected = next(r for r in col if r[0] > 0)
        col[reflected] = -col[reflected]
        self.assertNotEqual(odd_sums.raw(odd_sums.documents(flipped)[0]), good)
        extra = dict(built, J=[dict(c) for c in built["J"]])
        extra["J"][5][(3, 4, 5)] = extra["J"][5].get((3, 4, 5), 0) + 1
        self.assertNotEqual(odd_sums.raw(odd_sums.documents(extra)[0]), good)
        # A hidden exterior term breaks J S = 0 on the moves of its block.
        _, s = slots(built["W"])
        self.assertNotEqual(apply(extra["J"], [s[2 * 1].get(i, 0) for i in range(87)]), {})
        # A repeated block or a column in the wrong basis order changes the bytes too.
        repeated = dict(built, J=built["J"][:3] + built["J"][:84])
        self.assertNotEqual(odd_sums.raw(odd_sums.documents(repeated)[0]), good)
        swapped = dict(built, J=built["J"][3:6] + built["J"][:3] + built["J"][6:])
        self.assertNotEqual(odd_sums.raw(odd_sums.documents(swapped)[0]), good)

    def test_checks_survive_optimized_python(self):
        for path in (ROOT / "qa/integration/beilinson-soule/odd_sums.py", ROOT / "verification/check_linear.py"):
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("\n    assert ", source, path.name)
            self.assertNotIn("\nassert ", source, path.name)
        for flags in ("-IB", "-IBO"):
            out = subprocess.run([sys.executable, flags, str(ROOT / "qa/integration/beilinson-soule/odd_sums.py"),
                                  "check"], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(out.stdout),
                             {"checked": True, "rows": 165, "slots": 87, "blocks": 29, "moves": 58})


class BlockQuotient(unittest.TestCase):
    """B1 on both sectors: the issue's PR 9 acceptance table, replayed without native code."""

    @classmethod
    def setUpClass(cls):
        cls.operands = {sector: odd_sums.operands(sector) for sector in ("full", "odd")}
        cls.certificates = {sector: json.loads((FOLDER / f"block-quotient-{sector}.json").read_bytes())
                            for sector in ("full", "odd")}

    def replay(self, sector, cert=None, **change):
        docs = self.operands[sector]
        inputs = {"matrix": docs["J.json"], "second": docs["S.json"], "blocks": docs["blocks.json"],
                  "representative": docs["representative.json"]}
        inputs.update(change)
        return check_linear.check(cert or self.certificates[sector], **inputs)

    def test_operands_rebuilt_from_labels_match_the_pinned_odd_files(self):
        docs = self.operands["odd"]
        for name in ("J.json", "S.json"):
            self.assertEqual(odd_sums.raw(docs[name]), (FOLDER / name).read_bytes(), name)
        for name in ("blocks.json", "representative.json"):
            self.assertEqual(docs[name], json.loads((FOLDER / name).read_bytes()), name)

    def test_acceptance_table(self):
        for sector in ("full", "odd"):
            want = EXPECTED["block_quotient"][sector]
            replay = self.replay(sector)
            self.assertEqual(replay["scope"], "original_slots_mod_supplied_moves")
            self.assertEqual((replay["rank_W"], replay["gap"], replay["blocks"]),
                             (want["rank_W"], want["kernel_W"], want["W_columns"]), sector)
            self.assertEqual(replay["rank_S"], want["slots"] - want["W_columns"])
            minimum = want["minimum_nonzero_support"]
            self.assertEqual(replay["fixed_class"],
                             {"status": "optimal", "objective": minimum, "support": minimum, "is_zero_class": False})
            self.assertEqual(replay["nonzero_class"], {"status": "optimal", "objective": minimum, "support": minimum})
            body = self.certificates[sector]["certificate"]
            self.assertEqual(body["span_proof"]["kind"], "rank")
            self.assertEqual(len(body["W_rank_proof"]["kernel"]["vectors"]), 1)
            # The Laurent class is the nonzero class: its totals are a multiple of the kernel vector.
            totals = {i: Fraction(x) for i, x in body["fixed_class"]["totals"]}
            u = {i: Fraction(x) for i, x in body["nonzero_class"]["kernel_vector"]}
            self.assertEqual(set(totals), set(u))
            self.assertEqual(len({totals[i] / u[i] for i in u}), 1)

    def test_operands_and_charges_are_bound(self):
        rejected = check_linear.Rejected
        with self.assertRaises(rejected):
            self.replay("odd", representative=None)
        with self.assertRaises(rejected):
            self.replay("odd", charged_columns=[])
        with self.assertRaises(rejected):
            self.replay("odd", cert=self.certificates["full"])
        self.assertEqual(self.replay("odd", charged_columns=list(range(87)))["gap"], 1,
                         "an explicit full charge list is the omitted one")
        blocks = dict(self.operands["odd"]["blocks.json"], weights=["1"] * 86 + ["-1"])
        with self.assertRaises(rejected):
            self.replay("odd", blocks=blocks)

    def test_mutated_certificates_are_rejected(self):
        good = self.certificates["odd"]
        mutations = [
            ("fixed_class", "lower_bound", 19), ("fixed_class", "objective", 19),
            ("fixed_class", "support", 21), ("nonzero_class", "objective", 19),
            ("quotient", "gap", 2), ("W_sha256", None, "0" * 64), ("version", None, 2),
        ]
        for outer, inner, value in mutations:
            cert = json.loads(json.dumps(good))
            if inner is None:
                cert["certificate"][outer] = value
            else:
                cert["certificate"][outer][inner] = value
            with self.assertRaises((check_linear.Rejected, KeyError, TypeError), msg=(outer, inner)):
                self.replay("odd", cert=cert)
        cert = json.loads(json.dumps(good))
        cert["certificate"]["section_indices"][0] = 1
        with self.assertRaises(check_linear.Rejected):
            self.replay("odd", cert=cert)
        cert = json.loads(json.dumps(good))
        self.assertEqual(cert["certificate"]["fixed_class"]["move_coefficients"], [],
                         "the Laurent representative already has one slot per active block")
        cert["certificate"]["fixed_class"]["move_coefficients"] = [[0, "3"]]
        with self.assertRaises(check_linear.Rejected):
            self.replay("odd", cert=cert)
        cert = json.loads(json.dumps(good))
        cert["certificate"]["nonzero_class"] = {"status": "no_nonzero_class"}
        with self.assertRaises(check_linear.Rejected):
            self.replay("odd", cert=cert)
        cert = json.loads(json.dumps(good))
        cert["certificate"]["fixed_class"]["note"] = 1
        with self.assertRaises(check_linear.Rejected):
            self.replay("odd", cert=cert)

    def test_command_line_replay_under_optimized_python(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = self.operands["full"]
            for name, doc in docs.items():
                Path(tmp, name).write_text(json.dumps(doc))
            for flags in ("-IB", "-IBO"):
                out = subprocess.run(
                    [sys.executable, flags, str(ROOT / "verification/check_linear.py"),
                     str(FOLDER / "block-quotient-full.json"), *(str(Path(tmp, n)) for n in ("J.json", "S.json", "blocks.json")),
                     "--representative", str(Path(tmp, "representative.json"))],
                    capture_output=True, text=True)
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertEqual(json.loads(out.stdout)["replay"]["fixed_class"]["objective"], 35)
                out = subprocess.run(
                    [sys.executable, flags, str(ROOT / "verification/check_linear.py"),
                     str(FOLDER / "block-quotient-full.json"), *(str(Path(tmp, n)) for n in ("J.json", "S.json", "blocks.json"))],
                    capture_output=True, text=True)
                self.assertEqual(out.returncode, 1, "the representative must be supplied again")

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LINEAR"), "needs the native command")
    def test_native_recertification_agrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            for sector in ("full", "odd"):
                names = []
                for name, doc in self.operands[sector].items():
                    Path(tmp, name).write_text(json.dumps(doc))
                    names.append(str(Path(tmp, name)))
                proof = Path(tmp, f"{sector}.json")
                out = subprocess.run([os.environ["ENCABULATOR_LINEAR"], "block-quotient", *names[:3],
                                      "--representative", names[3], "--out", str(proof)],
                                     capture_output=True, text=True, check=True)
                summary = json.loads(out.stdout)
                self.assertEqual(proof.read_bytes(), (FOLDER / f"block-quotient-{sector}.json").read_bytes(), sector)
                self.assertEqual(summary["replay"], self.replay(sector))
                out = subprocess.run([os.environ["ENCABULATOR_LINEAR"], "check", str(proof), *names[:3],
                                      "--representative", names[3]], capture_output=True, text=True, check=True)
                self.assertEqual(json.loads(out.stdout)["replay"], self.replay(sector))


if __name__ == "__main__":
    unittest.main()
