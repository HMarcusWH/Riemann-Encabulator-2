# Mathematical research notes

## Exact polynomial lumping

Let \(f:\mathbb Q^n\to\mathbb Q^n\) be a polynomial vector field and let \(C\) contain all requested linear output rows. For a full-row-rank \(D\), with section \(S\) satisfying \(DS=I\), exact linear lumping means \(C=LD\) and \(Df(x)=g(Dx)\) as polynomial identities.

### A smaller verification problem

Fix \(u\in\ker D\). A directional derivative of \(F(x)=Df(x)\) annihilates this direction at every \(x\) exactly when each Jacobian coefficient row of \(F\) annihilates \(u\). Equivalently, every coefficient row \(w\) satisfies \(w=(wS)D\). Then \(F(SDx+t(x-SDx))\) has zero derivative as a polynomial of \(t\). Over characteristic zero this polynomial is constant. Thus
\[
  Df(x)=Df(SDx).
\]
Checking \(Df(Sy)=g(y)\) is sufficient to prove the desired original-coordinate identity. It is also necessary since \(DS=I\). It avoids expanding \(g(Dx)\) in a potentially dense ambient basis. The independent verifier implements both routes. The characteristic-zero assumption matters. In characteristic \(p\), \(t^p\) has zero derivative yet is nonconstant.

The companion extends the output rows by invariant closure under the coefficient matrices of \(J_f\). It can materialize those matrices, as in the direct form of the CLUE algorithm. The alternative computes each projected polynomial \(r f\) before extracting its derivative coefficients. Linearity gives exactly the same coefficient rows. It can expose cancellation earlier and avoids storing a dense coefficient pencil. It cannot change the closed row span. Capacity limits still apply to the intermediate reduced polynomials.

To prove minimality, each retained row has a derivation from an output seed by a labelled coefficient action. Thus every admissible invariant row space must contain all retained rows. Their right inverse proves independence. The verified quotient identity and output decoder prove the matching upper bound. Minimum refers to linear outputs and a linear state map. A nonlinear model might admit a different reduction.

The criterion is classical. Li and Rabitz developed the Jacobian invariance characterization. CLUE develops exact coefficient algorithms, including modular mechanisms. The implementation uses independently written rational arithmetic and adds comparison between two exact replay routes. [Li and Rabitz](https://doi.org/10.1016/0009-2509(89)85014-6) · [CLUE](https://arxiv.org/abs/2004.11961)

### From nonlinear identity to a new observable

Differentiating a checked \(Df=g\circ D\) yields
\[
  D J_f(p)=J_g(Dp)D.
\]
Let a new requested row \(h=wD\). Over any ordered list of supplied anchors \(p_i\), induction gives
\[
  hJ_f(p_1)\cdots J_f(p_s)=wJ_g(Dp_1)\cdots J_g(Dp_s)D .
\]
This bridge is general across anchors, and it applies to a new output when its representation is verified. It does not assert that a list of anchor Jacobians is an exact derivative of a nonlinear flow across arbitrary time steps. The new implementation reuses a certificate, derives the word target from current data and verifies consistency or nonidentifiability on the original affine fibre. If the new output falls outside the span or the model changes, original evidence cannot transport it.

A quotient for only a finite set of evaluated Jacobians may have smaller dimension than the global polynomial quotient. For example, an extra coupling multiplied by \(x_1\) vanishes on the anchor hyperplane \(x_1=0\) while its coefficient matrix still affects the global problem. Such a finite-anchor closure is a possible distinct future strategy with a narrower reuse contract.

## Common blocks of a nonlinear field

A reducing projector \(P\) that commutes with every coefficient of \(J_f\) satisfies \(P J_f(x)(I-P)=0\) and \((I-P)J_f(x)P=0\). As in the section argument, \(Pf(x)\) depends only on \(Px\), and \((I-P)f(x)\) depends only on \((I-P)x\). Their complementary subspaces give product dynamics in a reconstructed coordinate chart.

Enumerating all coefficient operators can be costly. The implemented product route constructs a candidate from at most six independent coefficient maps, then separately certifies each quotient from the *full* vector field. A positive conclusion requires absence of cross-sector terms in every child. In a test, a degree-five cross coupling was invisible in the maps used to choose the chart, yet the complete verifier rejected that chart. Conversely, if the admitted subset already has no rational metric-orthogonal split, adding maps does not create one.

The common reduction algorithm solves a rational metric-adjoint commutant. For coprime factors of an annihilating polynomial of a self-adjoint commutant element, a Bézout identity constructs a complementary idempotent. Exact replay checks original similitude, metric congruence and every off-sector entry. In the irreducibility certificates, a one-dimensional self-adjoint commutant excludes nontrivial metric-orthogonal projectors. If the entire relevant commutant is generated by an element with irreducible polynomial, the field has only zero and unit idempotents. Existence of a purely real splitting is a different claim. [Maehara–Murota](https://doi.org/10.1137/090779966)

## Discovering a Cauchy chart from reciprocals

For a zero-free rational matrix \(A\), form \(B_{ij}=1/A_{ij}\). If \(A_{ij}=u_i v_j/(x_i-y_j)\), the reciprocal has rank at most two. Distinct axes and nonzero row and column weights give rank two for square order at least two.

Converse for rank two. Factor \(B=p r^{\mathsf T}+q s^{\mathsf T}\), and choose \(\lambda\in\mathbb Q\) avoiding the finitely many zeros of \(q_i+\lambda p_i\) and \(r_j-\lambda s_j\). Define
\[
 x_i=p_i/(q_i+\lambda p_i),\quad y_j=-s_j/(r_j-\lambda s_j),\quad
 u_i=1/(q_i+\lambda p_i),\quad v_j=1/(r_j-\lambda s_j).
\]
Then \((x_i-y_j)A_{ij}=u_i v_j\). For distinct axes it suffices to rule out proportional reciprocal rows and proportional reciprocal columns. The fractional linear coordinate maps preserve this distinction. Nonzero original entries give disjoint row and column axes. Repeated axes are a real counterexample to the argument that rank alone implies a nonsingular structured problem.

To solve \(A x=b\), interpolate a numerator of degree at most \(n-1\) for the rational function with known denominator \(\prod_j(z-y_j)\). Its values at row nodes are derived from \(b_i/u_i\), and the residues give the unknown scaled coordinates. The final replay evaluates the displacement and all original residuals. The recurrence and interpolation routes can be quadratic when the chart exists. In particular this does not assert a global speedup for discovering unknown operators. The library comparison includes Bareiss and p-adic Dixon controls, with differing exact operation scopes. The rank test and chart reconstruction here are an independent derivation using standard Cauchy geometry, with no priority claim. [Bostan et al.](https://doi.org/10.1137/16M1062855)

## The right scope for a negative result

A finite search can establish that a tried representation violates a particular premise. It cannot prove a global absence of useful mathematics. A full observable span proves no smaller quotient in the stated linear class. A field proof excludes only the specified rational metric-orthogonal projector. A small operation budget returning open proves neither. In the linear solver, a zero leading pivot in an invertible Toeplitz system can stop the structured recurrence while pivoted exact elimination still solves the same target. In the controller, decomposition can cut problem size and nevertheless increase total search and replay cost.
