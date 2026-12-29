"""Portable application, solver and proof-v1 reviews with no proposal code installed."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock

from encabulator_proof import (ProofVerifier, VerificationResult, VerificationStatus,
                               pack_manifest, replay_manifest)

ROOT = Path(__file__).resolve().parents[3]


def load(path):
    return json.loads((ROOT / path).read_bytes())


def digest(value):
    return sha256((json.dumps(value, sort_keys=True, separators=(",", ":"))+"\n").encode()).hexdigest()


def node(nid, family, goal, scope, claim, parents=None):
    return dict(id=nid, family=family, goal=goal, parents=parents or [],
                objective=dict(scope=scope, conclusion=claim, allowed_assumptions=[]))


def example():
    lp = "qa/integration/research-capabilities/cases/inputs/lp-12-portable."
    g = load(lp + "goal.json")["statement"]
    z = load("companions/solver/examples/zeta/gain_contradiction.json")
    spec = importlib.util.spec_from_file_location("_z",ROOT / "verification/check_solver_zeta.py")
    reviewer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reviewer)
    action = load("companions/discovery/examples/trace-recurrence.json")
    question = dict(operation="trace_transport", data=action["action"])
    action["parent_digests"] = [dict(id="transport", goal_sha256=digest(question),
                                     evidence_sha256=digest(action["transport"]))]
    parent = dict(id="transport", conclusion="shtuka", role="inference",
                  transformation="read", rule="trace_action_v1")
    spec = importlib.util.spec_from_file_location("_trace",ROOT / "companions/discovery/trace_recurrence.py")
    trace = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trace)
    proof, _ = trace.propose(action)
    nodes = [
        node("law", "trace_recurrence", action, "all_states", {"minimal": True}, [parent]),
        node("transport", "shtuka", question, "finite_shtuka", {"equivalent": False}),
        node("lp", "proof_v1", g, "exact_goal", g),
        node("z", "solver", z, "conditional_comparison", {"bounds_incompatible": True})]
    request = dict(nodes=nodes, requested=["z", "law", "lp"])
    raw = dict(lp=load(lp+"proof.json"), law=proof, transport=action["transport"],
               z=dict(format="encabulator/solver-evidence-v1",goal_sha256=digest(z),
                      result=reviewer.compare(z)))
    return request, raw


class ManifestTests(unittest.TestCase):
    def test_move_and_check_without_producers(self):
        request, evidence = example()
        bundle = pack_manifest(request, evidence, root=ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            # Only the reviewer modules and reference data are copied.
            root = Path(tmp)
            for pattern in ("verification/check*.py", "companions/discovery/research_case.py",
                            "companions/boardman/lean/*.lean", "companions/boardman/data/*.json",
                            "companions/solver/data/composition.json",
                            "companions/solver/lean/*.lean","companions/solver/data/catalogue.json",
                            "companions/solver/data/shtuka/*.json"):
                for file in ROOT.glob(pattern):
                    copy = root / file.relative_to(ROOT)
                    copy.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(file, copy)
            moved = root / "packet.json"
            moved.write_bytes(bundle)
            result = replay_manifest(moved.read_bytes(), expected_request=request, root=root)
            reviews = result["python"]["reviews"]
            self.assertEqual(len(reviews["z"]["external_hypotheses"]), 4)
            self.assertEqual(result["native"]["lp"]["status"], "not_run")
            verifier = Mock(spec=ProofVerifier)
            verifier.verify.return_value = VerificationResult(VerificationStatus.REJECTED)
            other = replay_manifest(bundle, expected_request=request, root=root, verifier=verifier)
            self.assertEqual(other["python"], result["python"])
            self.assertEqual(other["native"]["lp"]["status"], "rejected")
            verifier.verify.assert_called_once()
            checker = root / "verification/check_solver_zeta.py"
            checker.write_text(checker.read_text() + "\n# changed checker\n")
            with self.assertRaisesRegex(ValueError, "identity"):
                replay_manifest(bundle, expected_request=request, root=root)

    def test_request_family_and_obligation_controls(self):
        request, evidence = example()
        bundle = pack_manifest(request, evidence, root=ROOT)
        bad = deepcopy(request)
        bad["nodes"][0]["goal"]["probe"] = 1
        with self.assertRaises(ValueError):
            replay_manifest(bundle, expected_request=bad, root=ROOT)
        bad = deepcopy(request)
        bad["nodes"][0]["family"] = "proof-v2"
        with self.assertRaisesRegex(ValueError, "unsupported proof"):
            pack_manifest(bad, evidence, root=ROOT)
        for key in ("dependency_provenance", "external_hypotheses"):
            packet = json.loads(bundle)
            packet["reviews"]["z"][key].pop()
            with self.assertRaises(ValueError):
                replay_manifest(json.dumps(packet).encode(), expected_request=request, root=ROOT)
        bad = deepcopy(request)
        bad["nodes"][0]["parents"] = []
        with self.assertRaises(ValueError):
            pack_manifest(bad, evidence, root=ROOT)
