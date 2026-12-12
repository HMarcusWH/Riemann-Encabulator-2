# Encabulator Python proof SDK

This Python 3.10+ package runs the standalone Encabulator Rust proof verifier.
The Python client has no runtime dependencies. From the repository root in an activated Python virtual environment, install it and build the verifier using its pinned Cargo manifest. The closed-proof example below also uses Node.js 22+ to construct a proof.

```sh
python -m pip install ./companions/python-sdk
target_dir=${CARGO_TARGET_DIR:-companions/proof-verifier/target}
cargo build --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$target_dir"
```

Supply proof, goal and policy as their exact canonical UTF-8 bytes. The SDK
passes those bytes through unchanged. Select the goal and policy independently
before replay.

```python
import json
import os
import subprocess
from fractions import Fraction
from pathlib import Path

from encabulator_proof import ProofVerifier, VerificationStatus, canonical_bytes

binary_name = "encabulator-proof-verifier.exe" if os.name == "nt" else "encabulator-proof-verifier"
target_dir = Path(os.environ.get("CARGO_TARGET_DIR") or "companions/proof-verifier/target")
binary = target_dir / "debug" / binary_name
verifier = ProofVerifier(binary, timeout_seconds=30)
policy = verifier.policy()  # Inspect or save separately before use.
runtime = Path("companions/proof-runtime")
expected = json.loads((runtime / "examples/affine-quadratic.goal.json").read_bytes())
goal = canonical_bytes(expected)
proof = subprocess.check_output([
    "node", str(runtime / "cli.mjs"), "plan", "affine-quadratic",
    str(runtime / "examples/affine-quadratic.input.json"),
])
result = verifier.verify(proof, goal=goal, policy=policy)

if result.status is VerificationStatus.ESTABLISHED:
    print(result.receipt.statement)
    print(result.receipt.receipt_sha256)
else:
    print(result.status.value, result.phase, result.message)

assert canonical_bytes({"coordinate": Fraction(-2, 6)}) == b'{\n  "coordinate": "-1/3"\n}\n'
```

The example establishes the minimizer `(1, 2)` and value `-9/2`. Use `Fraction` with integer or
decimal-string input when assembling rational data, or call `rational` on an
exact integer or `Fraction`. JSON integers are reserved for bounded metadata
such as indices and dimensions. The canonical encoder rejects floats and
booleans.

An established receipt contains the exact statement, canonical response bytes,
work count and the three independently matched input digests. The SDK checks
the rule-registry and Rust-source digest syntax. Supply
`expected_registry_sha256` and `expected_verifier_source_sha256` when you have
trusted identities to pin. Use a verifier executable from a trusted source.

The failure statuses are `invalid_input`, `rejected`, `unsupported`,
`resource_limit` and `input_error`. An executable failure raises
`VerifierInvocationError`, a time limit raises `VerifierTimeout`, and an
inconsistent response raises `VerifierProtocolError`. The client starts a fresh
verifier subprocess for each request and stores exact inputs in a private
temporary directory.

Use the native worker for repeated verification in one context. Each item has its own proof, independent goal, policy, timeout and receipt checks. A timeout ends the worker, and the next call in the same context starts a fresh process.

```python
with verifier.batch() as worker:
    result = worker.verify(proof, goal=goal, policy=policy)
```

The worker also supports `verify_conditional`. It starts a fresh process after 100 requests.

## Conditional spectral proofs

Use `ProofVerifier.verify_conditional(proof, sequent=..., policy=...)` when
the caller supplies an implication with explicit antecedents and a consequent.
The default conditional policy authorizes zero antecedents. For example, the
packaged spectral proof adds the lower bounds 2 and −1 for the one-dimensional
matrices [4] and [−1], then concludes that their sum [3] is positive definite.
To reproduce the example from the repository root, use the same `verifier`
instance as above and supply the two permitted statements independently.

```python
import json
from pathlib import Path
from encabulator_proof import VerificationStatus, canonical_bytes

examples = Path("companions/proof-verifier/examples")
proof = (examples / "conditional-proof.json").read_bytes()
sequent = (examples / "conditional-goal.json").read_bytes()
policy = json.loads(verifier.conditional_policy())
policy["allowedAssumptions"] = [
    {"type": "matrixLowerBound", "matrix": [["4"]], "lowerBound": "2"},
    {"type": "matrixLowerBound", "matrix": [["-1"]], "lowerBound": "-1"},
]
outcome = verifier.verify_conditional(proof, sequent=sequent, policy=canonical_bytes(policy))
if outcome.status is VerificationStatus.CONDITIONAL:
    receipt = outcome.receipt
    print(receipt.statement, receipt.used_antecedent_indices, receipt.used_assumptions)
```

The receipt reports indices `(0, 1)` and the two corresponding typed
antecedents. A permitted premise that the proof does not use is omitted.
`ESTABLISHED` on this interface requires an empty actual dependency set.
A rejected proof has no receipt. The client checks the consequent, input
digests, used indices and their authorized statements. Conditional and closed
proof registries have distinct identities. If pinning `expected_registry_sha256`,
configure the client with the identity for the chosen mode. The same source
identity covers the native executable's two replay modes.
[Native conditional format and rules](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/CONDITIONAL.md)

## Pinned finite polynomial sources

`verify_polynomial_source_integral` checks a rational integral from exact finite
source bytes. Obtain the source SHA-256 from an approved identity independently
of the supplied bytes. The SDK recomputes that digest and accepts the specified
canonical source format.

```python
from fractions import Fraction
from encabulator_proof import VerificationStatus, canonical_bytes, verify_polynomial_source_integral

# A constant value of 1 on [0, 2] has integral 3/2 over [1/2, 2].
source = canonical_bytes({
    "format": "riemann-encabulator/polynomial-source-v1",
    "coordinate": "normalized-cell-ascending-power",
    "knots": ["0", "2"],
    "polynomials": [["1"]],
})
approved_source_sha256 = "36dcd05f0064d259beee96f7d62a7ab74c439d8704680e41ceb95eebeeedd104"
result = verify_polynomial_source_integral(
    source,
    source_sha256=approved_source_sha256,
    window=(Fraction(1, 2), 2),
    enclosure=(Fraction(0), Fraction(7, 4)),
)
assert result.status is VerificationStatus.ESTABLISHED
assert result.evidence.integral == Fraction(3, 2)
```

Author the source object with `canonical_bytes`. Use format
`riemann-encabulator/polynomial-source-v1`, coordinate
`normalized-cell-ascending-power`, strictly increasing `knots` as reduced
rational strings, and one `polynomials` coefficient array for each consecutive
knot pair. On a cell `[a,b]`, the ascending coefficients are powers of
`u = (x-a)/(b-a)`. An empty coefficient array is zero. At internal knots
the choice of either side does not affect the integral.

The verifier clips every cell to the independently requested window, evaluates
exact rational antiderivatives, and checks the requested inclusive enclosure.
A request outside the source partition is rejected because it needs additional
source or tail evidence. An established finite integral applies to the specified
source polynomial data and window. Correspondence with a separate analytic
function or a published mathematical source requires its own evidence.

`SourceIntegralLimits` sets finite bounds for cells, degree, rational digits,
intermediate bits, and work. Work charges parsed values, visited cells, and
exact arithmetic. The canonical wire format has its own hard byte and shape
ceilings. Input and enclosure endpoints accept only `int` or `Fraction`.

## Checks

```sh
python -B verification/check_python_proof_sdk.py --unit
python -B verification/check_python_proof_sdk.py /path/to/encabulator-proof-verifier companions/proof-verifier
```

The [three-host package workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/.github/workflows/proof-verifier.yml) builds
the source distribution, builds the universal wheel from that archive and installs
the wheel into a fresh Python 3.12 environment. Linux also tests a Python 3.10
consumer. Each installed consumer runs the unit suite, checks its SDK import
location, and exercises both closed and conditional replay against the executable
built from the extracted Rust package. The conditional checks cover a spectral
derivation with two used assumptions, a closed proof with zero dependencies,
an unauthorized premise and a changed consequent.

The workflow artifact's `python-sdk/` directory contains the wheel, source
distribution and `replay.json`. The report identifies the tested interpreter
versions, archive and native executable hashes, and the package modules and
notices checked against the repository. Both distributions contain the repository
`LICENSE` and `NOTICE`. From outside the checkout, point pip in a fresh virtual
environment at the downloaded wheel with
`python -m pip install --no-index --no-deps path/to/riemann_encabulator_proof-2.0.0a1-py3-none-any.whl`.
Pass the matching `staged/` executable to `ProofVerifier`.
[Build, install and replay the delivered artifacts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#3-test-the-checkout-and-extracted-packages)
