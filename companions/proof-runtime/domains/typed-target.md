# Typed target expressions

Use the two [machine commands](../MACHINE.md#build-and-inspect-a-caller-owned-target) or import `buildTypedGoal(expression)` and `inspectGoal(bytes)` from `@riemann-encabulator/proof-runtime/domains/typed-target`. The first returns `{goal,formula,goalSha256}` and the second returns `{formula,goalSha256}`.

The outer object has precisely two fields, `predicate` and `arguments`. The predicate is one of the following proof-v1 proposition names. Supply all listed fields under `arguments`.

| Predicate | Arguments |
| --- | --- |
| `positiveDefinite` | Square `matrix` |
| `notPositiveSemidefinite` | Square `matrix`, `witness` vector, `quadraticValue` |
| `matrixLowerBound` | Square `matrix`, `lowerBound` |
| `uniqueGlobalMinimum` | `problem:{hessian,linear,constraints,rhs}`, `point` vector, `value` |
| `linearProgramOptimal` | `problem:{objective,constraints,rhs}`, `point` vector, `value` |
| `linearProgramInfeasible`, `linearProgramUnbounded` | `problem:{objective,constraints,rhs}` |
| `linearSystemInconsistent` | `system:{variables,matrix,rhs}` |
| `polynomialNonnegative` | `coefficients` vector in ascending order |
| `stoppingCoverExists`, `strictHighPathExists` | `problem:{nodes,delay,limit}` |

| Typed input | Encoding |
| --- | --- |
| Exact scalar | A canonical rational string such as `"-5/3"`, or `{op,args}` |
| Scalar arithmetic | `neg` takes one scalar. `add`, `sub`, `mul`, and `div` take two scalars. `dot` takes two equal-length vector literals. Operators may be nested. |
| Vector | `{type:"vector",length,entries:[scalar,…]}` |
| Matrix | `{type:"matrix",rows,columns,entries:[[scalar,…],…]}` in row-major order |
| Tree | `{type:"tree",length,entries:[node,…]}`. A node is `{kind:"leaf",cost}` or `{kind:"fork",cost,left,right}`. Child indices and delays are unsigned integer fields. Costs and limit accept exact scalar expressions. |

Each named coordinate dimension must agree throughout the expression. For example, zero affine constraints on two variables require `{type:"matrix",rows:0,columns:2,entries:[]}` and a zero-length right-hand-side vector. The goal codec validates all lowered data, including symmetry, original domains, tree topology and canonical rational widths. Explicit dimensions and tree indices are JSON integers. Scalar fields use rational strings.

Each dimension is at most 24. Arithmetic uses the exact runtime's 256-digit literal cap and 16,384-bit intermediate cap. A direct literal in a result field can use the existing wider proof-v1 result encoding, including coordinates of a negative witness. The builder visits at most 8,192 scalar nodes with nesting depth at most 24. The CLI and wire codec retain their 1 MiB bounds.

The grammar has no code execution, name lookup, functions, file references or implicit floats. The human-readable formula is generated only after validating the canonical target. Admission uses those canonical bytes and the submitted proof.
