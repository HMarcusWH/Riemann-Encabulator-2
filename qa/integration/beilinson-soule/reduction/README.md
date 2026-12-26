# Batch-reduction fixtures

These fixtures test certified batch reduction (R1 of [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52)) on small controls and on research data from [Beilinson–Soulé commit e639d12](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/e639d12716cb8626b615a9c94b430b1246593dbd). A `reduce` certificate proves g = rank [S T] − rank S for the matrices it names. A case document says which research question those matrices encode. [Batch reductions in LINEAR.md](../../../../companions/mcp/LINEAR.md#batch-reductions) describes the certificate.

See [finite enlargement and descent](../trace/README.md) for the R2, R3 and U9c replay commands.

## Contents

| File | Role |
| --- | --- |
| [manifest.json](manifest.json) | Every case with input digests, certificate digest and the expected g and reducible targets. Four negative certificates must be rejected. |
| [sparse_columns.py](sparse_columns.py) | Exact sparse column exporter. Refuses floats, Booleans and noncanonical strings, combines equal labels and keeps empty dimensions. |
| [export_split.py](export_split.py) | Runs the research `split_reach` extraction at a research root and writes S, T and the case document before any projection. |
| [replay.py](replay.py) | Standard-library case check. Binds the certificate to the case and manifest, regenerates S and T from the original tuples and reconstructs every target and dual row in original symbols. |
| [build.py](build.py) | Rebuilds every fixture and the manifest with `encabulator-linear`. |
| [test_fixtures.py](test_fixtures.py) | Offline tests run in CI. |
| [acceptance.py](acceptance.py) | Regenerates the split windows and times every route. Not run in CI. |
| [benchmarks/](benchmarks) | Recorded acceptance runs. |

## Cases

- **Small controls.** An exterior row that a cropped problem would lose, a stale separator, a multiple of a prime that is zero modulo that prime, an earlier dual row that must be updated, repeated targets and a zero ambient space.
- **Graphs.** A square with and without its diagonal and a 3 × 3 annulus. The annulus has one cycle that no face fills.
- **Whole kernels.** Local C₄ and C₆ and the degree-two F₂ case of W3. Each uses a checked kernel basis of J as T, checks JS = 0 and requires g = 0.
- **Split window, radii 1/2.** C₂ × ℤ, `split 2,0 1 2`: 244 × 912 with 14,332 nonzeros and 15 targets. g = 5 with representatives 0, 1, 2, 4 and 12.
- **Literal presentation.** The factors `[0,2]` of the research test give 387 × 1,041 and the same g = 5 after the factor permutation.
- **Cropped window.** Keeping only the rows of T gives a valid certificate with g = 0. The case check rejects it, because it answers a different problem.

## Commands

Run from the repository root.

```bash
python3 -IB qa/integration/beilinson-soule/reduction/test_fixtures.py -v
```

```bash
python3 -IB qa/integration/beilinson-soule/reduction/replay.py \
  qa/integration/beilinson-soule/reduction/split-r12-case.json \
  qa/integration/beilinson-soule/reduction/split-r12-reduce.json \
  qa/integration/beilinson-soule/reduction/split-r12-S.json \
  qa/integration/beilinson-soule/reduction/split-r12-T.json \
  --manifest qa/integration/beilinson-soule/reduction/manifest.json
```

The rebuild and the acceptance run need the research checkout at e639d12 and its pinned environment.

```bash
python -B qa/integration/beilinson-soule/reduction/build.py \
  --linear companions/mcp/native/target/release/encabulator-linear --research BS_ROOT
```

```bash
python -B qa/integration/beilinson-soule/reduction/acceptance.py BS_ROOT \
  --linear companions/mcp/native/target/release/encabulator-linear --cases r12,r13 --out DIR
```

## Measurements

Recorded on 26 December 2026 at engine commit 4c11aa2: x86_64 Linux, 4 CPUs, rustc 1.100.1, Python 3.13.18. The arithmetic is over Q. The radii 1/2 figures are medians over three runs and the radii 1/3 figures come from one run. Every route gives g = 5 with the same representatives. The full records are [split-r12.json](benchmarks/split-r12.json) and [split-r13.json](benchmarks/split-r13.json).

| Window | Route | Wall time | Peak memory | Work units | Factorizations | Certificate |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 244 × 912 | shared | 0.12 s | 20 MiB | 47,190,189 | 2 | 6,307 B |
| 244 × 912 | repeated | 1.26 s | 37 MiB | 525,433,009 | 20 | 6,307 B |
| 244 × 912 | one solve per target | 2.41 s | 32 MiB | — | 15 | none |
| 244 × 912 | research `split` | 0.56 s | 29 MiB | — | — | none |
| 881 × 4,952 | shared | 4.33 s | 93 MiB | 4,009,216,810 | 2 | 42,586 B |
| 881 × 4,952 | repeated | 69.5 s | 539 MiB | 45,629,766,121 | 20 | 42,586 B |
| 881 × 4,952 | one solve per target | 90.0 s | 489 MiB | — | 15 | none |
| 881 × 4,952 | research `split` | 1.90 s | 55 MiB | — | — | none |

- **Replay.** At radii 1/3 the native check takes 0.26 s, the independent Python check 0.70 s and the reconstruction in original symbols 5.2 s.
- **Export.** The research extraction takes 1.25 s and 4.58 s before any elimination.
- **Comparison.** The research route computes ranks without a certificate and is faster on the larger window. One solve per target decides each target alone and gives no joint dimension.
- **MCP limit.** The repeated route exceeds the MCP budget of 30·10⁹ work units at radii 1/3. The shared route fits.

## Open upstream work

The research repository is read-only here. These changes belong upstream:

- a `reduce_targets` adapter in `roadmap/encabulator.py` that calls `encabulator-linear reduce`;
- the exact sparse exporter in place of `entries(rows)`, which reads integers only;
- regeneration of `e_column` from the original tuple on the research side.

Until then, these fixtures pin the research outputs and check them independently.
