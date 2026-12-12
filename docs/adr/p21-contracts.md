# Finite canonical Schur response and inertia

## Canonical response

Let a verified rank minor determine pivot columns and free-column
coordinates $C$. In the original order every row of $A$ lies in the
row space of $R=[I\ C]$. The selected minor has full proved rank, so
the row spaces coincide. For a symmetric $A$, this is the image of
$A$ and equals $(\ker A)^\perp$. If a compatible right-hand side has a
solution whose pivot coordinates are $u$ and whose free coordinates
are zero, a row-space solution $x=R^T\alpha$ must satisfy
$(I+CC^T)\alpha=u$. The coefficient matrix is positive definite
because $RR^T$ has quadratic form $\|R^Tz\|^2$ and $R$ contains
$I$. Checking $Ax=b$ and $x=R^T\alpha$ establishes existence and
uniqueness in the specified Euclidean coordinates. An incompatible
right-hand side requires a separate checked left-kernel obstruction.

`prepare_canonical_response` borrows the verified symmetric system and
stores the factored row Gram in caller-owned storage. For proved rank $r$
the factor uses $r^2$ rationals and $r$ pivot indices. Each `apply_into`
uses $r$ temporary rationals and checks the original equations for its own
right-hand side. Reuse the factor only for the borrowed system. The same
branch-specific outputs and capacity errors apply as in the one-shot call.

## Actual block and witness

The full symmetric target has blocks $A,B,B^T,D$. For any
$AX=B$, the congruence by
$T=\begin{pmatrix}I&-X\\0&I\end{pmatrix}$ yields
$T^TMT=\operatorname{diag}(A,D-B^TX)$. The checked Schur routines
require the actual target and a canonical response for each column.
For a compatible scalar shell the vector $(-x,1)$ has energy
$c-b^Tx$, strictly negative only when that scalar is negative.
For an obstruction $Az=0$ and $d=b^Tz\ne0$, the scaled vector
$((-1-c)z,2d)$ has energy $-4d^2$. Both constructors replay the
energy on the supplied original target.

## Original-coordinate inertia

Symmetric elimination chooses a nonzero diagonal pivot when
available. If the remaining diagonals vanish, any nonzero
off-diagonal entry $d$ yields the invertible block
$\left(\begin{smallmatrix}0&d\\d&0\end{smallmatrix}\right)$, with
one positive and one negative direction. Each step subtracts the
pivot block's exact Schur contribution. A remaining zero block
contributes only null directions. The independent certificate checks
the permutation, unit lower factor, pivot structure and every entry
of $P^TAP=LDL^T$. Congruence preserves inertia, and the reported
counts follow from the verified pivot blocks.

## PSD predecessor and regular prefixes

The one-shell classifier first establishes PSD by checking the
predecessor's complete congruence. A compatible response adds the
sign of the checked scalar to the predecessor inertia. If coupling
to the kernel is nonzero, remove the component in the range by
congruence, then choose a kernel basis containing one vector whose
coupling is nonzero. The residual shell has an invertible
two-dimensional block of negative determinant. It adds one positive
and one negative direction and consumes one predecessor zero
direction. A strict negative classification also requires its full
original-target energy witness. See the [pinned Lean
source replay](../../verification/source_audits/p21c/README.md).

The fixed-order regular ledger independently requires every prefix
pivot to be nonzero. Each Schur step adds the pivot's sign to inertia
and multiplies the preceding determinant by the pivot. This ledger
records coordinate pivots and cannot substitute for general pivoted
inertia across a singular prefix.
