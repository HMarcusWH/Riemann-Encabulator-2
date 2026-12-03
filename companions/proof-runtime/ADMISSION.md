# Proof-v1 target admission

Use the admission API when a caller has an exact goal in addition to a proof. The caller supplies its own goal bytes. The verifier derives the candidate conclusion from the proof graph and then compares the result with those goal bytes.

```js
import { readFileSync } from 'node:fs';
import { admitProof, encodeCanonicalGoal } from './admission.mjs';

const proofBytes = readFileSync('proof.json');
const expected = JSON.parse(readFileSync('reviewed-goal.json', 'utf8'));
const goalBytes = Buffer.from(encodeCanonicalGoal(expected), 'utf8');
const outcome = admitProof(proofBytes, goalBytes);
```

For interchange, create canonical goal files with `encodeCanonicalGoal` and supply their original bytes directly. `parseCanonicalGoal` validates them without running a proof. Both proof and goal wire use the proof-v1 canonical JSON layout with UTF-8 bytes and a final line feed. Inputs are bounded to 1 MiB each. Duplicate keys, alternative layouts, BOMs, invalid UTF-8, and malformed or extra proposition fields are rejected.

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

Use the CLI to check a proof against a canonical goal file and obtain the same
typed admission outcome as JSON.

```sh
node cli.mjs admit proof.json canonical-goal.json
```
