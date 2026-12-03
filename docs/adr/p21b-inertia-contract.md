# P21b symmetric congruence and inertia

The `inertia` module accepts a square exactly symmetric `Rational128Matrix`.
It constructs a finite rational certificate for

$$P^T A P=L D L^T.$$

At position $i$, the permutation stores the original index of row and column
$i$ in the permuted matrix. The lower factor is row-major and has identity
blocks on the diagonal. The diagonal factor contains nonzero scalar pivots,
two-by-two zero-diagonal blocks with nonzero coupling, and one trailing zero
block. `PivotBlock` stores these blocks using one entry per coordinate.
The order-zero input has empty factors and inertia $(0,0,0)$.

## Construction

In the active symmetric trailing matrix, choose the first nonzero diagonal.
When all active diagonals vanish, choose the first nonzero pair above the
diagonal in row-major order. If no pair exists, the active part is zero.
Move the selected indices by symmetric row and column exchanges and reorder
the previously installed multipliers on those rows. This preserves the
relation between the original indices and completed pivots.

For a scalar $d$, the inverse is $1/d$. For a pair
$B=\begin{bmatrix}0&b\\b&0\end{bmatrix}$, its inverse exchanges the coordinates
and divides each by $b$. Both pivots are nonsingular by construction. Writing
the active matrix in pivot coordinates as

$$
\begin{bmatrix}B&C^T\\C&E\end{bmatrix}
=
\begin{bmatrix}I&0\\C B^{-1}&I\end{bmatrix}
\begin{bmatrix}B&0\\0&E-C B^{-1} C^T\end{bmatrix}
\begin{bmatrix}I&B^{-1}C^T\\0&I\end{bmatrix},
$$

shows that the newly installed multipliers are $C B^{-1}$ and that the
remaining active matrix is its Schur complement. Induction gives the stated
factorization. A scalar contributes one count in its sign. A two-by-two
zero-diagonal block contributes one positive and one negative because the
vectors $(1,1)$ and $(1,-1)$ have opposite nonzero form signs. Inertia is
invariant under the invertible permutation and triangular changes of basis.

## Independent acceptance

The checker validates a bijection of the original indices, the coefficient
and pivot shapes, the identity diagonal blocks of the lower factor, and the
nonzero pivots. It evaluates each entry of the symmetric product from the
supplied factors and compares it with the original input under the
permutation. It also checks that the original matrix's independently
certified P20a rank equals the sum of the positive and negative counts.
Arithmetic or workspace failures have separate error variants from
mathematical rejection. A constructor result contains the factors and
inertia only after this check succeeds.

The producer needs $n$ output indices, $n^2$ output rationals, and $n$
output pivot entries. Scratch is the square P20a budget of $n^2$ native
integers, $2n$ indices and $n^2$ rationals. The constructor uses the rational
area for the Schur matrix and reuses it during rank replay. All output and
scratch extents are checked before either area is written. A later checked
failure may leave work data there. The library uses no dynamic allocation.
Construction and replay each take $O(n^3)$ bounded exact arithmetic.
The profile can report capacity on intermediate rational or independent
integer-rank work.

## Verification

The independent small-matrix oracle derives the coefficients of the cubic
characteristic polynomial from principal minors and counts signs using
Descartes' rule on $p(t)$ and $p(-t)$. Symmetry makes all roots real, so
those two variation counts are exact after zero roots are removed. Tests
exhaust all 729 symmetric three-by-three matrices with independent entries
in $\{-1,0,1\}$. A rational Vandermonde change of coordinates supplies an
additional rank-deficient form with independently known inertia. Other
controls include pair reordering, false factors, invalid pivots, forged
zero rank, nonsymmetry, empty forms, positive forms and capacity errors.

```sh
cargo +1.85.1 test --offline --locked --test test_exact_inertia
cargo +1.85.1 test --offline --locked --release --test test_exact_inertia
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```

The authority for this contract is classical symmetric elimination and
Sylvester's law, with the local specialization above. Paper XXVI §§5–6 and
Appendix A provide context for a later shell ledger and retain their
separate source audit. [Research source map](../RESEARCH_EXTRACTION_MAP.md)
