# Release checklist for Rust 2.0.0-alpha.13 and MCP 0.11.0

The [release record](RELEASE_STATUS.md#alpha13-release-evidence) identifies the publication state. A local result, a pull request merge test and a protected-main build have different identities. Keep the SHA, tree, workflow, run, attempt, platform, compiler, command, package hashes and first failure with each observation.

## Reproduce the source checks

Use a [clean checkout](ALPHA13.md#select-the-source) with the matching native tools and the Python package built from its source distribution. Set `ENCABULATOR_SOLVER` to the absolute path of the new solver and `ENCABULATOR_LEAN` to the trusted Lean 4.37.1 executable. Install `jsonschema>=4.23,<5` in the same environment for the installed discovery checks. Keep output files outside the checkout. The immutable [test plan](../qa/calculus/test-plan.csv) defines 372 operation checks and 108 composition checks.

Run the [campaign](../companions/solver/tests/calculus_campaign.py) once to retain all 480 observations, the two archives, 331 scales, the projected-cell sweep, analytic controls, causal regressions and sharp endpoints. The full campaign also compares the Rust and Python input domains, checks mathematical invariants, validates emitted goals against the installed schemas, checks 224 Bernoulli plans against an independent sieve, exercises the operator at the dimension limit and replays [six Green and common-window proofs](SOLVER_COMPOSITION.md#choose-a-green-method) in a second process. These are additional checks outside the 480 planned observations. Without `--full` the campaign runs a five-operation smoke check. Use the [review regression table](../verification/measurements/alpha13/REVIEW.md) to trace a finding to its test. The individual commands below reproduce selected steps in separate paths.

```sh
set -eu
d=$(mktemp -d)
t=companions/solver/tests
python3 -IB "$t/calculus_campaign.py" "$ENCABULATOR_SOLVER" --full --out "$d/offline"
python3 -IB "$t/end_to_end.py" "$ENCABULATOR_SOLVER" --out "$d/solver.json"
```

To reproduce only the recorded semantic controls, use the same environment and a fresh directory.

```sh
d=$(mktemp -d)
python3 -IBS verification/render_calculus.py --check
python3 -IBS verification/test_alpha13_acceptance.py
python3 -IBS "$t/test_lag_tail.py"
python3 -IB "$t/calculus.py" "$ENCABULATOR_SOLVER" --out "$d/operations.json" --observations "$d/operations.jsonl"
python3 -IB "$t/calculus_composition.py" "$ENCABULATOR_SOLVER" --lean "$ENCABULATOR_LEAN" \
  --installed-schemas --out "$d/compositions.json" --observations "$d/compositions.jsonl"
python3 -IBS verification/alpha13_acceptance.py --solver "$ENCABULATOR_SOLVER" \
  --out "$d/semantic.json" "$d/operations.jsonl" "$d/compositions.jsonl"
python3 -IB "$t/test_nonseparation.py" "$ENCABULATOR_SOLVER" --out "$d/causal.json"
python3 -IB "$t/calculus_shared_window.py" "$ENCABULATOR_SOLVER"
python3 -IB "$t/calculus_window_domains.py" "$ENCABULATOR_SOLVER"
```

The installed route test exercises 70 routes and checks 16 additional Boolean requests on scalar polynomial brackets. It runs each decision through the CLI, MCP and a reviewer without the producer. Keep the extra assertions distinct from the 350 planned route observations.

Read all six observations for each operation. Inspect the positive case, valid unmet objective, rejected proof, domain or missing-premise control, exact work boundary and moved replay without the producer. Keep the [sharp sum](ALPHA13.md#recover-the-sharp-sum), [level-307 objectives](ALPHA13.md#what-level-307-establishes) and [measured comparison](../verification/measurements/alpha13/README.md) separate. An open canonical positivity result is the expected outcome.

## Verify historical coverage and the SDK

The [strategy check](../verification/measurements/alpha13/legacy_coverage.py) reruns the frozen generator in an isolated directory and verifies that the current registry retains all of its subjects and rules. Use the [current SDK builder](../verification/measurements/alpha13/sdk.py) for the expanded solver. Keep the Alpha 11 evidence manifest unchanged.

~~~sh
python3 -IBS verification/measurements/alpha11/evidence.py
python3 -IBS verification/measurements/alpha13/legacy_coverage.py --check
python3 -IBS verification/measurements/alpha13/sdk.py --offline --out "$d/solver-sdk.zip" \
  --python "$REVIEW_PYTHON" --lean "$ENCABULATOR_LEAN"
python3 -IBS verification/measurements/alpha13/verify_results.py
~~~

Set `REVIEW_PYTHON` to the absolute interpreter path in a separate installation of the wheel. The SDK control builds an independent Rust consumer, checks a Lean premise and rejects a modified scale cutoff. See the [defect ledger and reruns](../verification/measurements/alpha13/AUDIT.md).

## Review the installed clients

The [development inventory](../verification/measurements/alpha13/SURFACE.md) compares named Alpha 12 and Alpha 13 calls and explains the changed refusals. Repeat the checks against the selected candidate before relying on its artifacts.

1. Compare the wheel built from the sdist against the [reviewed installed inventory](../qa/calculus/wheel_paths.json). Check the version and four registry hashes. Exercise both stale pairings, the working pair and the previous pair in their own installations.
2. Run the [MCP workflow](../.github/workflows/mcp.yml) on Linux and Windows. Compare the [528 named tests](../verification/measurements/alpha13/platforms.py) against the original 513, including both polynomial regressions. Keep each suite's named complete, partially skipped and wholly skipped tests. The Alpha 12 comparison is 513 complete on Linux, 351 complete plus 1 partial and 161 skipped on Apple Silicon, and 340 complete plus 1 partial and 172 skipped on Windows. Explain provider differences individually. A runner that never started provides no platform result.
3. On the full Linux installation test all seven profiles, the installer, its own bundle, the SDK and the [interface plan](../qa/calculus/interface-plan.csv). Check all 18,795 planned interactions, including 280 tool memberships across two transports and two protocol versions. Check both success and refusal. Keep the 160 distinct names, 107 workflow resources and aliases separate from invocation counts.
4. Exercise W68, W71–W88 and J09–J11 with the original mathematical input in a new session. Check the [recovery path](SOLVER_COMPOSITION.md#how-to-review-a-partial-proof) for interrupted review. Test both direct and queued delivery under load, with exact proof comparison and an accounting of every retry.
5. Check native and WASI proof verification, the installed Python SDK, Node public exports and dimension refusals. Inspect the [Lean receipts](LEAN_CHECKS.md) and compiler configuration for any formal claim.

## Rehearse the Rust release

Run Rustfmt, Clippy with warnings denied, debug tests, release tests, doctests and Rustdoc across all 16 current manifests under Rust 1.100.1. The three historical research manifests retain their original version requirements for historical replay. Do not silently substitute the new package version in those experiments.

Rebuild the [twelve archives](../verification/release-packages-alpha13.json). Test package contents, exact-version dependencies, six embedded builds, isolated installed consumers, registry guides and the minimum supported compiler. The [archive procedure](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) and [integration delivery](../verification/research/delivery.py) spell out the prerequisites. Run `python3 -B verification/replay_integration.py --shard delivery` to compare the nine filter cases across native, WASI and Python consumers.

The [production-3 selection](../verification/epochs/production-selection.json) retains the reviewed Alpha 10 predecessor, kernel projection and the [bounded loop changes](../verification/scope_fragments/bounded-loop-maintenance.json). Review the changed sources, ownership and contract inventory. The 207 bounded contracts do not establish correctness for all research tools.

## Reconcile continuous integration

Linux and Windows are required for cross-platform checks. Run [Apple silicon compatibility](../.github/workflows/macos-compatibility.yml) separately with **Run workflow** on the desired ref. Record the tested SHA and the result separately. If no runner was available, report macOS as untested. A compatibility run cannot replace a required job or supply release artifacts.

Use the [job and artifact inventory](../verification/measurements/alpha13/ci.json) and a GitHub CLI identity with read access to Actions. For a PR pass the tested synthetic merge SHA and the source head SHA separately. For a protected-main push use the actual merge commit. The manual MCP scan is a distinct event.

```sh
python3 -IBS verification/ci_acceptance.py --event pull_request --head "$HEAD_SHA" --sha "$MERGE_TEST_SHA" --out "$d/pr.json"
python3 -IBS verification/ci_acceptance.py --event push --sha "$CANDIDATE" --out "$d/main.json"
python3 -IBS verification/ci_acceptance.py --event workflow_dispatch --sha "$CANDIDATE" --out "$d/mcp.json"
```

Reject missing jobs, unexplained skips, expired or substituted artifacts, mismatched trees and mixed attempts. Preserve the first failure and repeat the complete affected run after correcting it. The [benchmark protocol](../verification/measurements/alpha13/README.md) records measurement revisions independently from qualification.

## Publish the selected candidate

1. Select the reviewed protected-main SHA. Reconcile Linux and Windows from one [staging attempt](../.github/workflows/profile-packages.yml). Compare the normalized package set, locks, consumers, archive digests and core size. Review the [hosted candidate](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate).
2. Bind [production qualification](../verification/epochs/README.md#hosted-production-qualification-v1) to the reviewed trusted verifier, predecessor, candidate tree, external approval commit and authenticated digest. Check the exact staged core. Record the independent E6 decision.
3. Dispatch [research integration](../.github/workflows/research-integration.yml) for that candidate, staging run and attempt. Review every shard and the delivery summary. A restaged package needs a matching new integration result.
4. Record the owner's decision for the candidate and all three reviewed attempts. Leave `release_approved` false pending that decision. The [publisher](../.github/workflows/publish-crates.yml) checks and publishes the twelve archives in order. If a partial release occurs, stop and compare registry bytes before deciding how to recover.
5. Verify the tag, crate checksums and downloads in fresh consumers. Reconcile the MCP wheel, sdist, installer, Linux bundle and Python proof SDK against their own workflow attempts and SHA-256 values. Test the released bundle and check every checksum before updating the [download links](RELEASE_STATUS.md#published-downloads).
