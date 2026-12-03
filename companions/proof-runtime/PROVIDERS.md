# Reuse a pinned proof provider

`replayProviders` accepts the caller's canonical goal bytes, a caller-approved provider manifest, and the proposed provider artifacts. The manifest chooses one root and pins the exact goal and proof bytes for each entry with SHA-256. It lists the complete dependency closure using `requires` arrays. When multiple entries require the same dependency, replay checks that dependency once.

```js
import { readFileSync } from 'node:fs';
import { replayProviders } from '@riemann-encabulator/proof-runtime/providers';

const target = readFileSync('expected.goal.json');
const selection = JSON.parse(readFileSync('reviewed-provider-manifest.json', 'utf8'));
const artifacts = [{
  id: 'candidate',
  goalBytes: readFileSync('candidate.goal.json'),
  proofBytes: readFileSync('candidate.proof.json'),
}];
const outcome = replayProviders(target, selection, artifacts, { maxReplays: 1 });
```

The manifest in this example has `format` set to `riemann-encabulator/proof-providers-v1`, `root` set to `candidate`, and a `providers` array. Its single entry has `id` set to `candidate`, lowercase `goalSha256` and `proofSha256` pins, and `requires` set to `[]`. For a larger closure, pass one artifact per selected entry. The caller supplies the target independently of the manifest and artifacts.

The replay snapshots the selected bytes, checks their pins, and uses the existing proof-v1 admission API on each dependency before its consumers. The root is replayed against the caller's target. A successful outcome includes the root `admission`, ordered `receipts` with the checked digests, and `wireBytes`. Dependency arcs identify the provider artifacts the caller requires for this selection. Every portable proof is individually complete and uses the proof-v1 rule set. A dependency receipt may be reused by replaying its pinned bytes.

`maxReplays` defaults to 8 and permits up to 16. `maxWireBytes` defaults to 4 MiB and permits up to 8 MiB. The wire cap includes the external target and every selected goal and proof. Each individual input also follows proof-v1's 1 MiB cap. Replay reserves these limits independently of planner search. A caller can use the deterministic planner separately and submit its output through the same admission path. A proof byte sequence from an external planner follows the same contract.

| Outcome code | Meaning |
| --- | --- |
| `PROVIDER_TARGET_MISMATCH` | The root goal pin differs from the external target. |
| `STALE_PROVIDER` | A supplied goal or proof byte sequence differs from its manifest pin. |
| `CYCLIC_PROVIDER` | The required provider graph contains a cycle. |
| `MISSING_PROVIDER` | A root or required entry has no pin. |
| `RESOURCE_LIMIT` | A replay or admission budget was exceeded. |

Admission failures carry the failed `providerId` and the underlying admission outcome. Pins express the caller's chosen revision. If artifacts arrive from an external service, the caller authenticates the manifest separately.
