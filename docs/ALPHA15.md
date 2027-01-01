# Alpha 15 · Replaying a checked result

Use one revision for the source, the installed clients and the verifier. Save the original request, budgets and proof alongside its reviewer. The [published Alpha 14 artifacts](RELEASE_STATUS.md#alpha14-release-evidence) remain available for reproducing an earlier run.

[Build from source](#select-the-source) · [Component versions](#compatible-components) · [Input limits](#check-the-input-limits) · [Release checks](ALPHA15_RELEASE_CHECKLIST.md)

## Post-release corrections

This candidate includes the fixes reviewed after Alpha 14. Run a fresh check when moving a case to the new verifier. An earlier verdict describes the original input and software.

| Area | How to use the corrected behavior |
|---|---|
| [Homological replay](SOLVER_HOMOLOGICAL.md#input-conventions) | Supply the request's coefficient width on replay. A 65-bit value fails a 64-bit budget. The guide now covers all 19 examples and the bounded arity and degree combinations. |
| [Sparse matrices](../qa/integration/linear-grammar/README.md) | Use an array for entries, including an empty array for a zero matrix. |
| [Chain grading](API.md#graded-complexes-in-the-current-checkout) | Shifting the least signed 32-bit chain degree by −1 yields the greatest signed 32-bit cochain degree. |
| [Signed atoms and Pick forms](guide/13-weighted-finite-forms.md) | Recheck canceling masses and reversed samples with the overflow fallbacks. Exact capacity failures remain possible. |
| [Blind kernels](API.md#when-a-finite-observation-kernel-persists) | A short horizon leaves the dimension test inconclusive. Equal consecutive nullities give an exact check. |
| [Laurent coefficients](guide/laurent-prefixes.md#bound-a-local-coefficient-from-circle-data) | Establish holomorphy throughout the punctured region up to and including the contour. |
| [Spectral gaps](guide/signed-spectral-abel.md) | Validate the supplied atoms and justify coverage separately when using a larger spectrum. |

To exercise the corrections on Linux, start in a clean checkout with Python 3.12 and the pinned Rust toolchain. The [scope procedure](../verification/epochs/README.md#contract-summary-corrections-after-alpha-14) describes the generated registry corrections and review boundary.

```sh
cargo +1.100.1 test --locked --test graded_core --test x05 --test x15 --test x19 --test signed_spectral_abel --test test_exact_recovery
export CARGO_TARGET_DIR="$PWD/target/review"
cargo +1.100.1 build --locked --manifest-path companions/mcp/native/Cargo.toml --bin encabulator-linear --bin encabulator-solver
export ENCABULATOR_LINEAR="$CARGO_TARGET_DIR/debug/encabulator-linear"
python3 -IBS -m unittest discover -s verification -p test_linear_grammar.py
python3 -IBS companions/solver/tests/test_homological.py "$CARGO_TARGET_DIR/debug/encabulator-solver"
python3 -B verification/test_production_scope.py
```

## Replay the projective calculation

The result remains **B₈(81) = 5**. The [issue 84 proof](ISSUE-84.md) separates the 16,646-cycle census and lower bound from the conditional geometric implications. Use the [Alpha 14 worked example](ALPHA14.md#replay-the-projective-calculation) with the matching client. Run `python3 -IBS verification/check_projective.py --all` to check both fields and the length-ten witnesses.

## Verify the build

The [Linux procedure](ALPHA15_RELEASE_CHECKLIST.md#rebuild-the-linux-programs) compiles seven executables twice in different directories and compares the bytes. The [filter receipts](../qa/integration/filter/alpha15-receipts.json) bind three clients to the current proof verifier. The [production selection](../verification/epochs/README.md) retains 207 bounded contracts. Independent human E6 review remains pending.

## Select the source

Set `REVISION` to a reviewed commit SHA or, after publication, `v2.0.0-alpha.15`. Compare the selected commit and tree with the [release record](RELEASE_STATUS.md#alpha15-release-evidence). With an existing checkout at that revision, start at `git rev-parse`.

```sh
set -eu
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git fetch origin "$REVISION"
git checkout --detach FETCH_HEAD
git rev-parse HEAD 'HEAD^{tree}'
python3 -B verification/replay_profile_packages.py --check-manifest
```

Expect `Validated 12 release manifests and locks at 2.0.0-alpha.15`. To build the solver, linear tool and worker, install Rust 1.100.1 with rustup and a C linker. The first dependency fetch needs network access.

```sh
export CARGO_TARGET_DIR="$PWD/target"
manifest=companions/mcp/native/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path "$manifest"
cargo +1.100.1 build --locked --offline --release --manifest-path "$manifest"
export ENCABULATOR_NATIVE="$CARGO_TARGET_DIR/release/encabulator-mcp-native"
export ENCABULATOR_SOLVER="$CARGO_TARGET_DIR/release/encabulator-solver"
python3 -IBS verification/alpha13_compatibility.py --solver "$ENCABULATOR_SOLVER"
```

The [compatibility check](../verification/alpha13_compatibility.py) retains its original filename. It compares versions and four registry hashes against the [current manifest](../qa/calculus/versions.json). For an MCP client, [install the full profile](../companions/mcp/README.md#install-from-source).

## Compatible components

| Component | Version | How to use it |
| --- | --- | --- |
| [Twelve public crates](../verification/release-packages-alpha15.json) | `2.0.0-alpha.15` | Pin direct dependencies to `=2.0.0-alpha.15` and check the new lockfile. |
| [MCP](../companions/mcp/README.md) | `0.13.0` | Use the wheel or full Linux bundle from the same release. |
| [Native worker](../companions/mcp/native/Cargo.toml) | `0.6.1` | Build the private dispatcher and linear tool together. |
| [Solver](../companions/solver/README.md) | `0.3.1` | Replace the private solver alongside the worker. |
| [Python proof SDK](../companions/python-sdk/README.md) | `2.0.0a5` | Select a trusted installation to review evidence. |
| [Node proof runtime](../companions/proof-runtime/package.json) | `0.2.0` | Use the private module from this exact revision. |

Keep the old installation, original question, policy and proof bytes together for [Alpha 13 replay](ALPHA13.md#compatible-components). After a version or registry change, start from the original question. Resume an open case only under a matching installation with [permitted limit changes](SOLVER.md#resume-an-open-request).

## Check the input limits

| Request | Accepted input |
| --- | --- |
| [Filtered lifts and bounded targets](SOLVER_HOMOLOGICAL.md#spectral-pages-and-comparisons) | Up to 36 generators over `F_p` for a prime through 65,521, or 12 over `Q`. Use signed integer strings over the prime field. Pages range from 0 to 64. Start at most at 63 for an [adjacent-page comparison](COMPOSITION-PILOTS.md#contracts-and-boundaries). |
| [Based homology](SOLVER_HOMOLOGICAL.md#input-conventions) | Up to 24 generators. |
| [Explicit integral presentations](SOLVER_HOMOLOGICAL.md#k-theory-calculations) | Up to 128 generators and 48 relation columns with at most 32 active rows. Each all-zero row contributes one free summand. Presentations from vector spaces still allow 32 generators. |
| [Integral Schur compression](INTEGRAL-COMPRESSION.md#larger-finite-blocks-and-replay-work) | Up to 384 generators overall and 128 per degree. Sparse products retain the original work charges. |

For oversized homology or presentation inputs, `encabulator-solver solve` exits with code 2, writes a JSON error with numeric limits to stderr and creates no case directory. A valid request can still exhaust its work budget. Keep its `open` receipt and [resume the calculation](INTEGRAL-COMPRESSION.md#resume-an-interrupted-composition) with the appropriate checkpoint. The offline solver permits larger work budgets than MCP.
