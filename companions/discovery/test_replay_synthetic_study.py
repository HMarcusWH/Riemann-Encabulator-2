"""Replay-only regression checks with hand-computed, small certificates."""

from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest

import replay_synthetic_study as study
from verify import VerificationError, problem_digest


def small_case():
    # x+y = 5, z = 4, x+y+z = 9 force x+y+2z = 13 while leaving x free.
    point = ["2", "3", "4"]
    goal = {"kind": "observable", "dimension": 3, "operators": [], "word": [],
            "target": ["1", "1", "2"], "rhs": ["5", "4", "9"],
            "rows": [["1", "1", "0"], ["0", "0", "1"], ["1", "1", "1"]]}

    def proof(query, kind, **data):
        return {"problem_sha256": problem_digest(query), "certificate": {"kind": kind, **data}}

    def control(query, kind, **data):
        return {"problem": query, "evidence": proof(query, kind, **data)}

    first = {**goal, "rows": goal["rows"][:1], "rhs": ["5"]}
    coordinate = {**goal, "target": ["1", "0", "0"]}
    controls = {
        "first_row_only": control(first, "ambiguous", point=point, direction=["0", "0", "1"]),
        "coordinate_zero": control(coordinate, "ambiguous", point=point, direction=["1", "-1", "0"]),
        "contradiction": control({**goal, "rhs": ["5", "4", "10"]}, "inconsistent",
                                 left=["-1", "-1", "1"]),
    }
    quotient = {"kind": "quotient", "dimension": 3, "operators": [], "outputs": [goal["target"]]}
    sub = control(quotient, "quotient", basis=[goal["target"]], actions=[],
                  output_map=[["1"]], origins=[["output", 0]])
    other = {**goal, "rows": goal["rows"][::-1], "rhs": goal["rhs"][::-1]}
    direct = {"route": "direct", "route_evidence": None,
              "evidence": proof(goal, "forced", point=point, value="13", **{"lambda": ["1", "2", "0"]}),
              "reversed_order": {"evidence": proof(other, "forced", point=point, value="13",
                                                   **{"lambda": ["1", "1", "0"]})}}
    return {"case_id": "small-3", "family": "small", "rank": 1, "planted_coordinate_bits": 3,
            "maximum_input_bits": 4, "observable_value_bits": 4, "problem": goal,
            "routes": [direct, {**direct, "route": "quotient", "route_evidence": sub}],
            "controls": controls, "witnesses": [point, ["3", "2", "4"]]}


class StudyReplayTests(unittest.TestCase):
    def test_exact_replay(self):
        case = small_case()
        self.assertEqual(study.replay_case(case), 14)
        case["witnesses"][1][0] = "4"
        with self.assertRaisesRegex(VerificationError, "original observations"):
            study.replay_case(case)

    def test_control_cannot_substitute_another_valid_query(self):
        case = small_case()
        case["controls"]["coordinate_zero"] = case["controls"]["first_row_only"]
        with self.assertRaisesRegex(VerificationError, "substituted control"):
            study.replay_case(case)

    def test_binds_order_goal_and_metadata(self):
        case = small_case()
        common = {k: v for k, v in case.items() if k != "routes"}
        pair = [{"case_id": case["case_id"], "route": r["route"],
                 "goal_sha256": problem_digest(case["problem"]),
                 "result_sha256": problem_digest({**common, "route": r})} for r in case["routes"]]
        study.authenticate(case, pair)
        for update in ({"routes": case["routes"][::-1]}, {"routes": [None, None]},
                       {"routes": []}, {"rank": 2}, {"problem": {}}, {"route": {}}):
            with self.subTest(field=next(iter(update))), self.assertRaises(VerificationError):
                study.authenticate({**case, **update}, pair)

    def test_malformed_files_return_clean_failure(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(io.StringIO()):
            path = Path(folder) / "study.json"
            self.assertEqual(study.main([str(path)]), 2)
            for value in ("[]", '{"cases":[],"cases":[]}', " " * (1024 * 1024 + 1),
                          json.dumps({**study.HEADER, "cases": []}),
                          json.dumps({**study.HEADER, "cases": [None] * 24})):
                path.write_text(value, encoding="ascii")
                self.assertEqual(study.main([str(path)]), 2)


if __name__ == "__main__":
    unittest.main()
