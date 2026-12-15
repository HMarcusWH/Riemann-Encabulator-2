# Why the bounded policy missed 60 dense laws

This comparison uses the 200 previously generated companion orbits and the final retrained state of the dc1c653 replay. Each problem supplies 32 exact integer observations. The underlying generator has degree 9 through 16. The first d terms are zero except for a final one. Its leading d-square Hankel block has anti-diagonal entries one and zeros above, so its determinant is ±1. The source verifier checks the supplied state transition and confirms minimality independently.

## Results

The full Hankel solver here is the Encabulator’s own native Rust implementation, called directly. The upgraded worker can call that same solver on a miss. BM uses the repository’s rational Berlekamp–Massey routine in Python. Timings are about these implementations on this workload. They establish no universal algorithm ranking.

| Strategy | Verified / 200 | Median discovery time, batch ms | Median time with proof, batch ms | Median checked time per case, ms |
|---|---:|---:|---:|---:|
| Direct native Hankel | 200 | 48.62 | 583.61 | 2.170 |
| Rational BM | 200 | 93.89 | 618.82 | 2.442 |
| Bounded with trained methods | 140 | 738.49 | 1,007.40 | 4.446 |
| Trained methods and native fallback | 200 | 767.65 | 1,303.79 | 5.504 |

"With proof" includes the same judge for each strategy. A miss incurs no certificate construction, so bounded timings include 60 failures. Direct native Hankel was 2.23× as fast as the full policy for this 200-case batch using the ratio of the two batch medians.

| Shape and degree | Count | Bounded direct | Learned support | Full pass required | Direct Hankel ms | Rational BM ms | Upgraded worker ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Binomial 9–12 | 40 | 20 | 20 | 0 | 57.53 | 67.17 | 152.30 |
| Binomial 13–16 | 40 | 0 | 40 | 0 | 81.66 | 97.39 | 208.34 |
| Dense 9–12 | 60 | 60 | 0 | 0 | 153.54 | 157.83 | 376.00 |
| Dense 13–16 | 60 | 0 | 0 | 60 | 288.27 | 293.73 | 571.79 |

Each time is the median of the eight totals for that subset, including proof and verification. Medians need not add.

## Diagnosis

The bounded policy solved 60 of 120 dense inputs. Its direct constant-coefficient trials end at order 12. All 60 higher-degree dense examples had the correct modular rank estimate and exhausted their 12 ordinary shifts plus two learned support trials and two filter trials. Every one of those 960 attempted systems had nullity zero. There was no worker error.

A post-run audit considered every stored program, independent of planner selection. The retrained snapshot contains 417 laws, 113 support templates and 128 filters. Across the 60 dense higher-degree examples there were zero compatible templates and zero compatible filters. A support of the same degree must include every nonzero position of the minimal polynomial, and these dense laws use all positions. Stored supports omit at least one. A monic filter of lower degree must divide the minimal polynomial to produce it by convolution. Exact polynomial division showed no matches. SymPy also classified all 60 of these monic polynomials as irreducible over the rationals. The independent program diagnostic never supplies a reference or class to the search.

Increasing the number of learned programs attempted within this same snapshot cannot recover those particular 60 minimal laws. Direct full Hankel recovered them all. For the higher-degree binomials, previously learned positions were enough to recover all 40 laws. Direct full Hankel also solved them and ran faster. No supplied case required estimating a recurrence from too few observations.

## Measurement and replay

Use Linux with a single available logical CPU, Python 3.12.16 and SymPy 1.14.0. Set CHECKOUT to the source repository at dc1c65393cf2e6f25d27aaace2162cd1d4782001. Run from this directory. The supplied compressed inputs are sufficient. The optional prepare.py script recreates them in a fresh directory from the expanded Encabulator-Replay-dc1c653 archive, including its learning and novel directories.

```bash
export CARGO_TARGET_DIR="$(mktemp -d)"
cargo +1.85.1 build --release --locked --jobs 1 --manifest-path "$CHECKOUT/research/accumulation/engine/Cargo.toml"
export ACC_BIN="$CARGO_TARGET_DIR/release/accumulate"
taskset -c 2 python -IB measure.py "$CHECKOUT" fresh
taskset -c 2 python -IB summarize.py fresh
```

All solvers ran on one shared-host CPU with one persistent worker. Each had 16 warm-ups spanning the two shapes and eight degrees. Eight paired trials used a deterministic new case order per trial and balanced rotations of the four solvers. Each solver occupied each position twice per case. The elapsed clock starts immediately before prediction and includes any Python-to-Rust round trip. It stops after the common judge returns. Model loading, startup, validation against archived digests and evidence persistence are excluded. The learned state is read-only. Batch time is the median of eight per-trial sums. Per-case time is the median of 200 per-case medians. Repetitions are timing measurements on the same inputs.

Inspect results/summary.json for all aggregates, results/times.csv.gz for all 6,400 trials, results/predictions.json.gz for verified policy outputs and worker traces, and results/diagnostics.json for compatibility details. Every prediction digest and successful proof digest matched the previous replay. The archived worker binary digest is recorded with its revision in results/run.json.
