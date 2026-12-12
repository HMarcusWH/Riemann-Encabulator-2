# Build the core and replay an exact proof

This walkthrough starts from a clean Git checkout, runs an exact Rust calculation, then constructs a portable proof and checks it against a separately supplied goal. The final section describes what an independent reviewer needs to qualify that revision for release.

## 1. Check out the candidate and build the core

Use Git, rustup and a working host linker. Run the commands in Bash, including Git Bash on Windows, and keep the same shell through step 3. The core build needs only Rust. For the proof and package steps, use Node.js 22 and Python 3.12 with pip and venv, as in the hosted tests. On systems where that interpreter is named `python`, substitute it for `python3`. Toolchain installation, cloning the repository, and fetching the locked Rust dependencies and Python build tools require network access.

For **alpha.2**, select the [candidate checkout](GETTING_STARTED.md#install-from-a-local-checkout) and follow the [integrated build](../INTEGRATED-BUILD.md) and [crate rehearsal](RUST_CRATE_PREPARATION.md). The commands below default to the exact historical candidate from the 3 December 2026 three-host rehearsal. To evaluate another revision, set `CANDIDATE_COMMIT` to its full commit hash before running the block. The commit and tree printed by Git identify the source being tested. [Rehearsal results](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199)

```sh
set -e
CANDIDATE_COMMIT=${CANDIDATE_COMMIT:-cce9526816dc9e84fabfca98d345925a9939372e}
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git checkout --detach "$CANDIDATE_COMMIT"
test "$(git rev-parse HEAD)" = "$CANDIDATE_COMMIT"
git rev-parse HEAD 'HEAD^{tree}'
rustup toolchain install 1.85.1 --profile minimal
cargo +1.85.1 build --lib --offline --locked
cargo +1.85.1 run --offline --locked --example rational_arithmetic
```

The last command prints `1/2 + 1/3 = 5/6`. The example also checks that division by zero returns `Error::InvalidDomain`. The root crate is allocation-free, `no_std` and has no external dependencies. The dependency entry below reproduces the pinned historical rehearsal at `cce95268`, whose root package was named `riemann-encabulator`. For a checkout of the renamed release candidate or a crates.io installation, use the [release package instructions](GETTING_STARTED.md). For the historical checkout and a new application in a sibling directory, add the following entry to the existing `[dependencies]` table in its `Cargo.toml`. From the application directory, generate the lockfile with `cargo +1.85.1 generate-lockfile --offline`, then build with `cargo +1.85.1 build --offline --locked`. The public Rust import is `riemann_encabulator`. [Getting started](GETTING_STARTED.md)

```toml
riemann-encabulator = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.1" }
```

### Current source checkout

For the current alpha.2 candidate in the same sibling layout, use the renamed package entry. The Rust import stays `riemann_encabulator`. Generate and use the consumer lockfile with the same offline Cargo commands.

```toml
riemann-encabulator-2 = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.2" }
```

## 2. Construct and independently replay a proof

Run these commands from the repository root in the same shell. The worked problem minimizes a quadratic on an affine space. Its independently written example goal specifies the unique point `(1, 2)` and objective `-9/2`. For another problem, obtain the expected proposition and replay policy from the caller or reviewer before taking a proof from a producer. Use exact rational strings for the mathematical data.

```sh
work=$(mktemp -d)
runtime=companions/proof-runtime
manifest=companions/proof-verifier/Cargo.toml
cargo +1.85.1 fetch --locked --manifest-path "$manifest"
cargo +1.85.1 build --release --locked --offline --manifest-path "$manifest" --target-dir "$work/verifier-target"
bin="$work/verifier-target/release/encabulator-proof-verifier"
if [ -f "$bin.exe" ]; then bin="$bin.exe"; fi
```

The packaged-verifier smoke test runs the complete example with a binary of your choice. It writes its proof, canonical targets, policy, inspection, Rust acceptance and rejection, and both Python replay results to a fresh directory. It requires both implementations to reject the same false target with value `-4`. The package workflow runs this command's underlying example on the binary built from the extracted archive on every supported host.

```sh
python3 -B verification/replay_rust_proof_verifier.py --guide-smoke "$bin" --out "$work/example"
```

To run the individual operations, start with the verifier's policy and the independently supplied example goal. The example uses the default rule allowlist and budgets. Read the policy before adopting it. Then run the planner on the **problem input**.

```sh
"$bin" policy > "$work/policy.json"
node --input-type=module - "$work" <<'JS'
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { encodeCanonicalGoal } from './companions/proof-runtime/admission.mjs';
const expected = JSON.parse(readFileSync(
  'companions/proof-runtime/examples/affine-quadratic.goal.json', 'utf8'));
writeFileSync(join(process.argv[2], 'goal.json'), encodeCanonicalGoal(expected));
JS
node "$runtime/cli.mjs" plan affine-quadratic \
  "$runtime/examples/affine-quadratic.input.json" > "$work/proof.json"
"$bin" inspect "$work/proof.json" "$work/policy.json" > "$work/inspection.json"
"$bin" verify "$work/proof.json" "$work/goal.json" "$work/policy.json" > "$work/receipt.json"
python3 -B verification/check_proof_v1.py "$work/proof.json" "$work/goal.json" > "$work/python-goal.json"
python3 -B -O verification/check_proof_v1.py "$work/proof.json" "$work/goal.json" > "$work/python-optimized-goal.json"
cmp "$work/goal.json" "$work/python-goal.json"
cmp "$work/goal.json" "$work/python-optimized-goal.json"
```

Inspection reports the rule graph. Successful Rust verification exits zero and writes an `established` receipt containing the checked statement and identities for the proof, goal, policy, registry and verifier sources. The separately implemented Python checker recomputes the mathematical conclusion with `Fraction` and writes canonical goal bytes. Both `cmp` commands should exit zero with no output. Keep the three inputs with the receipt so another operator can replay the result. For an executable obtained from CI, check its bytes against the corresponding trusted host's `artifact.json`. [Verifier and artifact checks](../companions/proof-verifier/README.md)

The Rust CLI returns exit 1 for a typed verification failure. Its JSON status distinguishes `invalid_input`, `rejected`, `unsupported` and `resource_limit`. An invocation or file error returns exit 2. A failed search can leave an open obligation. Only a successful `verify` establishes this goal under the supplied policy. [Rule contracts](../companions/proof-verifier/RULES.md) · [Typed machine interface](../companions/proof-runtime/MACHINE.md)

## 3. Test the checkout and extracted packages

For a caller-authored proposition, use the [typed expression and target builder](../companions/proof-runtime/domains/typed-target.md) to create the canonical bytes and inspect the formula before submitting a proof. For a conclusion that depends on a hypothesis, follow the [conditional spectral example](../companions/proof-verifier/CONDITIONAL.md). That example binds two lower bounds to the caller's policy and returns their indices and propositions in the receipt. An application consuming that receipt must satisfy both hypotheses to use the resulting positivity claim unconditionally.

```sh
cargo +1.85.1 test --offline --locked --all-targets
cargo +1.85.1 test --release --offline --locked --all-targets
cargo +1.85.1 test --offline --locked --doc
(cd companions/proof-runtime && node --test)
python3 -B verification/replay_python_wheel.py prepare --wheelhouse "$work/sdk-build-tools"
ENCABULATOR_VERIFIER_EVIDENCE="$work/native" python3 -B verification/replay_rust_proof_verifier.py \
  --wheelhouse "$work/sdk-build-tools"
```

The preparation command fetches the three hash-pinned Python build tools. The final replay runs offline. It builds and tests the checkout verifier, packages it, extracts the Cargo archive, and builds that copy in release mode. It builds the SDK wheel in a separate environment, installs the wheel into a fresh consumer environment, verifies the import location, runs the SDK unit suite, and checks an established closed proof, four closed failure outcomes and conditional spectral receipts against the extracted verifier. It saves the executables under `$work/native/checkout` and `$work/native/staged`, and the tested wheel and its SHA-256 report under `$work/native/python-sdk`. The hosted workflow exercises Python 3.12 consumers on Linux, Windows and macOS and a second Python 3.10 consumer on Linux. Each successful host report lists its actual interpreter versions in `consumerPythons`. On Linux the verifier also compares direct, manual, planner and pinned-provider routes. [Native and Python package replay](../.github/workflows/proof-verifier.yml) · [Comparison fixtures and expected outcomes](../verification/PROOF_CONSTRUCTION_COMPARISON.md)

### Replay the alpha.2 documentation on Linux

In the current 2.x checkout, use Node.js 22 with npm. Run the first command before compiling Rust to catch broken imports and incorrect results. After generating `$work/native` above, run the second command to exercise the verifier README, the packed runtime, the documented proof and the installed SDK together. It uses the wheel and staged executable from the same delivery. Both commands work offline with the locked Rust dependencies already fetched.

```sh
python3 -B verification/replay_documentation_examples.py --runtime
CARGO_NET_OFFLINE=true python3 -B verification/replay_documentation_examples.py --native-delivery "$work/native"
```

### Install and verify the delivered wheel

The wheel is built from the archived source distribution. Both archives include the original repository `LICENSE` and `NOTICE`. The package check compares those notices and all four SDK modules with their repository bytes. To try the delivered wheel from outside the checkout, use the local replay's `$work/native` directory as below. For a hosted delivery, set `delivery` to the absolute path of the extracted artifact for the chosen revision and host. Obtain its `replay.json` and `staged/artifact.json` from that trusted run. The installed SDK supports Python 3.10 and later.

```sh
delivery=${delivery:-"$work/native"}
staged="$delivery/staged/encabulator-proof-verifier"
if [ -f "$staged.exe" ]; then staged="$staged.exe"; fi
node companions/proof-verifier/artifact.mjs "$delivery/staged/artifact.json" "$staged"
if [ ! -x "$staged" ]; then chmod u+x "$staged"; fi
python3 -m venv "$work/consumer"
consumer="$work/consumer/bin/python"
if [ -f "$work/consumer/Scripts/python.exe" ]; then consumer="$work/consumer/Scripts/python.exe"; fi
(
  cd "$work"
  "$consumer" -I - "$delivery/python-sdk" "$staged" <<'PY'
import hashlib, json, subprocess, sys
from pathlib import Path

directory, binary = map(Path, sys.argv[1:])
report = json.loads((directory / 'replay.json').read_bytes())
wheel = directory / report['wheel']
for path, field in ((wheel, 'wheelSha256'), (binary, 'nativeVerifierSha256')):
    if hashlib.sha256(path.read_bytes()).hexdigest() != report[field]:
        raise SystemExit(f'SHA-256 mismatch for {path.name}')
subprocess.run([sys.executable, "-I", "-m", "pip", "install",
                "--no-index", "--no-deps", str(wheel)], check=True)
PY
  "$consumer" -I - "$staged" <<'PY'
import sys
from pathlib import Path
from encabulator_proof import ProofVerifier, VerificationStatus

example = Path('example')
verifier = ProofVerifier(Path(sys.argv[1]))
proof = (example / 'proof.json').read_bytes()
policy = (example / 'policy.json').read_bytes()
for name, expected in [('goal', VerificationStatus.ESTABLISHED),
                       ('wrong-goal', VerificationStatus.REJECTED)]:
    result = verifier.verify(proof, goal=(example / f'{name}.json').read_bytes(), policy=policy)
    if result.status is not expected:
        raise SystemExit(f'{name} returned {result.status.value}')
    print(f'{name}: {result.status.value}')
PY
)
```

The installed SDK prints `goal: established` and `wrong-goal: rejected` after pip completes. The subshell returns to the checkout for the remaining commands. [SDK verification example](../companions/python-sdk/README.md)

| Optional route | How to run it | What to keep |
| --- | --- | --- |
| Rust profiles and analytical scalar checker | Install 1.85.0, add `thumbv7em-none-eabi` to 1.85.1, fetch the arbitrary-precision and proof-verifier manifests' locked dependencies, then run `python3 -B verification/replay_profile_packages.py --out "$work/profiles"`. [Exact setup](OPTIONAL_PROFILE_PACKAGES.md) | Nine candidate archives, the external consumer lockfile and `replay.json`. |
| Python SDK | Install the delivered wheel into the fresh environment above and supply the staged native executable. [SDK example](../companions/python-sdk/README.md) | The wheel, its report, exact input bytes and result. The SDK invokes Rust. The Python checker in step 2 supplies a separate arithmetic implementation. |
| WebAssembly | Build the verifier for `wasm32-wasip1` with the documented 64 MiB link-time cap. Run `wasm.mjs` with the module followed by the same `verify proof goal policy` arguments. [Build and launch](../companions/proof-verifier/README.md#replay-through-webassembly) | The module and launcher identities, the policy, and the result for the same goal. |
| Lean | Follow the source and compiler pins from the candidate's kernel workflow. It retrieves the required source closure, rebuilds the generated instances and checks their expected types and recorded receipts. [Kernel workflow](../.github/workflows/lean-kernel.yml) · [Evidence registry](LEAN_CHECKS.md) | The exact source identities, independent targets and kernel receipts. The registry distinguishes source audit, instance replay and soundness of a named executable checker. |

## 4. Determine what qualifies for release

The 2.0.0-alpha.1 bounded-core proposal names its inherited scope and each selected additive fragment. Optional packages, proof tools and additional v1.9 mathematical operations have their own acceptance boundaries. For example, a test of a finite rational matrix establishes the stated property of that matrix. A claim that it represents a named analytic source also needs the source identity and mathematical specialization. Use the scope and evidence recorded for the precise operation and revision. [Production selection](../verification/epochs/production-selection.json) · [Expansion status](EXPANSION_BUILD_STATUS.md) · [Research extraction map](RESEARCH_EXTRACTION_MAP.md)

For a reviewer working in a separate repository or clean checkout, assemble the following packet.

1. **Fix the identities.** Supply the repository URL, candidate commit and tree, pinned predecessor, selected fragments, package identities, protected verifier revision and proposed scope digest. List each optional profile included in the decision and the deferred ones. Keep approved goals, policy, scope expectations and their digests under reviewer control.
2. **Inspect the scope and source.** Run `production_review.py inspect` from the trusted verifier checkout against the candidate and predecessor. Supply the pinned research checkout(s) for source blob comparison. Record the disposition of each statement, its premises and specialization, resource limits, positive and negative controls, and package/licensing evidence. Resolve unidentified sources and missing or mismatched evidence before admission. [Review command and input format](../verification/epochs/README.md#independent-review-inputs-and-local-report-replay)
3. **Authenticate the expectation and qualify the exact tree.** The reviewer supplies the approval through a separately controlled channel. Dispatch the production qualification workflow on the protected verifier ref with the candidate, predecessor, approval repository and commit, and authenticated digest. Capture the workflow run ID and attempt. The three host jobs produce their reports and the final job reconciles them. [Workflow and required inputs](../.github/workflows/production-qualification.yml)
4. **Reproduce the evidence.** Use the trusted `production_hosted.py verify` command with read-only Actions access. It checks the three host archives and final archive from that attempt against provider digests and independently reconstructs the report. Record the commit and tree, exact membership, package hashes, and any unresolved discrepancy. A P24 rehearsal supplies technical evidence for the proposed scope. [Rehearsal and production replay](../verification/epochs/README.md#hosted-production-qualification-v1)
5. **Record the decision.** E6 covers independent reproduction and the reviewer's findings for the exact proposed tree. The owner records the release decision and scope. Check the [GitHub prerelease](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases) for the public package checks and the source commit to which they apply. [Release status](RELEASE_STATUS.md)
