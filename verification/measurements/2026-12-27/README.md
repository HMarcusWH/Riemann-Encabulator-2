# RE2 benchmark rerun · 27 December 2026

We measured [main at a598844](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a598844914bbc272e6ca3da66e9015ff86b64d77) after merging [the end-to-end audit](../../end-to-end-audit.md). The measured tree is `9bc7f9fe179a43a17bc4931429a83abaa8337a6c`. Both its parent [71b0f1b](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/71b0f1bd70a7ddf59f9c5dd745534842e53508bb) and the earlier solver baseline [d5c6fc4](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d5c6fc410671c50657682a88e606fdebc527e5db) matter. Comparing those revisions answers different questions.

Use paired measurements within a panel. The Linux x86-64 host (AMD EPYC 9V74, CPython 3.12.16) ran several studies on different logical CPUs concurrently. Contention varied. Absolute wall times differ from earlier sessions even for byte-identical code. Work counts, independent replay and changed-input controls are the stronger checks of what the algorithm accomplished. The historical release reports retain their original samples. The separate [24-case fixed regression](rust/README.md#fixed-integer-lattice-examples) also ran five times on each of two toolchains.

## Which result matters for my work?

| Decision | Matched evidence | What to do with it |
| --- | --- | --- |
| Review many goals together | [Case packing and replay](#what-changed-in-pr-57) | Replaying 32 goals was 8.14× and 8.69× faster in the two runs. Keep a separate expectation for each goal. |
| Resolve inconsistent equalities | [Proof construction and discovery](proof/README.md) | With column reduction and a limit of 256 systems, completed cases rose from 16 to 24 out of 24. With a limit of two, completion rose from zero to 24. Compare coverage before comparing costs. |
| Reuse a method or fit directly | [Recurrences, studies and MCP calls](research/README.md) | Both routes verified 50/50 archived laws. Direct fitting took 1.84 s against 2.20 s with support transfer, including case replay. The combined workload sped up relative to earlier code. Direct fitting still won on this panel. |
| Optimize an exact solve | [Structured systems](#does-the-structured-solver-still-save-work) and [seven matrices](#seven-exact-linear-problems) | Check the original equations after reducing work. The native linear comparison kept identical certificates for every pair. |
| Estimate library costs | [Rust kernels, profiles, capacity and pivot choices](rust/README.md) | Compare matched release builds and inspect the unchanged-code controls. The [combined driver check](#can-the-combined-rust-report-run-on-the-repository-toolchain) uses the newer compiler. |
| Compute a forward value | [Replayed arithmetic](#forward-arithmetic-on-disclosed-inputs) | Specialized references were faster on all 736 published cases. |

### What reproduced?

The [discovery campaign](proof/README.md) ran **55,440 attempts** across its three public partitions in 506.1 seconds. Independent replay took 159.3 seconds. It agreed on **38,545 verified outcomes and 16,895 open outcomes** with zero replay failures. These are attempts across methods and budgets. Multiple attempts can address the same problem. On the 600-unit held-out comparison, `quotient-auto` gained 321 verified goals over `qualified` and lost none, at the cost of 10.7% fewer verified goals per CPU hour. The ablation attributed 51 gains to free-column arithmetic and 270 to quotient routing.

Across 19 core and 29 profile workloads, the median elapsed changes against the pre-audit checkout were −0.15% and +0.27%. The arithmetic was unchanged. Those small differences illustrate measurement noise. The larger differences against alpha.1 span several releases.

All 15,850 recurrence-learning attempts agreed with the archived decisions after dropping clocks. On the primary 1,000 models, wide Hankel, Berlekamp–Massey and the retrained default all reached full coverage. Their totals were 6.32 s, 10.64 s and 13.55 s respectively. The [study details](research/README.md) identify pinned engines and pre-existing human or model answers. Rerunning these experiments on known inputs tests reproducibility. Evidence of generalization requires a fresh partition.

## What changed in PR 57?

Each batch compared 71b0f1b with the merged implementation. The [first run](audit.json) used eight alternating pairs on CPU 7. A [repeat](replication.json) used sixteen on CPU 8. Each started with one warm-up pair. Times are separate medians in milliseconds. Each speedup is the median of the individual baseline / candidate time ratios. The final column counts pairs with a faster candidate across the two runs.

| Workload | First baseline → merged (ms) | First speedup | Repeat baseline → merged (ms) | Repeat speedup | Faster pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pack a 32-goal case | 564.024 → 91.766 | 6.57× | 708.334 → 126.482 | 5.88× | 24/24 |
| Replay the case | 197.521 → 23.270 | 8.14× | 269.464 → 29.854 | 8.69× | 24/24 |
| Exhaustive replay, two thresholds | 88.044 → 9.062 | 10.47× | 132.663 → 8.051 | 14.23× | 24/24 |
| Exhaustive replay, last of 12 scenarios fails | 764.136 → 25.451 | 27.69× | 996.184 → 30.464 | 32.99× | 24/24 |
| Both recurrence routes on 50 models | 5,177.814 → 2,294.102 | 2.09× | 5,926.344 → 2,870.602 | 1.91× | 23/24 |

The [driver](../../measure_research_audit.py) verifies the checker hash for each revision. All remaining case manifest fields and the entire set of recurrence reports matched across both runs and the [pre-merge audit](../research-audit.json). Every goal still gets its own check. The two exhaustive timings cover independent enumeration of 4,096 assignments. The recurrence timing includes fitting and verifying **both** arms in one process per batch and excludes loading the archive, server startup, transport and subsequent case replay.

Two other checks measure work directly. A late cap required 79 trials before and one after, with the same starting index of 500,000,000,000. A mixed problem with 20 forced cells returned open after 20,000 visits before the change. The new search took 8,191 visits. The independent enumeration proved that no common lift exists.

The [elimination control](oracle.json) compares against a separate rational calculation on 240 seeded models. At full budget both routes solved 240. Under reduced budgets both solved the same 75 and left 165 open. No checked law disagreed. These trials cannot establish an advantage for transfer over direct search.

## Does the structured solver still save work?

[Sixteen pairs](tensor.json) compare d5c6fc4 with merged main on twelve 16-row systems per batch, including independent admission. Each process warmed up once. The geometric rates range from 1 to 12. The first ten dimensions fit the work law and the next twelve test it. At dimension 16 the predicted and observed counts are **806 → 46**. All coefficient laws, answers and proof records agreed. Each altered matrix was refused.

| Clock | Baseline median | Merged median | Median paired ratio | Pairs faster |
| --- | ---: | ---: | ---: | ---: |
| Wall | 460.262 ms | 137.355 ms | 2.85× | 16/16 |
| Process CPU | 206.694 ms | 61.099 ms | 2.80× | 16/16 |

The [solver study](../../../docs/tensor-transfer.md#how-the-encabulator-found-a-shortcut-in-its-own-solver) explains the quadratic and linear counts. Both paths were already present during the preceding audit. This rerun compares against the earlier implementation to isolate the original optimization.

## Seven exact linear problems

[Six alternating pairs per input](linear.json) compare full Rust 1.100.1 release builds of the native linear command at d5c6fc4 and merged main. The timed interval includes launch, reading input, solving, native replay and certificate output. The independent Python check follows the timed interval. Each pair produced identical certificates, summaries and logical work. All seven summaries also matched the [original experiment](../../../qa/integration/beilinson-soule/reduction/benchmarks/linear-pairs.json).

| Input | Baseline ms | Merged ms | Ratio of wall medians | Baseline CPU ms | Merged CPU ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| local-c6 | 49.84 | 26.41 | 1.89× | 16.27 | 10.41 |
| split-r12 | 214.69 | 89.88 | 2.39× | 89.19 | 38.17 |
| literal-r12 | 278.28 | 150.00 | 1.86× | 121.39 | 62.82 |
| odd-sums | 20.39 | 16.52 | 1.23× | 9.41 | 5.49 |
| rank-six | 916.10 | 266.08 | 3.44× | 256.88 | 75.28 |
| elliptic-d5 | 213.74 | 98.30 | 2.17× | 57.60 | 28.68 |
| split-r13 | 9,859.71 | 3,260.68 | 3.02× | 2,935.23 | 1,043.75 |

The largest window still leaves all 15 targets individually obstructed under its supplied relations. Its certificate is identical even though less time was spent producing it. See [the reduction and its assumptions](../../../docs/linear-performance-study.md).

## Forward arithmetic on disclosed inputs

The [aggregate](forward.json) covers the original 704 synthetic inputs and 32 wider cases. We matched the external bundle's SHA-256 to the [archived record](../alpha4/forward.json) and verified both bundled arithmetic modules byte for byte against merged main. Four workers repeated the five timing batches, memory runs, certificate checks and deterministic replay. The 4,832 method results matched the original digest. The checks admitted 1,472 certificates and rejected 1,472 altered controls.

On the 216 structured matrices, forcing the quotient used 67.5% fewer charged operations and 60.3% less wall time than the engine's direct method, using geometric means of per-case ratios. It won 173 of 216 wall-time comparisons. The automatic route still took 27.15× the specialized reference time on that family and lost to the corresponding reference on every one of the 736 inputs. Choose the specialized calculation when only a forward value is needed. The reference does less work than the certificate path. These are repeat measurements on known inputs. The separate input archive is required to repeat them.

## Can the combined Rust report run on the repository toolchain?

The measured checkout ran the historical Rust benchmark with the earlier compiler selected for both stages. The default combined command tried to join a core run on Rust 1.100.1 with a capacity probe forced to 1.85.1. The equality check correctly rejected that mix. The [driver correction](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/f06c98d7b2813cbad73c7bd9422d1fc2ac329d91) uses the active compiler for both and keeps the equality check. The standalone probe still supports historical toolchains.

The [combined report](combined.json) is a separate validation on that follow-up commit. Only the machine name was removed. It records **27,000 accepted calls and 3,000 expected domain rejections** across 30 batches, plus five samples for each of five capacity operations. For example, the 32-row Hilbert determinant hit the native capacity limit at `EliminationProduct` and the wider calculation returned the exact fraction with a 1,966-bit denominator. On this run their medians were 45.027 µs and 12.117 ms respectively. The two outcomes differ, so the shorter time describes early refusal.

The first rebuild of the probe was killed under load. The completed run reused the checkout's own release target. From a clean checkout of the driver revision on Linux, run the following with Rust 1.100.1.

```sh
ENCABULATOR_PROBE_TARGET="$PWD/target" CARGO_BUILD_JOBS=1 taskset -c 6 \
  python3 -B verification/run_benchmarks.py --p24-trials 5
```

## Repeat the checkout measurements

Use a full Git checkout and the [research runtime](../../../companions/mcp/README.md) with its native bridge. Set `ENCABULATOR_NATIVE` to an absolute path. Use the same binary for the two planner versions. Replace the CPU numbers with available logical CPUs on your Linux machine. The scripts validate answers independently of clock values.

```bash
set -eu
out=$(mktemp -d)
git worktree add --detach "$out/measured" a598844914bbc272e6ca3da66e9015ff86b64d77
git worktree add --detach "$out/previous" 71b0f1bd70a7ddf59f9c5dd745534842e53508bb
git worktree add --detach "$out/earlier" d5c6fc410671c50657682a88e606fdebc527e5db
cd "$out/measured"
export ENCABULATOR_SOURCE="$PWD"
taskset -c 7 python -IB verification/measure_research_audit.py --baseline "$out/previous" --planner --pairs 8 > "$out/audit.json"
taskset -c 8 python -IB verification/measure_research_audit.py --baseline "$out/previous" --planner --pairs 16 > "$out/replication.json"
taskset -c 7 python -IB qa/integration/tensor-transfer/self_study.py --base "$out/earlier" --pairs 16 > "$out/tensor.json"
python -IB companions/mcp/tests/audit_recurrence.py > "$out/oracle.json"
for tree in earlier measured; do
  cargo +1.100.1 build --release --locked --bin encabulator-linear \
    --manifest-path "$out/$tree/companions/mcp/native/Cargo.toml" --target-dir "$out/bin-$tree"
done
d=qa/integration/beilinson-soule/reduction
taskset -c 6 python -IB "$d/compare_linear.py" "$out/bin-earlier/release/encabulator-linear" \
  "$out/bin-measured/release/encabulator-linear" --repeat 6 > "$out/six-inputs.json"
```

For the seventh input use the [pinned Beilinson–Soulé export](../../../docs/linear-performance-study.md#replay) and add `--r13` with that directory to the last command. The comparison refuses an input digest mismatch. The same script checks both summaries and certificate bytes before reporting timings.

In the checkout containing **this report**, run `python -IB verification/test_measured_main.py` to check the stored primary samples against the earlier results. This check compares fixed evidence and arithmetic summaries. It places no minimum on the speedups.
