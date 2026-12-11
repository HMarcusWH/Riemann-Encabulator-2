# Inherited build and regression checks

The integrated build retains the previously delivered discovery and strategy candidate. The following results apply to that source and its Rust, Node and Python dependencies. The analytical extensions have separate coverage.

The original Strategy source archive SHA-256 was 4908f6ea01784c6ae17971deaf8c7cfa150a12f0a84a9ec27fec78bd3d5474b9. All 1,110 manifest entries matched their digests and the corresponding staged files. The separate Strategy evaluator archive SHA-256 was f49812e6c0bde4c24c18ec4ed85cf0268597746f0e7d07ffda2c3154709f4593. All 402 entries matched its manifest. The evaluator's original target commitment passed. Its historical 51 automatic cases were rechecked against the original independent oracle, original checker and altered-witness controls. Elapsed times in replay.txt were stored in that earlier experiment. They describe the earlier run.

The Rust build used 1.85.1 on Windows x86-64 GNU with locked dependencies and offline compilation. The initial local cache lacked autocfg 1.5.0 and num-integer 0.1.46 for the arbitrary-precision profile. Both exact official archives were obtained and checked against the profile lock. The verifier's 26 locked dependencies were separately checked. The pinned serde family has a known registry withdrawal warning from the earlier package rehearsal. Fresh registry resolution remains a release consideration. No new release or hosted qualification is claimed.

## Repeat from the source root

Use Python 3.12, Node 22+ and Rust 1.85.1. Install the exact locked dependencies in advance with Cargo fetch for each manifest if needed, then run the checks below. The first test run used CARGO_PROFILE_TEST_DEBUG=0. The native release builds used CARGO_PROFILE_RELEASE_STRIP=symbols and remapped the build and compiler path prefixes to build and rust. Command paths below use the default Cargo target locations, while the recorded builds used separate scratch target directories.

~~~text
cargo test --locked --offline
cargo test --locked --offline --manifest-path profiles/arbitrary-precision/Cargo.toml
cargo test --locked --offline --manifest-path profiles/exact-complex/Cargo.toml
cargo test --locked --offline --manifest-path profiles/finite-combinatorics/Cargo.toml
cargo test --locked --offline --manifest-path profiles/integer-lattice/Cargo.toml
cargo test --locked --offline --manifest-path profiles/multivariate/Cargo.toml
cargo test --locked --offline --manifest-path profiles/validated-real/Cargo.toml
cargo build --release --locked --offline --manifest-path companions/proof-verifier/Cargo.toml
cargo test --release --locked --offline --manifest-path companions/proof-verifier/Cargo.toml
cargo build --release --locked --offline --manifest-path companions/discovery/native/Cargo.toml
cargo test --release --locked --offline --manifest-path companions/discovery/native/Cargo.toml
node verification/check_rust_proof_verifier.mjs PATH_TO_VERIFIER
python -B verification/test_check_conditional_proof.py --native PATH_TO_VERIFIER
node --test companions/proof-verifier/artifact.test.mjs
python -B companions/discovery/strategy/rust-evidence/replay_companion.py . companions/discovery PATH_TO_VERIFIER NEW_DIRECTORY
~~~

Use node --test from companions/proof-runtime. Then change to companions/discovery and set ENCABULATOR_SPECTRAL_PYTHON to the full path of the Python interpreter to enable the Python comparison. Import the strategy tests by their qualified package names to resolve the relative imports.

~~~text
node --test spectral.test.mjs
python -B -m unittest test_integration test_verify
python -B -m unittest strategy.test_strategy strategy.test_blocks strategy.test_poly strategy.test_displacement strategy.test_product
python -B strategy/formal/replay.py audit
python -B strategy/formal/coefficient_replay.py audit
~~~

The last two commands check the archived Lean evidence for ten earlier theorems. Fresh compilation instructions accompany those formal sources. The native verifier handles the stock proof-v1 and conditional formats. The discovery executable solves bounded rational linear systems. The independent Python checkers remain necessary for the distinct companion certificates.

## Results by component

| Component | Result |
|---|---|
| Rust core including doctests | 362 passed |
| Optional Rust packages | 93 passed across all six packages |
| Native verifier and helper | 6 and 4 passed respectively |
| Node proof runtime, native artifact checks and spectral companion | 217, 2 and 10 passed respectively |
| Python discovery and strategy | 18 and 45 passed respectively, including the nonlinear product suite |
| Standalone signed-Gram and shifted-factor Python tests | 13 passed in normal mode and again in optimized mode on earlier generated fixtures |
| Rust verifier replay | 25 portable proofs established and 19 controls rejected. Independent Fraction replay agreed on 38 examples in each of the two Python modes |
| Native conditional integration | 7 passed |
| Original spectral matrix lower bound | Accepted for the original bound and rejected for the substituted goal |

The earlier strategy evaluator and its problem labels remain in the separately delivered evaluator package. A fresh regression ran the actual candidate's solver on all 51 previous problems. The checker accepted the 51 original conclusions, agreed with the earlier independent oracle and rejected 51 altered certificates. These cases are now regression data. The receipt is in regression.json. To repeat from this folder, run the following command with the source root and the extracted Strategy-Evaluator folder.

~~~text
python -B regress.py SOURCE_ROOT STRATEGY_EVALUATOR
~~~

Use the evaluator's README for reconstruction of the original evaluation, and keep the original references separate from new discovery trials.
