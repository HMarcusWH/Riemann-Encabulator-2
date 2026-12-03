# Exact sparse rational operators

Import these operations from `@riemann-encabulator/proof-runtime/domains/operators`. Operators map the standard rational coordinate space with `columns` coordinates to the one with `rows` coordinates. The adjoint uses the standard dot product on each space.

An operator is a record `{ rows, columns, entries }`. Each entry is `{ row, column, coefficient }`, with zero-based integer coordinates and a nonzero canonical rational string. Entries are in strictly ascending row-major order. Omitted coordinates are zero. The shape is explicit even for `0 × n`, `n × 0`, and all-zero data.

| API | Exact result |
| --- | --- |
| `addOperators(left, right, work?)` | Sum on equal shapes. |
| `applyOperator(operator, vector, work?)` | Image of a dense vector of canonical rational strings with one coordinate per column. |
| `composeOperators(left, right, work?)` | Composition that applies `right` first. The left input dimension must equal the right output dimension. |
| `adjointOperator(operator, work?)` | Transposed operator in canonical row-major order. |
| `verifyOperatorAdjoint(operator, candidate, work?)` | Check the complete reversed shape and transposed coefficients. |
| `verifyOperatorReconstruction(target, { left, right }, work?)` | Check that the supplied ordered factors compose to the exact target. |
| `verifyGramReconstruction(target, { factor, adjoint }, work?)` | Check the adjoint against the factor, then check that their composition equals the supplied target. |

Verifiers return `false` for incompatible well-formed shapes or failed identities. Malformed input throws `INVALID_PROOF`, as does a shape mismatch in a constructor. A resource limit throws `RESOURCE_LIMIT`.

Each dimension is at most 24, with at most 576 nonzero entries and the shared rational input, intermediate and output limits. The integer work budget defaults to 50,000 and is capped at 100,000. It covers declared coordinates, term parsing, accumulation and comparisons. A composition checks products only for pairs of nonzero entries with a matching inner coordinate.
