# Encabulator Python proof SDK

The SDK sends canonical proof, goal and policy bytes to a trusted Rust executable and checks the returned receipt against those inputs. The client supports Python 3.10+ with no third-party Python runtime dependencies. For a separate arithmetic check, use the [Python Fraction replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof).

For the filter examples, [build the alpha.15 verifier from this checkout](#run-from-the-checkout). You can also use the [alpha.15 verifier from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/companions/proof-verifier/README.md#reproduce-the-published-verifier). The proof SDK has its own version (`2.0.0a5`) and delegates verification to that executable.

| Task | SDK entry point |
| --- | --- |
| Check a closed proof against a separate goal | [`verify` and `policy`](#check-a-closed-proof-and-reject-a-changed-goal) |
| Inspect the assumptions a spectral proof used | [`verify_conditional` and `conditional_policy`](#conditional-spectral-proofs) |
| Check an integral against pinned polynomial data | [`verify_polynomial_source_integral`](#pinned-finite-polynomial-sources) |
| Establish a finite filter optimum | [`filter_goal` and `filter_policy`](#replay-a-positive-real-filter-certificate) |
| Establish a lower and upper bound | [`filter_bounds_goal` and `bounds_policy`](#verify-an-interval-with-a-separate-policy) |
| Establish a linear certificate above 24 variables | `linear_policy()`, the [version 2 policy](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md#linear-policy-version-2) for at most 1,024 |

## Run from the checkout

Use Bash at the repository root with a Python virtual environment activated, rustup, a host linker and Node.js 22. Node constructs the sample proof. An application replaying an existing proof only needs Python, the SDK and the verifier. The initial installation and dependency fetch require network access.

```sh
python -m pip install ./companions/python-sdk
rustup toolchain install 1.100.1 --profile minimal
target_dir=${CARGO_TARGET_DIR:-companions/proof-verifier/target}
cargo +1.100.1 fetch --locked --manifest-path companions/proof-verifier/Cargo.toml
cargo +1.100.1 build --offline --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$target_dir"
```

## Check a closed proof and reject a changed goal

Run the Python examples in order from the repository root. Read the expected answer from the caller's separate goal file before running the planner. The SDK passes canonical UTF-8 bytes through unchanged. Review the default policy before using it with your own inputs.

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
    raise RuntimeError(result.status.value, result.phase, result.message)

wrong_goal = canonical_bytes({**expected, "value": "-4"})
changed = verifier.verify(proof, goal=wrong_goal, policy=policy)
if changed.status is not VerificationStatus.REJECTED or changed.receipt is not None:
    raise RuntimeError("expected rejection without a receipt")
print(changed.status.value)

assert canonical_bytes({"coordinate": Fraction(-2, 6)}) == b'{\n  "coordinate": "-1/3"\n}\n'
```

Expect the statement with minimizer `(1, 2)` and value `-9/2`, a receipt digest and then `rejected`. The control changes only the requested value to `-4`. Use `Fraction` with integer or
decimal-string input when assembling rational data, or call `rational` on an
exact integer or `Fraction`. JSON integers are reserved for bounded metadata
such as indices and dimensions. The canonical encoder rejects floats and
booleans.

Computed objective values can exceed Python's default 4,300-digit integer
conversion limit. The encoder handles exact results up to the verifier's
16,384-bit ceiling per component without changing the interpreter settings.
Ordinary proof input literals still have a 256-digit limit per component.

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

## Replay a positive-real filter certificate

Keep the problem before calling search. Here both signs have optimum one.
Each shifted dual is singular, so this also exercises zero-pivot handling.
This policy selects the filter problem and optimum rules. Use the verifier
from the first example.

```python
from encabulator_proof import filter_goal

problem = {"kind": "positiveRealHingeV1", "rows": 2, "columns": 2,
           "rowMajor": ["2", "1", "-2", "1"], "signs": ["-1", "1"]}
expected_filter = filter_goal(canonical_bytes(problem), value=1)
witness = {"a": ["1", "-1"], "sign": "1", "value": "1", "boundary": "l1",
           "lower": [{"sign": "-1", "box": [[1, "1"]]}, {"sign": "1", "box": [[0, "1"]]}]}
packet = canonical_bytes({
    "format": "riemann-encabulator/proof-v1", "conclusion": "Q",
    "statement": json.loads(expected_filter),
    "steps": [
        {"id": "P", "rule": "positiveRealFilterProblem", "premises": [], "witness": problem},
        {"id": "Q", "rule": "positiveRealFilterOptimum", "premises": ["P"], "witness": witness},
    ],
})
checked = verifier.verify(packet, goal=expected_filter, policy=verifier.filter_policy())
if checked.status is not VerificationStatus.ESTABLISHED:
    raise RuntimeError(checked.status.value, checked.message)
if verifier.verify(packet, goal=expected_filter, policy=verifier.policy()).receipt is not None:
    raise RuntimeError("unexpected default filter acceptance")
```

The digest binds the finite input. Establish its relationship to an external
source separately. To pin both languages, create two clients with their
respective closed and conditional registry identities.

## Verify an interval with a separate policy

Use `filter_bounds_goal` with the original canonical problem and independently
selected endpoints. Integers and `Fraction` values are accepted. Here the
constant polynomial gives an upper bound of 2. Two endpoint contacts for the
negative sign prove a lower bound of 1/2, and one contact for the positive sign
proves 1. The weaker of the two lower bounds covers both choices of sign.

```python
from encabulator_proof import filter_bounds_goal

interval = filter_bounds_goal(canonical_bytes(problem), lower=Fraction(1, 2), upper=2)
certificate = {
    "sign": "1", "a": ["1", "0"], "value": "1/2", "upper": "2",
    "boundary": {"kind": "bernsteinV1", "left": 0, "right": 0,
                 "square": ["1"], "residual": ["1", "0"], "tree": "0"},
    "lower": [
        {"sign": "-1", "box": [[1, "1"]], "value": "1/2",
         "contacts": [["-1", "5/4"], ["1", "1/4"]]},
        {"sign": "1", "box": [[0, "1"]], "value": "1", "contacts": [["1", "1"]]},
    ],
}
bounds_packet = canonical_bytes({
    "format": "riemann-encabulator/proof-v1", "conclusion": "Q",
    "statement": json.loads(interval),
    "steps": [
        {"id": "P", "rule": "positiveRealFilterProblem", "premises": [], "witness": problem},
        {"id": "Q", "rule": "positiveRealFilterBoundsV1", "premises": ["P"],
         "witness": certificate},
    ],
})
bounds = verifier.verify(bounds_packet, goal=interval, policy=verifier.bounds_policy())
if bounds.status is not VerificationStatus.ESTABLISHED:
    raise RuntimeError(bounds.status.value, bounds.message)
if verifier.verify(bounds_packet, goal=interval, policy=verifier.filter_policy()).receipt is not None:
    raise RuntimeError("interval accepted under the optimum policy")
```

An established receipt certifies the interval. Only equal rational endpoints
establish the exact minimum. The default and conditional policies exclude
both filter conclusions.

## Checks

Use the same Bash session as the checkout setup. The first command runs unit tests and the second exercises the local verifier.

```sh
python -B verification/check_python_proof_sdk.py --unit
binary="$target_dir/debug/encabulator-proof-verifier"
if [ -f "$binary.exe" ]; then binary="$binary.exe"; fi
python -B verification/check_python_proof_sdk.py "$binary" companions/proof-verifier
```

## Use the delivered wheel

For a complete local run, start at [step 2 of the end-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof). It creates the working directory and proof files and fetches the Rust dependencies. Continue through step 3 in the same shell to build the packages, check their hashes and replay both goals outside the checkout.

The [three-host package workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/.github/workflows/proof-verifier.yml) builds
the source distribution, builds the universal wheel from that archive and installs
the wheel into a fresh Python 3.12 environment. Linux also tests a Python 3.10
consumer. Each installed consumer runs the unit suite, checks its SDK import
location, and exercises both closed and conditional replay against the executable
built from the extracted Rust package. The conditional checks cover a spectral
derivation with two used assumptions, a closed proof with zero dependencies,
an unauthorized premise and a changed consequent.

The SDK has its own version, `2.0.0a5`, for the alpha.15 Rust verifier. For solver evidence, use [MCP 0.13.0 and solver 0.3.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15.md#compatible-components) from that revision.
The workflow artifact's `python-sdk/` directory contains the wheel, source
distribution and `replay.json`. The report identifies the tested interpreter
versions, archive and native executable hashes, and the package modules and
notices checked against the repository. Both distributions contain the repository
`LICENSE` and `NOTICE`. Use the reports from the trusted run for your host and commit to check the wheel and executable. In a fresh virtual environment, install from the extracted artifact root with
`python -m pip install --no-index --no-deps python-sdk/riemann_encabulator_proof-2.0.0a5-py3-none-any.whl`.
Pass the matching `staged/` executable to `ProofVerifier`.

## Move a mixed evidence packet

The versioned manifest keeps each proof in its original family. It accepts `solver`, `shtuka`, `trace_recurrence` and closed `proof_v1` objects. Choose a trusted local RE2 checkout or installed engine directory for `root`. The packet cannot select code or paths. Save the original request independently of the packet.

```python
import json
from pathlib import Path
from encabulator_proof import pack_manifest, replay_manifest

root = Path.cwd()
example = json.loads((root / "companions/discovery/examples/trace-recurrence.json").read_bytes())
question = {"operation": "trace_transport", "data": example["action"]}
request = {"requested": ["transport"], "nodes": [{
    "id": "transport", "family": "shtuka", "goal": question, "parents": [],
    "objective": {"scope": "finite_shtuka", "allowed_assumptions": [],
                  "conclusion": {"equivalent": False}},
}]}
packet = pack_manifest(request, {"transport": example["transport"]}, root=root)
result = replay_manifest(packet, expected_request=request, root=root)
assert result["python"]["status"] == "verified"
assert result["native"]["transport"]["status"] == "not_run"
```

A receiving installation needs the same checker sources and reference data. Replay checks the requested objectives and registered inference edges, reconstructs the outstanding conditions and compares checker identities. It requires no generator. Up to 16 nodes and 8 MiB are supported. To add a separate Rust verdict for closed proof-v1 nodes, pass a trusted `ProofVerifier` as `verifier`. Other proof families retain `not_run` in the native column. See the [moved four-family example and rejection controls](tests/test_manifest.py).

## Review Alpha 13 solver evidence

Version 2.0.0a3 added `solver_capabilities`, `review_calculus` and `review_composition`. Choose a trusted installation with the RE2 data and independent Python reviewers. The input packet cannot supply an executable or a checker path. For a live worker, pass `executable=path_to_encabulator_solver` to `solver_capabilities` to compare the CLI version, route counts and four registry hashes. Offline review needs no solver executable.

For a spectral bracket, inspect `objective_met` separately from proof validity. A null `unique` or `existence` means the test left that decision open. Asking for the null field cannot turn it into a satisfied decision. You can ask for `{"assessment": "unresolved"}` alone to verify that the bracket is inconclusive.

```python
import json
from pathlib import Path
from encabulator_proof import review_calculus, review_composition, solver_capabilities

root = Path.cwd()
def read(name):
    return json.loads((root / name).read_bytes())

assert solver_capabilities(root=root)["routes"] == 70
question = read("qa/calculus/scale.request.json")
evidence = read("qa/calculus/scale.evidence.json")
result = review_calculus(question, evidence, root=root)
assert result.objective_met and result.conclusion["cutoff"] == 17211
question["objective"]["conclusion"]["cutoff"] = 17210
assert not review_calculus(question, evidence, root=root).objective_met

original = read("companions/solver/examples/composition/strip_transfer.json")
example = read("companions/mcp/src/encabulator_mcp/reviews.json")["strip_transfer"]
checked = review_composition(original, example["arguments"]["proof"], root=root)
assert checked.method == "strip_transfer_v1" and checked.objective_met
```

A successful call returns a `SolverReview` with request and proof hashes, scope, method, conclusion, formal status and objective result. Invalid evidence raises an exception. A valid proof can miss the objective. Read the assessment and retain every conditional obligation. Where a composition needs a formal child, supply `lean=path_to_pinned_lean`. Only the root's own proof can set its formal flag. Solver evidence and closed proof-v1 certificates use separate protocols.
