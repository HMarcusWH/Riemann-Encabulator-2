# Laurent certificates for SUMS (2)–(4)

B2 of [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8083365419). The Laurent generator comes from [Beilinson–Soulé PR 9](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/9), [SUMS.md §3](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/SUMS.md#3-complete-description-on-an-infinite-cyclic-subgroup), pinned at f503121. The checks below are finite identities in Q[T^±1, X1^±1, X2^±1, X3^±1]. They say nothing about the remaining odd primitive image or elliptic vanishing.

```bash
python3 -IB verification/check_laurent.py F-product.goal.json F-product.evidence.json
python3 -B companions/discovery/laurent.py prove GOAL.json --out EVIDENCE.json
python3 -IB qa/integration/beilinson-soule/laurent/make.py --out DIR
python3 -IB -m unittest discover -s verification -p test_laurent.py -v
```

## How a claim is checked

- **Tables.** One signed 32-bit exponent per variable, terms sorted and unique, reduced rational coefficients. Empty terms are zero.
- **Shift, then multiply.** Each nonzero table is shifted by its componentwise minimum. The shifted tables are multiplied with [`check_polynomial.Ring`](../../../../verification/check_polynomial.py), which never sees a negative exponent. The shifts are added separately.
- **Always multiply back.** For an exact division the supplied quotient is multiplied by the factor product and compared with the dividend.
- **Boxes are reported, not trusted.** Coordinate extrema add under multiplication. Interior monomials can still cancel, so the identity itself is always checked.
- **Integer lattice only.** A cyclic group of finite order has zero divisors in its group ring. Such a goal is refused.

## Results

| Case | Operation | Terms | Box | Checks |
| --- | --- | ---: | --- | --- |
| `D` | P² T⁻⁴ ∏ over all eight masks of (T − X_I⁻¹) | 153 | T in [−4, 4], each X in [−2, 2] | expected support |
| `F-product` | the product form of F against the determinant form | 1,680 | T in [−4, 4], each X in [−5, 5] | swaps, reflections, joint inversion, 8 zero substitutions |
| `F-over-D` | F / D, with the quotient det(X_i^j − X_i^−j) | 1,680 | quotient: no T, labels in [−3, 3] | the same, plus swaps and reflections of the quotient |
| `F-translated-over-D` | (3/7) T² P F / D: labels a → a + 1, sums s → s + 2 | 1,680 | T in [−2, 6] | swaps, reflections, zero substitutions; joint inversion fails, as it should |
| `outside-rule` | (X⁻² − 1)(X² + 1) = X⁻² − X² | 2 | [−2, 2] | the interior exponent 0 is missing |

The determinant form is expanded in [`laurent.py`](../../../../companions/discovery/laurent.py) by six signed permutations and the signs of the powers. The checker multiplies the product form. The two agree, and both agree with the B0 builder's `laurent_determinant`.

## From blocks back to F

[`test_laurent.py`](../../../../verification/test_laurent.py) `Blocks` takes the coefficient of F at (s, a1, a2, a3) for the first endpoints of each B0 block. It re-expands all eight endpoint choices and all six signed permutations:

- **All of F.** The 35 active blocks give 35 × 48 = 1,680 monomials, equal to F with every exterior monomial.
- **A cycle.** J v = 0 in the full sector, before any odd projection.
- **B1 agrees.** The digest of v equals `representative_sha256` in [block-quotient-full.json](../odd-sums/block-quotient-full.json), and the active blocks equal its `fixed_class`.
- **Odd lift.** The odd representative rebuilt from F equals the stored [representative.json](../odd-sums/representative.json).

## Adverse controls

Each is built from the committed fixtures with a fresh goal digest, and each is refused:

| Control | Refused because |
| --- | --- |
| Remove the empty-mask factor T − 1 from D | the product differs |
| Change the unit shift T⁻⁴ to T⁻³ | the product differs |
| Exchange X1 and X2 without the sign | the product differs |
| Delete the orientation factor X2 − X1 | the product differs |
| Delete two interior monomials of F | the product differs; the box is unchanged |
| Change one coefficient | the product differs |
| Forge one quotient coefficient | the product differs |
| A zero factor, or multiplicity −1 | refused on reading |
| Group Z/7 | refused: zero divisors |
| Joint inversion on the translated seed | it is not odd about zero |

## Not done

- **Accelerated cross-check.** The Rust sparse multivariate profile is not wired in. The Python replay takes about 0.2 s per case.
- **General factorization.** The factors are supplied. The proposer only expands or divides.
