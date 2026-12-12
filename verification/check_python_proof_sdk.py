"""Replay the exact Python SDK protocol against a hosted verifier executable."""

import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import sysconfig
from threading import Event
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "companions/python-sdk"
INSTALLED = sys.argv[1:2] == ["--installed"]
if not INSTALLED:
    sys.path.insert(0, str(PACKAGE / "src"))

import encabulator_proof
from encabulator_proof import ProofVerifier, VerificationStatus, VerifierTimeout, canonical_bytes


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
    conditional = check_conditional(verifier, source, proof, goal_value)
    check_batch(verifier, (proof, goal, policy, canonical_bytes(bad_policy)), conditional)


def check_conditional(verifier, source, closed_proof, closed_statement):
    examples = source / "examples"
    proof = (examples / "conditional-proof.json").read_bytes()
    goal = exact_json((examples / "conditional-goal.json").read_bytes())
    # Authorize one extra antecedent and check that the receipt only attributes
    # the two actually used to derive this strictly positive spectral result.
    actual = list(goal["antecedents"])
    unused = {"type": "positiveDefinite", "matrix": [["7"]]}
    goal["antecedents"].append(unused)
    sequent = canonical_bytes(goal)
    default = verifier.conditional_policy()
    policy = canonical_bytes({**exact_json(default), "allowedAssumptions": goal["antecedents"]})
    result = verifier.verify_conditional(proof, sequent=sequent, policy=policy)
    require(result.status is VerificationStatus.CONDITIONAL and result.receipt is not None, "lost conditionality")
    receipt = result.receipt
    require(receipt.status is result.status and receipt.sequent_bytes == sequent, "incorrect sequent receipt")
    require(receipt.statement == goal["consequent"] and receipt.used_assumptions == tuple(actual)
            and receipt.used_antecedent_indices == (0, 1), "SDK receipt lost its exact hypothesis bindings")
    denied = verifier.verify_conditional(proof, sequent=sequent, policy=default)
    require(denied.status is VerificationStatus.REJECTED and denied.receipt is None, "unauthorized hypothesis accepted")
    wrong_goal = canonical_bytes({**goal, "consequent": unused})
    mismatch = verifier.verify_conditional(proof, sequent=wrong_goal, policy=policy)
    require(mismatch.status is VerificationStatus.REJECTED and mismatch.receipt is None, "wrong consequent accepted")
    wrapped = canonical_bytes({"format": "riemann-encabulator/conditional-proof-v1",
                               "steps": [{"rule": "closedReplay", "proof": closed_proof.decode("utf-8")}]})
    external = canonical_bytes({**goal, "consequent": closed_statement})
    grounded = verifier.verify_conditional(wrapped, sequent=external, policy=policy)
    require(grounded.status is VerificationStatus.ESTABLISHED and grounded.receipt.used_assumptions == (),
            "a closed proof replay acquired an unused premise")
    print("Python SDK checked conditional and closed sequent results, and rejected two wrong bindings.")
    return proof, sequent, policy, default


def check_batch(verifier, closed, conditional):
    proof, goal, policy, limited = closed
    candidate, sequent, allowed, denied = conditional
    # Alternate policy on each proof across both worker boundaries.
    commands = (
        lambda client: client.verify(proof, goal=goal, policy=policy),
        lambda client: client.verify_conditional(candidate, sequent=sequent, policy=allowed),
        lambda client: client.verify(proof, goal=goal, policy=limited),
        lambda client: client.verify_conditional(candidate, sequent=sequent, policy=denied),
    )
    controls = tuple(command(verifier) for command in commands)
    require(tuple(result.status for result in controls) == (
        VerificationStatus.ESTABLISHED, VerificationStatus.CONDITIONAL,
        VerificationStatus.RESOURCE_LIMIT, VerificationStatus.REJECTED,
    ), "one-shot rollover controls changed")

    workers = []
    with verifier.batch() as batch:
        for index in range(201):
            slot = index % len(commands)
            require(commands[slot](batch) == controls[slot], f"batch result drift at request {index + 1}")
            # Compare process objects because the OS can recycle a PID.
            if not workers or batch._process is not workers[-1][1]:
                workers.append((index, batch._process))
        require([index for index, _ in workers] == [0, 100, 200], "expected batches of 100, 100 and 1")
        require(all(process.poll() is not None for _, process in workers[:-1]), "old worker still running")

        # Delay delivery of a real authorized result. Neither its receipt nor
        # its policy should leak into the next call after the timeout.
        release = Event()
        exchange = batch._exchange

        def delayed_exchange(*args):
            result = exchange(*args)
            release.wait(5)
            return result

        try:
            with patch.object(batch, "_timeout_seconds", 1), patch.object(
                    batch, "_exchange", delayed_exchange):
                commands[1](batch)
        except VerifierTimeout:
            require(workers[-1][1].poll() is not None, "timeout left the verifier running")
        else:
            raise ValueError("the stalled exchange did not time out")
        finally:
            release.set()
        for slot in (3, 1, 0):
            require(commands[slot](batch) == controls[slot], "batch recovery changed the result")
        replacement = batch._process
        require(replacement is not workers[-1][1], "the timed-out worker was reused")
    require(replacement.poll() is not None, "verifier process outlived its context")
    print("Python SDK matched 201 batch requests against one-shot controls and recovered after timeout.")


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
