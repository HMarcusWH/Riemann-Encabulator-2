# Short prefixes and learned powers

## When does reuse help?

The search knows the number of observable samples and, on some routes, which powers can have nonzero coefficients. Every successful fit must also pass the same Rust minimum-law check on the supplied matrix, starting state and observation row. Constant-coefficient recurrence discovery on a prefix alone has less information. The ordinary restricted Hankel solve uses the same three unknown coefficients as the Encabulator and matches its coverage.

These are the exact 500 graph targets from the previous transfer panel. A deterministic seed generates 125 colored tiling problems. Each is paired with an unchanged graph return law, a changed weight, a new edge and a delayed edge. The first two share the source's coefficient positions. In all four the verifier has the full model. The sparse fit sees only d+3 observations, 7 through 10 terms here, and a set of four powers including the leading power d learned from a verified tiling law. The models have n = 3d+1 coordinates including a long chain. Tiling-to-graph pairing is supplied.

### Why these observations alone cannot determine the law

For each of 250 compatible targets, the d+3 terms impose exactly three independent constraints on d unknown monic-law coefficients. A structured fit on three non-leading positions has a nonsingular three-by-three matrix. Without those positions, the rational coefficient solution space has dimension d−3. A compatible source model or outside assumptions are needed to distinguish the possible continuations.

Consider group 1 with the changed weight. The first seven values are 2, 6, 19, 45, 110, 282 and 730. Both of these degree-four laws reproduce the entire prefix and are minimal for their respective continuations.

* y(t+4) = 2y(t+3) + 2y(t+1) + 4y(t). Next term 1,860.
* y(t+4) = 15y(t+3) − 27y(t+2) + 3y(t+1) − 35y(t). Next term 2,091.

The first law uses the learned powers 0, 1, 3 and 4 and passes the graph-model check. The second describes a different sequence. See ambiguous.json for one such pair per compatible case. Each record contains the initial terms, ascending monic taps, next values, rank of the three-row constraint matrix and the number of free coefficients. The script constructs an integer null-direction by signed minors and verifies the leading d-square Hankel ranks of both continuations with FLINT.

### Compatible inputs only

| Search route | Verified out of 250 | Median microseconds per target |
|---|---:|---:|
| Unrestricted Rust Hankel using only d+3 terms | 0 | 1.41 to decline |
| Rust refit with transferred support | 250 | 55.66 |
| Conventional three-by-three Cramer solve with the same support | 250 | 55.43 |
| Exhaustive sparse support scan with the degree given | 250 | 66.14 |
| Ordinary Hankel with 2n supplied terms | 250 | 60.48 |
| Generate up to 2d from the supplied model, then fit and check | 250 | 75.20 |
| Generate up to 2n from the supplied model, then fit and check | 250 | 113.73 |

The unrestricted Rust prefix solver tries degrees through half the term count. A refusal is expected on every compatible target. The two-continuation records establish the mathematical ambiguity independently of this implementation limit. The sparse algorithms solve projected Hankel equations. The shared minimum-law verifier uses Hankel rank internally. No method is credited with recovering the general answer from an ambiguous prefix in isolation.

### Mixed workload, including incompatible support

| Route | Verified out of 500 | Sum of target medians, ms |
|---|---:|---:|
| Support only | 250 | 18.83 |
| Cramer with same support | 250 | 18.71 |
| Ordinary Hankel, 2n supplied observations | 500 | 46.65 |
| Generate 2n using the model, then ordinary Hankel | 500 | 73.39 |
| Generate 2d first, extend to 2n on failure | 500 | 64.58 |
| Support first, generate 2n on failure | 500 | 61.58 |

The stored law and support cost an additional 2.68 ms once across the 125 sources, including proof, save and replay. Charge this when training from scratch. A degree hint can be supplied independently. If inferred from the same sources, it carries the same training charge. All 125 delayed controls rejected the short transferred answer. The sparse routines rejected 127 erroneous proposals and lacked an integer fit on 123 targets. No erroneous proposal was admitted.

One warm-up and 16 rotating wall-time trials per target used one CPU on a shared Linux host. The median for each route is the median across those per-target medians. Timed results include fit and model verification when a candidate exists. Generation of supplied observations, independent checking, file I/O and process launch are excluded. The extension arms pay for forward model iteration from the initial state, including recomputing the internal states behind the short prefix. Their fallback starts that iteration again when needed. The two direct support solvers use identical information. The degree-only scan must search for the nonzero positions. The Rust scan and full-model fallback policy are external drivers using the real theorem crate.

### Reproduce

Use the Git checkout at dc1c65393cf2e6f25d27aaace2162cd1d4782001, Rust 1.85.1 managed by rustup, and Python 3.12 with python-flint 0.9.0. Use a copy of this folder because the script writes cases.csv, ambiguous.json, summary.json and a disposable tmp folder. Choose an available CPU number.

```bash
taskset -c 3 bash run.sh "$CHECKOUT"
python -B audit.py
```

The driver regenerates all source/target models in a fixed order. The checked SHA-256 digest matches the original transfer batch. Python FLINT independently recovers every model's minimum recurrence from a larger observation matrix. Timing values may vary. The benchmark driver is separate from the published crates.
