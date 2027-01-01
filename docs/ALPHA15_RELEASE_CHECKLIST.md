# Release checklist for Rust 2.0.0-alpha.15 and MCP 0.13.0

Record the tested commit, tree, workflow and attempt, platform, compiler, commands, results and artifact digests. Preserve the first failure. A pull request merge test, a protected-main build and a public installation answer different questions. [Release status](RELEASE_STATUS.md#alpha15-release-evidence) · [Component versions](ALPHA15.md#compatible-components)

## Reproduce the source checks

Use a clean checkout and the [matching native executables](ALPHA15.md#select-the-source). Use Python 3.12 and set `ENCABULATOR_LEAN` to the absolute path of the trusted Lean 4.37.1 executable. Keep evidence outside the checkout.

```sh
set -eu
d=$(mktemp -d)
t=companions/solver/tests
python3 -IBS verification/render_calculus.py --check
python3 -IBS verification/check_projective.py --all > "$d/projective.json"
python3 -IBS verification/test_projective.py
python3 -IBS verification/test_affine_incidence.py
python3 -IB verification/test_check_linear_smith.py --full "$CARGO_TARGET_DIR/release/encabulator-linear"
python3 -IB "$t/test_projective_rigidity.py" "$ENCABULATOR_LEAN"
```

Compare the signed census, projection search, witnesses and marked pairs with the [issue 84 proof](ISSUE-84.md). Confirm that altered certificates fail. Review the Lean hypotheses separately from the finite checks. The Smith tests check matrix invariants.

## Rebuild the Linux programs

Use Linux x86-64, Python 3.12 and Rust 1.100.1. Install the matching musl target and use an empty destination. The regular installer retains the host target. The release build uses Rust's bundled linker and C runtime.

```sh
rustup target add --toolchain 1.100.1 x86_64-unknown-linux-musl
export ENCABULATOR_REPRODUCIBLE=1
python3 -I companions/mcp/install.py --full --dest "$d/full engine"
python3 -IB companions/mcp/tests/reproducible.py "$d/full engine"
python3 -IB companions/mcp/tests/full_client.py --dest "$d/full engine"
```

Compare all seven executable digests with the second build and the extracted bundle. Keep the report with the tested revision. Archive timestamps, Python environments and Lean downloads are outside this comparison.

## Review the installed clients

Build the MCP wheel from its source distribution and install with the [test dependencies](../companions/mcp/README.md) in a fresh environment. Keep `ENCABULATOR_NATIVE` and `ENCABULATOR_SOLVER` set to the absolute paths from the source build. Run these commands in the same shell.

```sh
python3 -IB companions/mcp/tests/affine_incidence.py
python3 -IB companions/mcp/tests/projective_handoff.py
(cd "$d" && python3 -IB -m encabulator_mcp._engine.verification.check_projective --all)
python3 -IB "$t/test_homological.py" "$ENCABULATOR_SOLVER"
python3 -IB "$t/test_schur_composition.py" "$ENCABULATOR_SOLVER"
python3 -IB "$t/test_schur_formal.py" "$ENCABULATOR_SOLVER" "$ENCABULATOR_LEAN"
python3 -IB "$t/calculus_campaign.py" "$ENCABULATOR_SOLVER" --full --lean "$ENCABULATOR_LEAN" --out "$d/offline"
python3 -IB "$t/end_to_end.py" "$ENCABULATOR_SOLVER" --out "$d/solver.json"
```

1. Run the [MCP workflow](../.github/workflows/mcp.yml). Check the [installed test inventory](../verification/measurements/alpha13/platforms.py), including the prime-field comparison and expected platform-specific skips. Exercise all seven profiles, the installer, the full Linux bundle and the [interface plan](../qa/calculus/interface-plan.csv). Check stale worker and solver refusals. Replay all six projective cases without the producer.
2. Run the [solver workflow](../.github/workflows/solver.yml). Test the [input limits](ALPHA15.md#check-the-input-limits), including inactive presentation rows, field mismatches, interrupted Schur work and oversized requests. Compare the [calculus campaign](../qa/calculus/test-plan.csv) and the [installed solver replay](../companions/solver/tests/end_to_end.py) against the original questions. Verify the [external Rust SDK](../verification/measurements/alpha13/sdk.py) with a separate reviewer.
3. Exercise the [Python proof SDK](../companions/python-sdk/README.md), Node exports and [native and WASI verification](END_TO_END.md#install-and-verify-the-delivered-wheel). Compare the [filter receipts](../qa/integration/filter/alpha15-receipts.json) to their predecessors and verify the source identities before updating pins.

## Rehearse the Rust release

Run Rustfmt, Clippy with warnings denied, debug and release tests, doctests and Rustdoc for all current manifests under Rust 1.100.1. Follow [Rust crate preparation](RUST_CRATE_PREPARATION.md) for the [twelve public packages](../verification/release-packages-alpha15.json). Check exact pins and lockfiles, registry guides, archive contents, embedded targets, external consumers and the supported minimum compiler.

## Reconcile continuous integration

Reconcile the [job inventory](../verification/measurements/alpha13/ci.json) using GitHub CLI read access. Use the actual source head and synthetic merge SHA for the pull request. Then check the selected protected-main commit and the separate manual MCP campaign. Keep runs, attempts and archives together.

```sh
python3 -IBS verification/ci_acceptance.py --event pull_request --pr "$PR" --head "$HEAD_SHA" --sha "$MERGE_TEST_SHA" --out "$d/pr.json"
python3 -IBS verification/ci_acceptance.py --event push --sha "$CANDIDATE" --out "$d/main.json"
python3 -IBS verification/ci_acceptance.py --event workflow_dispatch --sha "$CANDIDATE" --out "$d/mcp.json"
```

Keep the [pre-merge receipt](../.github/workflows/pr-evidence.yml) with the reviewed artifacts. If GitHub later drops a run's PR association, supply the PR number and original test SHA. The checker verifies the repository, branch, parents, tree and PR lifetime. A conflicting association invalidates the run. A separate push receipt is still required.

## Publish the selected candidate

1. Reconcile Linux and Windows from one [staging attempt](../.github/workflows/profile-packages.yml). Compare archive identities, locks, consumers, core size and the offline rehearsal.
2. Bind [production qualification](../verification/epochs/README.md#hosted-production-qualification-v1) to the exact candidate tree, trusted verifier, predecessor and authenticated external approval. Check all 207 selected contracts and their replay evidence. Record independent E6 review separately.
3. Dispatch [research integration](../.github/workflows/research-integration.yml) for that candidate and staging attempt. Review all shards and the delivery summary. Repeat integration if staging changes.
4. Record the owner decision and all three reviewed attempts. Use the [publisher](../.github/workflows/publish-crates.yml) only for the approved commit and reconciled archives. Verify the tag, twelve crate checksums and registry installs.
5. Compare the MCP wheel, source distribution, installer, full Linux bundle, solver SDK and checksum files against the reviewed workflow artifacts. Download them again from the public release. Test a clean installation and publish the resulting digests and evidence with the exact revision.
