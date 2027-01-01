# Replaying the research inventory

The [Alpha 15 filter receipts](filter/alpha15-receipts.json) use the updated verifier lock. All nine cases agree across the native verifier, WASI and the installed SDK. Keep earlier receipts with their original builds.

The [Alpha 14 filter receipts](filter/alpha14-receipts.json) bind the new verifier lockfile. Native, WASI and installed Python consumers replayed all nine cases. Their goals, proofs and work counts match Alpha 13. The integration tests compare both archives and check that each receipt changed with the verifier.

The [alpha.13 filter receipts](filter/alpha13-receipts.json) were regenerated with the native verifier, WASI and an installed Python wheel. They preserve all nine filter goals, proofs and work counts. The new verifier source digest and the nine source-bound receipts changed. The previous records remain available for replay.

The [alpha.12 filter receipts](filter/alpha12-receipts.json) bind the new verifier source. The nine input, proof and work records match [alpha.11](filter/alpha11-receipts.json). The verifier lockfile changes the source and receipt digests.

The [manifest](manifest.json) maps 41 acceptance groups to 26 implementation units. Paper identifiers are provenance labels for reusable finite tests. Every group names a positive check and adverse control. The [driver](../../verification/replay_integration.py) assigns groups after the corresponding suite succeeds. The Node package, Python modules and Rust binaries have different supported interfaces.

| Shard | Required evidence |
|---|---|
| `quick` | Historical tag and candidate inventory, fresh system and filter replay, routing, meter and retention regressions, obstruction index, CI and release controls on Linux and Windows |
| `finite` | [Screened recurrence search](../../docs/RESEARCH_METHODS.md#screened-recurrence-search) on 50 archived models, Linux domain suites, Python references, paired route samples, protected case identities, five comparison families and installed npm examples |
| `spectral` | Linux npm planning and admission of 1,123 finite LPs, independent Python replay, target and primal mutations and both width outcomes |
| `delivery` | Linux source reconstruction and installed npm, Python and optimized Python, installed native verifier, WASI and isolated SDK wheel with nine pinned arithmetic packets, four fresh filters, two interval controls and three million-word replays. Hosted delivery also checks 1,000 exact breakpoint comparisons and 63 generated arithmetic packets using an isolated solver environment |

The finite workflow also runs the [six recurrence comparisons](../../research/recurrence-benchmarks/README.md) alongside the screened-worker checks. These experiments retain their own case counts and measure distinct objectives. They leave the 41 acceptance groups unchanged. Wall times are reported for comparison and have no pass threshold.

For the newer source studies, follow the [sixth-route transfer and flag checks](../../docs/tensor-transfer.md) and the [Beilinson–Soulé investigation](../../docs/beilinson-soule-investigation.md). Their fixtures live here alongside the manifest suites. The [inherited regression counts](../base/README.md) describe an earlier build. The [release record](../../docs/RELEASE_STATUS.md) identifies the published Rust packages.

Run `python -B verification/replay_integration.py --list` from the root to inspect all groups. Use `--shard spectral` to run a single suite. The [guide](../../docs/RESEARCH_METHODS.md) includes setup, full replay and individual examples. The [filter pins](filter/alpha11-receipts.json) identify independently regenerated public witnesses. Release evidence additionally binds the actual installed artifact hashes to a successful workflow attempt. Re-run the complete workflow after a change to an input, checker or policy.

Use `--obstructions` to list failed implications and conditions for reopening them. A `review` record describes a missing argument or a counterexample awaiting executable formalization. It does not award a successful computation. The compact trace, Gram, normalization and exponent checks isolate only the indicated inference. Other IDs point to the named finite replay.

The numerical field tests run in the delivery job, which can pass all fresh packets directly to installed consumers. For local reproduction in a virtual environment follow [Try both signs](../../docs/RESEARCH_METHODS.md#try-both-signs) and run `python -B qa/integration/filter/test_discover.py`. The remaining suites can run without NumPy or SciPy.

## Release replay on alpha.11

The [six lanes](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52434377424/attempts/1) replayed the [twelve staged packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254859/attempts/1). Compare the [release record](../../docs/RELEASE_STATUS.md#alpha11-release-evidence) with the [solver and MCP panels](../../verification/measurements/alpha11/README.md) for their distinct scopes.

## Release replay on alpha.10

The [release record](../../docs/RELEASE_STATUS.md#alpha10-release-evidence) links the alpha.10 integration run to the staging run for the same twelve Rust packages. Review `integration.json` alongside the [host and shard requirements](../../docs/ALPHA10_RELEASE_CHECKLIST.md#review-a-single-protected-main-revision). The [MCP 0.8.0 workflow experiments](../../verification/measurements/workflows/README.md) record separate solver and client checks.

## Release replay on alpha.9

The [six release lanes](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52131586014/attempts/1) checked all 41 groups against the twelve staged packages. The quick lane ran on three hosts. Use the [alpha.9 results](../../verification/measurements/alpha9/README.md#research-outcomes) and [sample files](../../verification/measurements/alpha9/samples) to compare the original studies below with the alpha.9 replay.

## Follow-up checks on 27 December 2026

The [local integration run](../../verification/benchmark-closure.md#end-to-end-verification) passed all 41 groups across the four shards. The following comparisons have separate denominators and add no acceptance groups.

| Study | What the check established |
|---|---|
| [Refined filters](../../verification/measurements/2026-12-27-followup/filter.json) | All 1,000 two-column controls passed. Of 63 arithmetic matrices, 40 kept their exact packets and 23 gained tighter intervals. The [consumer receipts](../../verification/measurements/2026-12-27-followup/filter-consumers.json) bind proof and goal digests to work counts. |
| [ODE follow-up](../../verification/measurements/2026-12-27-followup/lie.json) | Six previously unresolved problems yielded two separating polynomial first integrals and four impossibility certificates for the specified classes. |
| [Sequence forecasts](../../verification/research/SEQUENCES.md) | Of 46 prefixes, 39 predictions matched all 48 subsequent terms, six failed and one prefix received no prediction. Finite agreement gives no universal sequence proof. |

Use the [reproduction commands](../../verification/measurements/2026-12-27-followup/README.md#rerun) to repeat these studies. The theorem and sequence follow-ups used previously revealed inputs. The [original theorem score](../../research/theorems/README.md#findings) remains unchanged.

All public fixtures are generated or authored for this repository under its [license](../../LICENSE). No external research drive or private archive is needed.
