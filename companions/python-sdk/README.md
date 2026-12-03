# Encabulator Python proof SDK

This Python 3.10+ package runs the standalone Encabulator Rust proof verifier.
The Python client has no runtime dependencies. Install it from the checkout
and build the verifier using its pinned Cargo manifest.

```sh
python -m pip install ./companions/python-sdk
cargo build --locked --manifest-path companions/proof-verifier/Cargo.toml
```

Supply proof, goal and policy as their exact canonical UTF-8 bytes. The SDK
passes those bytes through unchanged. Select the goal and policy independently
before replay.

```python
from fractions import Fraction
from pathlib import Path

from encabulator_proof import ProofVerifier, VerificationStatus, canonical_bytes

binary = Path("companions/proof-verifier/target/debug/encabulator-proof-verifier")
verifier = ProofVerifier(binary, timeout_seconds=30)
policy = verifier.policy()  # Inspect or save separately before use.
proof = Path("proof.json").read_bytes()
goal = Path("goal.json").read_bytes()
result = verifier.verify(proof, goal=goal, policy=policy)

if result.status is VerificationStatus.ESTABLISHED:
    print(result.receipt.statement)
    print(result.receipt.receipt_sha256)
else:
    print(result.status.value, result.phase, result.message)

assert canonical_bytes({"coordinate": Fraction(-2, 6)}) == b'{\n  "coordinate": "-1/3"\n}\n'
```

On Windows use the verifier's `.exe` path. Use `Fraction` with integer or
decimal-string input when assembling rational data, or call `rational` on an
exact integer or `Fraction`. JSON integers are reserved for bounded metadata
such as indices and dimensions. The canonical encoder rejects floats and
booleans.

An established receipt contains the exact statement, canonical response bytes,
work count and the three independently matched input digests. The SDK checks
the rule-registry and Rust-source digest syntax. Supply
`expected_registry_sha256` and `expected_verifier_source_sha256` when you have
trusted identities to pin. Use a verifier executable from a trusted source.

The Rust verification statuses are `invalid_input`, `rejected`, `unsupported`,
`resource_limit` and `input_error`. An executable failure raises
`VerifierInvocationError`, a time limit raises `VerifierTimeout`, and an
inconsistent response raises `VerifierProtocolError`. The client starts a fresh
verifier subprocess for each request and stores exact inputs in a private
temporary directory.

## Checks

```sh
python -B verification/check_python_proof_sdk.py --unit
python -B verification/check_python_proof_sdk.py /path/to/encabulator-proof-verifier companions/proof-verifier
```

The standalone Rust replay workflow exercises the SDK with both the checkout
binary and the binary built from the extracted Cargo package, without installing
Python packages.
