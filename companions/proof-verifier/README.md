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

The closed rules cover affine constrained quadratic minima, signed Gram
negativity, positive definiteness by LDL and shifted factors, whole-complement
spectral lower bounds and linear-program certificates. The policy specifies an
explicit rule allowlist and budgets for wire bytes, JSON depth and nodes, proof
steps, dimensions, rational input digits, intermediate component bits and
aggregate exact operations. Policies may lower the published limits. Established
receipts record an empty set of used assumptions and SHA-256 identities for the
proof, exact goal, policy, rule table and verifier sources with their lockfile.

The standalone package uses a pinned allocation-based arithmetic profile. Online
dependency retrieval happens at build preparation. The verifier binary can then
replay completely offline. The project CI also constructs portable fixtures with
the Node planner and verifies them after extracting the Cargo package.
