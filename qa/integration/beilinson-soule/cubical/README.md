# Signed cubical traces for defect at most two

B3 of [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8083365419). The dictionary is [DEFECT §2–§5](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/DEFECT.md#2-defects-one-and-two) of Beilinson–Soulé at f503121.

**Status: Evidence.** Every trace here is a finite identity in the formal dictionary. The fillings of zero-total blocks also rest on two geometric premises, which each result lists under `conditional_on`:
- `defect3-q-faces`: the faces of Q_t in DEFECT (8);
- `j-face-identification`: J_t = J_(s−t) from DEFECT §5.

Nothing here is the bundle interpretation or a vanishing theorem. Mixed-sum cycles, the odd primitive image and elliptic vanishing stay **Open**.

```bash
python3 -IB verification/check_cubical.py pilot-first.trace.json
python3 -B companions/discovery/cubical.py reduce PROBLEM.json --out TRACE.json
python3 -B companions/discovery/cubical.py thin TRACE.json --out FLAT.json
python3 -IB qa/integration/beilinson-soule/cubical/make.py --out DIR
python3 -IB -m unittest discover -s verification -p test_cubical.py -v
```

## What the checker recomputes

[`check_cubical.py`](../../../../verification/check_cubical.py) imports nothing from the proposer.

- **Signs.** A cell with ordered marks m_1..m_p has boundary Σ (−1)^(i−1) (modify_i − forget_i). Each declared orientation must equal the sign that sorts its marks.
- **Formal faces.**
  - F(t; S) has boundary −∂.
  - T(a, b; S) forgets to −∂.
  - Modifying T at x gives F(a + b − x; S − x), and zero at a root.
  - Degree-three T rows are collected under relation (3), double roots included.
- **Geometric faces.**
  - Q_t has ten face records, one forget and one modify at each mark, and a missing face is refused.
  - Records citing `defect3-q-faces` must match the table in DEFECT (8).
  - The J identification must have the form J_t = J_(s−t) with sign +1.
- **Replay.**
  - Check d4 z = 0 on all rows.
  - Run the phases root pairs, then orbit blocks, then lower chain.
  - Recompute the remainder from the original input after every step.
  - The phase key must decrease strictly at each completed step.
  - Replay the flattened five-chain once more against the input.
- **Composites.** d4 d5 = 0 holds on every formal column and on every collected step.
- **Quadruple part.**
  - B_C is computed from the face table and from equations (6)–(7), and the two must agree.
  - R_C c must be closed.
  - The chain must equal the sum of its orbit-block slots.
  - Each result compares the lower chain with the cone c + h_m R_C c.

## Results

Each row comes from `make.py`; `manifest.json` stores every replay summary.

| Case | Input terms | Steps (root pairs, blocks, lower) | Five-cells | Premises | Status |
| --- | ---: | --- | ---: | --- | --- |
| `pilot-first`: slots (2, 0, −2) at s = 0 | 8 | 0, 1, 0 | 2 Q | both | reduced |
| `pilot-second`: (−2, 2, 0) | 8 | 0, 1, 0 | 2 Q | both | reduced |
| `pilot-half`: (1, −1, 0), coefficients ±1/2 | 8 | 0, 1, 0 | 2 Q | both | reduced |
| `boundary-T`: d of two T five-cells | 20 | 2, 0, 7 | 60 | none | reduced |
| `double-root`: d T(2, 2; −1, 0, 1, 3, 4) | 10 | 1, 0, 5 | 30 | none | reduced |
| `mixed-zero-totals`: s = 0, 1, 2 plus a boundary | 41 | 1, 3, 0 | 13 | both | reduced |
| `cyclic-13`: in Z/13, also replayed as a table group | 21 | 1, 1, 0 | 5 | both | reduced |
| `b0-witness`: the nine-sum Laurent cycle of B0 | 420 | 0, 0 | 0 | none | residual: 35 blocks |

The pilot uses the three pairs (−3, 3), (−2, 2), (−1, 1) of the B3 specification. The pilots and the mixed case have no lower chain, because R_C c = 0 for zero-total blocks. The double root and the boundary case have lower chains of 25 and 50 F columns.

## The nine-sum witness

The B0 representative, as 140 C terms plus its F cone at the mark 6, is a cycle with 420 terms. B_C c = 0 holds both ways, and R_C c has 280 closed F terms with labels from −9 to 9, outside the point window.

- **All 35 active blocks have nonzero total.** The trace stops after the root pairs and returns each block with its slots, its total and the separator (1, 1, 1). That separator vanishes on both fillings and equals the total.
- **The guard does not apply.** There are nine sums. The eight-sum determinant test covers at most eight.
- **Missing premise:** a filling for blocks of nonzero total. DEFECT §5 fills fixed-sum cycles only.
- **The same 35 blocks** are B1's `fixed_class` in [block-quotient-full.json](../odd-sums/block-quotient-full.json).

## Synthetic linear controls

`synthetic-controls.json` holds three check_linear certificates on the full-sector J and S of B0. They are linear tests only; neither fabricated column is a geometric filling.

| Control | Replay |
| --- | --- |
| Append v to S | `gap` certificate: gap 0, against gap 1 in B1 |
| Add a row with 1 on the candidate, 0 on the moves and on the target | `solve`: inconsistent, witness (1, 1, 1) on one block and −total on the new row |
| Add an independent cancellation of that row | `solve`: solution with coefficient 1 on the candidate and on the cancellation |

## Adverse controls

[`test_cubical.py`](../../../../verification/test_cubical.py) refuses each of these:

- a repeated mark;
- a dropped lower-chain column;
- a dropped Q face;
- a flipped face sign, column sign or orientation;
- J_t = J_u with u ≠ s − t, and J_t = −J_(s−t);
- an unauthorized premise;
- a hidden term whose only rows carry the label 100;
- a mark outside the declared marks;
- Q_t and Q_t' in separate steps (grouped cancellation);
- a residual declared reduced, and a forged residual block list;
- reversed phases, and a wrong family in a phase;
- a J cell in the input.

The guards are checked too:
- **Eight-sum separation.** It passes for weights (1, 2, 4) on three free coordinates. It fails with a collision for (1, 1, 0) and for a finite-only group. It enumerates all 40,320 permutations at eight sums.
- **PAIRS reversal.** It refuses an intersecting pair, a repeated label, a triangle, an invalid transport and an odd total. With other flags and no certificate it is conditional.
- **Row bound.** The conditional bound 4·C(|S|, 4)·(q + 1)⁴ lists its missing premises.

## Changes to stored files

- **2026-12-26, solve bodies.** The two synthetic solve certificates in `synthetic-controls.json` gained their null key: `"witness": null` for `cancelled` and `"solution": null` for `blocked`. The shared solve grammar of issue #52 U4 requires both keys with exactly one null, as every producer writes them, and Rust already refused the one-key form. The replays and `manifest.json` are unchanged.

## Continue a mixed residual

The [retained goal](../cubical-lift/goal.json) stops the existing mixed-zero-totals example after root-pair elimination. Its ordered groups contain only authorized five-cell IDs and rational coefficients. The first group is available initially. The next two enlarge the space.

```sh
p=qa/integration/beilinson-soule/cubical-lift
python3 -IB verification/check_cubical_lift.py "$p/goal.json" "$p/evidence.json"
out=$(mktemp -d)
python3 -IB companions/discovery/cubical_lift.py "$p/goal.json" --budget 2000000 --gap --out "$out/evidence.json"
python3 -IB -m unittest discover -s verification -p test_cubical_lift.py
```

Regeneration uses `encabulator-linear` on PATH. The checker reconstructs each boundary, including every lower or exterior row. It requires J faces to cancel inside each group, checks the differential and recomputes block totals for the old and enlarged spaces. A nonzero total invalidates the block compression. A null result for that test means the move is outside the slot basis. The checker always runs the full R1/R2 route.

The original dual fails on enlargement. The full target reduces via one grouped R3 step, then the original B3 prefix and new columns flatten to 13 five-cubes. The finite complex still has gap **2**. Without a separate gap certificate the gap remains unknown. The Q faces and J identification remain geometric premises.

The nine-sum example still has 35 nonzero block totals and 420 residual terms. The checker reports the missing premise, block separators and a full-space dual for the admitted columns. No new geometric filling for those directions is claimed.
