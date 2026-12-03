# Exact rational expressions

`normalizeRationalExpression(nodes)` accepts a one-variable expression as an
array in dependency order. A leaf is `{ op: 'variable' }` or
`{ op: 'constant', value: '3/2' }`. A binary node gives `op` as `add`,
`subtract`, `multiply`, or `divide` and uses `left` and `right` as earlier
node indices. The final node is the root. All nodes belong to its dependency
graph. Shared nodes are evaluated once.

The result contains reduced `numerator` and monic `denominator` coefficient
arrays in ascending powers. The `nonzero` array lists exact polynomials that
must remain nonzero. These constraints retain domain holes from nested divisions
and algebraic cancellation. Dividing by an identically zero expression
produces an invalid-input error.

`compareRationalExpressions(left, right)` returns `equal` from exact reduced
polynomial identities and the combined `nonzero` domain conditions. On that
common real domain, an established identity holds for every permitted input.
An intermediate polynomial has degree at most 24, the DAG has at most 64
nodes, and all coefficients obey the runtime's rational input, intermediate and
output limits.
