# Complete real Krylov span

The observation module accepts a supplied square rational matrix `K`
and a vector `e` with the same state dimension. The caller chooses
`Vector` to begin at `e` or `Image` to begin at `Ke`. The output
is a checked basis of the complete generated invariant subspace,
its Euclidean Gram, and the final dependence in that basis.

Paper XI (A16) Proposition 3.2 and equations (3.7)–(3.8) use the
image start and a model with distinct nonzero spectral nodes. The
paper's realification and bilinear congruence have separate premises.
The finite real proofs below apply to supplied rational data and
include arbitrary singular or nondiagonal matrices. Complex
bilinear coordinates and Hermitian adjoints are a separate profile.
The manuscript blob is `f74d4bc3480e017ffdb456734f7cf8fc0375bafa`.
[Pinned Paper XI][a16]

## Completeness and arrest

Let `w` be the chosen starting vector. A successful certificate with
rank `r>0` contains the columns
`B=[w,Kw,…,K^(r-1)w]` and coefficients `a` with
`K^r w = B a`. The checked consecutive-column equations give
`K b_j = b_(j+1)` for `j<r-1`. The final relation places the image of
the last column in the same span. Every basis column belongs to the
actual orbit, and invariance implies every subsequent iterate belongs
to the basis span. A nonsingular original-row minor proves all
`r` columns independent. When `r=0`, the checker verifies `w=0`.
The zero-dimensional state space is cyclic by the full-span criterion.

For construction, reduce each pending actual iterate against the
independently selected pivot rows of the earlier reduced columns.
Each retained column has a nonzero pivot and zeros at prior pivots.
If `C` denotes the reduced columns, elimination records the
unit-upper-triangular coordinates `B=C U`. At the first zero
remainder the active factors express the pending iterate in `C`.
Unit triangular back substitution converts them to coefficients in
the original `B` basis. The constructor stops there. It builds the
exact Gram `BᵀB` and verifies the returned certificate using the
actual inputs and the existing P20 rank-minor checker. The checker
does its work in original coordinates with no constructor state.

Image-start vectors for singular `K` belong to `range(K)`. In
positive dimension this bounds their rank below full dimension.
For example, the shift of the order-two Jordan block at eigenvalue
two gives `K=[[0,1],[0,0]]`. With `e=(0,1)` the vector-start
rank is two and the image-start rank is one. An unshifted Jordan
block can be cyclic even with a repeated eigenvalue. The generic
certificate uses the actual iterate and minor equations.

## Workspace and checks

The constructor queries checked sizes with `krylov_workspace_size(n)`.
It requires `n²` rational positions each for basis and Gram, `n`
relation entries and pivot indices, and `2n²+n` rational scratch plus
`n` scratch indices. Basis storage is column-major and the returned
view has logical shape `n×r`. Gram storage is row-major with
logical shape `r×r`. Outputs are borrowed only through their written
certificate prefixes. Shape and capacity validation precede writes.
An arithmetic failure can invalidate outputs and scratch.

At actual arrest rank `r`, at most `r` applications to retained
columns are needed to construct the orbit, with one additional
initial multiplication for the image convention. Reductions and
the Gram use `O(n r²)` scalar operations. Verification covers the
actual recurrence with `O((r+1)n²)` scalar work, the Gram with
`O(n r²)`, and the selected rank minor with `O(r³)`.
The verification-only workspace uses `r²` rationals and `r`
indices. The fixed rational capacity still applies to every
intermediate, including squared Gram coefficients.

The [independent Fraction model](../../verification/s08_reference.py)
forms the full powers, determines rank by enumerating exact
determinant minors, and solves the final relation with Cramer's rule.
The [public API tests](../../tests/s08.rs) replay 288 cases across
both conventions, reject forged start, closure, independence and
Gram evidence, and test arrest before a later unnecessary power
would overflow.

[a16]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XI_Finite_Quadratic_Rigidity_Lattice_NonRepair_2026-10-27_v0_2_PROOFREAD.pdf
