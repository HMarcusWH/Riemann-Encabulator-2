# Finite Markov stationarity and convergence

These checkers are exported by `@riemann-encabulator/proof-runtime/domains/finite`. They take a square row-stochastic matrix `transition` and a row distribution `stationary` in the same coordinate order. Each entry is a canonical rational string. Every row and the supplied distribution must be nonnegative and sum exactly to one.

| API | Check |
| --- | --- |
| `verifyStationaryDistribution(transition, stationary, work?)` | Verify `stationary · transition = stationary` in every coordinate. |
| `verifyUniqueStationaryDistribution(transition, stationary, work?)` | Verify stationarity and full column rank of the normalized system obtained by appending the sum equation to `(transitionᵀ − I)x = 0`. |
| `verifyMarkovConvergence(transition, stationary, { power, contraction }, work?)` | Verify stationarity, compute the exact transition power, and check its total variation contraction coefficient against the supplied strict rational bound. |

For the convergence witness, `power` is a positive integer and `contraction` is a rational number `q` in `[0, 1)`. The coefficient is half the largest sum of entrywise absolute differences between two rows of the computed power. A successful check establishes, for every initial distribution and every time `t`, that its total variation distance from `stationary` is at most `q^floor(t/power)` times its initial distance. The factor for zero completed blocks is one. A strictly positive finite power admits such a bound. A periodic chain can have a unique stationary law and still fail every strict contraction check.

The maximum dimension is 24 and the maximum power is 64. The integer work budget defaults to 400,000 and is capped at 1,000,000. Shared exact rational limits apply. Failed mathematical checks return `false`. Malformed inputs throw `INVALID_PROOF`, and exceeded resource limits throw `RESOURCE_LIMIT`.
