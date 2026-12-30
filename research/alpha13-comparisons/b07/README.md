# B07 · An integral shift and an energy budget

For one fixed family and one integer assignment, decide both admissibility of a filtered inverse and an integral inequality. A negative conjunction is a successfully reviewed decision with `objective_met=false`. The two independent reasons for failure remain visible.

## Experiment

Run `python -B -m b07.tests` from the directory containing `z3bridge.py`. The benchmark uses its own JSON format. It imports no RE2 implementation, receives no derived shift condition and never loads an expected verdict in its producer or reviewer. The mathematical method was selected with knowledge of the problem.

The default question asks about the direct sum, with a two-state shift alternating weights a and b at successive levels 2n+1. The energy is the integral of a² from 1 to 2 with budget 1. The output encodes the exact solution set by requiring every entry in `zero_products` to vanish and |a| to be at most `abs_a_at_most`. For example, `["ab"]` requires ab = 0 while `["a","b"]` requires a = b = 0. An empty list imposes no support condition. The conjunction is specialized at the requested pair.

| Pair | Filtered inverse on sum | Filtered inverse on product | Energy | Joint on sum | Joint on product |
| --- | --- | --- | --- | --- | --- |
| (0,7) | Yes | Yes | 0 | Yes | Yes |
| (1,0) | Yes | Yes | 1 | Yes | Yes |
| (2,0) | Yes | Yes | 4 | No | No |
| (1,1) | No | Yes | 1 | No | Yes |

## How the infinite step is justified

Use the tail filtration on basis positions (i,n) with n ≥ 0. T sends each basis vector to one successor with weight a or b. At state i the new level is qᵢn+dᵢ with qᵢ,dᵢ ≥ 1. The operator tested is I−T.

1. Every step strictly increases level. In a product only finitely many terms of the geometric inverse contribute to a fixed output coordinate. This gives a two-sided inverse preserving each tail.
2. On the direct sum, if every directed cycle contains a zero edge, every path with as many steps as there are states must have zero weight. The inverse terminates uniformly.
3. Otherwise an impulse on a live cycle forces infinitely many nonzero terms at strictly increasing levels, since the coefficient ring has no zero divisors. Uniqueness in the product rules out any finite-support inverse for that impulse.
4. The finite state transition matrix P forgets level. Each column has a single outgoing monomial, so a column of P raised to the state count represents exactly one path weight. There is no cancellation between paths from one input state. Its vanishing is equivalent to the cycle condition.

The producer raises P using SymPy and extracts the minimal zero-product clauses. It integrates the square of a(c+dt) on a real interval and computes the exact integer radius allowed by the budget. The reviewer traverses cycles and recomputes the quadratic integral using Simpson's rule, exact for degree two. It checks every field and both occurrences of the same assignment against an independently retained request.

The reviewer also enumerates the four zero patterns for a and b. For each, removing zero edges and iteratively discarding nodes with no surviving predecessor identifies whether a cycle remains. It asks Z3 for an integer pair where this criterion and the exact integral disagree with the producer's clauses and integer radius. The query contains the exclusive disjunction of the two complete predicates. Only an unsatisfiable result passes. Two intentionally weakened predicates exercise the satisfiable route.

The infinite support lemma above, the finite reduction, the quadrature identity and the solver are trusted. Z3 checks the translated integer obligation. Its result does not supply a formal proof of the support lemma. The explicit O(N)-step support argument is essential even when a short symbolic calculation suffices to produce ab.

## Limits and checks

The comparison admits 1–12 states, two integer variables, a single successor per state, positive integral level coefficients, and exact nonzero affine factors on nondegenerate integer-endpoint intervals. Entered integer data have magnitude at most one million. The symbolic equivalence ranges over all pairs of integers. Rational coefficients in the result are serialized as exact fractions. The family has a complete criterion, so an attempted downgrade to a sufficient-only premise is rejected. Unsupported carriers and missing assignments fail validation. This benchmark does not implement a general conditional inference engine or the MCP protocol itself.

The six test groups exercise all 234 deterministic labelled graphs on one to three states, alternate assemblies, a transient zero with a surviving cycle, nonuniform level maps, an integral with coefficient 1/3, a tight budget, all ten mutation controls, invalid scalar types and two deliberately weakened SMT claims. These probes test different properties. They do not measure random-population error rates.

For comparison see the [RE2 condition documentation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/312cd70ce7b1c7e50c802fd6eb198ad41b45606b/docs/CONDITION-DISCOVERY.md) and [input family](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/312cd70ce7b1c7e50c802fd6eb198ad41b45606b/companions/solver/examples/composition/parametric.json).
