"""Compact support-exclusion records, encabulator/support-exclusion-v1 (issue #52, U5).

    python3 -IB -m unittest discover -s verification -p test_support_exclusion.py -v

The checker is verification/check_linear.py. Records here are written by hand or
derived from the legacy support exhaustion, so this test needs no producer.
"""
import copy
import importlib.util
from itertools import combinations
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("check_linear", ROOT / "verification/check_linear.py")
linear = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(linear)

ROW = linear.Matrix({"rows": 1, "columns": 3, "entries": [[0, 0, "1"], [0, 1, "1"], [0, 2, "1"]]})
ONES = linear.vector(["1", "1", "1"], 3)
SPEC_BODY = {"format": linear.EXCLUSION_FORMAT, "through_size": 2,
             "levels": [{"size": 1, "eligible": 3, "span_exceptions": []},
                        {"size": 2, "eligible": 3, "span_exceptions": [[0, [[0, "1"]]], [1, [[0, "1"]]],
                                                                       [2, [[0, "1"]]]]}]}


def compact(m, z, legacy):
    """The compact record of a legacy support exhaustion: keep spans, by ordinal, where no row is met once."""
    cols = linear.supports(m)
    live = [j for j in range(m.columns) if cols[j]]
    records = iter(legacy["exhaustion"])
    levels = []
    for size in range(1, len(legacy["support"])):
        exceptions, ordinal = [], 0
        for subset in combinations(live, size):
            if not any(z[j] for j in subset):
                continue
            tag, data = next(records)
            if linear.single_row(cols, subset) is None:
                assert tag == "span"
                exceptions.append([ordinal, data])
            ordinal += 1
        levels.append({"size": size, "eligible": ordinal, "span_exceptions": exceptions})
    return {"format": linear.EXCLUSION_FORMAT, "through_size": len(levels), "levels": levels}


class Exclusion(unittest.TestCase):
    def rejects(self, body, m=ROW, z=ONES, why=None):
        with self.assertRaises(linear.Rejected) as caught:
            linear.check_exclusion(m, z, body)
        if why:
            self.assertIn(why, str(caught.exception))

    def test_the_issue_example(self):
        self.assertEqual(linear.check_exclusion(ROW, ONES, SPEC_BODY),
                         {"excluded_through": 2, "eligible": [3, 3], "span_exceptions": [0, 3], "subsets_checked": 6})
        self.assertEqual(linear.check_exclusion(ROW, ONES, {**SPEC_BODY, "through_size": 1,
                                                            "levels": SPEC_BODY["levels"][:1]})["excluded_through"], 1)
        self.assertEqual(linear.check_exclusion(ROW, ONES, {**SPEC_BODY, "through_size": 0, "levels": []}),
                         {"excluded_through": 0, "eligible": [], "span_exceptions": [], "subsets_checked": 0})

    def test_mutations_are_rejected(self):
        level2 = ("levels", 1, "span_exceptions")

        def mutate(path, value=None, delete=False):
            body = copy.deepcopy(SPEC_BODY)
            node = body
            for key in path[:-1]:
                node = node[key]
            if delete:
                del node[path[-1]]
            else:
                node[path[-1]] = value
            return body

        self.rejects(mutate(level2 + (1,), delete=True), why="needs a span exception")
        self.rejects(mutate(level2 + (1, 0), 2), why="strictly increase")
        self.rejects(mutate(level2, [[0, [[0, "1"]]], [0, [[0, "1"]]], [1, [[0, "1"]]], [2, [[0, "1"]]]]),
                     why="strictly increase")
        self.rejects(mutate(level2 + (2, 0), 3), why="out of range")
        self.rejects(mutate(level2 + (0, 1), []), why="y D_T differs")
        self.rejects(mutate(level2 + (0, 1), [[0, "2"]]), why="y D_T differs")
        self.rejects(mutate(level2 + (0, 0), True), why="[ordinal, y]")
        # A fabricated exception where a row is met once, and a fabricated null record.
        self.rejects(mutate(("levels", 0, "span_exceptions"), [[0, [[0, "1"]]]]), why="takes no span exception")
        self.rejects(mutate(("levels", 0, "span_exceptions"), [None]), why="[ordinal, y]")
        # An interrupted final level: a short count, a missing level, or a level presented as complete early.
        self.rejects(mutate(("levels", 1, "eligible"), 2), why="eligible subsets")
        self.rejects(mutate(("levels",), SPEC_BODY["levels"][:1]), why="through through_size")
        self.rejects(mutate(("through_size",), 3), why="through through_size")
        self.rejects(mutate(("levels", 1, "size"), 3), why="contiguous")
        self.rejects(mutate(("levels",), SPEC_BODY["levels"][::-1]), why="contiguous")
        self.rejects(mutate(("format",), "encabulator/support-exclusion-v2"), why="unsupported")
        self.rejects(mutate(("note",), "x"), why="exactly format")
        self.rejects(mutate(("levels", 0, "note"), "x"), why="exactly size")
        self.rejects(mutate(("through_size",), -1), why="natural")

    def test_an_omitted_size_one_hit(self):
        """Column 3 has no rows and meets z, so it is a support of size one."""
        m = linear.Matrix({"rows": 1, "columns": 4, "entries": [[0, 0, "1"], [0, 1, "1"], [0, 2, "1"]]})
        z = linear.vector(["1", "1", "1", "1"], 4)
        self.rejects(SPEC_BODY, m=m, z=z, why="support of size one")
        quiet = linear.vector(["1", "1", "1", "0"], 4)
        self.assertEqual(linear.check_exclusion(m, quiet, SPEC_BODY)["excluded_through"], 2)

    def test_a_span_that_holds_is_still_needed_where_no_row_is_met_once(self):
        """z = (1, 2, 3) is not y D on {0, 1}, so that subset cannot be excluded: a support of size two exists."""
        z = linear.vector(["1", "2", "3"], 3)
        body = copy.deepcopy(SPEC_BODY)
        self.rejects(body, z=z, why="y D_T differs")
        self.rejects({**body, "levels": [body["levels"][0], {"size": 2, "eligible": 3, "span_exceptions": []}]},
                     z=z, why="needs a span exception")

    def test_the_replay_limit_is_a_refusal(self):
        m = linear.Matrix({"rows": 1, "columns": 2000, "entries": [[0, j, "1"] for j in range(2000)]})
        z = linear.vector(["1"] * 2000, 2000)
        # Shape is checked first; the visit count is computed before any subset is enumerated.
        body = {"format": linear.EXCLUSION_FORMAT, "through_size": 2,
                "levels": [{"size": 1, "eligible": 2000, "span_exceptions": []},
                           {"size": 2, "eligible": 1999000, "span_exceptions": []}]}
        with self.assertRaises(linear.Refused):
            linear.check_exclusion(m, z, body)
        self.assertEqual(linear.eligible(2000, 0, 1) + linear.eligible(2000, 0, 2), 2_001_000)

    def test_agrees_with_the_legacy_support_record(self):
        """The 27 x 28 case of U3: every level of the legacy exhaustion compacts to a valid exclusion."""
        entries = sorted([[i, i, "1"] for i in range(27)] + [[i, 27, "1"] for i in range(4)])
        m = linear.Matrix({"rows": 27, "columns": 28, "entries": entries})
        z = linear.vector(["1"] * 28, 28)
        cols = linear.supports(m)
        live = [j for j in range(28) if cols[j]]
        records = []
        for size in range(1, 5):
            for subset in combinations(live, size):
                row = linear.single_row(cols, subset)
                records.append(["single", row])
        # Every subset of size <= 4 has a row met once here, so the legacy exhaustion is all singles.
        legacy = {"support": [0, 1, 2, 3, 27], "weights": [], "exhaustion": records,
                  "counts": [28, 378, 3276, 20475]}
        body = compact(m, z, legacy)
        self.assertEqual([lv["eligible"] for lv in body["levels"]], [28, 378, 3276, 20475])
        self.assertEqual(sum(len(lv["span_exceptions"]) for lv in body["levels"]), 0)
        self.assertEqual(linear.check_exclusion(m, z, body)["subsets_checked"], 24157)
        self.assertLess(len(linear.canonical(body)), 400)


if __name__ == "__main__":
    unittest.main()
