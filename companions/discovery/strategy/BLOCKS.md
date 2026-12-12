# Exact common reducing blocks

This route accepts rational square operators \(A_i\) acting on columns and a rational symmetric positive definite metric \(G\). A reducing sector is required to be orthogonal for \(G\). The claims concern \(\mathbb Q\) with this metric. A rational orthogonally irreducible family can have invariant subspaces that lack the required orthogonal complement. It can also split over an extension field.

## Constructive route

The linear system for the projector's containing space is

\[
 X A_i=A_i X\quad\text{for all }i,\qquad G X=X^\mathsf{T}G.
\]

It has \(n^2\) unknowns. The finder constructs the nullspace over exact rationals. A nonscalar vector in this space becomes a candidate generator \(X\). Additional deterministic linear combinations may expose partitions that any one chosen nullspace vector would miss. The minimal annihilating polynomial \(m\) follows from the first dependence among \(I,X,\ldots,X^n\). The SPD metric makes \(X\) self-adjoint over the reals and its minimal polynomial square-free.

If \(m=f g\) for two nonconstant coprime rational factors, compute \(b f+c g=1\). Then \(P=c(X)g(X)\) is a proper projector. It vanishes modulo \(g\) and equals one modulo \(f\), so \(P^2=P\) follows from \(m(X)=0\). Since \(f,g\) are coprime and both proper factors of the minimal polynomial, neither \(P=0\) nor \(P=I\) is possible. The polynomial functional calculus preserves commutation and metric self-adjointness. Independent columns of \(P\) and \(I-P\) give the two charts, and the same procedure recurs on each block. Recursion strictly decreases the dimension.

The degree-two case uses an exact rational square-root test on the discriminant. For higher degrees, try a bounded Kronecker interpolation search. Normalize the polynomial to a primitive integral polynomial. Any rational factor has a primitive integer representative by Gauss's lemma. Its values at distinct integer probes divide those of the original polynomial. Interpolate integer candidate factors from a bounded divisor search and check actual exact division. This can discover irreducible quadratic factors inside a reducible quartic even when there are no rational roots. Its trial and divisor-value limits are explicit. A miss does not establish irreducibility.

## What an independently checked leaf can prove

- The metric-adjoint commutant is computed independently by applying the constraint map to the standard matrix units. Nullity one proves there are only scalar elements, hence no proper projector.
- A candidate generator can instead carry an irreducible monic annihilator over \(\mathbb Q\). A quadratic discriminant may prove this directly. For higher degree, verify an irreducible reduction modulo a small prime where coefficient denominators are invertible. Frobenius powers and gcds independently check the finite-field assertion. With degree preserved, Gauss's lemma implies rational irreducibility. The certified minimal polynomial equals the irreducible annihilator, because the minimal polynomial is nonconstant and divides it. If the dimension of the metric-adjoint commutant equals the degree, the independent powers \(1,X,\ldots,X^{\deg(m)-1}\) fill the whole space. It is then the field \(\mathbb Q[X]\), whose only idempotents are zero and one.
- The verifier can accept a proper splitting identity even when some shorter blocks remain open. The result marks verified irreducible leaves separately. A one-block certificate with no verified obstruction cannot close an irreducibility objective.

For example, the matrix \(\left(\begin{smallmatrix}0&1\\2&0\end{smallmatrix}\right)\) is self-adjoint for \(\operatorname{diag}(2,1)\). It has invariant real lines with eigenvalues \(\pm\sqrt2\), yet lacks proper rational reducing subspaces. This is a field obstruction, not a failed factor search.

## Evidence contract

Input object fields are `kind: "block_decomposition"`, `dimension`, `operators`, and `metric`. The final chart consists of column basis \(B\), inverse \(C\), block dimensions \(d_j\), and block-diagonal reduced operators \(R_i\). Exact replay checks

\[
 C B=B C=I,\qquad A_iB=BR_i,\qquad B^\mathsf{T}GB\ \text{block diagonal}.
\]

These identities reconstruct every original \(A_i=BR_iC\). In particular \(P_j=B E_j C\) for the diagonal block mask \(E_j\) is an original-coordinate projector. The checked identities give \(P_j^2=P_j\), pairwise annihilation, \(\sum_jP_j=I\), commutation with all \(A_i\), and \(G P_j=P_j^\mathsf{T}G\). No floating-point spectrum is consulted. A cheap coordinate-support route can provide the same witness with a permutation basis and omit irreducibility claims.

The constructor exposes order at most 12 and up to six operators. The standalone verifier accepts order up to 24 for basis-only witnesses and up to 12 for leaf obstruction checks. Input entries are canonical rationals of at most 256 decimal digits per component; evidence entries at most 4096. The solver uses the common global exact arithmetic and bit budgets. The verifier has separate work and bit limits. An oversized input, arithmetic refusal or no proper factor within bounded search is an open route. This is neither a complete rational decomposition algorithm at arbitrary order nor a canonical choice among equivalent reducing decompositions.

The finder streams sparse equations and extends one elimination state through the successive powers of a proposed generator. Pivot rows with at least eight entries switch to contiguous storage when they occupy at least half the remaining columns. The conversion is charged to the work meter. Replay computes rank from the images of the standard units using its own column elimination. The interpolation cap counts 2,500 distinct normalized candidates per degree. Divisor tuple enumeration and interpolation also consume the overall arithmetic budget, including tuples that do not yield a new candidate.

Run the unit controls from the companion directory with `python -B -m unittest strategy.test_blocks -v`. The exact noncommuting pilot has all coordinate pairs connected in the union of supports. It discovers two irreducible sectors of dimension two. Tests also cover positive metrics not equal to the identity, the field obstruction, interpolation when no rational root exists, open routes, zero operator families, and forged inverse, block, metric and commutant claims.

## Literature correspondence

Maehara and Murota's Algorithm 3.5 derives a generic self-adjoint element from a commutant and diagonalizes it over \(\mathbb C\), with a real variant. The rational route uses the linear equations but replaces numerical eigenspaces and genericity assertions with exact rational factorization and projector witnesses. It does not import their generic finest-block or error guarantees into the rational scope. [Paper](https://doi.org/10.1137/090779966) · [Technical report, Section 3](https://www-new.keisu.t.u-tokyo.ac.jp/data/2009/METR09-53.pdf)

The spectral calculus, Kronecker interpolation, rational field theory and modular irreducibility tests are established mathematics. The contribution here is their integration into bounded candidate generation with independent rational replay.
