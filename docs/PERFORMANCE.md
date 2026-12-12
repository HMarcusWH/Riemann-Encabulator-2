# Fixed mathematical benchmark protocol

Use the [Rust example](../examples/math_benchmark.rs) to check a build and time ten fixed mathematical operations on the host. The optional P24 probe tests larger capacity boundaries. For search algorithms, the [observable study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md) counts how many goals each policy verifies for a fixed work allowance.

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
| Hilbert-32, native and wide | Native arithmetic stops at `Capacity(EliminationProduct)`. The 2,048-bit path completes with numerator 1 and a 1,966-bit denominator. The two times describe **different outcomes**. |
| Dense Sylvester construction and checking | Two order-four pencils give a rank-16 operator with determinant 212,625. Cap 15 refuses before workspace writes. Construction and independent checking have separate clocks. |
| Signed Cauchy–Binet | Both sides equal 81,431,559,705,600. The logical count includes all 252 subsets, including those with zero weight. Cap 251 refuses before workspace writes. |

## Evidence and limits

The manual Linux [Measured mathematical benchmarks workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/.github/workflows/measured-benchmarks.yml) uses five P24 trials. Download `math-benchmark-<run>-<attempt>` and match `run_id`, `run_attempt`, commit and tree in `math.json` to the chosen run. The separate production preview runs one P24 trial as a smoke check.

Compare equivalent inputs, outcomes, profiles and timing boundaries on the same host. Retain the raw samples. Shared runners, scheduling and clock resolution affect the results. A zero tick can reflect clock granularity. These timings establish no general speed ranking, scaling law or hardware guarantee. No timing threshold determines qualification or publication.
