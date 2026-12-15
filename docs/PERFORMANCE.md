# Mathematical evaluation and performance

## Alpha.3 and the alpha.4 source candidate

The 15 December 2026 rerun found **no clear speed change in the existing Rust arithmetic**. The material gains were in generating and checking new research problems. Those operations first appeared in the alpha.4 source branch, so they have a separate baseline.

### Workloads available in both versions

The comparison used [alpha.3](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/c30854aaafbf9f6f29304fc752734cf9ab77c053) and [the measured alpha.4 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/f1463d7705ccd203c37406f1ebaa0f3daf965646) on one logical CPU of a shared Linux x86-64 AMD EPYC 9V74 host. Rust 1.85.1 used release mode. Node used 24.24.0. Negative changes mean less wall time.

| Suite | Matched workloads | Alternating pairs per workload | Median paired change across workloads |
|---|---:|---:|---:|
| Rust core, including one expected capacity refusal | 19 | 16 | −0.08% |
| Six optional Rust profiles | 29 | 16 | +0.13% |
| Node proof planning and checking | 6 goals × 2 stages | 9 | −2.34% |

Each workload gets equal weight. We took the median candidate-to-baseline ratio within each workload, then the median across workloads. Both builds returned the same expected results and the Node proofs had identical bytes. The arithmetic implementations in the core and six profiles were unchanged. Small shifts on this shared host varied between runs. For example, an apparent 19.8% gain on the sparsest lattice case disappeared when both probes used identical compilation flags and omitted the extra layout trials.

The two strategy policies reproduced the same proof, work and stop records on both builds. At 600 construction units, `qualified` verified 1,233 of 3,456 held-out ordered goals and `quotient-auto` verified 1,554. The 321 extra completions come from choosing the policy and were already available in alpha.3.

### Research workloads before and after the optimization pass

These are median process CPU seconds from three alternating pairs between [the earlier alpha.4 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/187d2065baf07a6898fdcc1854bb1a07a7386473) and `f1463d7` on the same host. Each pair used fresh Python 3.12.16 processes. Reductions compare the two medians. The three filters use height 4,096.

| Workload | Before (s) | After (s) | CPU time saved |
|---|---:|---:|---:|
| Generate 28,672 Möbius cells across seven ratios | 7.064 | 1.701 | 75.9% |
| Replay 63 arithmetic packets independently | 3.781 | 2.907 | 23.1% |
| Search for a filter at 7/6 | 2.887 | 2.550 | 11.7% |
| Search for a filter at 33/32 | 2.669 | 2.188 | 18.0% |
| Search for a filter at 9/8 | 0.579 | 0.427 | 26.2% |
| Sum 1,048,576 ordered products with dense signed weights | 14.704 | 9.321 | 36.6% |

Median peak resident memory through cell generation fell from 145,644 to 79,308 KiB (45.5%). Cell hashes, proof conclusions, replay charges, filter witnesses and the dense result agreed. Three separate scaled ties that previously stayed open now verified exactly. They are excluded from the timing comparisons because their outcomes changed.

### Repeat the measurements

The source checkout includes the reports in `verification/measurements/alpha4/`. Run the following in Bash with Python 3.12, Rust 1.85.1 and Node 22 or later. Use a clean checkout with both measured revisions in its Git history. The probes build in separate temporary directories.

```sh
(
set -eu
out=$(mktemp -d)
echo "Comparison files in $out"
git worktree add --detach "$out/base" c30854aaafbf9f6f29304fc752734cf9ab77c053
git worktree add --detach "$out/candidate" f1463d7705ccd203c37406f1ebaa0f3daf965646
for tree in "$out/base" "$out/candidate"; do
  cargo +1.85.1 fetch --locked --manifest-path "$tree/profiles/arbitrary-precision/Cargo.toml"
done
python3 -B verification/compare_core.py "$out/base" "$out/candidate" --out "$out/core.json"
python3 -B verification/compare_optional_profiles.py "$out/base" "$out/candidate" --common-only --out "$out/profiles.json"
cp verification/compare_node_proofs.mjs "$out/candidate/verification/"
node "$out/candidate/verification/compare_node_proofs.mjs" "$out/base" --include-complement > "$out/node.json"
git -C "$out/candidate" restore verification/compare_node_proofs.mjs
git worktree remove "$out/base"
git worktree remove "$out/candidate"
)
```

Use `--common-only` for like-for-like profiles. The default retains the historical five extra candidate layout trials. Use `--include-complement` when both Node versions can check the spectral complement. The original alpha.1 runner measured that goal on the candidate alone.

Run `python -B verification/replay_integration.py --shard finite --samples paired.json` from a checkout with the alpha.3 history. The [research guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_METHODS.md) lists the dependencies. The output contains two panels.

- `core` compares the pinned alpha.3 commit with the current commit over 19 workloads on the same host. Both copies use the same fixtures, 16 alternating pairs and independent build directories.
- `research` compares direct and automatic routing under equal limits, with fresh worker processes for warm-ups and 16 alternating pairs on each of six inputs. It records work, elapsed time, memory and answer status. A refusal and a solution cannot be compared as equivalent results.

The 24 protected inputs retain their expected answers. Use `python -B verification/compare_research_routes.py --protected` for that check alone. Timing never changes solver policy. The historical measurements below retain their original release identities.

Evaluate the Encabulator as both research-derived mathematical machinery and executable software. First identify what information a problem supplies, what conclusion is required and what proof obligations remain. Then compare methods that answer the same question from the same information. The [contribution catalogue](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) concerns mathematical and architectural contributions; this page separates those claims from measurements of search coverage, capacity and runtime.

## Questions the evidence can answer

| Research question | Relevant evidence | Appropriate comparison |
| --- | --- | --- |
| Can mathematical structure remove the need to materialize an object? | [Hidden-rank derivation and certificate](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md); an attaining construction and exclusion of every smaller rank | Other exact methods using the same trace, norm and positive-index constraints, including optimized spectral bounds |
| Can a smaller representation preserve a requested output? | [Observable-reduction study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/README.md); invariance, dimension and adversarial controls | Structure-aware observable or reachable-space reductions; include the cost of obtaining a representation |
| Does a search policy finish more proofs under a fixed allowance? | [Observable campaign and ablation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md); completions, charged work, wall time and verifier cost | Policies in the same engine with the same problems, ordering, arithmetic limits and budget |
| Does accumulated knowledge help discover new laws? | [Ten-generation recurrence study](#discovery-versus-replay); held-out results, conventional baselines and transfer interventions | Fresh search on the same models; supplied-answer replay is a separate task |
| Is a mathematical conclusion established at the claimed scope? | [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md); written arguments, kernel checks, finite certificates and explicit assumptions | Compare the statements proved, including domains and conditional premises, before comparing counts |
| Is an implementation faster or able to represent a larger exact result? | [Paired version measurements](#alpha1-and-alpha2-on-the-same-inputs) and [capacity checks](#p24-capacity-checks) | Identical inputs, outcomes, representations, hardware and timing boundaries |

## Structural reduction and avoided computation

The hidden-rank example starts with aggregate constraints on unknown Hermitian matrices in dimension $10^9$. The scalar optimizer establishes minimum feasible rank **999,900**. A separate **266-byte certificate** records a diagonal attainment witness and dual slopes excluding every smaller rank. The input goal, checker and mathematical derivation are additional information. The [recorded result](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/7652cb5d94b56928b2fafe29a24642600b0c4274/qa/analysis/samples/31-hidden-rank.result.json) identifies the exact constraints and conclusion.

The hypothetical dense representation would have $10^{18}$ entries, but no such matrix is supplied or reconstructed. Dividing that entry count by certificate bytes measures neither data compression nor a speedup. Computing the rank of a supplied dense matrix is a different input problem. A useful baseline receives the same scalar summaries and may use the same known rank–trace inequalities. Report separately the dimension, scalar bit lengths, rank-search probes, construction time, checker time and proof bytes.

The [observable study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/README.md) similarly reports a rank-four representation for a synthetic signed-cycle family of dimension 268,435,456. Changing one sign can require full dimension. The dimension ratio describes a family-specific invariant structure, not a measured runtime ratio. Factorized-input experiments also begin with supplied factors. Tests of discovering structure must charge any search or preprocessing needed to obtain those factors.

## Search coverage and computational cost

In the [held-out campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#decision), `quotient-auto` completed 1,554 of 3,456 ordered goals at 600 construction units; `qualified` completed 1,233. The 321 extra successes comprise **51** from checking only free residual columns and **270** from quotient routing. The paired coverage gain was **9.29 percentage points**, with a recorded 95% bootstrap interval of **8.07–10.68 points**.

That improvement consumed more CPU time across all attempts: verified goals per CPU hour fell from **265,125 to 236,821**, and p95 wall time rose from **18.31 to 24.51 ms**. At a construction budget of 100,000, every policy completed every case. The default remains `qualified`. These outcomes motivate a choice between coverage under the engine's work accounting and throughput on those synthetic families; they do not establish a general speed advantage.

The [forced-value example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs) answers **5,952** despite incomplete input information. It uses 274 construction work units, 240 separately accounted auxiliary units and 438 units for independent replay. Preserve those boundaries when reporting the 300-unit construction limit. A failed search leaves the question open; it does not establish mathematical infeasibility.

For fixed execution workloads, the [Rust example](../examples/math_benchmark.rs) times ten mathematical operations. The optional P24 probe tests larger exact-capacity boundaries. The protocols below preserve the existing measurements and their source revisions.

## Discovery versus replay

The [ten-generation study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/research/accumulation/README.md) asked how often different search strategies **found** a law on the same 50 unseen systems. The [Rust replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md#replay-the-research-result) asks whether **supplied** laws hold and have minimum degree.

| Experiment | Result on the 50 systems |
| --- | --- |
| Static search at generation 10 | 29 verified |
| Reuse of stored facts | 27 verified |
| Reuse of executable mathematical methods | 34 verified |
| Conventional reuse | 47 verified |
| Full Hankel solve and rational Berlekamp–Massey | 50 verified by each |
| Rust replay of the archived answers | 50 minimal laws confirmed and 50 altered laws rejected |

The search using learned methods peaked at 35 in generation one. Excluding the five late-feedback controls leaves both the static and methods runs at 29 of 45. The [per-generation results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/research/accumulation/analysis/growth.csv) show why one successful transfer is insufficient evidence of sustained improvement. The paired timings below were recorded before the three Rust recurrence libraries were added.

## Alpha.1 and alpha.2 on the same inputs

The strongest repeatable gains in the core were in **wide exact determinants and Sylvester certificates**. Both versions returned the same exact results. Applications dominated by small fractions should expect much less change. For example, adding two rationals took about 23 ns in both builds.

The comparison used [alpha.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa) and [the alpha.2 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/e4eb516643ceeae2cd2cce9cced053bfd22baafe) on 12 December 2026. Each Rust comparison ran on one logical CPU of a shared Linux x86-64 AMD EPYC 7763 host with Rust 1.85.1 in release mode. Other tasks were running on the host. The tables report measured wall time per call.

| Core workload | Alpha.1 median | Alpha.2 median | Paired time change | Alpha.2 faster |
| --- | ---: | ---: | ---: | ---: |
| 32 × 32 Hilbert determinant, 2,048-bit | 178.50 ms | 8.71 ms | −94.73% | 16/16 |
| Construct a dense Sylvester certificate | 146.68 µs | 56.66 µs | −60.41% | 16/16 |
| Check that certificate independently | 114.12 µs | 28.12 µs | −75.25% | 16/16 |
| Signed Cauchy–Binet, 252 subsets | 322.54 µs | 206.52 µs | −30.29% | 11/16 |
| Weighted rational Gram, two equal columns | 230.18 µs | 107.06 µs | −50.58% | 13/16 |
| Weighted rational Gram, distinct columns | 303.77 µs | 210.53 µs | −21.75% | 11/16 |
| Add two rationals | 22.60 ns | 22.54 ns | −0.44% | 9/16 |

After one warm-up per version, the runner alternated which version went first over 16 pairs. A round uses the median of three batch averages for ordinary operations, five individual timings for each P24 operation and one batch average for each 1,024-row Gram input. Integer batches contain 256 calls and rational batches contain eight. The time columns give the median of each version's 16 round values. **Paired change** takes the median of the 16 within-pair ratios, subtracts one and multiplies by 100. Dividing the displayed medians can give a different percentage.

The [19 core cases and raw timings](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/verification/measurements/alpha2/core.json) include the time to refuse Hilbert-32 at native width. Compare that refusal only to another refusal. See [exact outputs and memory requirements](#p24-capacity-checks) for the calculation that completed.

### Where structure makes a difference

The [six optional profiles](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/verification/measurements/alpha2/profiles.json) contributed 29 paired workloads. The diagonal and dense matrix cases below have the same dimensions. Sparsity and the type of the entries change which operations the implementation can skip.

| Optional workload | Alpha.1 median | Alpha.2 median | Paired time change | Alpha.2 faster |
| --- | ---: | ---: | ---: | ---: |
| Validated real, identity preconditioner | 13.54 ms | 69.99 µs | −99.44% | 16/16 |
| Validated real, dense preconditioner | 14.59 ms | 1.48 ms | −89.21% | 16/16 |
| Exact complex matrix-vector product, real diagonal | 685.54 µs | 12.67 µs | −98.47% | 16/16 |
| Same shape, dense real entries | 712.75 µs | 353.57 µs | −47.68% | 16/16 |
| Same shape, dense complex entries | 736.25 µs | 779.58 µs | +3.95% | 5/16 |
| Integer lattice boundary check, 1 nonzero per row | 1.53 ms | 273.15 µs | −83.91% | 16/16 |
| Same check, 48 nonzeros per row | 1.39 ms | 2.01 ms | +0.16% | 8/16 |
| Full sphere count check, dimension 1, alphabet 128 | 2.25 ms | 62.28 µs | −96.93% | 16/16 |
| Modular product, 16 of 256 left coefficients nonzero | 307.18 µs | 19.00 µs | −94.86% | 16/16 |
| Add fractions with the same 4,096-bit denominator | 122.95 µs | 150.31 µs | +2.67% | 7/16 |

Both validated-real trials used the same 32 × 32 identity system and an exact all-ones solution. Only the preconditioner changed, from identity to one with off-diagonal entries of 1/1,000. The complex products were 32 × 32, the boundary checks 64 × 64 and the modular products used modulus 1,000,000,007. The small increases varied across runs. Recheck dense inputs on your own hardware before choosing a path.

Five additional comparisons used only alpha.2, with the original implementation measured first each time. For a 64 × 64 term polynomial product, providing scratch space reduced the median from 4.45 ms to 688.39 µs (−83.45% paired, 16/16). This measures the benefit of a different API and more caller memory on that input. The other four comparisons cover packed and rectangular sphere tables.

### Proof construction and search

For a 24-dimensional positivity problem, replay with a supplied shifted factor took **27.20 ms on alpha.1 and 10.01 ms on alpha.2**. All nine pairs favored alpha.2. Both versions accepted the same 29,629-byte proof. LDL planning favored alpha.2 in only four pairs. See [all six Node examples and samples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/verification/PROOF_CONSTRUCTION_COMPARISON.md#node-proof-runtime).

Search quality has another dimension. For an [observable with missing information](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs), an alternative search policy can finish within a work limit even when it takes more CPU time. The [campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#decision) compares policies within alpha.2. The [analytical examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md#what-the-measurements-show) cover rank bounds and proof graphs with no alpha.1 counterpart.

### Reproduce the paired Rust measurements

Run in Bash from a full checkout containing the [comparison scripts](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/78742b2311392f5046ca0cc94400d14b13d30992/verification) and both commits. Use Python 3.12 and Rust 1.85.1. The fetch step prepares the optional arbitrary-precision dependencies. The core comparison works offline without that step. Keep the two source trees clean and write the reports outside them.

```sh
(
set -eu
out=$(mktemp -d)
echo "Comparison files in $out"
git worktree add --detach "$out/base" 488b503371d1d573824d6c4b9493afd468dec7fa
git worktree add --detach "$out/candidate" e4eb516643ceeae2cd2cce9cced053bfd22baafe
python3 -B verification/compare_core.py "$out/base" "$out/candidate" --out "$out/core.json"
for tree in "$out/base" "$out/candidate"; do
  cargo +1.85.1 fetch --locked --manifest-path "$tree/profiles/arbitrary-precision/Cargo.toml"
done
python3 -B verification/compare_optional_profiles.py "$out/base" "$out/candidate" --out "$out/profiles.json"
git worktree remove "$out/base"
git worktree remove "$out/candidate"
)
```

On Linux the recorded runs used `taskset -c 1` for the core and `taskset -c 3` for the optional profiles. Use a CPU available to your process. The JSON reports record both Git revisions, source trees, compiler, probe hashes, call counts, execution order and timing samples. Check those identities before comparing runs.

Run `python3 -B verification/test_alpha2_measurements.py` from the checkout containing these reports to recompute the Rust and Node summaries and verify the [forced-value example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs). The tests check the recorded samples without imposing speed thresholds on your machine.

## Reproduce

### Run from the unpacked core crate or a checkout

Run from the directory containing the root `Cargo.toml` with Rust 1.85.1 and a host linker. The example prints tab-separated `BENCHMARK` rows to standard output.

```sh
cargo +1.85.1 run --offline --locked --example math_benchmark -- --smoke
cargo +1.85.1 run --offline --locked --release --example math_benchmark -- --measure
```

| Mode | Batches per case | Calls per batch | Rows | Accepted calls | Expected rejections |
| --- | ---: | ---: | ---: | ---: | ---: |
| `--smoke` | 1 | 1 | 10 | 9 | 1 |
| `--measure` | 3 | 1,000 | 30 | 27,000 | 3,000 |

Only `rational_reject` should fail. It divides by zero and must return `InvalidDomain`. The totals exclude one untimed check per case. The ordinary test suite skips the long measurement.

### Record a report from a Git checkout

The reporting scripts require the [development repository](https://github.com/HMarcusWH/Riemann-Encabulator-2). Start at its root with Python 3.12 or later and the pinned Rust 1.85.1 toolchain. The runner checks for a clean tree, including untracked files, before and after measurement. The first command should print nothing.

```sh
git status --porcelain=v1 --untracked-files=all
git rev-parse HEAD 'HEAD^{tree}'
python3 -B verification/benchmark_reference.py
python3 -B verification/test_benchmark_report.py
python3 -B verification/run_benchmarks.py --p24-trials 5
```

Expect ten reference cases, passing parser tests and `BENCHMARK_REPORT: 30 checked batches` followed by the report path. Each successful run replaces `target/benchmarks/math.json` in the checkout, even with an external `CARGO_TARGET_DIR`. Save a copy before repeating a measurement.

The Python runner always builds in release mode. Omit `--p24-trials 5` for the ten ordinary cases alone, or replace it with `--smoke` for ten single-call batches. The combined runner accepts odd P24 counts from 3 through 31 in measured mode only.

## Correctness and measurement scope

The [independent Fraction calculation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/benchmark_reference.py) checks the [fixture table](../tests/fixtures/benchmark.tsv). The ten cases supplement the 279 inherited operation-level references. They cover rational addition and refusal, matrix products and a quadratic form, polynomial evaluation and interpolation, a positivity certificate, block assembly and extraction, and a static tree value. The Rust example matches the complete result to the fixture before timing and compares every timed result to that first result.

| Report field | How to read it |
| --- | --- |
| `commit`, `tree`, `rustc`, `cargo`, `profile`, `host` | Match the revision to the Git output above. Record the compiler and host alongside every timing. |
| `rows` | Each case has a distinct row for each zero-based batch. Check dimensions, exact result, iterations and acceptance counts first. |
| `elapsed_ns` | Monotonic wall time for a batch, including calls, `black_box`, comparisons, counters and loop overhead. Divide by `iterations` for the **batch average** per checked call. Individual call latencies are unavailable. |
| `setup_ns` | Incremental preparation of inputs and caller buffers, measured once per case and repeated on its rows. Count it once. Some cases reuse earlier inputs. |
| `build_ns` | Time for the example's Cargo build, separate from setup and timed calls. |
| `caller_workspace_bytes` | Size of the explicit output and scratch arrays. Excludes immutable inputs, return values, host machinery and other stack use. See the [API inventory](API.md) and [resource guide](guide/08-errors-and-resources.md). |

## P24 capacity checks

The [capacity probe](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/p24-production-capacity.md) reuses preallocated buffers and times five operations individually. Read `p24.exact` before `p24.operations`. Each `samples_ns` array keeps execution order. The minimum, middle (median) and maximum come from sorting those samples.

| Operation | Expected result |
| --- | --- |
| Hilbert-32, native and wide | Native arithmetic stops at `Capacity(EliminationProduct)`. The 2,048-bit path completes with numerator 1 and a 1,966-bit denominator. The caller supplies 1,056 entries in both cases, occupying 16,896 and 287,232 bytes respectively on this host. |
| Dense Sylvester construction and checking | Two order-four pencils give a rank-16 operator with determinant 212,625. Cap 15 refuses before workspace writes. Construction and independent checking have separate clocks. |
| Signed Cauchy–Binet | Both sides equal 81,431,559,705,600. The logical count includes all 252 subsets, including those with zero weight. Cap 251 refuses before workspace writes. |

## Evidence and limits

The manual Linux [Measured mathematical benchmarks workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/.github/workflows/measured-benchmarks.yml) uses five P24 trials. Download `math-benchmark-<run>-<attempt>` and match `run_id`, `run_attempt`, commit and tree in `math.json` to the chosen run. The separate production preview runs one P24 trial as a smoke check.

Compare equivalent inputs, outcomes, profiles and timing boundaries on the same host. Retain the raw samples. Shared runners, scheduling and clock resolution affect the results. A zero tick can reflect clock granularity. These timings establish no general speed ranking, scaling law or hardware guarantee. No timing threshold determines qualification or publication.
