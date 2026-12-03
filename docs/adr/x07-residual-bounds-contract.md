# Primal and dual residual bounds and complete Schur transport

## Exact and conditional optimum intervals

On the supplied real rational Euclidean coordinates, the finite energy is `E(a)=q−2bᵀa+aᵀHa` for symmetric `H`. `exact_energy` evaluates that expression. `verify_coercivity` checks the actual shifted matrix `H−ℓI` with shared P21b symmetric congruence and independent rank verification, for `ℓ>0`. The returned evidence borrows the exact original matrix and retains no scratch. A negative shifted direction rejects the lower bound. Equality, including a zero-dimensional matrix, is allowed.

For this verified true `H`, the candidate gap is `(b−Ha)ᵀH⁻¹(b−Ha)≤||b−Ha||²/ℓ`. It follows from completing the square around the unique minimizer and diagonalizing the verified positive-definite form. `true_optimum_interval` returns this dual lower bound and the directly evaluated primal candidate upper. The result remains valid for negative finite energies. Arbitrary input does not establish a squared-residual premise.

For nominal data and nonnegative allowances `εq, εb, εH`, let `u≥||a||` and `g0≥||b̂−Ĥa||`. The candidate energy allowance and true-gradient radius are

- `B_E=εq+2εb u+εH u²`
- `g=g0+εb+εH u`

The first follows by expanding the scalar, linear and quadratic perturbations on the fixed candidate. The second follows from the actual residual identity and the vector/operator norm inequalities. A true lower bound `ℓ>0` then gives `[Ê−B_E−g²/ℓ, Ê+B_E]`. Both nominal vector norm hypotheses are checked directly. Conditional entry points make the true-data and positive lower premises explicit. With nominal verified `ℓ̂`, the supplied operator allowance `εH` implies conditional `ℓ=ℓ̂−εH` only if positive. The checked perturbation entry points instead compare actual and nominal data directly and bind the actual matrix to the verified true lower bound when computing an optimum interval.

The actual comparisons check the scalar absolute difference, the squared Euclidean forcing difference and the full squared Frobenius matrix difference. Frobenius bounds dominate operator norms and can be conservative. A valid operator bound can fail this sufficient test. No raw entrywise maximum is substituted for a matrix norm. A fixture with `H=Ĥ=1`, `q=q̂=2`, `b̂=0`, `b=1` and `a=0` gives nominal gradient zero and true optimum one. Dropping the forcing allowance would incorrectly claim the optimum was two.

## Three separately checked transport channels

A square operator `R` acts on Euclidean forcing coordinates. `verify_transport_operator` checks a Frobenius upper bound on its norm. `verify_transport_inverse` additionally checks the full original matrix product with the supplied inverse is the identity. Both procedures retain the exact borrowed operator. They permit a nonsymmetric or negative inverse in this absolute comparison. Two sides must use that exact operator and the same signed shift `η`. The vectors in the shift term use the same verified positive-definite physical metric `G`.

For baseline force `f`, changed force `g`, baseline vector `v`, changed vector `u`, and direct energies `Q_0,Q_1`, the verifier checks `||f||≤B`, `||g−f||≤d`, `|Q_1−Q_0|≤D`, `||v||_G≤M`, and `||u−v||_G≤e` against the supplied sides. The force term follows by expanding `gᵀRg−fᵀRf` into `(g−f)ᵀRg+fᵀR(g−f)`. The metric term follows by expanding `||u||_G²−||v||_G²` in the same inner product. The function returns the three separate allowances and the sum `||R||upper d(2B+d)+D+|η|e(2M+e)`. Distinct operators or shifts require their own finite perturbation calculation.

## Resources, evidence and source correspondence

Candidate and residual operations are quadratic in the finite order, use no heap allocation and need no added scratch. Coercivity uses a square shifted buffer plus the existing exact P21b buffers. Inverse verification is cubic. Transport uses one physical vector of caller scratch and quadratic operations in the supplied forcing and physical dimensions. All arithmetic is native checked `Rational128`. Squared norm comparisons and intermediate products may exceed its representation even when a final exact answer could fit. No heavier arithmetic route is required by these finite claims. The verified objects own no data and keep no hidden mutable working storage.

The exact independent Python fixture uses elementary completed squares, explicit determinant ratios and differences of squared geometric radii. Rust checks the actual data, a negative shift and indefinite inverse, wrong inverse and shift identities, omitted force/direct/metric channels, false coercivity and the zero-dimensional case. The five named results replay in both Python modes. The proposed scope records the finite derivations above as local justification for the exact APIs.

Paper XIII Theorem 8.4 and equation (8.11) give residual upper and optimum lower comparisons with certified actual data. Paper XXI §4 keeps the transported forcing, direct quadratic energy and shifted physical mass as separate channels on the same inverse. This finite implementation uses exact matrices and explicit norm comparisons. Native analytic source identities and smooth approximation guarantees remain external. [Paper XIII](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIII_Native_Causal_Probes_Finite_Gram_Certified_Regional_Exclusion_2026-10-27_v0_2_PROOFREAD.pdf) · [Paper XXI](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXI_Complete_Finite_to_Smooth_Schur_Transport_FINAL.pdf)
