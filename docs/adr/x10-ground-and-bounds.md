# X10 ground, first-crossing and spectral bracket certificates

The inputs are a supplied rational symmetric form `H` and an independently prepared positive definite Gram `G` in the same coordinates. `SpectralPencil` binds both actual matrices. The finite specialization uses the source results on one-shell birth, whole-complement positivity, the kernel tower, and the Gram-normalized regular determinant ratio. [Paper XXIII §§4, 6][xxiii] · [Canonical First-Crossing §§4–5][crossing] · [Paper XXVI Proposition 7.1][xxvi] · [Native complement theorem][lean]

## Ground and complete multiplicity

`check_ground` accepts a supplied rational level `λ`, a nonzero vector `v` and columns proposed as the full kernel of `H − λG`. It checks the original shifted equation on `v`, computes verified inertia on the actual shifted matrix, and requires zero negative index. It also checks every supplied kernel column against the actual shift and independently verifies column rank and the full nullity.

For any nonzero vector `z`, positivity of `G` makes `zᵀGz` positive. The verified shifted inequality gives `zᵀHz / zᵀGz ≥ λ`. The checked eigenvector attains equality. The complete shifted kernel therefore gives the actual ground multiplicity, including ties.

## First-crossing and complement

`check_first_birth` checks a supplied embedding `E` between pencils differing by one dimension. The actual restrictions must agree for both forms and metrics. Positive definiteness of `EᵀG_large E = G_small` proves that `E` is injective. Predecessor PSD bounds the successor negative index by one because any two-dimensional negative subspace intersects the embedded predecessor nontrivially. A strict negative quadratic value in the actual successor proves equality.

`check_negative_complement` accepts either a verified negative generalized eigenline with metric orthogonality or a strict negative witness with form orthogonality. It checks every pairing with the actual normal vector, the full rank of `n−1` columns, and PSD of the actual restricted form. For a metric eigenline, `Hv = λGv` converts metric orthogonality into form orthogonality. The full basis then splits off the one-dimensional negative block.

For `H = diag(−10,1)` and `G = I`, the negative witness `(1,2)` has energy −6. Its Euclidean orthogonal vector `(−2,1)` has energy −39. The form-orthogonal vector `(1,5)` has energy 15. The exact witness and eigenline checks distinguish these premises.

## Nested kernel and two-plane margins

`check_kernel_step` checks both actual nested PSD forms, the complete predecessor kernel, and its image in the actual successor kernel. The source deduction follows since a zero-energy vector of a PSD form belongs to the kernel. The implementation also checks the homogeneous equations on every image column. The step can be repeated across a supplied finite chain.

`check_negative_two_plane` checks the full actual Gram `BᵀGB` of two supplied columns for positive definiteness and `Bᵀ(H + ηG)B` for negative semidefiniteness with `η > 0`. These conditions prove strict negativity on the entire two-dimensional plane and give negative index at least two. The result retains both actual cross pairings for checking metric and form orthogonality.

`metric_normalized_shell_scalar` verifies actual nesting, computes the two consecutive form and metric determinants, and returns `(Δ_new / Δ_old)(ω_old / ω_new)`. The predecessor form must be regular. In the exact Paper XXVI example the frame ratio −75 and Gram factors 4 and 100 give the normalized pivot −3. The pivot describes the added shell after elimination. Its value enters the determinant and inertia ledger.

## Shifted counts and brackets

Congruence by the inverse square root of the positive metric identifies `H − tG` with a symmetric matrix shifted by `t` times identity. Its inertia therefore counts generalized eigenvalues above, below, and exactly at `t`, with multiplicity. The exact implementation reuses original-coordinate inertia and requires no square root. `check_shifted_inertia` verifies supplied congruence factors against the actual shift.

The ascending one-based index `k` is below the threshold when `k ≤ n_−`, at it when `n_− < k ≤ n_− + n_0`, and above it otherwise. `bracket_eigenvalue` checks the initial enclosure and every exact rational midpoint. A verified equality collapses the interval and returns the full tied index range. After the trial budget it returns the remaining closed enclosure. An empty pencil has no controlled index. A capacity or workspace error returns no certificate.

`bracket_eigenvalues_into` takes sorted one-based ranks, including repeated
ranks, and one output slot for each request. At each refinement round the
slots describe disjoint interval interiors. One checked inertia triple
partitions all ranks sharing an interval. The output preserves input order,
per-rank round limits, and full tie multiplicities. It uses the same shift
workspace as a scalar query and invalidates the batch on error.

## Reproducible checks

Size the scratch for the largest supplied order using `spectral_workspace_size`. The shifted and restriction arrays use quadratic caller storage, and the power-of-two bisection schedule reuses it at each trial. Work at each threshold follows the shared exact congruence and rank operations. General restrictions use dense products, and the two-plane check uses only two product columns.

The Rust tests check 448 shifted inertias with independent nonunitary pencil fixtures and the exact irrational bounds for both roots of `x²−2`. Additional controls cover a tied kernel, false inertia factors, a false ground eigenpair, nonidentity metrics, omitted complement columns, negative predecessor, singular kernel propagation, an indefinite plane with two individually negative directions, Gram determinant correction and checked overflow. [Rust tests](../../tests/x10.rs)

```bash
cargo test --locked --test x10
cargo test --locked --doc
```

[xxiii]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXIII_Joint_Quartic_Ground_Source_Rigidity_FINAL_v1_0.pdf
[crossing]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Canonical_First_Crossing_Shell_Rigidity_Weil_CCM_2026-10-01_v0_2_PROOFREAD.pdf
[xxvi]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXVI_Regular_Quartic_Spectral_Flow_Schur_Inertia_FINAL_v1_0.pdf
[lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/JointGroundBirth.lean
