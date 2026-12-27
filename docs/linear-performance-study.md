# Exact linear algebra on seven Beilinson–Soulé inputs

In the original run the largest split window fell from **3.62 s to 1.37 s** in the native command. Both builds returned the same 42,586-byte certificate. All 15 targets remain individually obstructed over the supplied relations. Their joint residual dimension is five, with representatives 0, 1, 2, 4 and 12. The larger matrix has 881 rows, 4,952 relation columns and 78,216 stored relation entries.

A [repeat against the merged checkout](../verification/measurements/2026-12-27/README.md#seven-exact-linear-problems) reproduced all seven answers. With the larger shared host load, the same window took 9.86 s on the old code and 3.26 s on the new. Compare within each pair of builds. The table below retains the original measurements.

## Certificate replay after PR 58

Two [later checks](PERFORMANCE.md#sparse-and-affine-replay) isolate replay from the end-to-end native timings in this study. For 16, 128 and 512 sparse directions, Rust verification improved 2.52×, 10.54× and 34.15× over 32 paired measurements per shape. The dense 16-direction control measured 1.01×. For the independent Python affine checker at rank six, the median paired speedup was 8.66× in process and 4.81× with fresh processes. Both runs rejected all 35 altered checks. These are separate workloads. The seven matrix timings below still describe their original native commands.

## What changed

The [batch reducer](../profiles/arbitrary-precision/src/linear/reduce.rs) requests just the target columns from an elimination of the augmented matrix. Previously it also cleared the other columns above every pivot. [Elimination](../profiles/arbitrary-precision/src/linear/echelon.rs) now uses the following rule when fewer than `floor(columns / 4)` columns are requested.

1. Choose pivots across **all** columns and clear below them. Neither the order nor a future pivot depends on clearing earlier rows.
2. On the pivot rows let U be the unit upper triangular pivot block and B the requested columns after forward elimination. Solve U X = B backwards. Row i of X equals row i of B minus the sum of Uᵢⱼ Xⱼ for j > i. This gives exactly the requested entries of Gauss–Jordan reduction. Other entries above pivots remain unspecified and are never read as results.
3. Reconstruct only requested free columns. A zero residue still consumes its budget and contributes zero to the candidate. A candidate always needs exact replay. The full Gauss–Jordan route remains active for profiling so that live-fill statistics retain their meaning.

Both routes index the nonzero part of a pivot suffix when it contains fewer than `floor(width / 4)` nonzero entries. The dense fallback bounds the index cost. These cutoffs are heuristics. The original workspace supplies the reduced rows, avoiding a second dense copy. [Rank certification](../profiles/arbitrary-precision/src/linear/rank.rs) keeps the kernel it already checked. Gap and block quotient computations borrow it. [Integer scaling and multiply-adds](../profiles/arbitrary-precision/src/linear/matrix.rs) bypass redundant denominator arithmetic on integral entries, retaining arbitrary precision.

## Measurements

The [paired samples](../qa/integration/beilinson-soule/reduction/benchmarks/linear-pairs.json) compare [main at d5c6fc4](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d5c6fc410671c50657682a88e606fdebc527e5db) with these profile changes on 27 December 2026. Both builds used Rust 1.100.1, the native release profile with overflow checks, and identical inputs. The Linux x86-64 host reported AMD EPYC 9V74, Python 3.12.16 and nine available logical CPUs. Both processes used logical CPU 3.

Each row gives medians over six pairs, alternating which build ran first. Time includes process launch, JSON input, computation, native replay and writing the certificate. CPU time is the child’s user plus system time. Speedup divides the baseline median by the candidate median. The final column is the unchanged work charge for either build.

| Case | Baseline ms | Candidate ms | Speedup | Baseline CPU ms | Candidate CPU ms | CPU ratio | Work units |
|---|---:|---:|---:|---:|---:|---:|---:|
| local-c6 | 19.99 | 11.55 | 1.73× | 17.78 | 11.21 | 1.59× | 527,223 |
| split-r12 | 81.28 | 37.61 | 2.16× | 78.52 | 36.73 | 2.14× | 47,190,189 |
| literal-r12 | 134.42 | 81.71 | 1.65× | 134.07 | 74.72 | 1.79× | 130,769,061 |
| odd-sums | 15.30 | 8.15 | 1.88× | 15.00 | 7.92 | 1.89× | 1,234,956 |
| rank-six | 294.77 | 83.82 | 3.52× | 265.75 | 79.43 | 3.35× | 872,476,314 |
| elliptic-d5 | 77.18 | 35.86 | 2.15× | 69.56 | 33.97 | 2.05× | 16,571,986 |
| split-r13 | 3,618.02 | 1,370.76 | 2.64× | 3,151.69 | 1,101.40 | 2.86× | 4,009,216,810 |

Wall times varied on the shared host. For example, the candidate elliptic-d5 runs ranged from 28 to 65 ms. These measurements cover the native `reduce` and `gap` calls on these fixtures only. They exclude research export, Python replay and network delivery. The earlier [historical measurements](../qa/integration/beilinson-soule/reduction/README.md#measurements) use a different host and revision.

## Replay

The [comparison script](../qa/integration/beilinson-soule/reduction/compare_linear.py) requires identical certificate bytes and identical summaries after removing elapsed time, including logical work. It then independently replays the common certificate with [Python](../verification/check_linear.py) outside the timer. The [Rust tests](../profiles/arbitrary-precision/tests/linear.rs) compare 24 batches against full elimination, force work refusals and change an exterior target entry. They also mutate kernels over three field sizes and exercise cancellation with 258-bit integers and mixed denominators.

Run from the RE2 root with a full Git checkout and Rust 1.100.1. The first six cases use repository inputs. The measured candidate overlays only the six changed linear modules on the baseline. This isolates other work on the branch. Rust includes absolute build paths in the executable, so its recorded hash identifies the timed binary and may change on a fresh checkout. The certificate bytes must still agree. On Linux the source checksum below should be `d1584829c45ffe9ab36bf41c67585331cd01a1db7f14741a09864f0e2be098b0`.

```bash
set -eu
work=$(mktemp -d)
mkdir "$work/base"
git archive d5c6fc410671c50657682a88e606fdebc527e5db | tar -x -C "$work/base"
cp -R "$work/base" "$work/trial"
files=(profiles/arbitrary-precision/src/linear/{block_quotient,echelon,gap,matrix,rank,reduce}.rs)
sha256sum "${files[@]}" | sha256sum
cp "${files[@]}" "$work/trial/profiles/arbitrary-precision/src/linear/"
for root in "$work/base" "$work/trial"; do
  cargo build --locked --release --bin encabulator-linear \
    --manifest-path "$root/companions/mcp/native/Cargo.toml" --target-dir "$root/companions/mcp/native/target"
done
b=companions/mcp/native/target/release/encabulator-linear
d=qa/integration/beilinson-soule/reduction
python3 -IB "$d/compare_linear.py" "$work/base/$b" "$work/trial/$b"
cargo test --locked --release --manifest-path profiles/arbitrary-precision/Cargo.toml
```

For all seven, use the same shell and set `BS` to a local Beilinson–Soulé checkout containing [the archived research revision](https://github.com/HMarcusWH/beilinson-soule-encabulator/commit/e639d12716cb8626b615a9c94b430b1246593dbd). The export needs python-flint 0.9.0. The comparison checks both regenerated input digests against the [pinned manifest](../qa/integration/beilinson-soule/reduction/manifest.json). On hosts without logical CPU 3, omit `taskset -c 3` or select an available CPU.

```bash
pin=e639d12716cb8626b615a9c94b430b1246593dbd
mkdir "$work/bs" "$work/r13"
git -C "$BS" archive "$pin" | tar -x -C "$work/bs"
python3 -B "$d/export_split.py" "$work/bs" 2,0 1 3 --tag r13 --commit "$pin" --out "$work/r13"
taskset -c 3 python3 -IB "$d/compare_linear.py" "$work/base/$b" "$work/trial/$b" --r13 "$work/r13"
```
