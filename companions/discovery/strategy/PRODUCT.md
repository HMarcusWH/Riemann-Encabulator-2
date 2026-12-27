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

## Choosing an initial search

The optional `adaptive` policy scans the monomial supports. A connected field favors refinement. Disconnected support normally favors the independent prefix. There is one exception when the prefix can fill up before it sees an interaction.

Suppose each term of component $f_i$ involving another variable also contains $x_i$. Differentiating that term in the other variable leaves a factor of $x_i$. In lexicographic order, derivatives of pure powers on later axes can precede this interaction. If at least six axes at or beyond the last mixed component have nonlinear self powers, the scheduler tries refinement first. The support test predicts a useful order and supplies no evidence of separability.

On the [late-coupling example](examples/late-coupling.json), this avoids a failed prefix attempt. Adaptive search used 2,200 units including 84 for support inspection, down from 2,874 with the earlier ordering. Explicit `refine` used 2,116. Reversing the coordinate order puts the interaction earlier and adaptive search keeps the cheaper prefix. The [regression test](test_refinement.py) compares primary evidence at three weights and checks the search limit one unit below completion.

## Ranking exact counterexamples

The default `qualified` policy still takes an independent prefix. With `--policy refine`, the solver starts with the first Jacobian coefficient, checks a candidate chart, and adds the first discarded coefficient whose transformed matrix has a nonzero off-block entry. Each change of basis requires a fresh scan. Use `--policy refine-scored` on a `polynomial_blocks` goal to compare up to four exact failures per round. Both refinement policies retain the limit of six selected matrices.

From `companions/discovery`, run the same goal under both policies with equal search budgets. The second command inside the loop independently checks the entire polynomial field.

~~~sh
work=$(mktemp -d)
goal=strategy/examples/late-coupling.json
for policy in refine refine-scored
do
  python3 -B strategy_cli.py "$goal" --policy "$policy" --max-work 2000000 \
    --write-evidence "$work/$policy.json"
  python3 -B strategy_check.py "$goal" "$work/$policy.json"
done
python3 -B -m unittest strategy.test_scored_refinement
~~~

For each candidate Jacobian coefficient $J_\alpha$, the solver forms $C J_\alpha$ and evaluates the cross-block entries of $C J_\alpha B$ exactly. A candidate enters the sample only if at least one such entry is nonzero. The search walks the discarded exponents in lexicographic order until four failures have been seen or the list ends. It ranks them as follows.

1. Prefer the largest number of distinct unordered pairs of blocks joined by a nonzero entry. Multiple entries and both directions for one pair count once.
2. Prefer the lower estimate $2n(s+nc)$ where $s$ counts nonzeros in $J_\alpha$ and $c$ counts occupied columns. For a future dense chart the left product needs at most $2ns$ scalar multiply and add operations. The right product needs at most $2n^2c$. This estimates one transformed coefficient. It cannot predict the cost of the new decomposition.
3. Break remaining ties by the least exponent tuple.

The search meter charges for key visits, matrix slots, dot-product scans, rational arithmetic, pair counts and candidate ranking. A trace entry gives the selected exponent, its first exact nonzero off-block entry, `block_pairs`, `estimated_arithmetic`, `sampled_failures` and `scan_work`. The latter is already included in discovery work. A completed scan with no failures needs no refinement entry. Budget exhaustion leaves the request open. The score never enters the proof. Admission still reconstructs the selected matrices, replays the child identities on the **full** vector field and checks joint reconstruction.

### Measured controls

The [tests](test_scored_refinement.py) use the existing late interaction at three weights and three coordinate orders, and a family of sparse polynomial fields. In the latter, coordinate zero depends on the squares of coordinates 1 through $n-2$. Each of those coordinates depends on the cube of coordinate zero. The last coordinate is independent. A single Jacobian coefficient can expose several couplings at once.

| Goal | Policy | Result | Search work | Fresh admission work | Search peak bits |
| --- | --- | --- | ---: | ---: | ---: |
| Original late interaction | refine | Verified | 2,116 | 3,786 | 3 |
| Original late interaction | refine-scored | Verified | 4,754 | 3,786 | 3 |
| Five coordinates | refine | Verified | 1,073 | 3,393 | 3 |
| Five coordinates | refine-scored | Verified | 1,660 | 2,743 | 3 |
| Eight coordinates | refine | Open | 2,201 | — | 4 |
| Eight coordinates | refine-scored | Verified | 12,189 | 14,074 | 4 |
| Ten coordinates | refine | Open | 3,438 | — | 4 |
| Ten coordinates | refine-scored | Open | 26,328 | — | 4 |

For the five-coordinate case, ranking reduces the number of refinements from three to one. For eight coordinates it certifies a 7+1 split using five selected matrices. For ten, both policies exhaust the matrix limit. The scored search takes more work on these examples. They support an optional route for exploring coverage under the map limit and give no evidence of a general speed gain.
