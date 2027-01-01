# Alpha 14 · Projective fillings and larger finite calculations

**How much can a larger field shorten a filling?** For cycles of signed length at most eight over the field of 81 elements in [issue 84](ISSUE-84.md), every minimum stays the same even over the algebraic closure. Each proposed witness needs exactly five terms. The worst case is also five.

[Replay the result](#replay-the-projective-calculation) · [Build from source](#select-the-source) · [Upgrade components](#compatible-components) · [Check input limits](#check-the-input-limits) · [Release evidence](RELEASE_STATUS.md#alpha14-release-evidence)

## Replay the projective calculation

From the repository root, use Python 3.12 with the standard library. The default checks the field of 81 elements. The second command also covers the field of 64 elements and nine smaller fields.

```sh
python3 -IBS verification/check_projective.py
python3 -IBS verification/check_projective.py --all
```

With the matching MCP wheel installed, run `python3 -IB -m encabulator_mcp._engine.verification.check_projective --all` outside the checkout.

| Result | What to check |
| --- | --- |
| B₈(81) = 5 | The census has 16,646 nonzero cycles up to sign. The checker verifies fillings for the 16,631 primitive cycles. Doubling accounts for the other 15. Even after adjoining every coordinate vector, four terms cannot fill the eight-coordinate witness. |
| B₈(64) = 4 | The checker verifies fillings for 5,135 primitive inputs and excludes three terms for one witness. |
| B₁₀(64) ≥ 5 | Twelve length-ten inputs require five terms. A matching upper bound for all length-ten inputs remains outside this calculation. |

The [proof](ISSUE-84.md#replaying-the-layers) identifies the geometric hypotheses, the implications proved in Lean and the finite checks made in Python. A Smith decomposition of a boundary matrix alone gives no minimum support.

To try the lower bound in the full or linear MCP profile, call `engine_status` with `{"guide":"projective:81:projection"}`. Pass the returned `arguments` to `linear_affine_support`. Read the minimum in `continuation.replay`. Follow the [six worked examples](../companions/mcp/LINEAR.md#projective-support-examples) to check the original matrix and right-hand side with `linear_check` on a second installation. Each call checks one finite dictionary. The census supplies the global upper bound.

## Select the source

Set `REVISION` to a reviewed commit SHA or, after publication, `v2.0.0-alpha.14`. Compare the selected commit and tree with the [release record](RELEASE_STATUS.md#alpha14-release-evidence). With an existing checkout at that revision, start at `git rev-parse`.

```sh
set -eu
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git fetch origin "$REVISION"
git checkout --detach FETCH_HEAD
git rev-parse HEAD 'HEAD^{tree}'
python3 -B verification/replay_profile_packages.py --check-manifest
```

Expect `Validated 12 release manifests and locks at 2.0.0-alpha.14`. To build the solver, linear tool and worker, install Rust 1.100.1 with rustup and a C linker. The first dependency fetch needs network access.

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
| [Twelve public crates](../verification/release-packages-alpha14.json) | `2.0.0-alpha.14` | Pin direct dependencies to `=2.0.0-alpha.14` and check the new lockfile. |
| [MCP](../companions/mcp/README.md) | `0.12.0` | Use the wheel or full Linux bundle from the same release. |
| [Native worker](../companions/mcp/native/Cargo.toml) | `0.6.0` | Build the private dispatcher and linear tool together. |
| [Solver](../companions/solver/README.md) | `0.3.0` | Replace the private solver alongside the worker. |
| [Python proof SDK](../companions/python-sdk/README.md) | `2.0.0a4` | Select a trusted installation to review evidence. |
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
