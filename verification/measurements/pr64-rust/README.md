# Rust checks after PR 64

[All measured calls](RESULTS.md) · [Raw samples](samples.json) · [Published alpha.9 protocol](../alpha9/README.md)

The candidate is [`218f24f`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/218f24fc949f421376c631931d7b3d8cd486a3a7), the merged PR 64 source. The paired control is the actual [`v2.0.0-alpha.9` release](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff). Both manifests still say alpha.9. The original alpha.9 measurements used the earlier `d759423` snapshot. They remain the reference for protocol hashes, workloads and expected answers. All clocks here are fresh. This directory supplies development observations only. It grants no release qualification or publication authority.

## Findings

The initial 16 pairs gave median changes of +0.56% across 19 core operations and +0.36% across 29 profile operations. Positive means slower. Across 64 additional pairs the profile median was +0.96%. The two largest slowdowns in the first profile sample were `lattice-64-per-row` (+7.45%, then +1.24%) and `residue-17-stride-16` (+7.46%, then +5.15%). In the repeat, the candidate won between 25 and 35 pairs out of 64 for every operation. This leaves the direction of small differences uncertain.

On the new rational complex, the square-zero, commutation and homotopy checks took 25.87, 49.13 and 60.78 µs respectively. On the existing native search panel of 729 prefixes, direct search took 0.691 and 0.754 µs per prefix across the two runs. Screening took 0.904 and 0.903 µs. The extra screening work did not pay for itself on this panel. For polynomial multiplication the scratch layout took 0.640 ms against 3.603 ms for insertion. That fixed-order comparison used space for 4,096 temporary terms.

## What changed

- PR 64 added `graded`, `chain_map`, `signed_action` and `filtered_map` to the finite core. The [new probe](graded.rs) times all 12 public operations with checked outputs and separate negative controls. Eleven weighted two-term complexes give a 22-dimensional rational test where `d² = 0` and `dh + hd = I`. It checks degrees and commutation separately, then exercises a wrong shift, reversed homotopy, invalid permutation, boundary index and overflow. The alpha.9 tag lacks these APIs, so their times have no baseline.
- Existing workloads use 16 alternating pairs with identical compiler flags. A second build runs 64 additional pairs across all 29 common profile operations. The two samples remain separate. Five alternative layouts use their own candidate executable and fixed order. They do not enter the comparisons between releases.
- Both toolchains run 10 fixed cases and 24 integer-lattice cases, including all expected refusals. Rust 1.85.1 also runs five P24 trials and the three [D1 drivers](../../run_d1_timing.py). Their dry passes must match the archived implementation and protocol hashes before timing starts. Each of six routed systems selected the lane with the lower measured standalone median in the routed driver. This describes these six inputs only.
- On Rust 1.100.1, two runs cover 22 native API inputs and five reduction shapes. Reduction uses 32 alternating pairs per run. Its arbitrary-precision profile sources are unchanged across the release boundary. Treat those differences as a guide to variability on this host.

## Supplemental checks

The [functional replay](checks.sh) ran the mathematical companions in debug and release mode. G7, G8 and the held-out transfer passed. The consumer accepted 50 minimal laws, rejected 50 altered laws, reloaded its saved state and rejected a truncated snapshot. Analytic Rust matched all 216 batch and individual receipts, six typed refusals and 27 wide PSD comparisons against exact fractions. The 2,000-dimensional stress case certified rank 1,998 and passed its separate check in 28.30 s total, within the test’s 60 s limit.

The production determinant and rank probe matched 1,625 Fraction cases and the factorial identity for Hilbert-32. Rust reproduced 21,246 first-pivot witnesses. The paired Rust/Python check and the independent Python run matched the [archived pivot decisions](../2026-12-27/rust/pivot.json) after excluding clock and memory counters. On the 133 stress cases, choosing pivots by width recovered six i128 capacity failures but lost one previously completed case. The production policy remains unchanged.

## Reproduce

On 28 December 2026 the measurements ran on Linux x86-64, an AMD EPYC 9V74, CPython 3.12 and Rust 1.85.1 and 1.100.1. Timed runs used one allowed logical CPU, one Cargo job and release mode. The shared host had other work on other CPUs. The short operations include loop, timer and assertion overhead. Neither a positive nor a negative small difference establishes a performance change. No time affects a mathematical decision.

Regenerate the tables from the committed data with Python 3.11 or later.

~~~bash
here="$PWD/verification/measurements/pr64-rust"
python -IB -X utf8 "$here/report.py" | diff -u "$here/RESULTS.md" -
~~~

For a fresh run, start at a full Git checkout with both toolchains and cached locked dependencies for the core, profiles, mathematical companions and verifier. Use trusted, clean local checkouts. Choose one CPU allowed on your Linux host in place of `8`. The runner creates a new directory outside the checkouts. The supplemental checks have no CPU affinity requirement.

~~~bash
set -eu
here="$PWD/verification/measurements/pr64-rust"
work=$(mktemp -d)
git worktree add --detach "$work/alpha9" d6bd63f748196c6728807f4a00d954a2ed86b5ff
git worktree add --detach "$work/head" 218f24fc949f421376c631931d7b3d8cd486a3a7
taskset -c 8 bash "$here/replay.sh" "$work/alpha9" "$work/head" "$work/out"
bash "$here/checks.sh" "$work/head" "$work/checks"
git worktree remove "$work/alpha9"
git worktree remove "$work/head"
~~~

The [runner](replay.sh) writes fresh `samples.json` and `RESULTS.md` into `$work/out`. The [report](report.py) retains ordered batches, exact fixture identities and unrounded elapsed times. Historical baseline sweeps against alpha.1, alpha.3, alpha.8 and PR 57 remain in the [original replay](../alpha9/replay.sh).
