# Proof runtime machine interface

Use `node cli.mjs machine` for a stream of newline-delimited UTF-8 JSON requests on standard input. The command writes one JSON response per input line in the same order. It also processes a final line that ends at EOF. These are the two request shapes.

| Command | Required fields |
| --- | --- |
| `plan` | `id`, `command`, `family`, `input`, `goal` |
| `admit` | `id`, `command`, `proof`, `goal` |

Use a nonempty ID of at most 64 UTF-16 code units. `family` and `input` use the [existing planner families](README.md#run-a-proof). The caller supplies `goal` as a string containing the exact canonical goal text, including its final LF. For `admit`, `proof` is a string in the canonical proof-v1 encoding. The outer request is serialized with `JSON.stringify` so the final LF in each inner document is escaped on the NDJSON line.

```js
import { readFileSync } from 'node:fs';
import { encodeCanonicalGoal } from '@riemann-encabulator/proof-runtime/admission';

const input = JSON.parse(readFileSync('examples/signed-gram.input.json', 'utf8'));
const goal = encodeCanonicalGoal(JSON.parse(readFileSync('examples/signed-gram.goal.json', 'utf8')));
process.stdout.write(JSON.stringify({
  id: 'gram-1', command: 'plan', family: 'signed-gram', input, goal,
}) + '\n');
```

A successful plan carries the admitted statement, canonical `proof`, and SHA-256 digests of the proof and goal. The adapter sends the planner’s encoded proof through the same admission path as a submitted proof. An `admit` success carries the checked statement and digests.

Every response includes `id`, `assumptionsUsed` and `openObligations`. `assumptionsUsed` is empty because registered rules check their own premises against the supplied exact data. A request whose ID cannot be read safely receives `id: null`.

| Status | Meaning |
| --- | --- |
| `established` | Replay checked the exact caller-owned goal. |
| `open_obligation` | The selected planner completed without a supported certificate. The response carries a `certificateRequired` obligation for that family. |
| `unsupported` | The command, planner family, proof format or goal type is unsupported. |
| `rejected` | A supplied witness fails its check or the verified conclusion differs from the exact external goal. |
| `invalid_input` | The request, encoding or goal shape fails validation. |
| `resource_limit` | A streaming, wire, arithmetic, dimension or search limit prevented completion. |
| `internal_fault` | An unexpected runtime error prevented completion. |

A failed response carries a `code`, `phase` and `message`. All computation uses the runtime’s registered, bounded exact planners and admission checker. Each proof and goal retains its 1 MiB limit. The NDJSON line has a separate byte limit exposed as `MAX_MACHINE_LINE_BYTES`. Oversized lines are discarded through their delimiter, after which the stream continues.

The package subpath `@riemann-encabulator/proof-runtime/machine` exports `handleMachineRequest(bytes)` for one UTF-8 byte array and `machineResponses(chunks)` for an asynchronous stream of byte chunks.
