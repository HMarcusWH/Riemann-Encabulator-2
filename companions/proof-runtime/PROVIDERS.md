# Reuse a pinned proof provider

`replayProviders` accepts the caller's canonical goal bytes, a caller-approved provider manifest, and the proposed provider artifacts. The manifest chooses one root and pins the exact goal and proof bytes for each entry with SHA-256. It lists the complete dependency closure using `requires` arrays. When multiple entries require the same dependency, replay checks that dependency once.

From `companions/proof-runtime`, run this JavaScript with `node --input-type=module`. The two example pins identify the shipped signed Gram goal and the deterministic proof for the shipped input. An application supplies its own reviewed manifest and provider artifacts.

```js
import { readFileSync } from 'node:fs';
import { replayProviders } from '@riemann-encabulator/proof-runtime/providers';
import { encodeCanonicalGoal } from '@riemann-encabulator/proof-runtime/admission';
import { planProof } from '@riemann-encabulator/proof-runtime/planner';
import { encodeProof } from '@riemann-encabulator/proof-runtime';

const fixture = kind => JSON.parse(readFileSync(`examples/signed-gram.${kind}.json`, 'utf8'));
const target = Buffer.from(encodeCanonicalGoal(fixture('goal')));
const selection = {
  format: 'riemann-encabulator/proof-providers-v1',
  root: 'candidate',
  providers: [{
    id: 'candidate',
    goalSha256: '7d43c0f804aff0a4d23d4c86b7174dc27f267b8f4ac7b4bc33f1d2b7ef2d4d23',
    proofSha256: '565b6f1a2e6f46fbcfdd01617287cc96540952e941c45b8fc69d2abbdf5134b3',
    requires: [],
  }],
};
const proof = planProof('signed-gram', fixture('input'));
const artifacts = [{
  id: 'candidate',
  goalBytes: Buffer.from(encodeCanonicalGoal(proof.statement)),
  proofBytes: Buffer.from(encodeProof(proof)),
}];
const outcome = replayProviders(target, selection, artifacts, { maxReplays: 1 });
console.log(outcome.status, outcome.receipts[0].providerId); // established candidate
```

For a larger closure, pass one artifact per selected entry. The caller supplies the target independently of the manifest and artifacts.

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
