# S06 exact spectral source bounds

The three checks use a verified metric pencil and actual original-coordinate pairings. Their finite algebra adapts the one-negative-level estimate, the oriented parity-gap inequality and its centered-index consequence, and the sharp shifted Gram radius. [Paper XXVII Lemma 11.1][xxvii] · [True-Ground Source Arithmetic Theorem 6.1][ground] · [Exact Parity Inertia Proposition 9.5][parity] · [Retained-Real Gamma Escape §§4–5][radius]

## One negative level

`one_negative_level` receives the actual lowest rational level `ν` and complete verified kernel from X10. It checks `α ≤ ν < 0` and that the full negative index equals that kernel's dimension. This allows repeats of `ν` and excludes a second negative level. It verifies the original dual equation `Gg = (H − αG)y` and computes the energy `gᵀHg` and pairing `yᵀGg`.

In orthonormal metric eigenvectors, the difference between the source energy and `ν(ν−α) yᵀGg` has coefficient `(λ−α)(λ−ν)(λ+ν−α)` on the squared component of `y`. At `λ=ν` this coefficient is zero. At `λ≥0` all factors are nonnegative. The implementation checks the original contractions, the full spectral premise, and the resulting inequality.

## Oriented parity gap

`parity_gap_source` checks the other sector's whole lower floor by verified inertia on `H_o − mG_o`. The bound requires `m > λ` for the certified selected ground `λ`. It checks the complete supplied operator equation `G_s T_s = H_s`, the full oriented defect `H_o D − G_o D T_s = (G_o g) S`, and the entire moment row `M4 = gᵀG_oD`.

For the actual vector `Dv`, these identities give its energy as `λ ||Dv||² + S(v)M4(v)`. With a nonzero transported ground and the checked floor, `(m−λ)||Dv||² ≤ S(v)M4(v)`, and the product is strictly positive.

`centered_parity_gap_source` additionally checks the full even and odd physical frames on one centered grid of radius `K≥2`. Each has `K−1` independent columns, with the appropriate reflection parity and all three boundary-flat moments zero. Their actual Grams match the prepared metrics. The dimension count follows from the `K+1` even coordinates with two independent conditions and the `K` odd coordinates with one. The verifier checks the actual relation `E_oD = diag(j) E_s` and the fourth coefficient moment on the full even frame.

The X14 centered-index norm comparison on the actual zero-sum vector gives `||v||² ≤ 4||Dv||²`. A certified nonnegative gap is sufficient for this branch. The verifier compares squared nonnegative magnitudes for `(m−λ)||v||² ≤ 4|S(v)||M4(v)|`.

## Sharp shifted Gram radius

`shifted_gram_radius` checks the actual symmetric full Gram, verifies that its leading restriction equals the actual predecessor `A`, and checks full PSD with shared inertia. The supplied force is dual and satisfies the checked equation `(A−λG)x=b` with `λ<0`. The PSD restriction and positive metric make the shifted form positive definite, so the equation uniquely identifies the response. The actual shell coupling satisfies `q−F = cᵀx`.

The verified predecessor energy is `xᵀAx=C+λxᵀGx`, with `C=xᵀb`. Thus the full PSD form gives `|q−F|² ≤ E_c(C+λxᵀGx) ≤ E_c C`. The exact squared sharp radius retains the negative shift. A supplied radius claim is checked against the computed exact value.

In the regression fixture `A=2, G=1, λ=−1, b=3, x=1, E_c=2`, the sharp squared radius is 4 and the loose squared radius is 6. Coupling `9/4` has square `81/16`, and its full Gram is indefinite. The checker rejects that input. An empty predecessor with a nonnegative shell and zero coupling yields zero radius.

## Resources and replay

Use the X10 workspace for the largest pencil or full Gram order. The centered branch additionally uses one rational slot per physical coefficient. All matrix products and shifted solves are verified with checked rational contractions and the existing exact inertia. A failed mathematical premise returns `Ok(None)`. Bad array sizes or an unavailable exact arithmetic operation return an error.

The tests cover repeated and distinct negative levels, the endpoint shift, false source relations, wrong whole opposite floors, altered dormant coordinates of the transport, nonorthonormal metrics, omitted physical moment constraints, asymmetric or indefinite full Grams, false radius claims and an empty predecessor. The independent Python oracle derives all nine accepted records from exact spectral coordinates, physical coefficient contractions and scalar Schur equations. The Rust fixtures compare every public numeric field to the resulting exact values. [Rust tests](../../tests/s06.rs) · [Exact oracle](../../verification/s06_reference.py) · [Local Lean proof replay](../../verification/source_audits/s06/README.md)

The checked pencils use the P22 metric and P21 exact inertia. The one-level and parity APIs consume X10 ground evidence, the source expression uses the X11 spectral transport setting, and the centered branch uses the X14 norm comparison. The X20 disk checker can consume the sharp radius separately. The proposed S06 scope records these finite rational checks and awaits integrated qualification and independent admission.

[xxvii]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXVII_Prime_Phase_Noncollision_Source_Packet_FINAL_v1_0.pdf
[ground]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/True_Ground_Source_Arithmetic_Rigidity_Weil_CCM_2026-09-26_v0_2_PROOFREAD.pdf
[parity]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Exact_Parity_Inertia_Moment_Filtration_Finite_Sign_Rigidity_Weil_CCM_2026-10-24_v0_2_PROOFREAD.pdf
[radius]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Retained_Real_Cross_Parity_Gamma_Escape_Weil_CCM_2026-09-24_v0_2_PROOFREAD.pdf
