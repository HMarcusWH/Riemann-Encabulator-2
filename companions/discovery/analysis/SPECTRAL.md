# Exact spectral profile · EA02 and EA06a

Run the focused suite from the companion directory with **python -B analysis/test_spectral.py**. In the analysis directory, spectral.samples() returns four caller-owned examples. Use spectral.propose(goal), then spectral.verify(goal, cert) with the original goal. Both functions raise ValueError for invalid domains, detected resource exhaustion, or an unsuccessful sufficient condition. An unsuccessful proof attempt leaves the mathematical target open.

All rational inputs are reduced strings with a positive denominator, for example "-2/3", "0", "5". Each matrix is an array of rows. The result is reconstructed from the caller's data. The SHA-256 subject field covers compact sorted-key JSON of that data. The digest binds the object and supplies no mathematical authority by itself.

## Compact interval inertia

The goal has kind **spectral-inertia**, interval [a,b] with a strictly less than b, and coefficients [H₀,…,H_d] of the symmetric pencil H(t) in ascending powers. Every coefficient is checked for symmetry. All real parameters on the closed interval are included.

The certificate contains the characteristic polynomial in two variables. Row k of `charpoly` is the polynomial $c_k(t)$, in ascending powers of $t$, multiplying $\lambda^{n-k}$ in $\det(\lambda I-H(t))$. The default proposal interpolates rational Faddeev–LeVerrier coefficients. The [optional modular proposer](MODULAR-PENCIL.md) reconstructs the same rows from finite fields when a bounded prime product suffices.

The verifier requires a monic polynomial and bounds each row's degree by $kd$. At $t=j$ for $j=0,\ldots,nd$, write $s=\max(1,\lceil j/d\rceil)$ for $d>0$, or $s=1$ for a constant pencil. Earlier evaluations have already determined all rows of degree less than $j$. The remaining discrepancy has degree at most $n-s$ in $\lambda$. The verifier compares exact determinants by rational elimination with row swaps at $\lambda=0,\ldots,n-s$. Together these triangular checks determine the polynomial exactly. Evaluation outside the requested interval is valid because the family is polynomial globally.

Let r be the largest k with a nonzero row. By real symmetry the rank at each t equals the number of nonzero eigenvalues. The generic rank is r and the exceptional parameters are precisely the roots of $c_r$. This includes pencils with identically vanishing determinant. A constant nullity gives no general claim of a fixed nullspace.

After square-free extraction and removal of endpoint factors, the verifier counts distinct interior roots with Sturm's theorem. Each pair in boxes represents one of these roots, in increasing order. A singleton is an exact rational root. A proper pair isolates one root in the open box, with both box boundaries certified regular. Disjoint interiors and a checked total root count exclude omissions. Inside an isolating interval the exceptional object is the unique algebraic zero, not the entire box. The two end points are treated directly.

Result arrays use the following conventions.

- **endpoints** gives a and b in that order.
- **exceptional** gives each interior root in the corresponding certificate box, ordered from left to right.
- **openCells** lists the full open intervals between these ordered points. The rational coordinate at is a regular representative. Constancy of inertia follows from eigenvalue continuity and constant rank over the interval.
- **inertia** is [positive count, negative count, zero count]. Exact sign variations of the characteristic polynomial and its reflected polynomial give the counts. Descartes' inequalities are equalities because all eigenvalues are real and zeros are counted separately.
- **contactOrders** gives the positive local vanishing orders of eigenvalue branches with a finite order. Permanently zero branches contribute to the nullity and are omitted from this list.

For a polynomial q and square-free defining polynomial p, the Sturm–Tarski query at a singleton algebraic zero uses the variation difference for the signed remainder sequence starting with p and the remainder of $p'q$ modulo p. It equals the sign of q there. Positive normalization of the remainders preserves all signs. Queries on successive derivatives give the exact vanishing orders of each nonidentically-zero characteristic row. The implementation uses the same sign and coverage routines for construction and replay. The determinant check uses a different method.

The contact-order argument uses real-analytic eigenvalue branches of a Hermitian polynomial family near a real point. Order their finite vanishing orders $v_1\le\ldots\le v_r$, including order zero for branches nonzero there. The valuation of $c_k$ is at least the sum of the first k orders, by expansion in elementary symmetric functions. At every strict jump after k, and at k=r, the product with minimum order is unique. Hence the lower convex hull of the points $(k,\operatorname{ord} c_k)$ has slopes exactly those orders, counted by horizontal lengths. Coefficient cancellation can raise points above the hull. The checker reconstructs the hull and tests integrality. This output concerns contact with zero. Classifying coincidences between two nonzero eigenvalues requires a different target. [Sign characteristics of Hermitian matrix polynomials](https://eprints.maths.manchester.ac.uk/2415/) · [Sturm–Tarski reference](https://api.repository.cam.ac.uk/server/api/core/bitstreams/deffab84-39e7-498a-8a28-87b42b1111b1/content#page=36)

## Punctured Schur response and singular base

The goal has kind **spectral-schur-germ**, a rational base, and symmetric coefficients of the block pencil $H=\begin{pmatrix}A&b\\b^T&d\end{pmatrix}$ with the final scalar coordinate distinguished. The predecessor A must be invertible over the rational function field. Its determinant may vanish at the base.

The proposal interpolates the predecessor determinant, each Cramer numerator, and the full determinant. At nonsingular grid points one elimination gives the determinant and solves for the coupling. At singular points the proposer evaluates the determinants directly. The checker verifies all identities using separate determinants on a disjoint grid of negative integers of sufficient size for the degree bound nd. These polynomials determine $A^{-1}b$, $b^TA^{-1}b$ and $d-b^TA^{-1}b$ on a punctured neighborhood. Each nonzero result has a signed order and a four-term normalized series starting at that order, in powers of t minus the base. An identically zero result carries a zero flag. These exact germs specify local behavior. A numerical radius or a uniform bound on an interval requires additional evidence.

The pointwise response has a separate certificate. A compatible response supplies a preimage y so that $x=Ay$ and $Ax=b$ hold at the base. Symmetry puts x in the orthogonal complement of the kernel, proving canonicity. Incompatibility supplies w with $Aw=0$ and $b^Tw\ne0$. For $A=t^2$, $b=t$, $d=1$ the punctured scalar response is 1, its canonical scalar value at zero is 0, and the vector response has order −1. These are three different assertions.

This profile adapts kernel-safe compatibility and local quotient arguments with classical Cramer algebra. The Zeta23 declarations concern the mathematics. The software checker has finite regression coverage and no general executable-refinement proof. [Kernel-safe Schur](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICARound3/KernelSafeSchur.lean) · [Local quotients](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICA/LocalQuotients.lean)

## Whole-complement sufficient certificate

The **spectral-complement** goal fields core, coupling, shift, perturbation, residualSquared and gamma stand for $A,B,V,C,R^2,\gamma$ respectively. The claim is positive semidefiniteness of $\begin{pmatrix}A&B\\B^T&V+C\end{pmatrix}$. Every input except B and the positive scalar gamma is symmetric. Legacy receipts prove the three residual matrices positive semidefinite with all principal minors. For dimension four or larger the proposer tries the `permuted-ldl/1` witness. The checker validates each permutation, verifies all pivots are nonnegative, and reconstructs every entry of the permuted residual matrix from the unit lower triangular factor. The matrix for $R^2$ is supplied directly. It is automatically positive semidefinite under the second condition.

$$ A-\gamma I\succeq0,\qquad R^2-B^TB-C^2\succeq0,\qquad \gamma V-\gamma^2 I/4-R^2\succeq0. $$

Summing the last two matrices and $(C+\gamma I/2)^2$ gives $\gamma(V+C)-B^TB$. Completing the core square proves the claim. The sample has noncommuting V and C. The tests include equality for the earlier scalar sharp threshold. A failure of a sufficient inequality carries no conclusion about the sign of the input. This is a finite specialization of the integrated roadmap's matrix-budget derivation. The earlier P22c implementation has a distinct contract. [P22c source contract](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/488b503371d1d573824d6c4b9493afd468dec7fa/docs/adr/p22c-core-certificate-contract.md)

## Capacity and reproducibility

Matrix size is bounded by 6 per square input, polynomial degree by 16, and nd by 24. Input numerator and denominator widths are capped at 96 bits. Proof polynomial and kernel-witness entries use up to 4096 bits and box endpoints up to 1024 bits. Isolation stops at depth 96. Selected arithmetic intermediates have a 12,288-bit guard. A width limit returns an open result with the stage, configured bit cap and observed width. Python integer temporaries can exceed this guard before reduction. A process-level quota is appropriate for a strict resource budget. The independent checks in the tests use known congruences, exact scalar examples, and negative mutations.
