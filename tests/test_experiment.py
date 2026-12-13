"""Protocol-level tests for blinded generation, freeze and reveal."""

from __future__ import annotations

import copy
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from key_recovery import ciphers
from key_recovery import experiment as study
from key_recovery import report as research_report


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
    def test_candidate_test_metric_is_normalised_for_csv_and_workflow_gates(self):
        result = study._normalise_solution(
            {
                "status": "recovered",
                "candidate": {"key": 1},
                "metrics": {"candidate_tests": 37},
            },
            "encabulator",
            study.OperationMeter(),
        )
        self.assertEqual(result["metrics"]["candidate_trials"], 37)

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
        if action == "admit":
            return study._admit_case(request)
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
            self.assertEqual(replay["certificates_replayed"], 4)
            self.assertEqual(report["summary"]["admission_count"], 2)
            self.assertRegex(report["summary"]["run_id"], r"^[0-9a-f]{24}$")

    @staticmethod
    def rewrite_ledger(target, entries):
        rebuilt = study.AuditLedger()
        for entry in entries:
            rebuilt.add(entry["phase"], entry["payload"])
        raw = b"\n".join(study.canonical(entry) for entry in rebuilt.entries) + b"\n"
        (target / "ledger.jsonl").write_bytes(raw)
        manifest_path = target / "manifest.json"
        manifest = study.read_json(manifest_path)
        manifest["files"]["ledger.jsonl"] = study.digest_bytes(raw)
        manifest_path.write_bytes(study.canonical(manifest) + b"\n")

    def test_replay_rejects_freeze_moved_after_reveal_with_valid_hash_chain(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target,
                study_seed="order-tamper-test",
                repetitions=1,
                families=("vigenere",),
                difficulties=("easy",),
                controls=("random",),
                solvers=("conventional",),
                run_kats=False,
                invoke_worker=self.fake_worker,
            )
            entries = study._read_jsonl(target / "ledger.jsonl")
            freeze = entries.pop(next(
                index for index, entry in enumerate(entries)
                if entry["phase"] == "solver_output_frozen"
            ))
            reveal_index = next(
                index for index, entry in enumerate(entries)
                if entry["phase"] == "answer_revealed"
            )
            entries.insert(reveal_index + 1, freeze)
            self.rewrite_ledger(target, entries)
            with self.assertRaises(study.ProtocolError):
                study.replay_study(target)

    def test_replay_requires_the_complete_declared_freeze_set(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target,
                study_seed="coverage-tamper-test",
                repetitions=1,
                families=("vigenere",),
                difficulties=("easy",),
                controls=("random",),
                solvers=("conventional",),
                run_kats=False,
                invoke_worker=self.fake_worker,
            )
            entries = [
                entry for entry in study._read_jsonl(target / "ledger.jsonl")
                if entry["phase"] != "solver_output_frozen"
            ]
            barrier = next(entry for entry in entries if entry["phase"] == "freeze_barrier")
            barrier["payload"]["frozen_outputs"] = 0
            self.rewrite_ledger(target, entries)
            with self.assertRaises(study.ProtocolError):
                study.replay_study(target)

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


    @staticmethod
    def rewrite_jsonl_artifact(target, name, rows):
        raw = b"\n".join(study.canonical(row) for row in rows) + b"\n"
        (target / name).write_bytes(raw)
        manifest_path = target / "manifest.json"
        manifest = study.read_json(manifest_path)
        manifest["files"][name] = study.digest_bytes(raw)
        manifest_path.write_bytes(study.canonical(manifest) + b"\n")

    @staticmethod
    def rewrite_json_artifact(target, name, value):
        raw = study.canonical(value) + b"\n"
        (target / name).write_bytes(raw)
        manifest_path = target / "manifest.json"
        manifest = study.read_json(manifest_path)
        manifest["files"][name] = study.digest_bytes(raw)
        manifest_path.write_bytes(study.canonical(manifest) + b"\n")

    def test_replay_rejects_a_changed_scored_row_even_with_updated_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target, study_seed="score-tamper-test", repetitions=1,
                families=("vigenere",), difficulties=("easy",),
                controls=("random",), solvers=("conventional",),
                run_kats=False, invoke_worker=self.fake_worker,
            )
            rows = study._read_jsonl(target / "results.jsonl")
            rows[0]["classification"] = "incorrect"
            self.rewrite_jsonl_artifact(target, "results.jsonl", rows)
            with self.assertRaises(study.ProtocolError):
                study.replay_study(target)

    def test_replay_rejects_tampered_csv_with_updated_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target, study_seed="csv-projection-tamper", repetitions=1,
                families=("vigenere",), difficulties=("easy",),
                controls=("random",), solvers=("conventional",),
                run_kats=False, invoke_worker=self.fake_worker,
            )

            csv_path = target / "results.csv"
            reader = csv.DictReader(io.StringIO(csv_path.read_text(encoding="utf-8")))
            rows = list(reader)
            self.assertEqual(len(rows), 1)
            rows[0]["exact_recovery"] = "0"
            rows[0]["wall_ns"] = "1"

            rendered = io.StringIO(newline="")
            writer = csv.DictWriter(
                rendered, fieldnames=reader.fieldnames, lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
            raw = rendered.getvalue().encode("utf-8")
            csv_path.write_bytes(raw)

            manifest_path = target / "manifest.json"
            manifest = study.read_json(manifest_path)
            manifest["files"]["results.csv"] = study.digest_bytes(raw)
            manifest_path.write_bytes(study.canonical(manifest) + b"\n")

            with self.assertRaisesRegex(
                study.ProtocolError, "exact projection of validated results.jsonl"
            ):
                study.replay_study(target)

    def test_replay_rejects_fabricated_full_cost_with_consistent_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target, study_seed="cost-arithmetic-tamper", repetitions=1,
                families=("vigenere",), difficulties=("easy",),
                controls=("random",), solvers=("conventional",),
                run_kats=False, invoke_worker=self.fake_worker,
            )
            rows = study._read_jsonl(target / "results.jsonl")
            rows[0]["metrics"]["full_wall_ns"] += 1
            self.rewrite_jsonl_artifact(target, "results.jsonl", rows)

            summary = study.read_json(target / "summary.json")
            summary.update(study.summarise(rows))
            self.rewrite_json_artifact(target, "summary.json", summary)

            with self.assertRaisesRegex(
                study.ProtocolError, "metrics.full_wall_ns arithmetic"
            ):
                study.replay_study(target)

    def test_replay_rejects_fabricated_summary_decision_with_updated_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target, study_seed="summary-decision-tamper", repetitions=1,
                families=("vigenere",), difficulties=("easy",),
                controls=("random",), solvers=("conventional",),
                run_kats=False, invoke_worker=self.fake_worker,
            )
            summary = study.read_json(target / "summary.json")
            for name in summary["decision"]["criteria"]:
                summary["decision"]["criteria"][name] = True
            self.rewrite_json_artifact(target, "summary.json", summary)

            with self.assertRaisesRegex(study.ProtocolError, "summary evidence mismatch"):
                study.replay_study(target)

    def test_replay_rejects_overstated_summary_controls(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target, study_seed="summary-control-tamper", repetitions=1,
                families=("vigenere",), difficulties=("easy",),
                controls=("random",), solvers=("conventional",),
                run_kats=False, invoke_worker=self.fake_worker,
            )
            summary = study.read_json(target / "summary.json")
            summary["controls"]["os_network_filesystem_isolation"] = True
            summary["controls"]["executed_leakage_sentinel"] = True
            self.rewrite_json_artifact(target, "summary.json", summary)

            with self.assertRaisesRegex(study.ProtocolError, "summary control claims"):
                study.replay_study(target)

    def test_replay_rejects_tampered_certificate_after_rehashed_freeze(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "study"
            study.run_study(
                target, study_seed="certificate-tamper-test", repetitions=1,
                families=("vigenere",), difficulties=("easy",),
                controls=("random",), solvers=("conventional",),
                run_kats=False, invoke_worker=self.fake_worker,
            )
            frozen_path = next((target / "frozen").iterdir())
            output = study.read_json(frozen_path)
            old_digest = output["certificate"]["candidate_sha256"]
            output["certificate"]["candidate_sha256"] = (
                ("0" if old_digest[0] != "0" else "1") + old_digest[1:]
            )
            raw = study.canonical(output)
            frozen_path.write_bytes(raw + b"\n")
            new_freeze = study.digest_bytes(raw)

            results = study._read_jsonl(target / "results.jsonl")
            results[0]["freeze_sha256"] = new_freeze
            self.rewrite_jsonl_artifact(target, "results.jsonl", results)

            entries = study._read_jsonl(target / "ledger.jsonl")
            for entry in entries:
                if entry["phase"] in {"solver_output_frozen", "result_scored"}:
                    entry["payload"]["freeze_sha256"] = new_freeze
            self.rewrite_ledger(target, entries)
            with self.assertRaises(study.ProtocolError):
                study.replay_study(target)

    def test_parent_generates_private_seed_when_omitted(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(
            study.secrets, "token_hex", return_value="ab" * 32
        ):
            target = Path(temp) / "study"
            report = study.run_study(
                target, repetitions=1, families=("vigenere",),
                difficulties=("easy",), controls=("random",),
                solvers=("conventional",), run_kats=False,
                invoke_worker=self.fake_worker,
            )
            manifest = report["manifest"]
            self.assertEqual(
                manifest["study_seed_origin"],
                "cryptographically-random-parent-process",
            )
            self.assertEqual(manifest["study_seed_revealed_after_freeze"], "ab" * 32)
            self.assertEqual(report["summary"]["admission_count"], 1)
            self.assertTrue(
                report["summary"]["controls"][
                    "separate_process_exhaustive_admission"
                ]
            )
            self.assertFalse(
                report["summary"]["controls"][
                    "independent_admission_implementation"
                ]
            )


class AdmissionAndArtifactTests(unittest.TestCase):
    def test_exhaustive_admission_rejects_hidden_ambiguity(self):
        request = {
            "challenge_id": "vigenere-easy-random-000",
            "family": "vigenere",
            "difficulty": "easy",
            "control": "random",
            "generator_seed": "admission-seed",
        }
        raw_public, raw_secret = ciphers.generate_challenge(
            "vigenere", "admission-seed", "easy", "random"
        )
        raw_public = {**raw_public, "pairs": []}
        public, answer = study._validate_generated(
            request, {"public": raw_public, "secret": raw_secret}, "private-seed"
        )
        admission = study._admit_case({"challenge": public})
        self.assertEqual(admission["status"], "ambiguous")
        with self.assertRaises(study.ProtocolError):
            study._validate_admission(public, answer, admission)

    def test_kat_import_failure_is_fatal(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(
            study.importlib, "import_module", side_effect=ImportError("missing")
        ):
            with self.assertRaises(study.ProtocolError):
                study._run_kats(Path(temp))


class ScoringTests(unittest.TestCase):
    def test_worker_failure_preserves_unknown_metrics_as_null(self):
        request = {
            "challenge_id": "vigenere-easy-random-000",
            "family": "vigenere",
            "difficulty": "easy",
            "control": "random",
            "generator_seed": "failure-seed",
        }
        raw_public, raw_secret = ciphers.generate_challenge(
            "vigenere", "failure-seed", "easy", "random"
        )
        public, answer = study._validate_generated(
            request, {"public": raw_public, "secret": raw_secret}, "study-seed"
        )
        output = study._solver_failure(
            public,
            "conventional",
            subprocess.TimeoutExpired(cmd="solver", timeout=1),
            elapsed_wall_ns=1234,
        )
        frozen = {
            "output": output,
            "freeze_sha256": study.digest(output),
            "output_bytes": len(study.canonical(output)),
        }
        scored = study.score_frozen(public, answer, "conventional", frozen)
        self.assertEqual(scored["status"], "timeout")
        self.assertIsNone(scored["metrics"]["full_operations"])
        self.assertEqual(scored["metrics"]["full_wall_ns"], 1234)
        self.assertIsNone(scored["metrics"]["cpu_ns"])
        self.assertIsNone(scored["metrics"]["peak_tracemalloc_bytes"])

        summary = study.summarise([scored])
        cell = summary["groups"][0]
        self.assertEqual(cell["median_wall_ns"], 1234)
        self.assertIsNone(cell["median_cpu_ns"])
        self.assertIsNone(cell["median_operations"])
        self.assertIsNone(cell["median_peak_tracemalloc_bytes"])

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
             patch.object(
                 study,
                 "_certificate_verification",
                 return_value=(None, 0, 0, 0, None, 0),
             ):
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
                "full_cpu_ns": wall + 1,
                "preprocess_wall_ns": 1,
                "solve_wall_ns": wall - 3,
                "certificate_generation_ns": 1,
                "certificate_generation_included_in_solver_wall": True,
                "certificate_verify_operations": 2,
                "peak_tracemalloc_bytes": 100,
                "full_peak_tracemalloc_bytes": 110,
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
        self.assertFalse(criteria["independent_rerun_same_direction"])
        self.assertFalse(criteria["ablation_supports_mathematics"])
        self.assertFalse(criteria["leakage_excluded"])
        self.assertGreater(summary["paired_cost"]["held_out_repetition_pairs"], 0)
        self.assertNotIn("independent_rerun_pairs", summary["paired_cost"])
        self.assertFalse(summary["paired_cost"]["encabulator_cost_reliably_higher"])

    def test_failed_final_repetition_is_not_relabelled_as_an_earlier_holdout(self):
        rows = []
        for repetition in range(3):
            challenge = f"vigenere-easy-random-{repetition:03d}"
            encabulator_success = repetition < 2
            rows.extend((
                self.row(
                    challenge,
                    "encabulator",
                    50 if encabulator_success else 500,
                    success=encabulator_success,
                ),
                self.row(challenge, "conventional", 100),
                self.row(challenge, "exhaustive", 150),
            ))
        summary = study.summarise(rows)
        paired = summary["paired_cost"]
        self.assertEqual(paired["pairs"], 2)
        self.assertEqual(paired["primary_pairs"], 2)
        self.assertEqual(paired["held_out_repetition_pairs"], 0)
        self.assertIsNone(paired["held_out_repetition_median_ratio"])
        self.assertFalse(paired["held_out_repetition_same_direction"])

    def test_omitted_encabulator_route_is_missing_evidence(self):
        summary = study.summarise([
            self.row("vigenere-easy-random-000", "conventional", 100)
        ])
        criteria = summary["decision"]["criteria"]
        self.assertIsNone(criteria["correctness_not_worse"])
        self.assertIsNone(criteria["certificates_valid"])
        classification, _reason, _checked = research_report.assess(summary)
        self.assertEqual(classification, "inconclusive")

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
