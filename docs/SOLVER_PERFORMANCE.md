# Solver measurements

## Alpha 13 decisions and replay

Start with the [17-question comparison](../verification/measurements/alpha13/RESULTS.md#seventeen-matched-questions) for the measured cost of composing a proof. B07 tests parameter and energy decisions. B11 tests an inverse with a certified infinite tail. C06 requires a single arithmetic window for all the witnesses. The implementations use different proof formats. The report lists each decision, offline disposition and construction and review time separately.

On the [72-case holdout](../verification/measurements/alpha13/samples/installed/holdout.json), adaptive selection decided 45 cases against 36 on the direct route. It needed 12 extra attempts. The [causal suite](../verification/measurements/alpha13/RESULTS.md#causal-search) tests a different question. Here one-way projection and a finite nonseparation witness resolved the original 96 open automatic cases. Six targets were positive and 114 had obstructions. These checks cover the sampled direct sums. A proof of nonseparation on one target says nothing about a different target.

For interface costs, use the [dispatch panel](../verification/measurements/alpha13/RESULTS.md#concurrent-clients). For fixed-precision arithmetic, use the [structured action](../verification/measurements/alpha13/RESULTS.md#synthetic-action). Reproduce both from the [measurement guide](../verification/measurements/alpha13/README.md).

See the [alpha.12 rerun](../verification/measurements/alpha12/README.md) for the installed goal batches, matched holdout and native rank grid.

## Earlier solver baselines

Renewed on [the causal solver update](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md) with [raw observations](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/results/closure.json). The [earlier measurements](../verification/measurements/pr64/results/solver.json) remain available for provenance. Measured on a shared Linux x86-64 host on 28 December 2026 with Rust 1.100.1 in release mode. The executable fixes the dimensions, columns, targets and expected comparisons. This is a new workload alongside the [alpha.9 study](../verification/measurements/alpha9/README.md). It does not replace that baseline.

Run the following from the repository root after fetching the locked crates.

```sh
cargo run --release --locked --offline \
  --manifest-path companions/solver/Cargo.toml --example measure
```

Each short workload uses 32 trials after one warm-up per mode. The driver alternates which method runs first. The timer includes source assembly, exact solution and Rust replay. The separate recheck uses the stored answer. Parsing, MCP startup and Python checks are excluded. The process high-water mark was 4,796 KiB on Linux for the complete run. The driver reports raw samples and the process high-water mark if available.

For comparisons of standalone calls, hand-assembled proofs and automatic selection with and without method history, see the [composition campaign](SOLVER_COMPOSITION.md#reproducible-comparisons). Those measurements include the cost of checking the selected graph. The single-provider results below have their own timing boundaries.

## Single targets

The diagonal case solves $2 I_n x=e_1$. The coupled case joins consecutive pairs with a rational off-diagonal entry. The deficient case duplicates a column and leaves the target row unsupported. The connected case is bidiagonal with the last unit target. All direct and automatic answers agreed, including the negative case. Times are microseconds. IQR is the difference of the order statistics at zero-based indices 24 and 8.

| Shape | n | Direct median | Direct IQR | Auto median | Auto IQR | Auto recheck |
|---|---:|---:|---:|---:|---:|---:|
| diagonal | 8 | 76.2 | 4.0 | 63.1 | 5.5 | 28.2 |
| diagonal | 64 | 388.0 | 40.2 | 285.2 | 37.1 | 138.8 |
| diagonal | 256 | 1,574.6 | 71.5 | 1,012.9 | 50.8 | 467.8 |
| coupled pairs | 64 | 549.1 | 239.9 | 517.0 | 230.4 | 279.5 |
| deficient | 64 | 539.5 | 40.7 | 424.5 | 40.8 | 196.0 |
| connected | 64 | 1,518.1 | 125.3 | 1,550.0 | 178.8 | 291.4 |

For a partial matching, direct division avoids a separate matrix per singleton. A disconnected block with an entirely zero target uses the zero solution. Isolated target rows and full recombination still undergo verification. In the connected case automatic selection also checks connectivity before using sparse elimination. It took more time here. Use direct mode when the support is already known to be connected.

## Shared right-hand sides

For $2I_{64}$ and the first twelve unit vectors, all twelve answers were positive. Twelve separate solves took 4.175 ms. One shared reduction including replay took 0.801 ms. The 3,999-byte answer took 0.319 ms to check separately. The [implementation](../companions/solver/src/relation.rs) computes the matrix digest once per phase and binds each target separately.

These are measurements of one fixture on a shared host. Separate calls repeat assembly. The observed ratio is not a general factorization speedup.

## Independent MCP batches

The [batch driver](../companions/mcp/tests/benchmark_goal_batches.py) alternates a fresh worker and the local Python callable on identical questions at concurrency one. Each valid item must match its complete individually checked receipt. The negative control replaces the second of four inputs with an invalid argument and checks every other receipt. See the [decisions, CPU and wall times](../verification/measurements/goal-batches.json).

The following measurements cover five pairs on a shared Linux x86-64 host with Python 3.12.16 and a debug native binary on 28 December 2026. Times are milliseconds per complete call. The nearest-rank p95 is the slowest of the five observations. Host load varied considerably, so use these data to inspect overhead and receipt equality. They do not predict production speedups. The worker times cover process startup and reply delivery through the pipe. HTTP, stdio JSON-RPC and model latency are excluded.

| Tool | Inputs | Worker median | Worker p95 | Local median | Local p95 | Worker CPU median |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `goal_solve` | Single call | 387.8 | 558.0 | 77.8 | 146.5 | 378.4 |
| `goal_solve` | Batch of one | 462.9 | 1206.6 | 119.1 | 224.4 | 452.2 |
| `goal_solve` | Four identical | 283.2 | 431.6 | 64.2 | 83.3 | 276.4 |
| `goal_solve` | Four distinct | 329.3 | 487.6 | 93.8 | 114.2 | 319.2 |
| `goal_solve` | Three valid, one invalid | 602.1 | 1007.3 | 155.0 | 211.8 | 367.7 |
| `case_replay` | Single call | 711.4 | 900.4 | 189.1 | 205.5 | 399.7 |
| `case_replay` | Batch of one | 408.6 | 595.8 | 87.3 | 175.2 | 357.9 |
| `case_replay` | Four identical | 853.8 | 1263.2 | 254.6 | 439.6 | 433.6 |
| `case_replay` | Four distinct | 842.2 | 1080.5 | 251.6 | 291.7 | 433.7 |
| `case_replay` | Three valid, one invalid | 730.8 | 1275.7 | 205.6 | 300.9 | 465.0 |

Separate probes measured median worker interpreter and solver imports at 248.8 ms, a native planning process at 9.2 ms, native construction including Rust checking at 9.6 ms and Python checking with an imported checker at 0.3 ms. Serialization and decoding took 0.1–0.6 ms at the median across these inputs. The probes have overlapping work. Peak RSS was 50,188 KiB for the driver and 49,916 KiB for a child. CPU includes the caller and its children. Each replay keeps a separate budget, including when a batch reuses imported checker code or identical native proposal bytes.

To reproduce in an environment with the MCP dependencies, point `ENCABULATOR_NATIVE` at a matching executable and run the following command at the repository root.

```sh
PYTHONPATH=companions/mcp/src python3 -B companions/mcp/tests/benchmark_goal_batches.py --repeats 5
```

## Earlier workloads

The [post-merge Rust comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64-rust/README.md) reruns the common 19 core and 29 profile operations, includes 64 additional profile pairs and checks 12 new operations. The [end-to-end replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md) covers discovery, study, packaging and proof workloads.

Using [the first integrated tree](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/44533be79585ba3bffae23d3e767a6ac1b4ba25b) we compared all 19 core and 29 common profile calls with [the published alpha.9 tree](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff) in 16 alternating pairs on Rust 1.85.1. The underlying core and profile implementations did not change in the subsequent companion work. The separate 2,000-square rank stress test on Rust 1.100.1 certified rank 1,998 in 19.482 s and finished checking at 21.865 s. This run covers selected historical suites. It does not update the entire alpha.9 measurement archive.

## Transport and domain campaigns

On [the original 48 questions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#current-solver-and-transport-clocks), the solver gave 26 positive and 22 negative decisions. Median offline solve and replay on the primary panel took 12.28 ms and 2.26 ms respectively. The parameter control took 15.96 ms and 3.21 ms. The two seeds share the same 24 templates. The replay includes the new proof paths for pivot selection, shears and projected obstructions.

The [installed client test](../companions/solver/tests/end_to_end.py) records native CLI time, MCP solve time and native-free replay time for all 70 methods. See the [Alpha 13 measurements](../verification/measurements/alpha13/README.md) for the repeated performance runs. Its last line is machine-readable JSON. Each method runs once, so these measurements are integration observations. On the original 52-method panel, the largest compact answer measured 5,703 bytes and the largest compact replay arguments measured 18,846 bytes. They are payload sizes before protocol envelopes. Tool transport enforces complete encoded sizes.

For the larger workloads see the [signed grids and flags](SOLVER_ELLIPTIC.md), [window and moment timings](SOLVER_ZETA.md) and [filtered examples](SOLVER_HOMOLOGICAL.md). In particular, prefix level 7 belongs in the offline workflow. Its independently checked maximum over 98 tests says nothing about a uniform tail estimate.
