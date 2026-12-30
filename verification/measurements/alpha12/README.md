# Alpha.12 candidate measurements

Measured [5fc2ce38](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/5fc2ce38db75a8184d9e331f81d5bdeb5347db7c) with MCP 0.10.0, Python 3.12.16 and Rust 1.100.1 on a shared Linux x86-64 host. Timings are local medians. Compare routes within a run. Keep the [earlier development run](../integrated-48.json) and the [alpha.11 proof campaign](../alpha11/README.md) with their own revisions.

## Which route should I use?

The [integrated panel](integrated.json) times complete workloads with isolated workers. Three rounds per route include process startup. All 36 samples reproduced the corresponding expanded witness digest from the earlier run on the same corpus. The last column uses selection for the first three rows and shared windows for the last.

| Workload | Separate calls | Ordinary batch route | Selection or windows |
| --- | ---: | ---: | ---: |
| 8 jets, 2 distinct | 1,109 ms | 142 ms | 108 ms |
| 8 jets, 8 distinct | 1,012 ms | 153 ms | 140 ms |
| 8 wide rational inputs | 1,078 ms | 156 ms | 122 ms |
| 24 blocks | 3,179 ms | 779 ms | 635 ms |

For 24 blocks, three shared windows returned 293,105 bytes against 402,120 separately and 404,643 in ordinary batches. Ordinary batches save worker starts but can add response overhead. The window saved 27.1% of the separate response bytes. Where a caller needs individual full replies, use a batch. For selection, retain the original list and check coverage before treating the frontier as complete. The [seven-sample jet comparison](shtuka.json) uses its own result encoding and clock.

## Latency and coverage

| Test | Result on this revision |
| --- | --- |
| [Worker calls](worker.json) and [stage clocks](stages.json) | 102.885 ms across 40 isolated calls after one warm-up per tool. Cold service startup measured separately at 281.879 ms. |
| [Checked batches](checked_batches.json) | Eight LPs took 127.71 ms together, or 15.96 ms each. A single LP took 106.79 ms. Every batch matched its reference. |
| [Goal construction and case replay](goal_batches.json) | At the eight-item limit the isolated calls took 122.24 ms for construction and 136.36 ms for replay. Read malformed middle items separately. |
| [Recurrence planning](recurrence_batch.json) | Direct planning plus replay of 50 targets took 703 ms. Automatic batching took 714 ms. Both chose 30 Hankel and 20 rational routes. |
| [Adaptive solver](holdout.json) | 45 of 72 decided versus 36. Nine wins, zero regressions, 27 still refused. Attempts rose from 72 to 84 and proof bytes from 50,630 to 59,938. |
| [Guide retrieval](retrieval.json) | On 71 held-out questions, 68 first choices and 71 top-three matches. All 14 controls across both splits stopped. The 28 development and seven alpha.11 additions all ranked first. This tests deterministic retrieval without a model. |

## Rust kernels

[Three release-mode runs](rust.json) record samples for each test in execution order. These clocks exclude MCP. The sparse 2,000 × 2,000 matrix produced rank 1,998 every time. Median construction took 1.259 s and the cumulative time with independent checking was 2.103 s.

| Workload | Median result |
| --- | --- |
| Zero product, size 480 | Dense loop 27.612 ms, indexed 0.078 ms, 960 products formed and 461,280 logical units charged |
| Prepared complex 4 × 4 system, 64 right-hand sides, nonsingular | Setup 3.345 µs, solve 40.931 µs, replay 26.961 µs, repeated calls 260.138 µs |
| Same dimensions, singular | Setup 4.076 µs, solve 36.314 µs, replay 20.951 µs, repeated calls 307.410 µs |
| Solver rank grid | 18.753 ms with 256 rank calls, 5.789 ms incrementally with zero such calls. Peak checked bits rose from 1 to 6. |

## Reproduce

Use a fresh checkout. For a comparable run, fetch and select the measured commit first. Follow the [full installation prerequisites](../../../companions/mcp/README.md#install-from-source). Keep the new results outside the tracked archive.

~~~sh
set -eu
git fetch origin 5fc2ce38db75a8184d9e331f81d5bdeb5347db7c
git checkout --detach 5fc2ce38db75a8184d9e331f81d5bdeb5347db7c
python3 -I companions/mcp/install.py --full
py=./.mcp-local/venv/bin/python
out=$(mktemp -d)
echo "$out"
export OPENBLAS_NUM_THREADS=1
"$py" -IB companions/mcp/tests/benchmark_integrated.py --rounds 3 --output "$out/integrated.json"
"$py" -IB companions/mcp/tests/benchmark_shtuka.py > "$out/shtuka.json"
"$py" -IB companions/mcp/tests/benchmark.py > "$out/worker.json"
"$py" -IB companions/mcp/tests/stage_benchmark.py > "$out/stages.json"
for name in checked_batches goal_batches recurrence_batch
do
  "$py" -IB "companions/mcp/tests/benchmark_$name.py" --repeats 3 > "$out/$name.json"
done
"$py" -IB companions/solver/tests/adaptive_holdout.py "$PWD/.mcp-local/bin/encabulator-solver" > "$out/holdout.json"
"$py" -IB verification/measurements/workflows/retrieval.py --check > "$out/retrieval.json"
~~~

The three Rust commands print the data recorded in `rust.json`. Run them in order three times with Rust 1.100.1. Use `--offline` once the locked dependencies are cached. For the complex test the archive normalizes durations to microseconds.

~~~sh
for round in 1 2 3
do
  cargo +1.100.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --release --locked --test linear -- --ignored --nocapture --test-threads=1
  cargo +1.100.1 test --manifest-path profiles/exact-complex/Cargo.toml --release --locked --test consumers -- --ignored --nocapture --test-threads=1
  cargo +1.100.1 test --manifest-path companions/solver/Cargo.toml --release --locked --lib measure_rank_grid -- --ignored --nocapture --test-threads=1
done
~~~

Compare `corpus_sha256`, each `expanded_sha256`, operation counts and decisions before comparing timings. Re-run the affected panels after changes to an operation, its checker, serialization, planner, worker startup or native implementation. A timing difference alone does not establish a regression. The [release gates](../../../docs/ALPHA12_RELEASE_CHECKLIST.md) also require package and integration evidence.
