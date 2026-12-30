"""The offline journal must retain the first failure and every distinct control."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alpha13_acceptance as audit


class JournalControls(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / "observations.jsonl"
        self.context = dict(commit="x"*40, tree="y"*40, plan=audit.PLAN_SHA,
                            solver="e"*64, environment=dict(attempt="1"))
        self.plan = {k: v for k,v in audit.plan().items() if k[:3] in ("V01","V03","C01")}
        self.rows = {}
        for case, spec in self.plan.items():
            phase = case[-1]
            is_v = case[0] == "V"
            refusal = phase == "D" and spec["expected"] != "unresolved_or_singular"
            details = dict(A=dict(objective_met=True, conclusion_sha256="b"*64),
                           B=dict(objective_met=False), C=dict(rejected=True),
                           D=dict(objective_met=False), E=dict(equality_passed=True, limit=9),
                           F=dict(producer_removed=True))[phase]
            if phase == "D":
                if not refusal:
                    details.update(assessment="unresolved")
                elif is_v:
                    details.update(exit_code=2)
                else:
                    details.update(missing=["sign"])
            self.rows[case] = dict(
                self.context, case_id=case, expectation=spec["expected"], actual=spec["expected"],
                first_failure=None, engine="solver" if is_v else "composition",
                profile="offline", transport="files", protocol="cli", details=details,
                replay_work=0 if refusal else 10, proof_bytes=0 if refusal else 400,
                elapsed_ns=1, started="2026-12-30T00:00:00+00:00",
                input_sha256=audit.digest("A" if phase in "CF" else phase),
                objective_sha256=audit.digest(is_v and phase == "B"),
                proof_sha256=None if refusal else audit.digest("A" if phase=="F" or (
                    is_v and phase in "BE") else phase))

    def check(self, extra=b""):
        self.file.write_bytes(b"".join(audit.raw(row)+b"\n" for row in self.rows.values())+extra)
        return audit.reconcile([self.file], self.plan, self.context)

    def test_scoped_union(self):
        result = self.check()
        self.assertEqual(result["cases"], 18)
        self.assertEqual(result["counts"]["replay_and_match"], 6)
        self.rows = dict(reversed(self.rows.items()))
        self.assertEqual(self.check(), result)

    def test_identity_and_first_failure(self):
        for key, wrong in (("commit","other"), ("environment",{"attempt":"2"}),
                           ("first_failure","under budget"), ("elapsed_ns",True),
                           ("actual","altered"), ("transport","http"), ("engine","solver"),
                           ("started","2026-12-30T00:00:00")):
            with self.subTest(field=key):
                row = self.rows["C01B"]
                previous, row[key] = row[key], wrong
                with self.assertRaises(ValueError):
                    self.check()
                row[key] = previous

    def test_no_missing_duplicate_or_ambiguous_line(self):
        with self.assertRaises(ValueError):
            self.check(audit.raw(self.rows["V01A"]))
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.check(b'{"case_id":"V01A","case_id":"V01C"}')
        del self.rows["C01D"]
        with self.assertRaisesRegex(ValueError, "missing"):
            self.check()

    def test_broken_relations(self):
        for key, field, wrong in (
            ("V01B", "proof_sha256", "4"*64), ("C01B", "proof_sha256", self.rows["C01A"]["proof_sha256"]),
            ("C01D", "details", dict(missing=[],objective_met=False)), ("V01D", "replay_work", 1),
            ("V03D", "details", dict(objective_met=False, assessment="exact")),
            ("V03D", "proof_bytes", 0), ("V01C","objective_sha256","f"*64),
            ("V01C", "proof_sha256", self.rows["V01A"]["proof_sha256"]),
            ("V01E", "details", dict(equality_passed=True, limit=10)),
            ("C01E", "input_sha256", self.rows["C01A"]["input_sha256"]),
            ("V01F", "details", dict(producer_removed=False)), ("V03F", "proof_bytes", 401)):
            with self.subTest(case=key, field=field):
                row = self.rows[key]
                previous, row[field] = row[field], wrong
                with self.assertRaises(ValueError):
                    self.check()
                row[field] = previous


if __name__ == "__main__":
    unittest.main()
