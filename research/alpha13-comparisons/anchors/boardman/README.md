# Eight native Boardman checks

This comparison uses the Alpha 12 native solver. All eight replayed successfully against their original questions. Two established the requested positive statement, one disproved it and five returned an inconclusive diagnosis under the selected criterion. All eight refused the saved result when the requested target was changed between limit and colimit. Two complete runs gave identical [observations](observed.json).

| Family | Target | Conditional convergence | RE∞ vanishes | W vanishes | Strong convergence under the selected rule |
|---|---|---|---|---|---|
| Recurrence grid over F₅ | Colimit | Yes | Yes | Yes | Proved |
| Same grid | Limit | Yes | Yes | Yes | Proved |
| Transposed grid | Limit | Yes | No | Yes | Inconclusive |
| Full quadrant | Limit | Yes | No | No | Inconclusive |
| Integral fold, product | Colimit | Yes | Yes | No | Disproved |
| Integral fold, direct sum | Colimit | No | Yes | No | Inconclusive |
| Rational intervals [0,n] | Limit | Yes | No | Yes | Inconclusive |
| Rational intervals [−n,n] | Limit | Yes | Yes | No | Inconclusive |

The original grid and its transpose have the same maximum nested crossing length of two. The derived cycle obstruction RE∞ changes. The product fold exhibits a different failure. The derived cycle obstruction vanishes but the whole-plane obstruction W survives. Each conclusion is about the specific family and target supplied. A failed sufficient condition alone cannot disprove strong convergence.

## Reproduce

Use Python 3.11+, Git, a clone containing the [pinned RE2 commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/312cd70ce7b1c7e50c802fd6eb198ad41b45606b) and a trusted matching native solver. From this directory run

```sh
python -IBS replay.py "$RE2" "$SOLVER" > fresh.json
cmp observed.json fresh.json
```

The [driver](replay.py) uses the pinned Git objects and temporary case directories. A different executable build can change the recorded binary hash. Check that identity separately before comparing the cases. The source pin identifies the inputs. The executable hash identifies the binary used and provides no independent build attestation.

Each case goes through native `solve` and a new process running `check --expect`. The latter reconstructs the recorded result against the retained original question. Both processes use the same executable and may share algebra routines. No Lean compilation, MCP call, third-party reproduction or Alpha 13 qualification is claimed here.

The [documented grid](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/312cd70ce7b1c7e50c802fd6eb198ad41b45606b/docs/BOARDMAN-CERTIFICATES.md) supplies the common request. The [native and MCP regression tests](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/312cd70ce7b1c7e50c802fd6eb198ad41b45606b/companions/solver/tests/test_boardman.py) specify the grid transformations and product fold. The [family definitions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/312cd70ce7b1c7e50c802fd6eb198ad41b45606b/docs/BOARDMAN-COUPLES.md) give the direct sum counterpart and the two rational endpoint controls. The latter three cases are explicit comparison variants. See the [limitations](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/312cd70ce7b1c7e50c802fd6eb198ad41b45606b/docs/BOARDMAN-LIMITATIONS.md) for executable scope.
