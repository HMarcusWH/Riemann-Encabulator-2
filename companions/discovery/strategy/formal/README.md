# Exact proof bridges for mathematical strategy discovery

The statements in [Targets.lean](Targets.lean) were elaborated and committed before the proof bodies were written. They concern exact mathematical certificate semantics.

| Lean theorem | Domain and consequence |
|---|---|
| affine_chain | Over a commutative ring, pulling a multivariate polynomial back along \(x+t v\) differentiates to the sum of its substituted formal partials weighted by \(v_i\). |
| polynomial_fibres | Over a characteristic-zero field, a polynomial is constant on every fibre of a linear map \(D\) exactly when its directional differential vanishes at every point along every member of \(\ker D\). |
| quotient_solve | If the projected polynomials pass that fibre test and \(D S=I\), evaluating them at \(S y\) gives the reduced vector field. The checked lift is the exact identity at all original coordinates. |
| vector_field_composition | Given \(D f=g D\), \(E g=h E\) and matching output factorizations at the same interface, \(E D\) intertwines the outer vector fields and carries the original outputs. |
| projection_split | An exact idempotent \(P\) gives unique decomposition \(x=u+v\) with \(P u=u\) and \(P v=0\). |
| commuting_split | If \(A P=P A\), solving \(A x=b\) is equivalent to solving the two equations with the same operator on the two invariant sectors and then summing the solutions. This statement includes singular \(A\). |
| scalar_commutant | If the operators' self-adjoint commutant for the specified form \(B\) consists of scalar maps, there is no nontrivial self-adjoint reducing projector for that form. |
| diagonal_displacement | If \(m_i\ne n_j\) across the two spectra, the rectangular displacement with diagonal operators is injective. This is the uniqueness condition for reconstructing that matrix from its displacement generator. |
| tangent_quotient | Given \(D f=g D\) and verified derivatives \(A_p\), \(R_y\), the Fréchet chain rule gives \(D A_p=R_{D p}D\). Induction transports every finite product indexed by a list of specified points, in chronological application order. |

## Why the bridges close

For the affine-line chain rule, induction over constants, addition and multiplication by a variable proves the claimed formal derivative formula. Pulling back to the line from two same-fibre points gives a polynomial in one scalar. The directional differential vanishes everywhere on that line. A polynomial over an infinite field with all values zero is the zero polynomial. In characteristic zero, the only polynomials with zero formal derivative are constants. This proves equality at the line endpoints. Conversely, fibre constancy makes the whole affine-line polynomial constant and its derivative at zero gives the stated vanishing. The characteristic-zero assumption matters. Over a field of characteristic \(p\), \(t^p\) has zero derivative even though it need not have constant value on the fibre of the zero map.

The tangent theorem works without a differentiable inverse, a guessed tangent basis or a numerical eigenvector. The projected nonlinear identity gives two expressions for the same function and the chain rule gives two derivatives. Uniqueness identifies them. It follows that one checked nonlinear quotient can also carry finite derivative-product targets. The theorem supplies equality under the caller's verified derivative data. It does not infer a trajectory, a stability condition or a time interval from finite samples. The companion uses rational polynomial identities to check concrete instances.

For blocks, the fixed and null sectors cover the entire original space. Applying \(P\) to \(A(u+v)=b\) isolates the fixed part and subtraction isolates the null part. The scalar commutant case restricts a self-adjoint idempotent to a scalar with projector equation \(t^2=t\). A higher-dimensional commutant alone does not imply a rational split. This theorem concerns reducing projectors and does not exclude arbitrary nonorthogonal invariant subspaces.

For diagonal displacement the \((i,j)\) entry is exactly \((m_i-n_j)a_{ij}\). A lack of cross-spectrum separation alone says nothing about whether a particular original system is inconsistent. The theorem establishes reconstruction uniqueness of the representation. It gives no solution or complexity assertion concerning that matrix.

The underlying calculus, CLUE criterion, commutant, and Sylvester arguments are standard mathematics. The bundle proves certificate implications. The implementation and experiments separately test construction, cost estimates, arithmetic failure and correspondence between serialized data and the stipulated mathematics. Neither proof compilation nor the replay establishes benchmark completeness or general search correctness.

## Archived checks and fresh replay

The SHA-256 statement commitment is 65cb197619e96c4d6ec94e022ec2f616071c199508d1a932fc9d1fd70f054117. This is a local content commitment. Lean 4.33.0-rc2, compiler revision d8b18978322de05a8f3dba51ef03cf5461676c17, and the exact [Mathlib dependency revisions](dependencies.json) were used. Statement elaboration, warning-as-error compilation and independent leanchecker replay took 14.302, 16.759 and 49.229 seconds. Replay consumed the newly compiled module. The exact axiom lists are archived. Each theorem uses only some subset of propext, Classical.choice and Quot.sound. The composition theorem uses none.

An initial target elaboration caught the Unicode API spelling of polynomial evaluation. The compile later caught an unused linter argument, the missing explicit field infinitude construction and two order-sensitive rewrite attempts. Those were corrected in the proof text. The statement commitment was unchanged after the successful statement-only run.

From this directory, check the archived sources, stages, logs and axiom lists with the standard library:

~~~text
python -B replay.py audit
~~~

For a fresh kernel replay, provide the actual Lean executable from the pinned toolchain with leanchecker alongside it, a prebuilt Lake package directory at the listed revisions, and a new output directory:

~~~text
python -B replay.py run PATH_TO_LEAN PATH_TO_LAKE_PACKAGES NEW_RECEIPT_DIR
~~~

The offline audit checks the archived run's file integrity. The fresh run rechecks the mathematics against the prebuilt imports.

## Jacobian coefficient criterion

The additional [CoefficientTargets.lean](CoefficientTargets.lean) independently fixes the target for coefficient_lumping. Its commitment is 9c51bdc915b6e2d91596b5ac27789f0fe14aed07afbd75fef2136843ad61dc66. The statement says that the canonical section-based quotient is exact if and only if every monomial coefficient of the Jacobian maps ker D into itself. It assumes that the supplied rows really represent D and that D S = I. It covers finite ambient index types over a characteristic-zero field. It does not impose a positivity assumption or use an analytic derivative.

The proof applies linearity of the partial derivatives to the projected component. For any direction v and monomial m, the coefficient of m in its directional derivative is the appropriate coordinate of D J_m v. Coefficient extensionality, uniqueness of polynomial functions over an infinite field, and polynomial_fibres give both implications. Consequently a verifier with an independently checked right inverse can validate the original polynomial identity using the gradient coefficient equations and an identity on the section. In particular a row b is in the row span of D exactly when it passes b S D = b, so the coefficient condition can be checked with those identities without constructing a kernel basis.

The universal Jacobian-invariance criterion is credited to Li and Rabitz in the CLUE paper. The paper's finite coefficient formulation and closure algorithms supply the discovery route. This formalization is a proof of the criterion behind that route. It does not assert that a particular search schedule finds a cheaper representation or that one pointwise Jacobian suffices. [CLUE paper, Sections 2–3 and Appendix I](https://arxiv.org/abs/2004.11961)

The first development attempt exposed a missing pointwise-zero simplification and an unnecessary characteristic-zero hypothesis on a private coefficient-extraction lemma. Its rejected compile log is preserved in coefficient-attempt1. The final target elaboration, warning-as-error compilation and independent replay took 20.130, 19.008 and 43.445 seconds, respectively, after compiling the imported proof in 21.119 seconds. The final axiom closure is propext, Classical.choice and Quot.sound. Audit or rerun it separately:

~~~text
python -B coefficient_replay.py audit
python -B coefficient_replay.py run PATH_TO_LEAN PATH_TO_LAKE_PACKAGES NEW_RECEIPT_DIR
~~~
