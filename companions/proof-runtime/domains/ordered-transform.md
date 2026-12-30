# Replay ordered transformations and finite restrictions

These domain calls run on bounded rational inputs. They return local calculations and direct checks. They carry no Lean or portable proof claim. The examples below run with Node 22 or later from the proof-runtime directory or a consumer of its npm tarball.

## Compare two evaluation orders

The matrices below commute. Every eight-slot word with the same letter counts therefore acts identically on the initial column. Count classes have binomial multiplicity. A second evaluator can replay all 256 words. Changing a single mask, breaking commutation or using unequal weights within a class disables grouping.

```js
import assert from 'node:assert/strict';
import { evaluateWordSum, verifyWordSum } from '@riemann-encabulator/proof-runtime/domains/word-compression';

const goal = {
  kind: 'orderedWordSumV1', dimension: 2,
  operators: [[['1','1'],['0','1']], [['2','1'],['0','2']]],
  initial: ['0','1'], masks: Array.from({length: 8}, () => [0,1])
};
const report = evaluateWordSum(goal);
assert.deepEqual([report.words, report.terms], [256, 9]);
assert.deepEqual(report.value, ['34992', '6561']);
assert(verifyWordSum(goal, {value: report.value}));
assert(!verifyWordSum({...goal, initial:['1','0']}, {value:report.value}));
console.log(report.value.join(','));
```

The optional `weights` array uses lexicographic slot order. Process slots from first to last, applying each selected letter on the left. Supply `{route:'grouped_words'}` to require grouping or `{route:'ordered_words'}` for direct evaluation. For unit or flat weights up to eight slots and 65,536 words, automatic routing falls back to ordered replay on a failed symmetry test. One unit represents a matrix scalar product term, final scalar contribution or explicitly checked slot in a class weight. The direct and grouped routes admit 1–8 letters, dimension 1–24 and at most one million work units.

All word routes accept up to 256 decimal digits per input numerator or denominator and 12,288 bits per reduced result component. Node checks intermediate arithmetic against its 16,384-bit limit.

For a `{value}` witness within the eight-slot, 65,536-word profile, replay normally evaluates each ordered word. When that expansion exceeds the one-million-unit ceiling and the goal uses implicit unit weights, replay sums the individual operator images at each slot. This costs $m(n^2+n)$ units for a slot of width $m$ in dimension $n$. A smaller caller budget still applies to the selected method. Flat weights always require ordered replay. If you provide a `prefixes` witness, every prefix is checked.

## Sum noncommuting choices in slot order

When the weight of a word is the product of independent slot factors, linearity permits a sum at each step. Each `slotWeights` row lists rational strings in the same order as that slot's mask. The example uses masks of different lengths and noncommuting operators. The four words have weights 1, 3/2, −2 and −3.

```js
import assert from 'node:assert/strict';
import { evaluateWordSum, verifyWordSum } from '@riemann-encabulator/proof-runtime/domains/word-compression';

const base = {
  kind:'orderedWordSumV1', dimension:2, initial:['0','1'],
  operators:[[['1','1'],['0','1']], [['1','0'],['1','1']]],
  masks:[[0,1],[1],[0,1]]
};
const goal = {...base,slotWeights:[['1/2','-1'],['2'],['1','3/2']]};
const {route,prefixes,value} = evaluateWordSum(goal);
assert.equal(route,'slot_sum_words');
assert.deepEqual(prefixes,[['1/2','-1/2'],['1','0']]);
assert.deepEqual(value,['5/2','3/2']);
assert(verifyWordSum(goal,{prefixes,value}));
assert.deepEqual(value,evaluateWordSum({...base,weights:['1','3/2','-2','-3']}).value);
assert(!verifyWordSum(goal,{prefixes:[['0','0'],prefixes[1]],value}));

const large = {...base,
  operators:[...base.operators,[['1','0'],['0','1']],[['2','0'],['0','1']]],
  masks:Array.from({length:10},()=>[0,1,2,3])
};
const report = evaluateWordSum(large);
assert.deepEqual([report.words,report.terms],[1_048_576,40]);
assert.deepEqual(report.value,['13919895','8798714']);
assert(verifyWordSum(large,{prefixes:report.prefixes,value:report.value}));
```

For unit weights, request `{route:'slot_sum_words'}` explicitly or let automatic routing select it when the input exceeds eight masks or 65,536 words. Providing `slotWeights` also selects this route. The limit is ten masks and 1,048,576 words. Flat `weights` require the original smaller profile and cannot be combined with `slotWeights`. Use a state transition or a streamed weight for dependencies across slots.

Construction forms each weighted sum of matrices and applies it to the previous vector. Independent replay applies each letter to the previous sum and combines the images. It checks every nonfinal vector in `prefixes`, then the final `value`. The 12,288-bit result limit applies to every prefix component.

For slot sums, `terms` counts the total number of allowed letter occurrences across all masks. A slot of width $m$ in dimension $n$ costs $(m+1)n^2$ units to construct and $m(n^2+n)$ to replay. Pass `{work:limit}` separately to each call. Exceeding the limit raises `RESOURCE_LIMIT`.

## Remember a letter or read a full weight table

For `weightTrain` the scalar weight of a word is the sole entry of the product of its transition matrices in slot order. Use indices for slot, mask position, incoming state and outgoing state. The first and last state spaces have width one. Adjacent widths must match and hidden widths may reach eight. The checker recomputes all intermediate state vectors before accepting the total. The following transitions give zero weight to repeated letters.

```js
import assert from 'node:assert/strict';
import { evaluateWordSum, verifyWordSum } from '@riemann-encabulator/proof-runtime/domains/word-compression';
const base = {
  kind:'orderedWordSumV1',dimension:2,initial:['0','1'],masks:[[0,1],[0,1]],
  operators:[[['1','1'],['0','1']],[['1','0'],['1','1']]]
};
const goal = {...base,weightTrain:[
  [[['1','0']], [['0','1']]],
  [[['0'],['1']], [['1'],['0']]]
]};
const {route,value,statePrefixes} = evaluateWordSum(goal);
assert.equal(route,'state_sum_words');
assert.deepEqual(value,evaluateWordSum({...base,weights:['0','1','1','0']}).value);
assert(verifyWordSum(goal,{value,statePrefixes}));
```

For arbitrary weights supply an independently bound `weightStream` descriptor and an explicit `weightsFile` path to both calls. The stream contains one canonical reduced rational per ASCII line including a final LF, with the last slot varying fastest. Only one weight representation is allowed. Checks cover every weight, byte, count and the file digest. With either new representation the limits are ten slots, eight operators, dimension 24 and 1,048,576 words. Node defaults to one million work units per call. Only streamed requests permit an explicit increase up to 100 million. Streams have a 64 MiB limit and the suffix table holds at most 32,768 rational coordinates. The parser can reuse up to 256 validated scalar spellings in one pass. Each pass still reads, hashes and charges the complete input.

```js
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { evaluateWordSum, verifyWordSum } from '@riemann-encabulator/proof-runtime/domains/word-compression';
const dir = mkdtempSync(join(tmpdir(),'enc-words-'));
try {
  const weightsFile = join(dir,'weights.txt');
  const bytes = Buffer.from('1\n-1/2\n2\n0\n');
  writeFileSync(weightsFile,bytes);
  const goal = {
    kind:'orderedWordSumV1',dimension:1,initial:['1'],masks:[[0,1],[0,1]],
    operators:[[['2']],[['3']]],
    weightStream:{encoding:'rational-lines-v1',order:'lexicographic',count:4,
      bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')}
  };
  const {split,value} = evaluateWordSum(goal,{weightsFile});
  assert.deepEqual(value,['13']);
  assert(verifyWordSum(goal,{split,value},{weightsFile}));
  writeFileSync(weightsFile,Buffer.from('1\n-1/2\n0\n2\n'));
  assert.throws(()=>verifyWordSum(goal,{split,value},{weightsFile}),/digest/);
} finally {
  rmSync(dir,{recursive:true,force:true});
}
```

Construction accumulates one input vector per suffix and evaluates each suffix in order. Verification independently enumerates prefixes and collapses the suffix table by common tails. Both methods preserve the supplied input order and use exact arithmetic.

## Distinguish shared axes from independent axes

```js
import assert from 'node:assert/strict';
import { planOrderedTransform, verifyOrderedTransform } from '@riemann-encabulator/proof-runtime/domains/ordered-transform';
import { projectSharedLabel, swapInvariant } from '@riemann-encabulator/proof-runtime/domains/shared-labels';

const identity = {shape:[2,2], entries:['1','0','0','1']};
const goal = {
  id:'same-index', sector:0, places:['infinity'],
  legs:[{id:'x', label:'i', point:['0','0']}, {id:'y', label:'i', point:['3','0']}],
  source:identity, catalyst:identity,
  steps:[{kind:'permute', register:'source', order:[1,0], account:'routing', cost:'1'}],
  target:{legs:['y','x'], tensor:identity}
};
const w = planOrderedTransform(goal);
assert.deepEqual(w.placement, [{label:'i', lower:'3', upper:'3'}]);
assert(verifyOrderedTransform(goal,w));
assert(!verifyOrderedTransform({...goal, sector:1},w));
assert.deepEqual(projectSharedLabel(identity), identity);
assert(!swapInvariant(identity));
```

Each leg has a distinct ID. A repeated label requires identical coordinates on the nonzero support of the input. The placement cost is the half-perimeter of the convex hull of that label's positions times the binary logarithm of its alphabet size. Two endpoints contribute two directed edges. The profile requires power-of-two alphabets. Irrational distances use outward dyadic bounds with 64 fractional bits. Compression, routing and restoration charges come from the caller's frozen schedule. The replay verifies their arithmetic and the returned catalyst. Use `verifyCostBracket(goal, lower, upper)` with endpoints of the form `{value, witness}` to check outward bounds on the sum of all charges and placements. Both endpoints must use the same verified trace. The model uses separate source and catalyst registers and does not infer optimal routing costs or verify joint entangling operations.

Mode steps take `axis` and an output-by-input `matrix` in the same row-major tensor format. Permutation steps take `order`. The two registers accept at most 24 steps in total with the existing [tensor limits](tensors.md). For an equality label of width up to six, [the synchronized projection](shared-labels.mjs) averages one shared signed cyclic permutation across both legs and cross-checks the trace formula. The two-copy swap checks exact rank at most one, including zero, for rational matrices up to 8 by 8. The active-slot check requires both a valid maximal-cardinality matching certificate and coverage of all active inputs.

## Preserve signs and operator order

```js
import assert from 'node:assert/strict';
import { splitSignal, verifySplitSignal, factorDisplacement, verifyDisplacement, bitPolynomial } from '@riemann-encabulator/proof-runtime/domains/displacement';
const goal = {signal:['-6','6'], modulus:'5', bound:'6'};
const lifts = splitSignal(goal,['4','4']);
assert(verifySplitSignal(goal,lifts));
lifts[1].second = '7'; // same residue as 2, different lift
assert(!verifySplitSignal(goal,lifts));
const A = {rows:2, columns:2, entries:[{row:0, column:1, coefficient:'1'}]};
const series = {times:['2','0'], cuts:['0','2'], letters:[A,A]};
const factors = factorDisplacement(series);
assert.deepEqual(factors.factors[2][1],A);
assert(verifyDisplacement(series,factors));
assert.deepEqual(bitPolynomial(2),['0','0','3','-2']);
```

Each occurrence in `letters` gets its own square-zero variable. The input product places the first listed factor on the left. For an arbitrary series, supply `coefficients` instead, indexed by subset bitmask beginning with identity. A product coefficient partitions its mask between the factors. Assign a block in positive degree to the interval containing (row time − column time) / degree. The ascending cuts define left-closed, right-open intervals. Multiply the factors from highest to lowest interval. `verifyRefinement` checks that collapsing consecutive fine intervals recovers every coarser factor. `canCancelSlot` checks commutation, the chosen side and the full-mask inverse coefficient on a product of letters. The limits are five slots, four cuts and dimension six.

For a positive cutoff and an idempotent operator, `bitCorrection({operator,times,cut,order})` uses the equal-letter binomial recurrence up to degree twice the order minus one. Orders 1–12 are accepted within the existing rational limits. `verifyBitCorrection` checks the resulting coefficients and ordered inverse and slow terms. The correction multiplies on the right of each inverse coefficient. Reversing this order changes the two-dimensional regression by −6 in the upper-right entry.

## Restrict a second reading and check a family of sets

```js
import assert from 'node:assert/strict';
import { restrictedAction, pairedGains } from '@riemann-encabulator/proof-runtime/domains/restricted-pairs';
import { findSunflowers, verifySunflower } from '@riemann-encabulator/proof-runtime/domains/sunflower';
const map = (rows, columns, entries) => ({labels:['a','b'], operator:{rows, columns, entries}});
const e = (row,column,coefficient) => ({row,column,coefficient});
const first = map(1,2,[e(0,0,'1'),e(0,1,'1')]);
const second = map(1,2,[e(0,0,'1'),e(0,1,'-1')]);
const basis = map(2,1,[e(0,0,'1'),e(1,0,'-1')]);
assert.equal(restrictedAction({first,second},basis).image.entries[0].coefficient,'2');
const gain = pairedGains({prime:2,c:'0',d:'-1/2',w:'0',pairs:[{u:'1',exponent:1,upperOrder:2}]});
assert.equal(gain.status,'conditional');
assert.equal(gain.bounds[0].paired,'0');
const family = {source:'pairs',family:[[0,1],[0,2],[0,3],[1,2]],petals:3,uniform:true};
const hits = findSunflowers(family);
assert.equal(hits.length,1);
assert(verifySunflower(family,hits[0]));
assert(!verifySunflower(family,{...hits[0],source:'different'}));
```

The [restriction check](restricted-pairs.mjs) requires matching labels, a complete rational kernel basis and agreement with the rank increment of the stacked maps. The paired-pivot formula is separate. Its local contact and derivative assumptions are supplied. It checks prime, range, ordering and non-overlap and applies the upper weight reciprocal to the prime power. The returned conditional calculation by itself proves no arithmetic supplier. `threeFullShift` checks the prime exponents of two consecutive positive integers below the configured bound. It serves as a finite negative control. Among the 3,720 admissible first values below one billion, none has a 3-full successor. This check gives no information beyond that bound.

The [sunflower checker](sunflower.mjs) accepts up to sixteen distinct sorted sets of up to 64 natural numbers each. Witnesses select increasing source indices, have the requested petal count, and require nonempty, disjoint residuals outside the exact common intersection. Set `uniform` to require equal cardinalities. This is a finite search and checker.

## Mathematical sources and scope

The [OpenAI preprint collection](https://github.com/openai/math/tree/d8a83e95f2784780115951f4e26343f0de305676/preprints) motivates these finite checks. The relevant results are Sections 15 and 19 of *The extended Riemann hypothesis for Dedekind zeta functions*, Sections 2, 8 and 10 of *Arithmetic tensor geometry*, Lemma D.1 of *Adelic comparison for tensors and Hodge filtrations* and Lemma 4.2 of *Beal’s conjecture and primes of order three*. The finite algorithms check specified hypotheses and instances. Asymptotic, transport and number-field statements require separate mathematics.
