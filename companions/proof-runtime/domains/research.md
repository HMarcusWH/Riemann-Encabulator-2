# Finite research methods in the Node package

Use the module names below under `@riemann-encabulator/proof-runtime/domains/`. The examples run from the source checkout or from a directory containing the installed private package. Each operation has its own input contract. Retain the original problem and compare a candidate with that problem before using its result.

| Module | What to call | Scope |
|---|---|---|
| `signed-prefix` | `signedPrefixTransform`, `signedPrefixProblem` | Signed cell sums, different cutoffs by level and a [dyadic test family](positive-real.md#generate-signed-prefix-inputs). The caller supplies the cells. |
| `positive-real` | `checkPositiveRealFilter`, `boundPositiveRealFilter` | A finite polynomial filter optimum or partial bounds. See [standalone proof admission](positive-real.md) for portable replay. |
| `signed-correlation` | `aggregateSignedCorrelation`, `gramTiles` | Signed divisor bins, ordered Gram blocks and finite energies. Keep zero bins and the declared starting population. |
| `covariance` | `weightedGram`, `planAdaptiveMinimum`, `checkAdaptiveMinimum` | Minimum of a specified quadratic envelope. The total is conditional on the supplied error and tail bounds. |
| `height-ledger` | `classifyPrimeRoles`, `verifyHeightLedger` | Prime labels, complete factorizations, radical and layer-specific balance. |
| `joint-rounding` | `verifyCommonLaw`, `planJointRounding`, `verifyJointRounding` | One common assignment across tests, with independent and conditional cases. Check the returned `accepted` flag. |
| `ordered-transform` | `placedCost`, `verifyOrderedTransform` | [Order, support, labels and costs](ordered-transform.md) for the stated tensor operations. |
| `displacement` | `splitSignal`, `factorDisplacement`, `verifyRefinement`, `verifyBitCorrection` | Integer splits with carries, signed displacement windows and ordered corrections for idempotent operators. |
| `word-compression` | `evaluateWordSum`, `verifyWordSum` | Group commuting words or [sum independent slot choices](ordered-transform.md#sum-noncommuting-choices-in-slot-order) with noncommuting operators. Replay the original words or every prefix sum. |
| `shared-labels` | `projectSharedLabel`, `swapInvariant`, `verifyActiveSlots` | Synchronized projection, swap identities and slot matchings on finite tensors. |
| `restricted-pairs` | `restrictedAction`, `pairedGains` | Test the second action on a complete first kernel. Paired bounds keep their arithmetic assumptions. |
| `inequality-lift` | `planInequalityLift`, `verifyInequalityLift` | Return a candidate for an inequality LP and replay in the original coordinates. |
| `sunflower` | `findSunflowers`, `verifySunflower` | A finite family with a common intersection and disjoint, nonempty remainders. |

These interfaces cover finite calculations. The filter extension adds two portable conclusions, an [exact optimum](positive-real.md#replay-the-two-row-tie) and a [certified interval](positive-real.md#check-a-portable-interval). Each requires its own admission policy and a separate goal. A local bound can carry partial information. Portable interval replay requires coverage of every permitted sign. Existing portable subproofs, such as a quadratic minimum, cover exactly the proposition they state.

## Compare candidate and original targets

This example uses one Gram matrix for both construction and independent replay. Removing an off-diagonal entry changes the problem. A second check compares grouped operator evaluation with the full ordered expansion.

```js
import assert from 'node:assert/strict';
import { weightedGram, planAdaptiveMinimum, checkAdaptiveMinimum }
  from '@riemann-encabulator/proof-runtime/domains/covariance';
import { evaluateWordSum, verifyWordSum } from '@riemann-encabulator/proof-runtime/domains/word-compression';

const gram = weightedGram([['2', '1'], ['0', '1']], ['1', '1']);
const problem = { gram, entryError: '1/8', tail: { kind: 'scalar', value: '1/2' } };
const proposed = planAdaptiveMinimum(problem);
assert.equal(checkAdaptiveMinimum(problem, proposed).conditionalTotal, '145/56');
assert.throws(() => checkAdaptiveMinimum({ ...problem, gram: [['4','0'],['0','2']] }, proposed));

const target = { kind: 'orderedWordSumV1', dimension: 2, initial: ['0','1'],
  operators: [[['1','1'],['0','1']], [['2','1'],['0','2']]],
  masks: Array.from({ length: 8 }, () => [0,1]) };
const candidate = evaluateWordSum(target);
const direct = evaluateWordSum(target, { route: 'ordered_words' });
assert.deepEqual([candidate.terms, direct.terms], [9, 256]);
assert.deepEqual(candidate.value, direct.value);
assert(verifyWordSum(target, { value: candidate.value }));
assert(!verifyWordSum(target, { value: ['34991','6561'] }));
```

## Check installed exports

The guide runner imports each advertised module by its package name from both the checkout and an isolated installation. These imports check availability. The domain tests exercise the mathematical contracts and rejected controls.

```js
import assert from 'node:assert/strict';
const methods = {
  'signed-prefix': ['signedPrefixTransform', 'signedPrefixProblem'],
  'positive-real': ['checkPositiveRealFilter', 'boundPositiveRealFilter'],
  'signed-correlation': ['aggregateSignedCorrelation', 'gramTiles'],
  covariance: ['weightedGram', 'planAdaptiveMinimum', 'checkAdaptiveMinimum'],
  'height-ledger': ['classifyPrimeRoles', 'verifyHeightLedger'],
  'joint-rounding': ['verifyCommonLaw', 'planJointRounding', 'verifyJointRounding'],
  'ordered-transform': ['placedCost', 'verifyOrderedTransform'],
  displacement: ['splitSignal', 'factorDisplacement', 'verifyRefinement', 'verifyBitCorrection'],
  'word-compression': ['evaluateWordSum', 'verifyWordSum'],
  'shared-labels': ['projectSharedLabel', 'swapInvariant', 'verifyActiveSlots'],
  'restricted-pairs': ['restrictedAction', 'pairedGains'],
  'inequality-lift': ['planInequalityLift', 'verifyInequalityLift'],
  sunflower: ['findSunflowers', 'verifySunflower'],
};
for (const [module, names] of Object.entries(methods)) {
  const api = await import('@riemann-encabulator/proof-runtime/domains/' + module);
  for (const name of names) assert.equal(typeof api[name], 'function', module + '/' + name);
}
console.log(Object.keys(methods).length);
```
