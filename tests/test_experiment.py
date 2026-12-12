"""Protocol-level tests for blinded generation, freeze and reveal."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from key_recovery import ciphers
from key_recovery import experiment as study


class CanonicalAndCommitmentTests(unittest.TestCase):
    def test_canonical_json_and_salted_commitment(self):
        answer = {
            "challenge_id": "case",
            "public_sha256": "a" * 64,
            "generator_seed": "hidden-until-reveal",
            "secret_key": {"key": 3},
            "equivalent_keys": [],
            "ambiguous": False,
            "commitment_salt_hex": "42" * 32,
        }
        first = study.answer_commitment(answer)
        self.assertEqual(len(first), 64)
        altered = copy.deepcopy(answer)
        altered["secret_key"]["key"] = 4
        self.assertNotEqual(first, study.answer_commitment(altered))
        altered = copy.deepcopy(answer)
        altered["commitment_salt_hex"] = "43" * 32
        self.assertNotEqual(first, study.answer_commitment(altered))
        self.assertEqual(study.canonical({"b": 1, "a": 2}), b'{"a":2,"b":1}')

    def test_generated_candidate_shape_is_preserved(self):
        for family in ("vigenere", "toy_rsa"):
            request = {
                "challenge_id": f"{family}-easy-random-000",
                "family": family,
                "difficulty": "easy",
                "control": "random",
                "generator_seed": "seed",
            }
            public_raw, secret_raw = ciphers.generate_challenge(
                family=family, difficulty="easy", control="random", seed="seed"
            )
            public, answer = study._validate_generated(
                request, {"public": public_raw, "secret": secret_raw}, "study-seed"
            )
            self.assertEqual(answer["secret_key"], secret_raw)
            self.assertGreater(public["keyspace_size"], 0)
            study._verify_answer(public, answer)


class LedgerTests(unittest.TestCase):
    def test_chain_rejects_reordering_and_payload_tampering(self):
        ledger = study.AuditLedger()
        ledger.add("one", {"x": 1})
        ledger.add("two", {"x": 2})
        ledger.verify()
        changed = copy.deepcopy(ledger.entries)
        changed[0]["payload"]["x"] = 9
        with self.assertRaises(study.ProtocolError):
            study.verify_ledger(changed)
        reversed_entries = copy.deepcopy(ledger.entries)[::-1]
        with self.assertRaises(study.ProtocolError):
            study.verify_ledger(reversed_entries)


class WorkerTests(unittest.TestCase):
    def test_direct_worker_solver_reports_required_measurements(self):
        public, _secret = ciphers.generate_challenge("vigenere", "worker", "easy", "random")
        result = study._solve_case({"solver": "conventional", "challenge": public})
        self.assertEqual(result["status"], "recovered")
        self.assertIsNotNone(result["candidate"])
        for field in ("operations", "wall_ns", "cpu_ns", "preprocess_wall_ns",
                      "solve_wall_ns", "peak_tracemalloc_bytes"):
            self.assertIn(field, result["metrics"])
            self.assertGreaterEqual(result["metrics"][field], 0)


class EndToEndProtocolTests(unittest.TestCase):
    @staticmethod
    def fake_worker(action, request, _timeout):
        if action == "generate":
            return study._generate_case(request)
        function = {
            "exhaustive": ciphers.recover_exhaustive,
            "conventional": ciphers.recover_conventional,
        }[request["solver"]]
        return function(request["challenge"])

    def test_all_outputs_freeze_before_any_answer_reveal(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            report = study.run_study(
                target,
                study_seed="protocol-test",
                repetitions=1,
                families=("vigenere",),
                difficulties=("easy",),
                controls=("random", "structured"),
                solvers=("exhaustive", "conventional"),
                run_kats=False,
                invoke_worker=self.fake_worker,
            )
            self.assertEqual(report["summary"]["runs"], 4)
            self.assertEqual(report["summary"]["exact_successes"], 4)
            ledger = study._read_jsonl(target / "ledger.jsonl")
            phases = [entry["phase"] for entry in ledger]
            barrier = phases.index("freeze_barrier")
            self.assertTrue(all(index < barrier for index, phase in enumerate(phases)
                                if phase == "solver_output_frozen"))
            self.assertTrue(all(index > barrier for index, phase in enumerate(phases)
                                if phase == "answer_revealed"))
            replay = study.replay_study(target)
            self.assertEqual(replay["status"], "verified")
            self.assertEqual(replay["frozen_outputs"], 4)

    def test_replay_rejects_a_changed_frozen_output(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target,
                study_seed="tamper-test",
                repetitions=1,
                families=("vigenere",),
                difficulties=("easy",),
                controls=("random",),
                solvers=("conventional",),
                run_kats=False,
                invoke_worker=self.fake_worker,
            )
            frozen = next((target / "frozen").iterdir())
            payload = json.loads(frozen.read_text(encoding="utf-8"))
            payload["candidate"] = {"key": [0, 0]}
            frozen.write_bytes(study.canonical(payload) + b"\n")
            with self.assertRaises(study.ProtocolError):
                study.replay_study(target)


class ScoringTests(unittest.TestCase):
    def test_undeclared_ambiguity_is_rejected_not_scored(self):
        request = {
            "challenge_id": "vigenere-easy-random-000",
            "family": "vigenere",
            "difficulty": "easy",
            "control": "random",
            "generator_seed": "seed",
        }
        raw_public, raw_secret = ciphers.generate_challenge("vigenere", "seed", "easy")
        raw_secret = {**raw_secret, "ambiguous": True, "equivalent_keys": []}
        public, answer = study._validate_generated(
            request, {"public": raw_public, "secret": raw_secret}, "study-seed"
        )
        output = {
            "format": study.RESULT_FORMAT,
            "challenge_id": public["challenge_id"],
            "solver": "conventional",
            "status": "recovered",
            "candidate": answer["secret_key"],
            "metrics": {},
        }
        frozen = {"output": output, "freeze_sha256": study.digest(output), "output_bytes": 1}
        with patch.object(study, "_candidate_observes_public", return_value=True), \
             patch.object(study, "_certificate_verification", return_value=(None, 0, None, 0)):
            scored = study.score_frozen(public, answer, "conventional", frozen)
        self.assertFalse(scored["valid_challenge"])
        self.assertFalse(scored["recovery_success"])
        self.assertEqual(scored["classification"], "invalid_ambiguous_challenge")


class DecisionSummaryTests(unittest.TestCase):
    @staticmethod
    def row(challenge, solver, wall, *, success=True):
        return {
            "challenge_id": challenge,
            "family": "vigenere",
            "difficulty": "easy",
            "control": "random",
            "solver": solver,
            "valid_challenge": True,
            "exact_success": success,
            "equivalent_success": False,
            "recovery_success": success,
            "certificate_present": True,
            "certificate_valid": True,
            "encabulator_math_used": True if solver == "encabulator" else None,
            "metrics": {
                "operations": 10,
                "full_operations": 12,
                "wall_ns": wall - 2,
                "full_wall_ns": wall,
                "cpu_ns": wall,
                "preprocess_wall_ns": 1,
                "solve_wall_ns": wall - 3,
                "certificate_generation_ns": 1,
                "certificate_verify_operations": 2,
                "peak_tracemalloc_bytes": 100,
            },
        }

    def test_complete_criteria_are_explicit_and_ablation_is_not_inferred(self):
        rows = []
        for repetition in range(2):
            for index in range(8):
                challenge = f"vigenere-easy-random-{repetition * 8 + index:03d}"
                rows.extend((
                    self.row(challenge, "encabulator", 50),
                    self.row(challenge, "conventional", 100),
                    self.row(challenge, "exhaustive", 150),
                ))
        summary = study.summarise(rows)
        criteria = summary["decision"]["criteria"]
        self.assertEqual(set(criteria), {
            "correctness_not_worse", "certificates_valid", "cost_interval_below_one",
            "full_cost_included", "independent_rerun_same_direction",
            "ablation_supports_mathematics", "leakage_excluded",
        })
        self.assertTrue(criteria["correctness_not_worse"])
        self.assertTrue(criteria["certificates_valid"])
        self.assertTrue(criteria["cost_interval_below_one"])
        self.assertTrue(criteria["full_cost_included"])
        self.assertTrue(criteria["independent_rerun_same_direction"])
        self.assertFalse(criteria["ablation_supports_mathematics"])
        self.assertTrue(criteria["leakage_excluded"])
        self.assertFalse(summary["paired_cost"]["encabulator_cost_reliably_higher"])

    def test_reliably_higher_full_cost_is_reported(self):
        rows = []
        for index in range(8):
            challenge = f"hill-easy-structured-{index:03d}"
            rows.extend((
                self.row(challenge, "encabulator", 200),
                self.row(challenge, "conventional", 100),
                self.row(challenge, "exhaustive", 160),
            ))
        summary = study.summarise(rows)
        self.assertTrue(summary["paired_cost"]["cost_interval_above_one"])
        self.assertTrue(summary["paired_cost"]["encabulator_cost_reliably_higher"])
        self.assertFalse(summary["decision"]["criteria"]["cost_interval_below_one"])


if __name__ == "__main__":
    unittest.main()
