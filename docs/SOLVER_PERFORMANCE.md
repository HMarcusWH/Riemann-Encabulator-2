# Solver measurements

Measured on a shared Linux x86-64 host on 28 December 2026 with Rust 1.100.1 in release mode. The executable fixes the dimensions, columns, targets and expected comparisons. This is a new workload alongside the [alpha.9 study](../verification/measurements/alpha9/README.md). It does not replace that baseline.

Run the following from the repository root after fetching the locked crates.

```sh
cargo run --release --locked --offline \
  --manifest-path companions/solver/Cargo.toml --example measure
```

Each result is the median of eleven in-process calls after a warm-up. The timer includes source assembly, exact solution and Rust replay. The separate recheck column measures a fresh Rust check of the stored result. Parsing, MCP worker startup and Python checks are excluded.

## Disjoint support

For $2I_n x=e_1$ the entries occupy separate rows and columns. The general component method initially constructed a separate matrix for each of the $n$ singleton components and spent more time than direct elimination in all three test sizes. The optimized route detects a partial matching, divides by the matched entries and examines unmatched target rows. This works for rectangular systems as well. Rust and Python still verify every original equation.

| n | Sparse solve, µs | Automatic solve, µs | Automatic recheck, µs |
| ---: | ---: | ---: | ---: |
| 8 | 50.1 | 34.1 | 18.2 |
| 64 | 272.7 | 224.2 | 90.8 |
| 256 | 2,081.8 | 1,516.5 | 346.0 |

## Shared right-hand sides

For $2I_{64}$ and the first twelve unit vectors, all twelve answers were positive. Twelve separate sparse solves took 8.258 ms. One shared reduction with independent target witnesses took 0.880 ms, including replay. The 3,999-byte answer took 0.212 ms to check separately. The [implementation](../companions/solver/src/relation.rs) computes the matrix digest once per phase and binds every right-hand side separately.

The comparison includes repeated assembly for independent requests. It does not isolate a factorization speedup. Host contention can materially change short timings. Re-run the [driver](../companions/solver/examples/measure.rs) on the intended workload before choosing a route.

## Transport and domain campaigns

The [installed client test](../companions/solver/tests/end_to_end.py) records native CLI time, MCP solve time and native-free replay time for each of the 37 methods. Its last line is machine-readable JSON. Each method runs once, so these measurements are integration observations. The largest compact answer measured 5,703 bytes and the largest compact replay arguments measured 18,846 bytes. They are payload sizes before protocol envelopes. Tool transport enforces complete encoded sizes.

For the larger workloads see the [signed grids and flags](SOLVER_ELLIPTIC.md), [window and moment timings](SOLVER_ZETA.md) and [filtered examples](SOLVER_HOMOLOGICAL.md). In particular, prefix level 7 belongs in the offline workflow. Its independently checked maximum over 98 tests says nothing about a uniform tail estimate.
