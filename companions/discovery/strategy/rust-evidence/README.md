# Standalone proof verifier qualification

The optional verifier at Encabulator 2.0 baseline [488b503](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa) builds and replays offline after installing its exact locked dependency archives. This check preserved the verifier code, rule table, policies, and lockfile. It did not qualify the new strategy certificate formats. Their independent checkers remain the admission boundary.

## What changed

The earlier empty local Cargo cache failed first on num-rational. A fresh locked Cargo fetch populated its crates.io index and then Windows Schannel failed to reach the certificate revocation server for the first static archive. Python's standard HTTPS client fetched the same official registry archives with default certificate validation. Each of the 26 archives matched its Cargo.lock SHA-256 before it entered an isolated cache. Cargo then built and tested offline with the untouched lock. No TLS configuration was changed.

The audit at locked-dependencies.json records source URLs, sizes and checksums. The existing pinned serde, serde_core and serde_derive 1.0.229 releases were reported as yanked by Cargo packaging. The exact locked build succeeded. Assess the pins separately before publishing, since a locked local replay and fresh package dependency resolution are distinct checks.

## Results

| Gate | Result |
|---|---|
| Core Rust tests and doc tests | 362 passed |
| Standalone Rust verifier unit tests | 6 passed |
| Checkout debug binary | 25 portable proofs established, 19 controls rejected |
| Release binary from extracted Cargo package | 25 portable proofs established, 19 controls rejected |
| Independent Fraction replay per native binary | 38 cases matched in both ordinary and optimized modes |
| Standalone Rust conditional replay cross-check | 7 Python test cases passed with the native binary |
| Baseline Node proof-runtime tests | 217 passed |
| Native artifact evidence tests | 2 passed |
| Python independent closed-proof tests | 13 passed in each of two interpreter modes |
| Discovery companion spectral proof | Native replay established the original target and rejected a different bound |

This is local evidence from Windows x86_64 GNU Rust 1.85.1. Binary identities at logs/checkout-artifact.json and logs/staged-artifact.json describe the tested binaries. Binaries and downloaded crates are intentionally absent from the source delivery. The hashes identify what was replayed on this host. They are not a guarantee of byte-identical builds across paths, toolchains or hosts.

## Reproduce

Use the pinned baseline, Rust 1.85.1, a compatible linker, Node.js 22 or newer and Python 3.12 for the archive commands. Set CARGO_HOME to a fresh writable directory. From the baseline root run the normal preparation and tests.

~~~sh
cargo fetch --locked --manifest-path companions/proof-verifier/Cargo.toml
cargo test --locked --offline --manifest-path Cargo.toml
cargo test --locked --offline --manifest-path companions/proof-verifier/Cargo.toml
cargo build --locked --offline --manifest-path companions/proof-verifier/Cargo.toml
~~~

If fetching fills the crates.io index but fails on static archives, the separately supplied fetch_locked.py can fill an isolated cache on a host that can reach the official registry. It expects Python 3.11 or newer and an existing sparse crates.io index produced by Cargo. It verifies already cached files before use.

~~~sh
python -B DISCOVERY_RUST_EVIDENCE/fetch_locked.py companions/proof-verifier/Cargo.lock "$CARGO_HOME"
~~~

Run the stock replay scripts against a built verifier. On Windows add the .exe suffix. Ensure the real Python interpreter is on PATH because the Node test calls it by name.

~~~sh
node verification/check_rust_proof_verifier.mjs PATH_TO_VERIFIER
python -B verification/test_check_conditional_proof.py --native PATH_TO_VERIFIER
node --test companions/proof-verifier/artifact.test.mjs
~~~

Package verification used cargo package --locked --offline --allow-dirty --no-verify with the proof-verifier manifest. The command emitted an archive but did not run Cargo's own build check. We then extracted that exact archive into a separate directory, checked the Rust source bytes, original manifest and lockfile against the checkout, and built it with cargo build --release --locked --offline before running replay. Neither run installed or published a crate.

The companion integration test builds its own expected matrix lower-bound goal directly from the original three-dimensional example.

~~~sh
python -B DISCOVERY_RUST_EVIDENCE/replay_companion.py BASELINE_ROOT DISCOVERY_COMPANION PATH_TO_VERIFIER FRESH_OUTPUT_DIRECTORY
~~~

The original failure, fetch failure, package warnings and successful replays are preserved under logs. Workspace prefixes have been redacted from textual logs. The signed-gram and shifted-factor examples used in the Python tests were generated with the stock planner and compared to their separately supplied baseline goals.
