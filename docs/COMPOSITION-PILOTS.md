# Five cross-domain proofs

Each [request](../companions/solver/examples/composition/) specifies an ordered subject, an objective and the rule that must discharge it. The [registry](../companions/solver/data/composition.json) fixes the child methods and dependencies. These five v1 rules accept only `specified_input` and an empty assumptions list. They establish checked instances. They do not generate Lean proofs of these compositions.

| Request | Rule | What the proof establishes |
|---|---|---|
| [Filtered pages](../companions/solver/examples/composition/filtered_pages.json) | `page_target_v1` | The rank-one second differential and the comparison of the next page with the filtered target of the same complex. |
| [Model orbit](../companions/solver/examples/composition/model_orbit.json) | `orbit_tail_v1` | Every term on the given orbit from the specified index is zero. |
| [Weil export](../companions/solver/examples/composition/weil_export.json) | `finite_weil_v1` | Positive definiteness of the registered shifted rational matrix. |
| [Exact triple](../companions/solver/examples/composition/dual_sequence.json) | `k0_relation_v1` | The additive relation in the given two-generator presentation. |
| [Filtered product](../companions/solver/examples/composition/dual_action.json) | `page_product_v1` | The binary table on the stated page in the stated action bounds. |

## Run and replay

From the repository root, use a solver and checkers from the same revision and a fresh output directory. Save the original request independently of the returned proof.

```sh
solver=/absolute/path/to/encabulator-solver
request=companions/solver/examples/composition/model_orbit.json
"$solver" compose-plan --request "$request"
python3 -IB companions/discovery/composition.py solve --request "$request" \
  --solver "$solver" --out orbit-run
python3 -IB companions/discovery/composition.py check --request "$request" \
  --proof orbit-run/proof.json
```

The [MCP guide](../companions/mcp/README.md) describes the corresponding `solver-composition` profile. Use `composition_plan` to inspect requirements, `composition_solve` with `action="solve"` for construction and `action="check"` to replay. Inspect `objective_met`, the rule and the scope on the verified result.

The [producer](../companions/discovery/composition_pilots.py) calls native leaf solvers, the recurrence route or the analytical constructors. The [independent checker](../verification/check_composition_pilots.py) derives the questions from the retained subject, replays all leaves and recomputes the conclusion. The [outer checker](../verification/check_composition.py) also checks the scope, selected plan, ordered dependencies and the supplied conclusion. An individual leaf verdict does not certify the composition.

## Contracts and boundaries

**Filtered pages.** Matrices of cochains and maps are serialized by columns. In the ordered basis $(x,y)$, $d x=y$, $d y=0$, the cochain degrees are $(0,1)$ and the decreasing filtration levels are $(0,2)$. The first two slots run `filtered_lifts` at pages 2 and 3. Their shared page must agree in bidegrees, differential, representatives and denominator subspaces. The transitions and inverses use the same coordinates. A separate `bounded_filtration` certificate identifies the stable representatives with the filtered cohomology basis. The target dimension is zero. Adding $z$ in degree 1 at filtration 0 with $d z=0$ gives another example. The target basis is then $z$ with comparison matrix $[1]$. A different ordered basis requires a separate transport rule.

For a mod-2 example, replace `objects.subject` in the [filtered pages request](../companions/solver/examples/composition/filtered_pages.json) with the object below. The differential is $d x=2a+b$. Over $\mathbb F_2$, $x$ survives to page 2 and hits $b$, so `differential_rank` is 1. Change `ring` to `Q` and remove `prime` to see rank 0 on page 2 because $x$ already supports a differential on page 0. Both targets have dimension 1.

```json
{
  "kind": "filtered_pages", "ring": "F_p", "prime": 2,
  "basis": ["x", "a", "b"], "filtration": [0, 0, 2], "page": 2,
  "complex": {
    "grading": "cochain", "degrees": [0, 1, 1],
    "d": [["0","2","1"], ["0","0","0"], ["0","0","0"]]
  }
}
```

All three leaves use the [same field and generator limits](SOLVER_HOMOLOGICAL.md#spectral-pages-and-comparisons). Choose page 0 through 63 so the next page also fits. If later differentials survive, request individual pages with `filtered_lifts` until the next page agrees with the stable target. For large inputs use the offline command with larger `construct_work` and `replay_work` values. The 35- and 36-generator regression cases use 40,000,000 for each and the default byte limits. The MCP transport has [smaller limits](SOLVER_COMPOSITION.md#limits-and-delivery).

**Orbit tail.** Write $u_t=cA^t x$ with a row observable $c$, a column state $x$ and the ordinary row-major matrix $A$. Taps $a_0,\dots,a_d$ are in ascending order with $a_d=1$ and $d>0$. `recurrence_route` verifies $\sum_{i=0}^d a_i u_{t+i}=0$ for every state at every nonnegative time. The `specialize_law` check fixes the same dynamics, observable and law on the given initial state. The `orbit.zero_window` slot recomputes exactly $u_N,\dots,u_{N+d-1}$. The constructor advances the state and the reviewer advances the observable. If all $d$ terms vanish, the monic law gives the next zero and induction gives the full tail on that orbit. The example begins $0,1,0,0,\ldots$ and uses $N=2$.

The accepted orbit family has dimension and order from 1 through 8 and $0\le N\le64$. Entries and taps are canonical integer strings in $[-1024,1024]$ over $\mathbb Q$. Ordered basis names are `x,y` in dimension two and `x0,x1,…` otherwise. A sample fit, a shorter window or a law valid only on the supplied orbit cannot establish these premises.

**Weil export.** The source is fixed at aperture $49/4$ and the original rational bracket is fixed at both endpoints. Replay reconstructs the source and checks `weil_bracket` before `weil_export`. For interval entries $[l_{ij},h_{ij}]$, midpoint matrix $M$ and bracket lower endpoint $b$, the finite claim is

$$
M-\left(b+\max_i\sum_j (h_{ij}-l_{ij})/2\right)I \succ 0.
$$

The checker compares every entry with the [registered statement](../companions/solver/data/pilots/weil/statement.json) and replays its proof-v1 shifted factor with slack exactly $10^{-33}$. A conditional parent fails the empty-assumptions requirement. The matrix proof alone supplies neither the analytical bracket nor an infinite positivity theorem.

**Exact triple.** For $D=\mathbb Q[\epsilon]/(\epsilon^2)$ in basis $(1,\epsilon)$, the injection sends $1$ to $\epsilon$ and the projection extracts the first coordinate. `minor_pair`, `field_classes` and `grothendieck_smith` use the same maps and compatible splitting coordinates for the underlying vector spaces. With ordered generators `[line,dual]` the relation $[D]-2[\mathbb Q]$ has coordinates $(-2,1)$. The dimension map $(1,2)$ annihilates this vector. Only that relation in the specified finite presentation is asserted. No completeness or higher K-group follows.

**Filtered product.** The same ordered dual numbers have degrees $(0,0)$ and filtration levels $(0,1)$. The normalized Barratt–Eccles action through arity 3 and degree 1 is checked against an independently replayed page 1. The proof checks signs, filtration, multiplication of representatives modulo the page denominators and the signed Leibniz law. The binary table in lexicographic input order is $(1,\epsilon,\epsilon,0)$. A second subject uses directed interval cochains on `[left,right,edge]` with levels all zero, page 0, arity 2 and degree bound 1. The odd edge has $\mathrm{edge}\smile_1\mathrm{edge}=\mathrm{edge}$, providing a sign-sensitive control. Both conclusions retain their explicit truncation.

## Regression coverage

```sh
python3 -IB companions/solver/tests/test_composition_pilots.py "$solver"
```

The [focused tests](../companions/solver/tests/test_composition_pilots.py) compare direct checks and hand-assembled proofs with automatic construction, then recheck the serialized records in another interpreter with native invocation and analytical construction disabled. Negative controls include incompatible but individually valid splittings, changed subjects with unchanged dimensions and verdicts, a falsely rebound zero window, conditional analytical premises and an incorrect cup-one sign.
