# X01 finite Gram and two-translate witnesses

These APIs check exact forms on supplied real rational vectors and matrices. The Gram component uses the existing P17 witness, and the two-translate component specializes the equal-diagonal matrix formulas from *Complete Two-Translate Detectors*, Propositions 1.5 and 1.7 and Lemma 3.2. The mounted manuscript has Git blob `4d9a19bc10145a78072e7b456b922c6137e764ae`. [P17 Gram contract](p17a-gram-contract.md) · [A39 manuscript][a39] · [Pinned Lean replay](../../verification/source_audits/x01/README.md)

## Gram margin and degeneration

For `B = c(xxᵀ − yyᵀ)`, let `a = xᵀx`, `b = yᵀy`, `g = xᵀy` and `Δ = ab − g²`. The checked canonical direction `w = ay − gx` satisfies `xᵀw = 0` and `yᵀw = Δ`. When `a, Δ, c > 0`, its energy is `−cΔ²` and its squared norm is `aΔ`. The positive companion `u = bx − gy` satisfies `xᵀu = Δ` and `yᵀu = 0`. Its exact energy is `cΔ²`. These strict opposite signs and the rank bound two give inertia `(1,1,n−2)`.

`positive_into` stages the companion in caller scratch and verifies the actual transverse norm and positive companion energy before copying it. `check_positive` also checks the supplied companion's canonical coordinates. The exact Rayleigh margin is `m = cΔ/a`. For a supplied symmetric background `E`, `compare_background` checks whether its squared Frobenius norm is below `m²` and computes the background and combined energies. Equality leaves the sufficient bound inconclusive. `full_target_energy` independently evaluates the checked direction on a supplied full symmetric matrix.

At `Δ = 0`, the vectors span at most a line. `negative_rank_one_witness` tests the actual form on a nonzero spanning vector and returns the borrowed vector only for strictly negative energy. The induced inertia is `(0,1,n−1)`. For example, `x = 0`, `y = (2,0)` and `c = 1` give a zero transverse vector and a rank-one direction `y` of energy −16.

## Real equal-diagonal form

`EqualDiagonalBlock::from_matrix` checks the actual entries of `[[d,c],[c,d]]`. The two independent directions `(1,1)` and `(1,−1)` give eigenvalues `d+c` and `d−c`. Sign comparisons give the exact inertia across the represented input range. Positive semidefiniteness requires `d ≥ 0` and `d²−c² ≥ 0`. For example, `d = −2, c = 1` has determinant 3 and two negative directions.

| Branch | Rational direction | Verified energy |
|---|---|---|
| `d < 0` | `(1,0)` | `d` |
| `d = 0, c ≠ 0` | `(−c,1)` | `−2c²` |
| `d > 0, d²−c² < 0` | `(−c,d)` | `d(d²−c²)` |

The public witness checker evaluates the original quadratic form and requires strict negativity and equality with the claimed energy. The determinant uses factored multiplication and detects either zero factor first. Materialized determinants, directions and energies can exceed exact rational capacity even where an inertia comparison succeeds. The bounded operations return typed arithmetic errors in those cases.

The exact tests cover all 81 integer blocks with `d, c ∈ [−4,4]`, fractional and signed-extreme blocks, wrong entries and witnesses, exact masking, Gram near dependence, and the degenerate rank-one branch. The public Rust examples run as doctests. [Rust tests](../../tests/x01.rs)

[a39]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Complete_Two_Translate_Detectors_Theorem_Core_v0_3_PROOFREAD.pdf
