# Exact rational tensor operations

The Node proof runtime represents a tensor in standard rational coordinates as `{ shape, entries }`. Axes are ordered, the last axis varies fastest and entries are canonical rational strings. Shape `[]` holds one scalar. Any zero extent gives zero entries. The caller chooses the basis and identifies the paired coordinate spaces for contraction. The functions below operate on the supplied arrays and return new storage.

| Operation | Exact result |
| --- | --- |
| `contractTensors(left, right, [])` from `finite.mjs` | Outer product. Result axes consist of the left axes followed by the right axes. Passing pairs instead contracts equal extents and sums over their coordinates. |
| `reshapeTensor(tensor, shape)` | Gives the same row-major sequence an equal-size shape. |
| `permuteTensorAxes(tensor, order)` | Output axis `i` represents input axis `order[i]`. The order must contain each input axis once. |
| `applyTensorMode(tensor, axis, matrix)` | Applies `matrix[output,input]` along one selected axis. Use a tensor with shape `[rows, columns]` for the matrix. The result replaces the selected extent with `rows`. |
| `flattenTensor(tensor, rowAxes)` | Returns `{ rows, columns, entries }`. The listed axes determine each row index in their supplied order. The remaining axes determine each column index in original order. Both groups use row-major indexing. |
| `verifyTensorCPDecomposition(tensor, terms, work?)` | Compares every tensor entry with the sum of products of the corresponding factor coordinates. A term gives one factor vector per axis. A scalar weight can be included in any one factor. |
| `verifyTensorRankLowerBound(tensor, witness, work?)` | Checks a specified flattening minor against a supplied rational inverse. A valid square minor of size `k` certifies rational CP rank at least `k`. |

For example, the following rational matrix has CP rank exactly two. Each term proves part of the upper bound. The identity `minor × inverse = I` supplies the lower bound. Every product of one vector per axis flattens to a matrix of rank at most one, so an invertible two-by-two minor requires at least two terms. The same argument applies to higher-order arrays.

```js
import assert from 'node:assert/strict';
import { verifyTensorCPDecomposition, verifyTensorRankLowerBound } from '@riemann-encabulator/proof-runtime/domains/tensors';

const tensor = { shape: [2, 2], entries: ['1', '0', '0', '-1/2'] };
const terms = [[['1', '0'], ['1', '0']], [['0', '1'], ['0', '-1/2']]];
const minor = { rowAxes: [0], rows: [0, 1], columns: [0, 1], inverse: [['1', '0'], ['0', '-2']] };
const upper = verifyTensorCPDecomposition(tensor, terms);
const lower = verifyTensorRankLowerBound(tensor, minor);
assert.equal(upper, true, 'Two rank-one terms should reconstruct the matrix');
assert.equal(lower, true, 'The invertible minor should prove rank at least two');
console.log(upper); // true
console.log(lower); // true
```

Each checker returns `false` for a well-formed failed identity and throws a typed error for malformed or over-budget inputs. The two checkers support tensor order 2 through 6. A verified decomposition with `r` terms proves rank at most `r`, including redundant terms. Matching lower and upper bounds certify exact rank. An empty decomposition represents the zero tensor.

The profile allows up to 6 axes, extent 24 and 4,096 entries. A mode contraction admits at most 65,536 output-entry/inner-index pairs and checks that every output fits the rational wire profile. Permutations and reshapes allocate at most a second copy of the entries plus bounded index storage. A flattening can have more than 24 rows or columns and stores only the bounded flat entries. Both CP checkers accept a work limit up to 65,536. With `N` entries, order `d` and `r` terms, decomposition verification charges `r × sum(shape) + N × (1 + r × (d + 1))` units. A lower-bound witness with minor order `k` charges `N + k² + k³` units. These checks cover at most 24 terms or a minor of order 24. Input parsing and coordinate reordering have the fixed shape and rational limits above. Multiplication and summation use the shared checked rational arithmetic.
