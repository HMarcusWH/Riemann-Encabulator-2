# Proof-v1 target admission

Use the admission API when a caller has an exact goal in addition to a proof. The caller supplies its own goal bytes. The verifier derives the candidate conclusion from the proof graph and then compares the result with those goal bytes. Run the following JavaScript from `companions/proof-runtime` with `node --input-type=module`. It admits the bundled signed Gram example, then rejects the same proof against a different energy.

```js
import { readFileSync } from 'node:fs';
import { admitProof, encodeCanonicalGoal } from '@riemann-encabulator/proof-runtime/admission';
import { planProof } from '@riemann-encabulator/proof-runtime/planner';
import { encodeProof } from '@riemann-encabulator/proof-runtime';

const expected = JSON.parse(readFileSync('examples/signed-gram.goal.json', 'utf8'));
const goalBytes = Buffer.from(encodeCanonicalGoal(expected), 'utf8');
const input = JSON.parse(readFileSync('examples/signed-gram.input.json', 'utf8'));
const proofBytes = Buffer.from(encodeProof(planProof('signed-gram', input)), 'utf8');
console.log(admitProof(proofBytes, goalBytes).status); // established
const changed = Buffer.from(encodeCanonicalGoal({ ...expected, quadraticValue: '-3' }));
console.log(admitProof(proofBytes, changed).status); // rejected
```

For interchange, create canonical goal files with `encodeCanonicalGoal` and supply their original bytes directly. `parseCanonicalGoal` validates them without running a proof. Both proof and goal wire use the proof-v1 canonical JSON layout with UTF-8 bytes and a final line feed. Inputs are bounded to 1 MiB each. Duplicate keys, alternative layouts, BOMs, invalid UTF-8, and malformed or extra proposition fields are rejected.

For display followed by replay, `prepareCanonicalGoal(goalBytes)` validates a private copy and returns a frozen `statement`, its `goalSha256`, and an `admit(proofBytes)` function bound to that goal. Invalid goals raise a `ProofError` during preparation. Each call to `admit` checks the proof afresh. The machine interface prepares a new goal for each request.

The admitted proposition types are `uniqueGlobalMinimum`, `notPositiveSemidefinite`, `positiveDefinite`, `matrixLowerBound`, `linearProgramOptimal`, `linearProgramInfeasible`, `linearProgramUnbounded`, `linearSystemInconsistent`, `polynomialNonnegative`, `stoppingCoverExists` and `strictHighPathExists`. Each LP goal includes the original objective, constraint matrix, and right-hand side. An optimality goal also specifies the exact point and value. A linear inconsistency goal retains the original variable count, matrix and right-hand side. A polynomial nonnegativity goal retains the exact trimmed coefficient vector in ascending degree order. Each stopping-tree goal binds the original nodes, delay and cost limit. Field and dimension checks use the same domain as the proof-v1 verifier. A success carries the checked statement and SHA-256 digests of the exact copied proof and goal bytes.

| Status | Meaning |
| --- | --- |
| `established` | Replay checked every reachable step and the verified statement exactly matches the external goal. |
| `invalid_input` | A supplied byte sequence or goal shape fails its input contract. |
| `unsupported` | The goal proposition type or proof format is outside this API. |
| `rejected` | The proof failed replay or its checked conclusion differs from the external goal. |
| `resource_limit` | A budget prevented input validation or replay. |
| `internal_fault` | Admission could not complete because an unexpected verifier error occurred. |

Failure outcomes identify the phase and include a code. Existing proof-v1 inspection through `verifyProof` and the CLI retains its interface and source format.

## Large exact scalar results

Proof-v1 input literals allow at most 256 decimal digits per numerator and denominator. Exact minimum values and negative-form results can be wider. The target parser accepts reduced result values when each component fits the existing 16,384-bit magnitude budget. This permits an independently authored goal for a valid result such as a 768-digit quadratic minimum value.

Call `checkScalarImport(value)` to check a result for reuse as a literal in a new proof-v1 graph. The `importable` outcome carries the unchanged canonical scalar string. A valid wider result returns `resource_limit` with code `SCALAR_IMPORT_LIMIT`. That outcome describes the next proof's literal profile. The original verified statement remains established.

For files, `node cli.mjs admit <proof-file> <canonical-goal-file>` prints the typed admission outcome as JSON. The [machine guide](MACHINE.md#build-and-inspect-a-caller-owned-target) walks through creating both files and running the check.
