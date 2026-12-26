# Gaps of complete integer sum windows

B5 of [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8083365419). The dictionary is the one of the [odd-sums fixtures](../odd-sums/README.md): points [−L, L], all sums [−R, R], every orbit triple and the two differences per block.

## The formula

For R < 4 both gaps are zero. Otherwise put A = L − 2, t = R − 4 and m_s = max(0, ⌊(2A + 1 − |s|)/2⌋). Then

- **full gap** = Σ over s from −t to t of C(m_s, 3);
- **odd gap** = Σ over s from 0 to t of C(m_s, 3).

[`check_integer_window.py`](../../../../verification/check_integer_window.py) evaluates both with a constant number of integer operations. It uses the hockey-stick identity on C(j, 4), the literal sum and an independent matrix route.

```bash
python3 -IB verification/check_integer_window.py L8-R6-odd.goal.json L8-R6-odd.result.json
python3 -IB qa/integration/beilinson-soule/integer-window/make.py --out DIR
python3 -IB -m unittest discover -s verification -p test_integer_window.py -v
```

## Status of the derivation

**Written argument, not refereed.** Its finite parts are checked by computation. A formula value lists the derivation under `assumptions`. A finite sweep is no theorem receipt; a U9c theorem would need the statement and independent proof obligations.

1. **Relations are Laurent polynomials.** After B1, a relation is an alternating Laurent polynomial F with the three individual reflection laws and F(1; X) = 0. Reflecting every subset gives all eight roots.
2. **F factors.** By B2, F = D H. Coordinate extrema add for nonzero Laurent products, so the extrema of D shrink the T radius by four and each point radius by two in H. D preserves the symmetry laws, so every such H gives a relation, and the two descriptions are equivalent.
3. **Counting.** At a fixed remaining sum there are exactly m_s two-element reflection orbits inside the smaller point window. Their differences are independent, and a block chooses three distinct orbits.
4. **The odd sector.** Joint inversion exchanges opposite sums and acts by −1 on every threefold wedge at zero. This gives the odd formula.

The B2 facts used in steps 1 and 2 are checked in the [Laurent fixtures](../laurent/README.md): 1,680 terms, the D box [−4, 4] × [−2, 2]³, F / D, and the eight zero substitutions.

## Checks

| Check | Count | Result |
| --- | ---: | --- |
| Fast formula against the literal sum, L = 2..102 and R = 0..226 | 22,927 pairs | equal, 0.23 s |
| Matrix gap against the formula, L = 3..8, R = 2..min(2L, 10), both sectors | 96 windows | equal, about 5 s |
| (5,4), (5,5), (6,5), (8,6) → (full, odd) | 4 | (1,1), (3,2), (12,8), (80,50) |
| L = R = 1,000,000, no matrix | 1 | 156248250007124987500008 and 78124208336145829250002 |

## The completeness gate

The formula is used only for a complete window over Z. An explicit window takes the matrix route if it has:
- a missing sum;
- torsion;
- a truncated pair list;
- an extra relation.

A window too large for the matrix route is refused before any allocation.

| Fixture | Route | Gap |
| --- | --- | ---: |
| `missing-sum-0-full`: points [−5, 5], sums [−4, 4] without 0 | matrix | 0, where the complete window has 1 |
| `cyclic-8-full`: Z/8, all points and sums | matrix | 2, as in the B0 table |
| `explicit-complete-L5-R5-odd` | formula and matrix | 2 = 2 |
| `saturated-L5-R100-full` | formula | 3, the same as R = 5 |
| `below-four-L9-R3-full` | formula | 0 |

The tests also cover these:
- an extra relation from the kernel, which lowers the (5, 4) gap to 0, and a perturbed relation, which is refused;
- a stale dictionary digest, L < 2, R < 0, 31-digit input, a wrong rule version, an oversized matrix and a forged result, which are all refused.
