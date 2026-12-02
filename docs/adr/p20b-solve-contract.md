# Exact systems from a verified rank profile

The rank certificate names actual original rows and columns. Write their
square intersection as B. The independent rank check verifies B is
nonsingular and every other column is an exact combination of the selected
columns. The prepared system then factors B once using ordinary rational
row-pivoted LU. It retains the original matrix and rank certificate, so a
factor cannot be reused with a different matrix.

To solve a right-hand side, solve the B system on the selected rows and set
the free coordinates to zero. Check all original rows against the actual
right-hand side. On failure at row i, solve Bᵀc = A[i,J]ᵀ using the same LU
and put coefficient 1 at i and −c at the selected rows. This combination
kills the selected columns, and hence all columns because the verified
certificate establishes their span. Its right-hand side product is the
nonzero original-row residual. The implementation checks both properties
on the full original matrix before returning an inconsistency verdict.

In ascending order of the free columns, the constructed basis puts an
identity on the free rows and the negatives of the stored dependency
coefficients on the pivot rows. The checker accepts any basis with the
right nullity. It tests all entries of AN and nonsingularity of the basis
restricted to the actual free rows. The restriction to free coordinates is
an isomorphism of the nullspace because the selected columns are
independent. Its inverse is given by the constructive basis.

The empty-row matrix has every right-hand side consistent and the entire
coordinate space as its kernel. The empty-column matrix has a trivial
kernel, and a nonzero right-hand side yields an original-coordinate basis
vector obstruction. Source authority is classical linear algebra and the
finite consequences proved above. The rank profile uses the original
unscaled matrix for verifying each output.

Construction uses the existing rank workspace plus `r²` rationals and
`r` indices for the prepared factor. Reuse it for each right-hand side
with another `r` scratch entries. Checking an arbitrary basis uses
`(n−r)²` rationals and `n−r` indices. Output has row-major order. Checked
arithmetic and workspace failures produce no outcome. The dense
arbitrary-precision reference compares augmented ranks on 432 supplied
systems, including rectangular, singular and both empty-axis cases.
