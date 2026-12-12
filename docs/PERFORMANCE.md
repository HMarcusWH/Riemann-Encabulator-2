# Fixed mathematical benchmark protocol

This host-only harness measures the library's existing ordinary finite mathematical operations. It makes no application-specific performance, superiority, hardware-certification, or asymptotic extrapolation claim. The harness does not optimize or replace a core algorithm.

## Reproduce

From an unpacked source package with Rust 1.85.1, the direct Rust example supports:

```sh
cargo +1.85.1 run --offline --locked --example math_benchmark -- --smoke
cargo +1.85.1 run --offline --locked --release --example math_benchmark -- --measure
```

For the full revision-bound host JSON and independent reference checks, use a clean **development repository** checkout with the pinned toolchain and Python 3.12 or newer. The host verification scripts are intentionally not part of the consumer crate:

```sh
python3 -B verification/benchmark_reference.py
cargo run --offline --locked --example math_benchmark -- --smoke
python3 -B verification/run_benchmarks.py
```

The last command builds the release-profile example and executes the actual compiled host binary. It checks a complete record for all ten fixed cases, each with three batches of 1,000 calls. `--smoke` on the Python runner selects one batch of one invocation per case. The Rust example also supports direct `--smoke` and `--measure` execution. Default ordinary test compilation does not run a long benchmark. The manual **Measured mathematical benchmarks** workflow runs the measured mode on Linux. Production preview keeps a single P24 trial as a smoke check.

## Correctness and measurement scope

The independent [Fraction oracle](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/benchmark_reference.py) specifies the exact results in [supplementary fixtures](../tests/fixtures/benchmark.tsv). These ten examples are additional usability/measurement controls, not replacements for the 279 operation-level mapped reference cases. The Rust harness checks the full result against its reference before timing and checks every timed result against that preflight result. Rejection of division by zero is the expected error case; the report records accepted and rejected counts separately. The matrix, polynomial, certificate, block and static tree cases have fixed manufactured inputs. Neither timing nor a passing sample proves a general mathematical contract.

The elapsed value is wall-clock monotonic nanoseconds for each batch, **including invocation, `black_box`, result comparison, count updates and loop overhead**. It is not an isolated CPU-cycle estimate. Setup times describe incremental construction of inputs and caller buffers for each workload; a workload that reuses an earlier input does not charge construction twice. The Python wrapper separately records build time, not included in batch time. The preflight is outside the timed interval. No subtraction of guessed overhead, adaptive workload tuning or cross-language speed ratio is used. Zero elapsed ticks are permitted on coarse clocks and do not imply zero execution time. No fixed throughput or timing threshold is a qualification gate.

The generated ignored `target/benchmarks/math.json` binds observations to the checked commit/tree, toolchain and release profile, host metadata, run/attempt when in CI, input dimensions, batch counts, exact expected outputs and elapsed/setup nanoseconds. `caller_workspace_bytes` is the measured `size_of_val` of explicit output/scratch arrays used by the case, excluding immutable inputs, return values and host machinery. It is not a stack high-water measurement. Core resource bounds are documented in [API and resource inventory](API.md) and the operation contracts. Host allocations for formatting, process execution and recording are outside the `no_std` core.

## Evidence and limits

To measure a candidate, dispatch **Measured mathematical benchmarks** at the desired revision. Download its `math-benchmark-<run>-<attempt>` artifact and inspect `math.json`. Check the commit, tree, run, attempt and exact results before interpreting the timings. CI runner sharing, compiler settings, scheduling and clock resolution affect repeatability.

The workflow runs `python3 -B verification/run_benchmarks.py --p24-trials 5`. This adds five raw observations per operation under `p24.operations`, in execution order, with the minimum, middle and maximum computed from sorted samples. The P24 probe independently checks the Hilbert-32 capacity result, dense Sylvester construction and verification, and signed Cauchy–Binet equality before the report is written. Its times measure individual calls. Compare them separately from the thousand-call math batches. A comparative performance claim would require a separately specified equivalent baseline and controlled experiments. The existing reference tests remain correctness gates, not a language-speed comparison. The host record and its parser checks do not authenticate an E6 review or grant publication permission.
