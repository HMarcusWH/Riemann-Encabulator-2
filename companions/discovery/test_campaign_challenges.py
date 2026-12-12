"""Independent v3 observable challenges, separate from the primary seed blocks."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest

import discover
import verify
from campaign_cases import generate, wire
from synthetic_width_benchmark import WIDTH_STOP, WORK_STOP, discover as run, local_cli, stopped


def cases():
    # Rectangular lifts, extra independent rows and unfamiliar row mixtures.
    for n, rank, dense, length, width in (
        (4, 2, False, 128, 128), (8, 3, True, 4, 768),
        (12, 4, False, 0, 32), (24, 5, True, 12, 512),
    ):
        raw, value = generate((200 + n, rank, dense, length, width, "shuffled"), n)
        yield f"lift-{n}", raw, rank, "forced", value

    # A signed cyclic permutation spans all four coordinates. Automatic
    # discovery should charge and discard the unhelpful full-rank quotient.
    eye = [[str(int(i == j)) for j in range(4)] for i in range(4)]
    cycle = eye[1:] + [["-1", "0", "0", "0"]]
    full = dict(kind="observable", dimension=4, rows=eye, rhs=["7", "-7", "1/2", "0"],
                operators=[cycle], target=eye[0], word=[0] * 5)
    yield "full", full, 4, "forced", "7"

    row = ["1/3", "-1/3", "0", "0"]
    zero = ["0"] * 4
    mixed = dict(kind="observable", dimension=4, rows=[row, zero, row, ["1", "1", "0", "0"]],
                 rhs=["0", "0", "0", "2/3"], operators=[], word=[], target=["1/7", "0", "0", "0"])
    yield "fractional", mixed, 2, "forced", "1/21"
    yield "inconsistent", dict(mixed, rhs=["0", "0", "1/11", "2/3"]), 2, "inconsistent", None
    yield "ambiguous", dict(mixed, target=eye[2]), 2, "ambiguous", None
    yield "zero", dict(mixed, rows=[zero], rhs=["0"], target=eye[3]), 0, "ambiguous", None


def reduce_rows(rows, n):
    """Independent exact elimination, retaining any augmented right-hand side."""
    table = [list(map(Fraction, row)) for row in rows]
    pivots = []
    for j in range(n):
        pos = len(pivots)
        pivot = next((i for i in range(pos, len(table)) if table[i][j]), None)
        if pivot is None:
            continue
        table[pos], table[pivot] = table[pivot], table[pos]
        table[pos] = [v / table[pos][j] for v in table[pos]]
        for i, row in enumerate(table):
            if i != pos and row[j]:
                table[i] = [a - row[j] * b for a, b in zip(row, table[pos], strict=True)]
        pivots.append(j)
    return pivots, table


def input_width(raw):
    vectors = [raw["target"], raw["rhs"], *raw["rows"]]
    vectors.extend(row for op in raw["operators"] for row in op)
    return max(int(component).bit_length() for row in vectors for item in row for component in item.split("/"))


class CampaignChallenges(unittest.TestCase):
    def check_oracle(self, raw, rank, kind, expected):
        n = raw["dimension"]
        equations = [row + [b] for row, b in zip(raw["rows"], raw["rhs"], strict=True)]
        pivots, reduced = reduce_rows(equations, n)
        self.assertEqual(len(pivots), rank)
        self.assertEqual(any(row[-1] for row in reduced[rank:]), kind == "inconsistent")
        if kind == "inconsistent":
            return

        def dot(row, point):
            return sum(Fraction(a) * b for a, b in zip(row, point, strict=True))

        # Construct independent feasible points, varying each free variable.
        # Evaluate the target in original coordinates without using either solver.
        values = set()
        for free in [None, *(i for i in range(n) if i not in pivots)]:
            x = [Fraction(i == free) for i in range(n)]
            for j, row in zip(pivots, reduced[:rank], strict=True):
                x[j] = row[-1] - dot(row[:-1], x)
            self.assertEqual([dot(row, x) for row in raw["rows"]], list(map(Fraction, raw["rhs"])))
            for index in reversed(raw["word"]):
                x = [dot(row, x) for row in raw["operators"][index]]
            values.add(str(dot(raw["target"], x)))
        if kind == "ambiguous":
            self.assertGreater(len(values), 1)
        else:
            self.assertEqual(values, {expected})

    def test_challenges(self):
        counts = Counter()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "goal.json"
            for name, raw, rank, kind, expected in cases():
                self.assertLessEqual(len(wire(raw)), verify.MAX_PROBLEM_BYTES)
                verify.parse_problem(raw)  # includes the decimal limit on every input component
                self.check_oracle(raw, rank, kind, expected)
                path.write_bytes(wire(raw))
                for route in ("direct", "quotient", "auto"):
                    with self.subTest(case=name, route=route):
                        report = run(path, route)
                        self.assertEqual(report["status"], "candidate")
                        proof = report["evidence"]
                        self.assertLessEqual(len(wire(proof)), verify.MAX_EVIDENCE_BYTES)
                        self.assertEqual(verify.verify(raw, proof)["kind"], kind)
                        self.assertEqual(proof["certificate"].get("value"), expected)
                        counts[kind] += 1
                        if kind == "forced":
                            forged = deepcopy(proof)
                            forged["certificate"]["value"] = str(Fraction(expected) + Fraction(1, 11))
                            with self.assertRaisesRegex(verify.VerificationError, "incorrect certified value"):
                                verify.verify(raw, forged)
                        if route == "quotient" and raw["word"]:
                            auxiliary = report["route_evidence"]
                            goal = dict(kind="quotient", dimension=raw["dimension"],
                                        operators=raw["operators"], outputs=[raw["target"]])
                            self.assertEqual(auxiliary["problem"], goal)
                            self.assertEqual(verify.verify(goal, auxiliary["evidence"])["kind"], "quotient")
                            basis = auxiliary["evidence"]["certificate"]["basis"]
                            self.assertEqual(len(reduce_rows(basis, raw["dimension"])[0]), rank)
                        if name == "full" and route == "auto":
                            self.assertNotIn("route_evidence", report)
                            self.assertIn("reject_full_dimension_quotient", [t["step"] for t in report["trace"]])

                        work = report["metrics"]["operations"]
                        peak = report["metrics"]["peak_bits"]
                        exact = run(path, route, work, peak)
                        for field in ("status", "evidence", "route_evidence"):
                            self.assertEqual(exact.get(field), report.get(field))
                        for field in ("operations", "peak_bits"):
                            self.assertEqual(exact["metrics"][field], report["metrics"][field])
                        if work:
                            short = stopped(run(path, route, work - 1, peak), WORK_STOP)
                            self.assertEqual(short["operations"], work - 1)
                            counts["work_probed"] += 1
                        else:
                            counts["work_ineligible"] += 1
                        width = input_width(raw)
                        self.assertGreaterEqual(peak, width)
                        if peak == width:
                            counts["bit_ineligible"] += 1
                        else:
                            narrow = stopped(run(path, route, work, peak - 1), WIDTH_STOP)
                            self.assertGreater(narrow["operations"], 0)
                            self.assertEqual(narrow["peak_bits"], peak)
                            counts["bit_probed"] += 1
        self.assertEqual(counts, {"forced": 18, "ambiguous": 6, "inconsistent": 3,
                                  "bit_probed": 12, "bit_ineligible": 15,
                                  "work_probed": 24, "work_ineligible": 3})

    def test_format_refuses_1024_bit_components_and_overlong_words(self):
        with self.assertRaisesRegex(ValueError, "unsupported synthetic dimensions"):
            generate((200, 2, False, 4, 1024, "original"))
        _, raw, *_ = next(cases())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "goal.json"
            for key, value, reason in (("rhs", str(1 << 1023), "digit cap"),
                                       ("target", f"1/{1 << 1023}", "digit cap"),
                                       ("word", 0, "operator word")):
                forged = deepcopy(raw)
                if key == "word":
                    forged[key].append(value)
                else:
                    forged[key][0] = value
                error = verify.VerificationError if key == "word" else verify.VerificationCapacity
                with self.assertRaisesRegex(error, reason):
                    verify.parse_problem(forged)
                path.write_bytes(wire(forged))
                report = local_cli(discover.main, path, code=2)
                self.assertEqual(report["status"], "unsupported")
                self.assertFalse({"evidence", "route_evidence"} & report.keys())


if __name__ == "__main__":
    unittest.main()
