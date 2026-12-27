# Replaying the research inventory

The [manifest](manifest.json) maps 41 acceptance groups to 26 implementation units. Paper identifiers are provenance labels for reusable finite tests. Every group names a positive check and adverse control. The [driver](../../verification/replay_integration.py) assigns groups after the corresponding suite succeeds. The Node package, Python modules and Rust binaries have different supported interfaces.

| Shard | Required evidence |
|---|---|
| `quick` | Historical tag and candidate inventory, fresh system and filter replay, routing, meter and retention regressions, obstruction index, CI and release controls on Linux, Windows and macOS |
| `finite` | [Screened recurrence search](../../docs/RESEARCH_METHODS.md#screened-recurrence-search) on 50 archived models, Linux domain suites, Python references, paired route samples, protected case identities, five comparison families and installed npm examples |
| `spectral` | Linux npm planning and admission of 1,123 finite LPs, independent Python replay, target and primal mutations and both width outcomes |
| `delivery` | Linux source reconstruction and installed npm, Python and optimized Python, installed native verifier, WASI and isolated SDK wheel with nine pinned arithmetic packets, four fresh filters, two interval controls and three million-word replays. Hosted delivery also checks 1,000 exact breakpoint comparisons and 63 generated arithmetic packets using an isolated solver environment |

The finite workflow also runs the [six recurrence comparisons](../../research/recurrence-benchmarks/README.md) alongside the screened-worker checks. These experiments retain their own case counts and measure distinct objectives. They leave the 41 acceptance groups unchanged. Wall times are reported for comparison and have no pass threshold.

For the newer source studies, follow the [sixth-route transfer and flag checks](../../docs/tensor-transfer.md) and the [Beilinson–Soulé investigation](../../docs/beilinson-soule-investigation.md). Their fixtures live here alongside the manifest suites. The [inherited regression counts](../base/README.md) describe an earlier build. The [release record](../../docs/RELEASE_STATUS.md) identifies the published Rust packages.

Run `python -B verification/replay_integration.py --list` from the root to inspect all groups. Use `--shard spectral` to run a single suite. The [guide](../../docs/RESEARCH_METHODS.md) includes setup, full replay and individual examples. The [filter pins](filter/receipts.json) identify independently regenerated public witnesses. Release evidence additionally binds the actual installed artifact hashes to a successful workflow attempt. Re-run the complete workflow after a change to an input, checker or policy.

Use `--obstructions` to list failed implications and conditions for reopening them. A `review` record describes a missing argument or a counterexample awaiting executable formalization. It does not award a successful computation. The compact trace, Gram, normalization and exponent checks isolate only the indicated inference. Other IDs point to the named finite replay.

The numerical field tests run in the delivery job, which can pass all fresh packets directly to installed consumers. For local reproduction in a virtual environment follow [Try both signs](../../docs/RESEARCH_METHODS.md#try-both-signs) and run `python -B qa/integration/filter/test_discover.py`. The remaining suites can run without NumPy or SciPy.

All public fixtures are generated or authored for this repository under its [license](../../LICENSE). No external research drive or private archive is needed.
