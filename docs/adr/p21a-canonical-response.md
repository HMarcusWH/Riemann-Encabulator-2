# Canonical symmetric response and finite Schur blocks

## Row coordinates

Let C be the independent selected columns in the verified rank profile, with
A = C R and R formed from the pivot identity columns and the stored free
dependencies. A consistent ordinary solve gives q = R x₀. Solve the exact
positive definite Gram system (R Rᵀ) α = q and set x = Rᵀ α. The pivot
identity contributes I to R Rᵀ. Each retained dependency column contributes
its outer product. The output is checked against the original system, and the
returned α checks membership in the original row space without reconstructing
the full kernel. Because the supplied A is symmetric, that row space is also
its image. If two solutions satisfy these conditions, their difference
belongs to the kernel and its orthogonal complement, so it is zero.

The uncompressed bordered system and explicit nullspace projection are
capacity comparison routes. The rank-coordinate path avoids forming a
bordered dense matrix and skips the projection entirely at full rank. For
rank r smaller than the order, it uses r² + r rational scratch entries and r
indices. Checked intermediate growth is a computational outcome.

## Schur blocks

For a compatible coupling B and checked canonical responses X, AX = B gives
S = D − Bᵀ X. Symmetry of A and D makes S symmetric. Multiplication with
T = [I −X; 0 I] gives Tᵀ [A B; Bᵀ D] T = diag(A,S). For a single column,
the negative regular witness (−x,1) has energy s. For an incompatible
column, a verified obstruction z satisfies Az=0 and d=bᵀz≠0. The scaled
vector ((−1−c)z,2d) has energy −4d². The implementation checks the actual
full symmetric target and independently evaluates the returned witness.

Source context includes the verification and canonical response premises
in [KernelSafeSchur.lean][response] and the original block energy identities
in [SchurNegativeWitness.lean][witness]. Exact source blob identities are
`47a922e36cca517f9854b5539fb793b75d3ecc7d` and
`7847c11479a999156fb6168574829b68b664a6bb` at the linked archive commit.
The row-coordinate implementation is justified by the finite derivation
above. The public tests include a separate closed-form rank-one oracle,
a consistent noncanonical vector, and full target controls.

[response]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound3/KernelSafeSchur.lean
[witness]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound3/SchurNegativeWitness.lean
