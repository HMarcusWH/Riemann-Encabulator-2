# Exact semialgebraic objective bounds

`verifySemialgebraicBound(problem, witness, work?)` is available from `@riemann-encabulator/proof-runtime/domains/ideal`. It checks a rational lower or upper bound for a multivariate polynomial over real points satisfying supplied polynomial inequalities and equalities.

The problem has fields `{ variables, objective, inequalities, equalities }`. Each inequality is `{ polynomial, relation }`, with `relation` either `nonnegative` or `nonpositive`. Each equality polynomial vanishes on the feasible set. Polynomials use the same canonical sparse exact terms as ideal membership.

The witness has fields `{ kind, value, remainder, inequalityMultipliers, equalityMultipliers }`. The kind is `lower` or `upper`. The bound value is a canonical rational string. The remainder and each inequality multiplier are lists of polynomial factors whose squares are summed. Each equality multiplier is an unrestricted signed polynomial. Both multiplier lists follow the corresponding constraint order.

For a lower bound, the checker verifies the exact coefficient identity for the objective minus the bound. For an upper bound it verifies the bound minus the objective. The other side of the identity is the free sum of squares plus the sum of each inequality multiplier times the nonnegative orientation of its constraint, plus the equality multiplier products. Every equality product vanishes at feasible points, and the remaining terms are nonnegative.

A failed coefficient identity returns `false`. Malformed inputs throw `INVALID_PROOF`, and exceeded limits throw `RESOURCE_LIMIT`. The shared caps apply to all inputs and intermediate polynomials. They permit at most 8 variables, 16 total constraints, 16 squared factors per SOS, 256 live terms per polynomial, and total degree 64. One work budget covers all SOS and identity checks, with a default of 250,000 and a cap of 1,000,000.
