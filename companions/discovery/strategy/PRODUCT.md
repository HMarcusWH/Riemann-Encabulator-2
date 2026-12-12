# From Jacobian splitting to nonlinear direct products

The product route composes the common-block finder with the exact polynomial lumping constructor. It looks for a *full* block-diagonal polynomial system under a single rational linear change of coordinates. Each smaller system evolves independently, and together their states reconstruct the original state.

## Exact transfer

Let \(f:\mathbb Q^n\rightarrow\mathbb Q^n\) be a polynomial vector field and let \(B\) be an invertible rational chart, with \(C=B^{-1}\). The chart yields \(y'=C f(By)\), whose Jacobian is

\[
 D_y(C f(By))=C J_f(By) B.
\]

If every Jacobian coefficient matrix in the original coordinates has zero cross-block entries after simultaneous similarity by \(C,B\), then the transformed Jacobian is block diagonal. In characteristic zero a polynomial is independent of a coordinate exactly when its formal derivative in that coordinate vanishes. It follows that every sector evolves independently. Conversely, an exact direct product in a linear chart has identically zero cross-block derivatives. Inverting the chart and comparing polynomial coefficients shows that the original-coordinates coefficient matrices commute with each original-coordinate sector projector.

There is also a direct reduction argument. For a projector \(P\) commuting with the whole Jacobian coefficient family and \(v\in\ker P\), the \(t\)-derivative of \(P f(x+tv)\) is \(P J_f(x+tv)v = J_f(x+tv)Pv=0\). Thus the projected vector field is constant on the fibres of \(P\). This implication is algebraic on the whole polynomial field and does not rely on one linearization point. It also needs characteristic zero.

## Construct and independently check

Input fields are `kind: "polynomial_blocks"`, `dimension`, `vector_field`, and `metric`. The vector-field and metric formats match the polynomial and common-block contracts, respectively. All coefficients are rational. The metric specifies the permitted reducing shapes. A full input rank exceeding the selected coefficient cap can still admit a sound result.

1. Extract the Jacobian coefficient matrices exactly. Retain up to six independent coefficient maps in exponent order. Record their exponent origins and pass the smaller family to the block constructor. First try connected components of the common coordinate support, including the metric. A disconnected graph yields an exact permutation chart. With connected support the search continues in the metric commutant. Both attempts use the same search budget.
2. Let \(C_j\) be the rows of the recovered inverse chart in sector \(j\). Feed those rows to polynomial lumping as the child output objective. With a true product chart, they are already invariant under every coefficient matrix and their minimal closure has exactly the sector's dimension.
3. Independently replay the block proof against coefficient matrices freshly recovered from the original polynomials. Independently replay each child lumping against the *entire* vector field and its original outputs \(C_j\). Require equality of child's rank and sector size. A change to an unselected high-degree term can pass the common-block condition on the subset and still fail the end-to-end child proof.
4. A child certificate has chart \(D_j\), reduced field \(g_j\), and output decoder \(O_j\), with \(D_j f(x)=g_j(D_jx)\) and \(C_j=O_jD_j\). The stacked child chart \(D\) may differ from \(C\). Setting \(O=\operatorname{diag}(O_j)\) gives \(C=OD\). The verifier constructs \(BO\), checks both inverse identities with \(D\), and returns this original-coordinate decoder. This ensures the child charts jointly recover the entire state. Using only one output quotient would not establish a product.

This proves an identity of full vector fields over the rational coefficient field. It also transports real trajectories over intervals where solutions exist. No global existence or stability assertion follows.

A closed no-split leaf for the selected Jacobian coefficient maps rules out a metric-orthogonal rational split for the full family: every admissible projector of the full family would commute with those selected maps. An open search on the subset cannot rule out a mathematical structure. A proper split with unresolved leaf refinements proves a product at the witnessed dimensions without proving the finest possible decomposition.

Positive or negative claims are tied to the original objective and the declared metric. General nonlinear charts, indefinite metrics, and rational functions with restricted domains require different contracts.

## Pilot and usage

From the companion directory run `python -B -m unittest strategy.test_product -v`. The pilot independently conjugates a nonlinear two-sector system by a rational dense reflector, erases the factorization, and supplies only the resulting field and metric. The solver discovers dimensions 2 and 2, finds both child fields, and reconstructs original coordinates. It also checks a coupled field with a closed irreducible outcome and a zero field with empty Jacobian support. A mutation appends a previously unselected degree-five term, so the original subset proof still sees the same matrices. Admission rejects that certificate because the purported child identity fails for the entire field. Another mutation corrupts a child coefficient.

The compared stages include Jacobian extraction, rank selection, block finding, exact child construction, and independent verification. A useful dimension split does not automatically beat a conventional direct solution. The proof-producing composition is the demonstrated capability and any timing or broader discovery advantage needs held-out measurements.
