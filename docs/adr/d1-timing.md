# D1 matched exact solve timing protocol

This protocol applies the owner's decision rule to the selected solve workloads. “If the more complex arithmetic does the job and no cheaper alternative (for the same operation) is available, implement it and log it as heavy.” A qualifying lane must solve the same exact problem within the pinned arithmetic and storage or lift budgets and pass the same original-coordinate check. Adopt a required more complex path when the supported operation needs it and no cheaper measured qualifying alternative is available. Record that operation as heavy. Use the simplest qualifying path where overlapping samples, conflicting resource measurements or unmeasured total memory leave cost ordering unresolved. The protocol sets no percentage target or universal dispatch threshold. [Timing protocol](../../verification/d1_timing_protocol.json) · [D1 capacity protocol](../../verification/d1_protocol.json)

## Workloads and sample plan

The protocol pins the D1 fixture generator and exact selected stream through SHA-256 digests. Every selected case is a square full-rank system with at least one RHS. Row clearing covers the coefficient matrix and every RHS. The solution uses reduced rational components in variable-major order. The pinned source fixture compares these results with independent `Fraction` calculations in the original rational problem. Every timed call is also checked with the shared exact residual verifier in the equivalent row-cleared integer coordinates. The driver joins each returned solution with the independent oracle outside both timed intervals.

| Workload | Iterations per lane in each round |
| --- | ---: |
| Rational metric pencil with two RHS columns | 64 |
| Confluent Hermite order 10 | 8 |
| Seeded banded order 12 | 8 |
| Seeded dense order 16 | 4 |
| Hilbert order 13 with the intended RHS | 4 |
| Hilbert order 32 with the intended RHS | 3 |

Run the four lanes in one worker process on the lowest allowed logical CPU using the pinned Rust 1.85.1 compiler, `x86_64-unknown-linux-gnu`, and optimization level 3. The four lanes are Bareiss with fixed, strided and packed cells, and adaptive Dixon. Every workload gets four unmeasured warmup rounds and twelve measured rounds. Rotate the first lane by one position per round. Each lane occupies every order position equally often. Instances of the solve are cold with respect to the solver's matrix and factors. Repeated RHSs inside one call share the lane's own preparation. OS cache state, system load and CPU frequency can still vary. Treat results as observations on this host and protocol.

## Measured intervals

- **Checked solve.** Start after the fixture is parsed and stop at the ready normalized solution. Include the lane's working storage setup, elimination or modular preparation, all required accepted and provisional checks, normalization, and solver-local storage teardown. The Bareiss route skips determinant extraction and rank reporting. All lanes establish uniqueness as part of the checked solve.
- **Common verifier replay.** Measure a second, separately reported call to the same exact residual verifier on the actual returned solution. This diagnostic is outside the checked solve interval. Dixon's check of provisional reconstructions is part of the algorithm's checked solve interval, even when it needs subsequent lifts.
- **Shared input parse.** Record once per fixture. Reference generation, fixture selection, the oracle's coordinate match, JSON serialization and destruction of the returned value are outside the solve interval.

Keep raw trial totals. The latency summary computes an upward-rounded nanosecond average per iteration for a trial and reports the minimum, 50th and 90th nearest-rank percentiles, and maximum of those averages across rounds. The samples compare cold verified solves. No factor reuse across independently prepared calls is measured here.

## Resource accounting

For Bareiss, report only the instrumented augmented matrix cells. Include reserved fixed cells or slab plus descriptors, the peak magnitude payload in the cells and the count of words moved by packed compaction. Report the logical memory extents of the parsed scalar input and returned rational value slots separately for all lanes. These extents exclude vector headers, spare capacities and allocator metadata. Arithmetic temporaries, stack, modular storage, verifier scratch and process-wide peak memory await separate instrumentation. The Dixon cell counters are unavailable. These observations cannot establish which route uses less total memory. Any later process-wide measurement needs a separate scope and should report the common baseline and its variation alongside the solver, without subtracting an unrelated run.

## Reproducible entry points

Run the dry check from the repository root with the pinned compiler. It uses no timing clock and exercises one full joined solve and common verifier replay for every lane and fixture. It also checks rejection of tampered expected coordinates and duplicate fixture IDs.

```sh
python3 -B verification/run_d1_timing.py --json target/d1-timing-dry.json
```

The measured command requires exact protocol and implementation digests from the reviewed dry report. Retain the raw JSON report with its toolchain, file digests, fixture identities and raw observations. The same implementation is compiled in both modes.

```sh
python3 -B verification/run_d1_timing.py --measure \
  --protocol-sha256 "$PROTOCOL_SHA256" \
  --implementation-sha256 "$IMPLEMENTATION_SHA256" \
  --json target/d1-timing.json
```

The protocol addresses the selected solve workloads and host profile. Determinant, shifted-factor certificate, embedded capacities, wider extraction workloads and any proposed accelerator each require their own measured or reviewed disposition. Independent source admission, resource decisions and production integration remain governed by their respective gates. [Backend workload proposal](exact-arithmetic-backend.md)

## Observed host results

The receipt uses Rust 1.85.1 with 64-bit limbs on a single logical CPU of an
AMD EPYC 9V74 Linux host. The source hash manifest binds the exact measured
implementation. The measured files match commit `e104ddc`, which records
this source snapshot and the receipt. Each entry is the median
checked solve time in microseconds.
[Raw trial receipt](../../verification/d1/receipts/solver-linux-x86_64.json)

| Workload | Fixed Bareiss | Strided Bareiss | Packed Bareiss | Dixon |
| --- | ---: | ---: | ---: | ---: |
| Metric pencil, two RHS | 7.23 | 7.57 | 7.61 | 10.03 |
| Confluent Hermite, order 10 | 663.57 | 689.60 | 691.03 | 59.93 |
| Banded, order 12 | 346.86 | 387.55 | 391.80 | 62.92 |
| Dense, order 16 | 7,705.15 | 7,887.81 | 8,233.36 | 115.04 |
| Hilbert, order 13 | 479.31 | 488.44 | 468.15 | 107.65 |
| Hilbert, order 32 | 63,339.96 | 63,354.19 | 64,124.62 | 1,158.96 |

Dixon's slowest round average was below each Bareiss layout's fastest on
all five of the larger fixtures. The metric pencil ranges overlap. These
measurements qualify the relative time observations for these fixtures and
host. P20m still needs the modular solver's total workspace and bounded
fallback evidence before a production integration decision.
