# Elliptic pencil fillings from Beilinson–Soulé PRs 10 and 11

Offline fixtures for issue #52, work packages B6–B8 and B12. They let RE2 rebuild the corrected nine-sum cycle and replay three explicit fillings of it. No BS checkout or network is needed. The checker is [`verification/check_pencils.py`](../../check_pencils.py) and the tests are in [`verification/test_bs10_11_pencils.py`](../../test_bs10_11_pencils.py).

**Scope.** These are explicit chain identities in the formal cubical model of the BS write-ups [SUMS.md](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/4b0a816c390cb14e4a6f5cfd2dfe89685a684502/roadmap/SUMS.md) and [PENCILS.md](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/14e8edefacce635bdb15bb309a4efbd45f609fba/roadmap/PENCILS.md). They fill one corrected cycle. The following stay **open**:

- general cross-pencil cancellation;
- the remaining odd primitive image;
- elliptic vanishing;
- Beilinson–Soulé in general.

## Source pins

| PR | Commit | Used for |
|---|---|---|
| [BS #10](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/10) | `4b0a816c390cb14e4a6f5cfd2dfe89685a684502` | The corrected target in SUMS.md and the upstream `-O` fix. No files copied. |
| [BS #11](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/11) | `14e8edefacce635bdb15bb309a4efbd45f609fba` | `roadmap/evidence/pencil-solve/`, copied byte for byte into `archive/`. |

[`source.json`](source.json) records:

- the source path and SHA-256 of every imported file;
- the digest of the upstream registry, whose entries `pencil-solve` and `pencil-solve-full` give the same file digests;
- the command and digests of each RE2-derived bundle.

Neither pin carries a license file. Both repositories have the same owner. The tests check every digest before they read any value.

## Contents

| Path | What it is | Producer |
|---|---|---|
| `archive/pencil-solve/{matrix,target,solve}.json` | Projected 128 × 38 system on four-times block totals and the archived five-pencil solve | BS #11 |
| `archive/pencil-solve/full/{chain,matrix,target,solve}.json` | The 557-term signed chain, its 1,796-row system and a solve returning the chain | BS #11 |
| `discovery/` | B6 then B7 from definitions alone. It enumerates the 38 pencils, solves the projection natively, lifts with w = 5 and solves the full system. The fresh solve is the archived `[(0,−2),(1,1),(4,−2),(5,1),(18,−1)]`, and `chain.json` is byte-identical to the archived chain. | RE2 `pencil_search.py discover` |
| `supplement/` | The PR 11 four-pencil recipe: pencils 22, 26, 34 and 35, weights −1, marks (2, −1, 3, 0). 398 terms, 1,342 rows. | RE2 `pencil_search.py export` |
| `winner/` | Same pencils and weights, marks (2, −1, −3, 0). 398 terms, 1,339 rows. | RE2 `pencil_search.py export` |
| `projected/support.json` | Minimum-support certificate on `[A | −b]`: no support of size up to four, so no three columns reach b | MCP `linear_support` |
| `scan/scan.json` | All 625 auxiliary-mark assignments for the fixed four-pencil solution | RE2 `pencil_search.py scan` |
| `expected.json` | Expected values copied from issue #52 comment 8084871501, independent of the proposer | Hand-written |

Each bundle holds `chain.json`, `matrix.json`, `target.json`, a native `solve.json` and `manifest.json`. The manifest is written last. It binds the four files and records both replays.

## Results

The checker rebuilds everything from labels: the Laurent cycle, the face table, every column and the row order.

| Fixture | P | Q | R | T | F | Terms | Rows | Nonzeros | Chain SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Archive, five pencils | 45 | 115 | 15 | 162 | 220 | 557 | 1,796 | 3,751 | `c66c46ee…c434` |
| Supplement, marks (2,−1,3,0) | 36 | 96 | 12 | 118 | 136 | 398 | 1,342 | 2,728 | `d6109548…c9e8` |
| Winner, marks (2,−1,−3,0) | 36 | 96 | 12 | 119 | 135 | 398 | 1,339 | 2,731 | `a6dde123…ddce` |

- **Target.** 140 leading T terms, 280 lower faces and 184 F terms in the cone, so 324 terms in all. dz = 0.
- **Archive rows by family.** P 90, J 80, R 60, T 804 and F 762. Only T 140 and F 184 carry nonzero target entries.
- **Projected system.** 128 rows, 38 columns, 798 entries, rank 24 and nullity 14. Archived solution `[(0,−2),(1,1),(4,−2),(5,1),(18,−1)]`.
- **Projected minimum.** All 8,436 column triples miss the target, by exact elimination. Pencils 22, 26, 34 and 35 with weights −1 reach it. The support certificate finds another four-column support, `[1, 5, 15, 18]`. Result: **minimum four in the 38 projected columns**.
- **Scan.** The scan covers 625 assignments. The minimum is 398 terms, with three ties at 1,339, 1,342 and 1,361 rows. Results:
  - **minimum 398 for this fixed solution and lift domain**;
  - **398 as an upper bound for unrestricted full support**.
- **Interrupted scans.** `pencil_search.py scan --limit N` stops at ordinal N. The result then carries a cursor with the next ordinal and the input and policy digests. `--resume FILE` continues from that cursor. A resume with other weights, pencils or domains, or with another lift rule or cost order, is refused.
  - **Replay.** `check_pencils.py scan` recomputes both digests and replays every present record. It reports only `upper_bound`.
  - **Tests.** Runs resumed under changed budgets (5, then 3, 9 and 12) equal a clean run to 12. Tampered cursors are refused.
  - **Budget cut.** A cut after 624 assignments keeps the checked incumbent of 398 terms and 1,339 rows with three ties, but only as an upper bound. The full lane `RE2_BS_FULL=1` replays all 624 records in about 16 s.

## Coverage of complete windows (B9)

[`check_relative_image.py`](../../check_relative_image.py) checks the window `all_sums_interval_v1`:

- **Inside.** I is every block of three distinct reflection orbits of a common sum in [−n, n].
- **Next map.** E is the wedge of the three first-minus-second orbit differences.
- **Columns.** The columns are the four-times block totals of every pencil lift at radius n − 1 with w = n, keeping every auxiliary orbit.

The checker requires E A = 0 on the whole union before it counts anything. [`relative_image.py`](../../../companions/discovery/relative_image.py) publishes native rank certificates for W, A and A_out. The checker replays them on matrices it rebuilds, and recomputes every rank exactly.

| n | Inside blocks | rank W | Pencils | rank outside | rank A | Covered | Missing | Stored |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 5 | 50 | 47 | 38 | 21 | 24 | 3 | 0 | `coverage/window-5/` bundle |
| 6 | 120 | 104 | 190 | 89 | 105 | 16 | 0 | `coverage/window-6/` bundle |
| 7 | 245 | 195 | 630 | 259 | 309 | 50 | 0 | `coverage/runs/window-7.*` (bundle 628 KB, 21 s to publish) |
| 8 | 448 | 328 | 1,643 | 605 | 725 | 120 | 0 | `coverage/runs/window-8.*` (bundle 3.4 MB, 190 s to publish) |

All four rows match issue #52. Coverage is proved in this finite coordinate model, for these four windows only. Nothing is claimed for n = 9 or beyond. The tests replay n = 5 and 6 on every run, and n = 7 and 8 with `RE2_BS_FULL=1`.

## Joint cancellation and the translate pilot (B10, B11)

- **B10.** `joint_cancellation` in `check_relative_image.py` returns one of four outcomes:
  - a failed cycle, when GHx ≠ 0;
  - a fixed-pencil case, when Hx = 0;
  - cancellation only after identification;
  - with allowed changes, a replayed separately cancelling representative or a persisting residual.

  `traces` checks two items on six free labels: `triangle_projection` (36 orderings, the overlap zero and the determinant identity, with a projected differential four times the formula) and `singleton_common_mark` (five deletions and both repeated-root examples). Five geometric premises stay **open** obligations: `defect4_prepend` and `defect3_local`; the reflection acting by −1; the vanishing defect-two image; and general cross-pencil cancellation. The finite parts of the first two now replay with [`check_descent.py`](../../check_descent.py) on the [descent witnesses](../../../qa/integration/beilinson-soule/descent/README.md). Their geometric premises stay open.
- **B11.** [`check_translate_rank.py`](../../check_translate_rank.py) replays `rank_only` cases:
  - the exact r_n;
  - factorization upper bounds;
  - single-input dependences.

  A conclusion about classes is only ever conditional on the four comparison hypotheses of BS CLOSURE §3–4. `chain_pilot` is refused with named obligations, because RE2 has no audited higher Chow chain encoder. The residue control {t, x₁} gives the diagonal pattern in characteristics 2 and 3, and the degree-one rule refuses it.

## Old and enlarged results side by side

| Dictionary | Same corrected cycle? | Result | Scope |
|---|---|---|---|
| Fixed-sum moves only (B0, [odd-sums](../../../qa/integration/beilinson-soule/odd-sums/README.md)) | Odd sector of the slot model | Gap one; minimum 20 of 87 odd slots and 35 of 144 slots in the full control | Obstruction modulo the displayed moves only |
| Fixed-sum moves and 38 degree-three pencils (B6–B8) | The full signed cycle z | Filled: five pencils (557 terms), four pencils (398 terms) | Explicit identity dY = z in the formal model |

The gap-one result stays true for its original moves. The pencils are new moves outside that dictionary.

## Commands

From the repository root, offline:

```bash
python3 -IB verification/check_pencils.py target
python3 -IB verification/check_pencils.py archive verification/fixtures/bs10_11/archive/pencil-solve/full
python3 -IB verification/check_pencils.py projected verification/fixtures/bs10_11/archive/pencil-solve
python3 -IB verification/check_pencils.py bundle verification/fixtures/bs10_11/supplement
python3 -IB verification/check_pencils.py discovery verification/fixtures/bs10_11/discovery
python3 -IB verification/check_pencils.py minimum verification/fixtures/bs10_11/expected.json verification/fixtures/bs10_11/projected/support.json
python3 -IB verification/check_pencils.py scan verification/fixtures/bs10_11/scan/scan.json verification/fixtures/bs10_11/expected.json
python3 -IB verification/check_relative_image.py window 5 --certificates verification/fixtures/bs10_11/coverage/window-5
python3 -IB verification/check_relative_image.py traces
python3 -IB -m unittest discover -s verification -p 'test_bs10_11*.py' -v
```

The full scan replay takes about 16 s. The tests run it only with `RE2_BS_FULL=1`.

## Regeneration

Run each step into a new directory. Then compare digests with `source.json`; never overwrite these files in place.

```bash
L=companions/mcp/native/target/debug/encabulator-linear
cargo build --manifest-path companions/mcp/native/Cargo.toml --bin encabulator-linear
python3 -B companions/discovery/pencil_search.py discover --linear "$L" --out "$(mktemp -d)/discovery"
python3 -B companions/discovery/pencil_search.py export --marks 2,-1,3,0 --linear "$L" --out "$(mktemp -d)/supplement"
python3 -B companions/discovery/pencil_search.py export --marks 2,-1,-3,0 --linear "$L" --out "$(mktemp -d)/winner"
python3 -B companions/discovery/pencil_search.py scan --out "$(mktemp -d)/scan.json"
python3 -B companions/discovery/relative_image.py window 5 --linear "$L" --out "$(mktemp -d)/window-5"
```

`export` stages beside its destination and reopens every file. It replays the solve with `encabulator-linear check`, then runs `check_pencils.py bundle` on the reopened files. It publishes with one no-replace rename.

The archive files come from `git show 14e8edefacce635bdb15bb309a4efbd45f609fba:roadmap/evidence/pencil-solve/…` in a BS checkout.

To regenerate the support certificate, build `[A | −b]` from the projected matrix and target with the last column −b. Then call `linear_support` with `max_size=5` and the functional e₃₈. The checker's `augmented` function gives the same matrix.
