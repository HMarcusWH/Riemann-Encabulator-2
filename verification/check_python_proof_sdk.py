"""Replay the exact Python SDK protocol against a hosted verifier executable."""

import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import sysconfig
import unittest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "companions/python-sdk"
INSTALLED = sys.argv[1:2] == ["--installed"]
if not INSTALLED:
    sys.path.insert(0, str(PACKAGE / "src"))

import encabulator_proof
from encabulator_proof import ProofVerifier, VerificationStatus, canonical_bytes


FIXTURE_PLAN = """
import { readFileSync } from 'node:fs';
import { encodeCanonicalGoal } from './companions/proof-runtime/admission.mjs';
import { planProof } from './companions/proof-runtime/planner.mjs';
import { encodeProof } from './companions/proof-runtime/verify.mjs';

const read = name => JSON.parse(readFileSync(
  'companions/proof-runtime/examples/signed-gram.' + name + '.json', 'utf8'));
const input = read('input');
const goal = read('goal');
const proof = planProof('signed-gram', input);
process.stdout.write(JSON.stringify({
  proof: encodeProof(proof),
  goal: encodeCanonicalGoal(goal)
}));
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def refuse_number(_):
    raise ValueError("the proof wire requires exact integers or strings")


def exact_json(data):
    return json.loads(data, parse_float=refuse_number, parse_constant=refuse_number)


def verifier_source_digest(source):
    digest = hashlib.sha256(b"encabulator-proof-verifier/source-v1\0")
    for relative in (
        "Cargo.lock", "src/lib.rs", "src/arithmetic.rs", "src/conditional.rs", "src/extensions.rs", "src/gram_energy.rs",
        "src/rules.rs", "src/wire.rs",
    ):
        contents = (source / relative).read_bytes()
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(len(contents).to_bytes(8, "big"))
        digest.update(contents)
    return digest.hexdigest()


def check_native(binary, source):
    run = subprocess.run(
        ["node", "--input-type=module", "-e", FIXTURE_PLAN],
        cwd=ROOT, capture_output=True, check=True, timeout=30,
    )
    fixture = exact_json(run.stdout)
    proof, goal = fixture["proof"].encode(), fixture["goal"].encode()
    goal_value = exact_json(goal)
    require(canonical_bytes(goal_value) == goal, "Node and Python goal bytes differ")
    require(canonical_bytes(exact_json(proof)) == proof, "Node and Python proof bytes differ")
    expected = verifier_source_digest(source)
    verifier = ProofVerifier(binary, expected_verifier_source_sha256=expected)
    policy = verifier.policy()
    require(canonical_bytes(exact_json(policy)) == policy, "invalid default native policy")
    valid = verifier.verify(proof, goal=goal, policy=policy)
    require(valid.status is VerificationStatus.ESTABLISHED, f"exact replay failed: {valid}")
    receipt = valid.receipt
    require(receipt.statement_bytes == goal, "established receipt binds another statement")
    require(receipt.work > 0, "established receipt lacks exact replay work")
    require(receipt.verifier_source_sha256 == expected, "native source identity drift")
    require(
        receipt.receipt_sha256 == hashlib.sha256(receipt.canonical_bytes).hexdigest(),
        "native receipt byte digest drift",
    )

    bad_policy = exact_json(policy)
    bad_policy["limits"]["maxWork"] = 1
    bad_inputs = (
        (proof, canonical_bytes({**goal_value, "quadraticValue": "-1"}), policy,
         VerificationStatus.REJECTED),
        (proof + b"\n", goal, policy, VerificationStatus.INVALID_INPUT),
        (proof, goal, canonical_bytes(bad_policy), VerificationStatus.RESOURCE_LIMIT),
        (canonical_bytes({**exact_json(proof), "format": "foreign-proof"}), goal, policy,
         VerificationStatus.UNSUPPORTED),
    )
    for proposed, target, limits, wanted in bad_inputs:
        result = verifier.verify(proposed, goal=target, policy=limits)
        require(
            result.status is wanted and result.receipt is None and result.phase and result.message,
            f"native rejection did not match {wanted.value}: {result}",
        )
    print("Python SDK replayed one native proof and four structured negative controls.")


def main(argv):
    if INSTALLED:
        expected = Path(sysconfig.get_path("purelib")) / "encabulator_proof" / "__init__.py"
        require(sys.prefix != sys.base_prefix and sys.flags.isolated, "expected an isolated consumer venv")
        require(Path(encabulator_proof.__file__).resolve() == expected.resolve(), "SDK import escaped site-packages")
        distribution = importlib.metadata.distribution("riemann-encabulator-proof")
        require(distribution.locate_file("encabulator_proof/__init__.py").resolve() == expected.resolve(),
                "SDK distribution and imported package disagree")
        argv = argv[1:]
    if argv == ["--unit"]:
        suite = unittest.defaultTestLoader.discover(str(PACKAGE / "tests"), pattern="test_*.py")
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if len(argv) != 2:
        print("usage: check_python_proof_sdk.py [--installed] (--unit | BINARY VERIFIER_SOURCE)", file=sys.stderr)
        return 2
    check_native(*(Path(argument).resolve() for argument in argv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
