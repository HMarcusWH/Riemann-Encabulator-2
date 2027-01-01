# Encabulator Rust proof verifier

**Rust 2.0.0-alpha.15** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.15](https://crates.io/crates/riemann-encabulator-2-proof-verifier/2.0.0-alpha.15) and its [API reference](https://docs.rs/riemann-encabulator-2-proof-verifier/2.0.0-alpha.15/encabulator_proof_verifier/).

Check a portable proof against a goal you kept independently. The Rust library and offline command replay each step of the `riemann-encabulator/proof-v1` certificate with exact rational arithmetic. The caller chooses which rules and resource limits to accept.

| What you need | Start here |
| --- | --- |
| A closed proof against an exact goal | [Construct and replay the example](#build-from-source-and-replay-the-example) |
| A result that depends on stated assumptions | [Supply a sequent and check the assumptions used](CONDITIONAL.md) |
| A finite positive-real filter optimum | [Authorize the optimum rule](RULES.md#positive-real-filter-optimum) |
| Lower and upper bounds on a filter optimum | [Use the separate interval rule](RULES.md#positive-real-filter-bounds) |
| A closed linear certificate with more than 24 variables | [Authorize policy version 2](RULES.md#linear-policy-version-2), up to 1,024 variables |
| An opt-in sparse linear proof | [Replay the source-build pilot](SPARSE.md) |
| The same proof in a WASI runtime | [Replay through WebAssembly](#replay-through-webassembly) |

The two filter conclusions require explicit policies. Keep the original problem and form the expected goal before reading the proof. A successful inspection alone does not establish that the proof matches that goal.

## Install the verifier

Build the verifier from this checkout in Bash. You can also [install the same version from crates.io](#reproduce-the-published-verifier).

```sh
cargo +1.100.1 install --locked --path companions/proof-verifier --root ./target/verifier
./target/verifier/bin/encabulator-proof-verifier policy
```

### Reproduce the published verifier

The alpha.15 lockfile pins `serde_json` to `1.0.157`. Install the binary separately to compare policies without replacing another executable on your path.

```sh
cargo +1.100.1 install --locked --version "=2.0.0-alpha.15" riemann-encabulator-2-proof-verifier --root ./target/alpha15
./target/alpha15/bin/encabulator-proof-verifier policy
./target/alpha15/bin/encabulator-proof-verifier optimum-policy
```

The alpha.8 binary lists 28 default rules. Alpha.9 added `negativeGramCoordinate`. Alpha.15 retains 29 default rules and 33 registry entries. Rebuild consumers and review the new source and registry pins before accepting this rule. An existing allowlist continues to exclude it. On the [collinear Gram example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/proof.json), the source verifier checked all three portable proofs in 37 work units each.

The `optimum-policy` command selects only the filter problem and exact optimum rules. Use `bounds-policy` for a certified interval. Use `linear-policy` for closed linear certificates with up to 1,024 variables ([policy version 2](RULES.md#linear-policy-version-2)).

For a sibling application, add `riemann-encabulator-2-proof-verifier = { path = "../Riemann-Encabulator-2/companions/proof-verifier" }` under `[dependencies]`. For a registry build, use `riemann-encabulator-2-proof-verifier = "=2.0.0-alpha.15"` under `[dependencies]`. The import is `encabulator_proof_verifier`. Check the [verifier identity](#identify-the-executable-used-for-replay) before updating any caller-owned `verifierSourceSha256` or registry pin.

## Build from source and replay the example

From the repository root, use Bash, Node.js 22+ and the pinned Rust toolchain. Build the verifier and check the bundled affine example. The example goal describes the unique minimizer `(1, 2)` with objective `-9/2` and is supplied separately from the proof.

```sh
target_dir=${CARGO_TARGET_DIR:-companions/proof-verifier/target}
cargo build --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$target_dir"
bin="$target_dir/debug/encabulator-proof-verifier"
if [ -f "$bin.exe" ]; then bin="$bin.exe"; fi
work=$(mktemp -d)
runtime=companions/proof-runtime
node "$runtime/cli.mjs" plan affine-quadratic "$runtime/examples/affine-quadratic.input.json" > "$work/proof.json"
node --input-type=module - "$runtime/examples/affine-quadratic.goal.json" > "$work/goal.json" <<'JS'
import { readFileSync } from 'node:fs';
import { encodeCanonicalGoal } from './companions/proof-runtime/admission.mjs';
process.stdout.write(encodeCanonicalGoal(JSON.parse(readFileSync(process.argv[2], 'utf8'))));
JS
"$bin" policy > "$work/policy.json"
"$bin" verify "$work/proof.json" "$work/goal.json" "$work/policy.json"
```

This command returns an established receipt and exits zero only after exact goal
matching. A nonzero exit reports invalid input, a rejected claim, an unsupported
format or rule, a resource limit, or a CLI error. The `verify` library entry point
accepts immutable UTF-8 byte slices and returns the same typed result.

The separate [conditional proof interface](CONDITIONAL.md) checks a caller-supplied
sequent, replays closed subproofs and reports the exact hypotheses used to
derive a spectral bound or positive-definiteness result.

### Inspect a portable proof

```sh
"$bin" inspect "$work/proof.json" "$work/policy.json"
```

The `inspect` command and Rust `inspect(proof, policy)` function return the
declared statement, root ID, ordered rule names and premise IDs, and hashes of
the proof and policy. They check the canonical wire format, policy allowlist,
step bounds, premise types, root reachability and declared statement shape.
Witnesses are opaque during inspection, so a mathematically false proof can
return `inspected` (exit 0). Use `verify` with an independently supplied
goal to obtain an `established` receipt. Input and policy failures carry the
same typed errors as replay.

The closed rules cover affine constrained quadratic minima, signed Gram
negativity, positive definiteness by LDL and shifted factors, whole-complement
spectral lower bounds and linear-program certificates.
The verifier also checks original-coordinate inconsistency from a left-null
witness, univariate polynomial nonnegativity from an exact sum of squares,
a resonant singular Schur shell, and finite stopping covers and high paths.
See the [portable rule contracts](RULES.md) for the accepting conditions.
The policy specifies an
explicit rule allowlist and budgets for wire bytes, JSON depth and nodes, proof
steps, dimensions, rational input digits, intermediate component bits and
aggregate exact operations. Policies may lower the published limits. Established
receipts record an empty set of used assumptions and SHA-256 identities for the
proof, exact goal, policy, rule table and verifier sources with their lockfile.

Use an explicit policy with `wholeComplementBudgetShift` in `allowedRules` to replay the sharper whole-complement certificate. The rule checks both orthogonal bases, both rank claims and the two sufficient matrix inequalities against the original matrix and lower bound.

The [positive-real optimum](RULES.md#positive-real-filter-optimum) requires explicit
authorization. Use `optimum_policy()` in Rust or save the output of
`encabulator-proof-verifier optimum-policy` with the native or WASI CLI. This sets `allowedRules` to
`["positiveRealFilterOptimum", "positiveRealFilterProblem"]`. Retain the exact
problem bytes before search and independently form the goal from their SHA-256
and the value to check. Use the existing `verify` command with this policy,
a closed proof and that separate goal. Both filter policies require explicit selection.

For a [certified interval](RULES.md#positive-real-filter-bounds), run
`encabulator-proof-verifier bounds-policy` and save its output as the policy
file. This command works in the native and WASI interfaces. The Rust library
exposes `bounds_policy()`. Supply both endpoints and the original problem hash
in a separate goal, and pass all three files to `verify`. Equal endpoints
establish the exact minimum. Unequal endpoints establish only the stated
interval. The two policy choices share the problem rule. Neither permits the
other's conclusion rule. All three filter rules are excluded from conditional
replay.

The [refined filter panel](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/filter-consumers.json) matched across native Rust, WASI and the installed SDK on all 63 cases. Use the optimum policy for 39 packets and the bounds policy for 24, including one with equal endpoints. A [separate denominator audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/companions/discovery/strategy/RESEARCH-METHODS.md#can-the-23-intervals-close-in-the-portable-format) shows why raising the work budget alone cannot close the 23 strict intervals. Any rational minimum there would require at least 257 denominator digits. Filter values and endpoints are subject to the 256-digit input cap.

The native `batch` command processes up to 100 framed verify requests. Each request starts with byte `0` for a closed proof, `1` for a conditional proof or `2` for a sparse proof, followed by proof, goal or sequent, and policy frames in that order. Each frame has a four-byte big-endian size followed by up to 1 MiB of bytes. The response starts with the per-item exit code and a frame containing the same canonical JSON as one-shot replay. The Python SDK provides a context manager for the worker.

The decoder charges each JSON value before storing it. The root has depth zero,
each array or object counts as one value, and object keys count toward the byte
limit. Byte, depth and node limits apply separately to the proof and goal. The
policy itself is decoded under the built-in caps. The native and WASI commands
report `resource_limit` and identify the affected input when it exceeds a cap.
Computed negative-witness coordinates and objective or energy values in the
independent goal can exceed the literal digit cap. Each is still bounded by
the component bit limit and must match the value reconstructed by replay.

The standalone package uses a pinned allocation-based arithmetic profile. Online
dependency retrieval happens at build preparation. The verifier binary can then
replay completely offline. The project CI also constructs portable fixtures with
the Node planner and verifies them after extracting the Cargo package.

## Identify the executable used for replay

The three-host Rust workflow archives the exact checkout debug and extracted
release binaries in separate `checkout` and `staged` directories. The WASI
workflow archives the module and its `wasm.mjs` launcher. Each directory
contains an `artifact.json` report. The host hashes the files before replay
and rechecks the delivered bytes after the corpus passes. The report binds
those SHA-256 digests and byte lengths to the registry and source identities
observed during replay.

Use the report from the trusted workflow run for the chosen revision and host.
To check a local executable or module against that report, run from the project
checkout (supply the launcher for WASI):

```sh
node companions/proof-verifier/artifact.mjs artifact.json ./encabulator-proof-verifier
node companions/proof-verifier/artifact.mjs artifact.json ./encabulator-proof-verifier.wasm ./wasm.mjs
```

The proof receipt's `verifierSourceSha256` is the existing framed digest of
`Cargo.lock` and the Rust library, arithmetic, conditional replay, extension, positive-real filter, signed Gram decision, rule and wire sources. The executable digest additionally identifies the compiled CLI or
module bytes. The workflow at the chosen commit records the Rust toolchain,
target selection and build commands. A digest check relies on the provenance
of the supplied report.

## Replay through WebAssembly

Build the same checked verifier for Rust's `wasm32-wasip1` target. The supplied
launcher uses Node's WASI Preview 1 API to run the trusted build with a private
temporary directory containing only the three input files. Keep the same
policy work and arithmetic limits, and use the explicit Wasm memory ceiling.

```sh
rustup target add wasm32-wasip1
target_dir=${CARGO_TARGET_DIR:-companions/proof-verifier/target}
cargo fetch --locked --manifest-path companions/proof-verifier/Cargo.toml
CARGO_TARGET_WASM32_WASIP1_RUSTFLAGS='-C link-arg=--max-memory=67108864' \
  cargo build --release --offline --locked --target wasm32-wasip1 \
  --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$target_dir"
module="$target_dir/wasm32-wasip1/release/encabulator-proof-verifier.wasm"
node companions/proof-verifier/wasm.mjs "$module" verify "$work/proof.json" "$work/goal.json" "$work/policy.json"
node companions/proof-verifier/wasm.mjs "$module" inspect "$work/proof.json" "$work/policy.json"
node companions/proof-verifier/wasm.mjs "$module" linear-policy
```

`linear-policy` prints the same version 2 policy bytes as the native command; see [Linear policy version 2](RULES.md#linear-policy-version-2).

For conditional spectral proofs, authorize the complete typed assumptions and pass the caller's sequent separately. Run the native example in the [conditional proof guide](CONDITIONAL.md) in this shell to create `conditional_work` and its `policy.json`. The same inputs replay in WASI.

```sh
node companions/proof-verifier/wasm.mjs "$module" verify-conditional \
  companions/proof-verifier/examples/conditional-proof.json \
  companions/proof-verifier/examples/conditional-goal.json "$conditional_work/policy.json"
```

A successful `verify-conditional` exits zero and returns a
`riemann-encabulator/conditional-receipt-v1`. Its status is `conditional`
when the derivation uses hypotheses and `established` when it uses none.
The receipt identifies each used assumption, the exact conclusion, and the
proof, sequent, policy, verifier source and rule registry. Verifier rejection
exits 1. Launcher or file errors exit 2. Each staged document has a 1 MiB cap.

The WASI workflow compares native and WebAssembly receipts byte for byte for
the shipped proof, an unused assumption and embedded closed replay. It also
compares rejections for altered goals, missing authorization and a zero lower
bound at the strict positivity step. Oversized files produce matching typed
errors for each input role. The workflow saves the case results and binary
digests in `conditional-wasi-parity.json`.

### Repeated WebAssembly checks

For one verification, use the commands above. When importing `runWasiVerifier` from `wasm.mjs`, await its numeric exit status and handle rejected promises separately. On Node.js 22 the launcher starts one child process per call. This prevents a host crash observed during repeated WASI starts on 22.24.0 and adds process startup time. Node.js 24 reuses the compiled module in the calling process with fresh WASI state for every request. Both paths use the same Rust module.

The [Zeta-23 batch regression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md#compare-webassembly-receipts) compares the native and WebAssembly receipts for 88 exact optimization problems. It also checks changed claims, a missing input and an oversized goal.
