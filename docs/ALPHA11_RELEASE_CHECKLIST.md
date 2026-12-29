# Alpha.11 release checklist

The [published prerelease](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.11) pairs Rust 2.0.0-alpha.11 and MCP 0.9.0 at [`33286cb3`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/33286cb36dc2f90e27dacb76e0f907ab80747d94). See the [release record](RELEASE_STATUS.md#alpha11-release-evidence) for the exact workflow attempts, package identities and public checksums. Independent E6 review remains pending.

## Source and evidence

1. Reconstruct [production-3](../verification/epochs/production-selection.json) from [the alpha.10 commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee) with the [kernel projection fragment](../verification/scope_fragments/kernel-projection.json). Verify its equations with [independent rational arithmetic](../verification/kernel_projection_reference.py) and the [Rust controls](../tests/kernel_projection.rs). The bounded scope contains 207 contracts and 237 sources. The private solver and Lean instance proofs have separate gates.
2. Run the [development and installed tests](ALPHA11.md#reproduce-the-gates), the preserved campaign and both new corpora. Preserve all original requests and failures. Check the [formal coverage table](ALPHA11-COVERAGE.md). Record the compiler and module pins, provider versions and evidence for the selected commit. Rebuild when they change.
3. Build the [twelve packages](../verification/release-packages-alpha11.json), the CLI, the Python wheel and source distribution. Exercise an external Rust application, an installed producer and a producer-free reviewer from separate directories. Replay the wheel built from the source distribution. Check the generated guide links and package contents. Compare the [solver workflow](../.github/workflows/solver.yml) archive `solver-sdk.zip` and checksum with a clean build of the [external Rust client](ALPHA11.md#external-rust-client).
4. Record the actual platform and job outcomes. An unavailable runner, skipped check or cancelled attempt is missing evidence. The exception for merging #67 does not qualify this release.

## Production

1. Select the reviewed commit on main. Rebuild the [scope proposal](../verification/epochs/README.md#additive-production-epochs) and independently compare every selected source and generated file. The owner approves the exact scope, tree and commit.
2. Bind staging, protected qualification and research integration to that same commit and to the exact successful workflow attempts. Record the status of the independent E6 review separately.
3. Obtain the release decision for the reviewed attempts before invoking the [publisher](../.github/workflows/publish-crates.yml). Verify all registry checksums and the tag. Attach the exact tested MCP distributions, solver SDK and checksums to the prerelease.
4. Repeat the consumer and offline verification checks against the public downloads. Verify the SDK checksum and its `CONTENTS.json` entries. From the extracted `application` directory, run `cargo run --release --locked --offline -- "$REVIEWER_PYTHON" "$LEAN"` with cached dependencies to check F2 again. Only then change the default installation links and [release status](RELEASE_STATUS.md).
