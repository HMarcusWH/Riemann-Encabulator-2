# Finite descent witnesses for defect four and three

Part of B10 in [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8084871501). **Status: Evidence** for the finite parts. The geometric premises stay **Open** obligations.

The source is [DESCENT §1–2](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/14e8edefacce635bdb15bb309a4efbd45f609fba/roadmap/DESCENT.md) at the pinned commit 14e8ede. That is a written argument for review, not refereed.

```bash
python3 -IB verification/check_descent.py two-pair.witness.json
python3 -IB companions/discovery/descent.py example fixed-pencil
python3 -IB qa/integration/beilinson-soule/descent/make.py --out DIR
python3 -IB -m unittest discover -s verification -p test_descent.py -v
```

## The line calculus

[`check_descent.py`](../../../../verification/check_descent.py) bounds defects with [DEFECT §1](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/14e8edefacce635bdb15bb309a4efbd45f609fba/roadmap/DEFECT.md#1-defect-and-a-distinguished-orientation):

δ_L = deg D − 2 deg L + #{marks transverse to L}, and the defect is at most the minimum over the supplied lines.

- **Deletion** lowers δ_L by one where the mark is transverse.
- **Modification** lowers δ_L by one where the mark is aligned.
- **Reversal** keeps δ_L and toggles alignment.

The supplied lines give upper bounds only. Whether the lines and zeros exist is a geometric premise. Every witness must name its premises, and the result lists them under `conditional_on`.

## Results

| Witness | Rule | Result |
| --- | --- | --- |
| `defect4-prepend` | `defect4_prepend` | 2 corrections, 18 added faces, all of defect ≤ 3; the second carries coefficient −2 |
| `defect4-double-zero` | `defect4_prepend` | zero divisor (z, z); 9 faces of defect ≤ 3 |
| `evaluation-prepend` | `evaluation_prepend` | 9 faces of defect ≤ 2 |
| `two-pair` | `two_pair_reorientation` | sign +1; the fibre lift N becomes distinguished and P has degree 2 at no mark; 9 faces of defect ≤ 2 |
| `two-pair-ramified` | `two_pair_reorientation` | fibres (a, b, a) and (d, e, e); same result |
| `fixed-pencil` | `fixed_pencil` | 7 terms on up to 4 fibres; filling of 2 terms on ≤ 2 fibres; cone of 5 terms; one 2+2 removed; one 3+1 left |
| `fixed-pencil-ramified` | `fixed_pencil` | fibre (p1, p2, p2); one 2+2 removed; one 3+1 left |
| `fixed-pencil-residual` | `fixed_pencil` | **residual**: one four-fibre cell leaves 4 rows with three distinct fibres |

The tests also check these refusals:
- a reused mark and a point outside the zero divisor;
- a second line that lowers the claimed defect;
- a non-aligned presentation and a missing premise;
- a reversal that is not a pair, and touching fibres;
- an evaluation pencil, a three-fibre or wrong filling, a stale cone point and a point in two fibres.

The simplicity and surviving-row guards are tested directly. With consistent lines they cannot be reached, because r ≤ p and the zero puts the degree-two line at the new mark.

## Not done

- **Open premises.** `defect4_prepend` and `defect3_local` stay listed as open obligations in [`check_relative_image.py`](../../../../verification/check_relative_image.py), now with `finite_replay` naming this checker.
- **Other obligations.** These are untouched and stay open: the reflection acting by −1, the vanishing defect-two image, and general cross-pencil cancellation.
- **Remaining distinction.** A triple with three distinct fibres may have several minimizing lines. Cancellation at each pencil is therefore sufficient only.
