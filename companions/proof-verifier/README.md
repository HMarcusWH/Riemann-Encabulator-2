# Encabulator Rust proof verifier

The opt-in Rust library and offline command verify `riemann-encabulator/proof-v1`
certificates against a separately supplied canonical goal and closed policy. The
verifier replays the finite dependency DAG using checked exact rationals. The
default Encabulator Rust core retains its allocation-free dependency profile.

```sh
cargo build --locked --manifest-path companions/proof-verifier/Cargo.toml
bin=companions/proof-verifier/target/debug/encabulator-proof-verifier
"$bin" policy > policy.json
"$bin" verify proof.json goal.json policy.json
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
"$bin" inspect proof.json policy.json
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
`Cargo.lock` and the Rust library, arithmetic, extension, signed Gram decision, rule and wire
sources. The executable digest additionally identifies the compiled CLI or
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
CARGO_TARGET_WASM32_WASIP1_RUSTFLAGS='-C link-arg=--max-memory=67108864' \
  cargo build --release --offline --locked --target wasm32-wasip1 \
  --manifest-path companions/proof-verifier/Cargo.toml
module=companions/proof-verifier/target/wasm32-wasip1/release/encabulator-proof-verifier.wasm
node companions/proof-verifier/wasm.mjs "$module" verify proof.json goal.json policy.json
node companions/proof-verifier/wasm.mjs "$module" inspect proof.json policy.json
```

For conditional spectral proofs, create a policy template, authorize the complete
typed assumptions in that template, and pass the caller's sequent separately.
The [conditional proof guide](CONDITIONAL.md) gives the exact policy for the
shipped example and defines its five rules.

```sh
node companions/proof-verifier/wasm.mjs "$module" conditional-policy > base-policy.json
# Save the authorized example policy from CONDITIONAL.md as policy.json.
node companions/proof-verifier/wasm.mjs "$module" verify-conditional \
  companions/proof-verifier/examples/conditional-proof.json \
  companions/proof-verifier/examples/conditional-goal.json policy.json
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
