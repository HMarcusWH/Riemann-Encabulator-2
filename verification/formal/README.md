# Generic Lean checker refinements

The [registry](registry.json) lists executable Boolean predicates on typed rational
inputs and their general acceptance theorems. Each theorem quantifies over every
input of its declared type. The [kernel controls](PortableCheckerControls.lean)
evaluate accepting and rejecting inputs by Lean kernel reduction.

| Portable outcome | Input accepted by the Lean predicate | Consequence proved |
| --- | --- | --- |
| Filter optimum, flat dual | All listed signs have box weights in the unit interval, zero nonconstant moments and a sufficient constant moment. The chosen sign and coefficient vector attain the stated cost and pass a boundary test. | The polynomial is nonnegative in real part at every angle. Every normalized real vector at any allowed sign has cost at least the claimed value. |
| Linear inconsistency | Exact left multiplier annihilates the original matrix and pairs nontrivially with the right-hand side. | The original system has no real solution. |
| LP infeasibility | The multiplier is dual nonnegative on every column and strictly negative on the right-hand side. | No nonnegative real point satisfies the constraints. |
| LP optimality | A nonnegative feasible primal point, a dual feasible multiplier and agreement of both objective values with the claimed value. | The supplied point attains the claimed value, which bounds the cost of every real feasible point. |
| LP unboundedness | A nonnegative feasible point and a nonnegative null ray of strictly decreasing cost. | A real feasible point exists below every real objective bound. |
| Stopping cover | A recursive stopping/splitting witness on a typed rational binary tree. Every selected node is eligible and at or below the threshold. | A complete cover exists and the real stopping value is at most the threshold. |
| Strict high path | A recursive choice of children ending at a leaf. Every eligible node visited has cost strictly above the threshold. | A high path exists and the real stopping value exceeds the threshold. |
| Affine quadratic minimum | Feasibility, objective, kernel span and coordinate identities, restricted stationarity, exact LDL, inverse identity and positive pivots. | The point attains the claimed objective and every other feasible real vector has strictly greater objective. |
| Spectral shift | Ambient and coordinate shapes, projection identities, shift and leakage budget, full-complement Frobenius residual and shifted projected PSD factorization. | The target Hermitian lower bound holds on every complex ambient direction. |
| Shifted factor | Symmetry, positive rational shift and a strictly bounded squared Frobenius residual for the supplied rectangular factor. | The exact real matrix is symmetric and its quadratic form is positive on every nonzero vector. |
| Positive LDL | Symmetry, a unit lower triangular factor, strictly positive rational pivots and exact entrywise reconstruction. | The real matrix is positive definite. The unit lower triangle supplies determinant one and hence injectivity. |
| Singular Schur | The full symmetric matrix, predecessor LDL, original-coordinate kernel and coupling, exact padded direction, and a strictly negative value at the submitted witness. | The predecessor is PSD and the full matrix has the claimed negative complex-form energy at that real witness. |
| Polynomial SOS | Coefficient-wise equality between the target and the sum of the submitted polynomial squares, computed by exact convolution and addition. | The target evaluates nonnegatively on every real input. |

## Flat filter certificates

The [filter checker](PortableFilterCheck.lean) accepts a normalized rational vector with either an absolute-sum bound or a rational subdivision of the Chebyshev interval. For each sign $s$, a box vector $w$ with $0\le w_i\le1$ gives $w_i y_i \le \max(0,y_i)$ for $y_i=s(A b)_i$. When all nonconstant components of $s A^\mathsf{T}w$ vanish, the sum on the left equals the constant moment for **every** real competitor $b$ with $b_0=1$. The theorem checks this lower bound for the full input sign list and proves attainment and boundary positivity for the proposed vector.

The [tied-row fixture](../../qa/integration/filter/multitie/proof.json) uses the coefficients $(1,1/2)$ and two tied weights $1,1/2$. Its value is $17/2$. The [controls](PortableFilterControls.lean) include damaged witnesses and a polynomial requiring subdivision. A valid certificate with a nonzero higher moment is outside this refinement. It still has the existing exact Toeplitz checker.

To render a standalone application from a directory containing `goal.json` and `proof.json`, run these commands from the repository root in the pinned Lean and Mathlib environment. Use a fresh directory. The supplied goal must come from the caller.

~~~sh
mkdir flat-replay
node verification/formal/fixture_controls.mjs qa/integration/filter/multitie flat-replay --filter-only
cp verification/formal/PortableFilterCheck.lean flat-replay/
cd flat-replay
export LEAN_PATH="$PWD:$LEAN_PATH"
lean -j1 --trust=0 -DwarningAsError=true -o PortableFilterCheck.olean PortableFilterCheck.lean
lean -j1 --trust=0 -DwarningAsError=true PortableFixtureControls.lean
~~~

The generator admits the original bytes with the opt-in policy, checks flatness and emits typed Lean input, a reduction and an application of `check_sound`. Only successful kernel checking establishes the generated declarations. Large instances can exceed Lean's reduction budget. The general theorem is independent of the number of examples replayed.

## Binding to fixtures

The source and emitted receipts identify the imported finite theorems, the checked
Lean declarations, their axiom dependencies and the exact implementation bytes.
The existing [signed Gram refinement](../../docs/adr/proof-v1-lean-signed-gram-checker.md)
has its own predicate, generic theorem and concrete instance receipt.

The [fixture generator](fixture_controls.mjs) also passes each registered portable
proof and independently supplied goal through the native Node admission interface.
It renders the target objects and submitted evidence into the registered typed
Lean predicate. The kernel proves each Boolean acceptance by reduction, then
applies that rule's registered general theorem to the accepted data. The
receipt binds the proof bytes, goal bytes, generated Lean declaration and checker
name for each fixture.

The linear predicates use dimension-indexed matrices and vectors. The stopping
predicates use a recursive tree and recursive witness. The polynomial predicate
uses ascending coefficient lists with zero extension. These types specify the
mathematical objects after input validation. Equivalence between the Rust or
JavaScript wire decoders, budgets, loops and these Lean predicates remains a
separate implementation-refinement obligation.

The hosted Linux kernel job runs these checks after replaying the portable
instances. It reuses the already compiled pinned source modules, runs Lean with
`--trust=0` and warnings as errors, and archives the normalized kernel output
and `generic-refinement-receipt.json`. To reproduce in the prepared environment
with the pinned Lean compiler on PATH and absolute Mathlib entries in LEAN_PATH:

```sh
python3 -B -I verification/formal/replay.py /path/to/hosted/replay /path/to/new-output
```
