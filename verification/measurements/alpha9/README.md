# Alpha.9 benchmark replay

[All measured tables](RESULTS.md) · [Raw samples and summaries](samples) · [Repeat a suite](#repeat-a-suite) · [Release status](../../../docs/RELEASE_STATUS.md)

**Rust 2.0.0-alpha.9 and MCP 0.7.0** were measured on [`d759423`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d759423e5f203a8b166a502aa424c5d31929ac73) on 27 December 2026. This is the source snapshot before adding these results and updating links. The [release commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff) has [separate package and qualification records](../../../docs/RELEASE_STATUS.md#alpha9-release-evidence). The [identity record](samples/identity.json) names the Git tree, runtimes and controls. The [integration record](samples/integration.json) covers all 41 groups. All 772 verification tests, 390 MCP tests and 300 Node tests passed. The [local rehearsal](samples/archive.json) checked the twelve candidate archives. The [publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52132798950/attempts/1) used fresh archives from the final merge commit.

## Which version ran?

Read the current results first. Each earlier record keeps its own inputs, decisions, clocks and reproduction instructions. A comparison can use an older control while running the candidate on the other side. The original blind results remain frozen. Repeating the work on disclosed inputs assesses reproducibility.

| Workload | Alpha.9 run | Original source and procedure |
| --- | --- | --- |
| 19 core and 29 profile calls | [Paired medians and every workload](RESULTS.md#rust-calls) · [core](samples/alpha8-core.json) · [profiles](samples/alpha8-profiles.json) | [Alpha.1 to alpha.2](../alpha2) · [alpha.3 to alpha.4](../alpha4/README.md) · [PR 57 controls](../2026-12-27/rust/README.md) |
| Fixed arithmetic, capacity and lattice | [Two Rust compilers](RESULTS.md#fixed-integer-lattice-workloads) · [fixed and P24 samples](samples/fixed.json) | [Fixed examples](../2026-12-27/rust/README.md#fixed-integer-lattice-examples) |
| Checked solves, scalar residuals and dispatch | [Nine inputs and the routed arm](RESULTS.md#exact-solves) | [Four lanes](../2026-12-27/rust/d1.json) · [scalars](../2026-12-27/rust/d1-scalar.json) · [routed](../2026-12-27-followup/d1-routed.json) |
| Recurrence fitting and transfer | [Rotations](samples/recurrence.json) · [planner](samples/mcp.json) · [paired routes](samples/workflow.json) | [Methods and archives](../../../research/recurrence-benchmarks/README.md) · [original rotations](../../../research/recurrence-benchmarks/FRESH_ROUTES.md) |
| Discovery and exact filters | [Campaign](samples/campaign-heldout.json) · [span, rank and refinement](samples/discovery.json) · [63 consumers](samples/filter-consumers.json) | [First campaign and controls](../2026-12-27/proof/README.md) · [refinement](../2026-12-27-followup/README.md) |
| Node proof planning, LP, signed Gram | [Twelve Node operations per control and four construction routes](samples/proof.json) · [solve limits and Lean receipt](samples/identity.json) | [Construction protocol](../../PROOF_CONSTRUCTION_COMPARISON.md) · [original LP](../../../companions/proof-runtime/domains/linear-program.md#reproduce-the-comparison) |
| Sparse, affine, tensor and linear work | [Native pairs](samples/native.json) · [repeat](samples/native2.json) · [affine, tensor, six linear inputs](samples/workflow.json) | [Earlier revision pairs](../2026-12-27/README.md) · [PR 58 follow-up](../2026-12-27-followup/README.md) |
| Research cases and MCP | [32-goal replay, affine and recurrence scopes](RESULTS.md#workflow-comparisons) · [per-item costs](RESULTS.md#recurrence-and-request-timing) | [Audit](../2026-12-27/README.md#what-changed-in-pr-57) · [worker study](../2026-12-27/research/README.md) |
| Structure discovery | [Fresh native bindings and outcomes](samples/identity.json) · [replication code](rebind.py) | [Original alpha.2 dependencies](../../../research/autonomous/README.md) · [earlier replay](../2026-12-27/research/README.md) |
| Theorem, accumulation, ODE and sequence panels | [Research outcomes](#research-outcomes) · [ODE and sequence receipts](samples/later.json) | [Frozen studies](../2026-12-27/research/README.md) · [later finite evaluations](../2026-12-27-followup/README.md) |
| External forward arithmetic | [Current counts, digest and paired summary](samples/identity.json) | [Separate public-input study](../alpha4/README.md#separate-forward-arithmetic-comparison) |

Use the [alpha.8 release tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.8) to reproduce the previous release. Run the measurement driver from the comparison revision named by each study. A tag can predate the driver.

## Research outcomes

| Study | Checked result and limit |
| --- | --- |
| Recurrence recovery | Four rotations verified the same 1,400 models with all three full methods. The two 200-model panels added 400 distinct laws. Screening alone missed 229. On the separate 200-model dense panel, the bounded arm reached 140 and the full fits reached 200. |
| Short and polynomial prefixes | 500 short targets, 250 non-uniqueness witnesses and 125 delayed-edge controls passed. All 214 ratio forecast checks passed and all 214 altered proofs failed. Constant-coefficient fits first diverged at index 32. Two universal runs agreed on 100 pairs. |
| Discovery cost | The held-out campaign checked 41,472 attempts and then replayed them. At 600 units, span preserved 1,554 hits and gained 216. Aggregate work rose from 3,827,439 to 4,129,221. At 100,000 units both reached all 3,456 goals. |
| Search controls | The [ablation](samples/strategy.json) reproduced 1,233 base, 1,284 free and 1,554 automatic hits at 600 units in both runs. The timing study rotated 1,728 calls. In each of two reuse cases setup first paid off at batch size 16. The same record includes 8 product cases, 12 motifs and the 12-case dot comparison. |
| Filter bounds | All 63 arithmetic matrices passed consumer replay. 39 optima and one equal-endpoint interval stayed fixed. All 23 remaining intervals tightened below a relative gap of `1e-13`. The denominator audit requires at least 257 digits for equality in those cases. |
| Exact linear checks | The 2,000-dimensional stress fixture certified rank 1,998. The 216 analytic receipts matched individual invocations. The two-solve LP fixture certified all 96 duplicate-rich problems with reduction. |
| Four structure searches | Rebuilding the workers against alpha.9 reproduced all four certificate files, the deterministic measurement fields and both score files. Each order had 31 strict successes on 56 control tasks and 15 on 16 science tasks. The six CLUE reductions reproduced twice. |
| Wide and implicit structure | Both explicit passes checked 18 streams through 2²⁸ vertices. On the five eligible cases the assisted/ordinary geometric means were 1.168 and 0.952. All 40 [implicit tensor cases](samples/studies.json) matched the archived predictions in both passes. The checker rejected 280 altered cases. No assisted route beat the best conventional time in both passes on any case. The median ratios of the fastest assisted to fastest conventional times were 1.460 and 1.469. |
| Theorems and accumulation | All 384 registry records replayed. Recursive Rust and SymPy each retained 50/71 verified proposals. The hybrid result remains 51/71. Archived AI responses were fixed inputs. All 26 deterministic accumulation files matched, along with 11 Lean modules and 13 axiom checks. |
| Later studies | The ODE checker accepted two integrals and four impossibility certificates within the declared class. Of 46 sequence forecasts, 39 matched 48 further terms, six diverged and one abstained. Two of nine separate claims matched 80 terms. These are finite checks. |
| External inputs | The separate `Encabulator-Evidence.zip` matched the older SHA-256. Both bundled arithmetic modules matched alpha.9 byte for byte. All 4,832 method results on 736 inputs matched the original digest. All 736 certificate pairs verified. |

### Interpreting the clocks

The host ran Linux x86-64 on an AMD EPYC 9V74, CPython 3.12.16 and Node 24.24.0. Rust comparisons used 1.100.1, with 1.85.1 for the original capacity protocol and selected controls. Timed suites ran on a shared machine with other jobs active. The tables keep slow results and repeated runs. Small differences and the largest short-call ratios are sensitive to host load. A zero wrong-accept count covers the exercised cases.

## Repeat a suite

Run `python -IB verification/measurements/alpha9/report.py` from this documentation checkout to regenerate [RESULTS.md](RESULTS.md) from recorded samples without running a timer. Run `python -IB verification/test_measured_alpha9.py` to check score, archive and replay consistency. The [suite runner](replay.sh) accepts a clean, trusted Git worktree. It writes into a new absolute directory. Use Linux with full history, the locked crates cached, and the [research prerequisites](../2026-12-27/research/README.md). Install [MCP 0.7.0](../../../companions/mcp/README.md) and its full dependencies in the active environment. Build the matching release workers as in the [build guide](../../../INTEGRATED-BUILD.md). Set `ENCABULATOR_VERIFIER`, `ENCABULATOR_NATIVE`, `ENCABULATOR_LINEAR`, `ACC_BIN` and `HELPER` to their absolute executable paths. The proof suite also needs the SDK wheelhouse, the pinned Beilinson–Soulé checkout in `BS` and the kernel workflow's Lean 4.33.0-rc2 in `GRAM_LEAN`. Set `LEAN` to Lean 4.37.1 for study replay. The structure suite uses `CLUE` at [0576e9b](https://github.com/clue-developers/CLUE/tree/0576e9b8477bc511e3fea29a3c296c5d30b688aa).

~~~bash
set -eu
guide="$PWD/verification/measurements/alpha9"
work=$(mktemp -d)
git worktree add --detach "$work/source" d759423e5f203a8b166a502aa424c5d31929ac73
cd "$work/source"
for suite in rust workflows proof discovery studies structure
do
  bash "$guide/replay.sh" "$suite" "$work/$suite"
done
~~~

For D1, run the three dry checks below. Review their workload inventories and source digests. For each driver rerun it with `--measure --protocol-sha256 HASH --implementation-sha256 HASH --json NEW_FILE` using that driver's checked pair. [Original](samples/timing.json), [scalar](samples/scalar_timing.json) and [routed](samples/routed.json) reports store the independent identities.

~~~bash
for driver in timing scalar_timing routed
do
  python -B "verification/run_d1_$driver.py" --json "$work/$driver-dry.json"
done
~~~

The [binding helper](rebind.py) extracts the selected Git objects into an empty directory. It verifies the original bank and implicit study manifests before adapting the local package versions. The bank's direct `num-integer` requirement changes from 0.1.46 to 0.1.47 to match the profile. For implicit tensors the outer child timeout rises from 180 to 900 seconds after the first attempts timed out. The memory ceiling, solver code, public inputs, score checks and two passes stay fixed. Dense measurement changes the required revision and pins the worker to one available CPU. The accumulation engine subtree at `dc1c653` is byte-identical to the candidate.

The external forward bundle is separate. Verify its SHA-256 against [the original manifest](../alpha4/forward.json) and compare `bench/vendor/discover.py` and `bench/vendor/verify.py` with `companions/discovery`. Run the bundle's full four-worker procedure and compare both deterministic digests. The replay does not redistribute the external inputs.
