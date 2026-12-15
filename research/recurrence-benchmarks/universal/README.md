# A law for every initial condition

We tested 100 pairs of integer linear systems. A scalar trace is exactly the same in both members for all time. The shortest recurrence valid for every initial condition is different. This is a question about information. A solver limited to that trace could never tell the members apart. With the full model, both tested methods solved every system.

## Construction and proof

Write the observed output as y(k) = c A^k x. Choose n from 8, 12, 16, 24 and 32. Choose d at least 2, a proper divisor of n. Before a shared signed coordinate permutation, c selects coordinate zero and x has ones at indices divisible by d, zero elsewhere.

* In one system, A shifts along a d-cycle and a disjoint (n−d)-cycle. The observation only sees the d-cycle.
* In the other, A shifts along a single n-cycle.

In either system the observed signal is 1 at multiples of d and 0 otherwise, forever. In the first system the rows c, cA, ... are distinct coordinate rows up to index d−1 and then repeat. In the second the repeat first occurs at index n. All rows up to that first repeat are linearly independent. Thus the shortest monic laws applying to every x are respectively t^d−1 and t^n−1. A signed permutation preserves these facts. For n=8 and d=2 both signals start 1,0,1,0,... but the required degrees are 2 and 8.

The claim concerns identifying the *minimum* universal law. For these pairs t^n−1 would be a common nonminimal annihilator for the shorter system. The paired construction is deliberately structured. It does not sample arbitrary matrices.

## Test and timings

The Rust theorem companion's ordinary scalar Hankel search on 2n supplied terms produced the exact minimum law for that orbit in 200/200 cases. The orbit verifier accepted all 200. Only 100 of the same answers passed universal replay. We never score the other 100 as errors on the original scalar task.

Both full-input routes start from (A,c) with no sample sequence. Each must return the same minimal law and pass the same Rust replay. The discovery companion directly eliminates the rows cA^i. The alternative generates 2n values using x = transpose(c), runs the theorem companion's scalar Hankel order search through n and checks the resulting taps against (A,c). We deliberately chose a probe that exposes the full observable rank for every member of this family. One probe need not work on other families. Two generated data streams and all three ranks were independently checked with FLINT outside the timed region.

| Route | Verified | First run, ms | Repeat, ms |
|---|---:|---:|---:|
| Direct row dependence and replay | 200/200 | 11.07 | 10.86 |
| Informative probe, scalar Hankel and replay | 200/200 | 24.43 | 23.93 |

Each column sums 200 per-system wall-time medians from 12 rotated warm trials on one shared-host CPU. The first aggregate ratio is 2.21 and the median of paired ratios is 1.91. Both routes were measured in the same compiled Rust harness. File I/O, startup, reference checks and the FLINT audit are outside the timer. These results compare specific implementations. The scalar-only time in the raw files excludes universal verification and answers a different question.

## Replay

From this directory use Python 3.12 with python-flint 0.9.0, rustup with Rust 1.85.1, and the checkout pinned in the root README. The companion libraries have no registry dependencies here. Replace CPU 1 by an allowed CPU. Choose a new output directory.

```bash
taskset -c 1 bash run.sh "$CHECKOUT" fresh
```

The Python driver uses seed 40348976104. It regenerates and hashes all 200 distinct inputs before passing them to the compiled worker. Both recorded runs have identical inputs, laws, samples and replay outcomes. The run directories contain the input digest, each answer and each time in nanoseconds, plus a summary. In cases.jsonl, times_ns arrays are direct, probe, and supplied scalar fit, in that order. The digest covers the exact text sent to the Rust worker.
