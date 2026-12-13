# Alpha.2 release control — review inputs

This branch is separate from protected main. Do not merge it into main. It records preparation for the twelve-package `2.0.0-alpha.2` release, not approval of the mathematics or publication.

Candidate: `f8169b150b069919f16097961994059162c61d1e`
Tree: `9cf9e28eb52bd91ca58dfe44c23a46d3945da776`
Scope predecessor: `f9c3d7afac9c94215509c7768f016b300a28c037`

[Release tracking issue #27](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/27) records the AI-assisted technical review. All six triggered post-merge workflows passed on the candidate. The current [staging run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49131014596), attempt 1, reconciled all twelve packages on Linux, Windows and macOS. The [scope draft](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49131014516) and [P24 rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49131014545) are PROPOSED/BLOCKED, not production qualification. The full canonical proposal digest reported by rehearsal is `afeb0fad6ef86045b457ac37dd36755aa2611b3105b6e69d36e314d563631b0c`.

## Prepare the review record

The preparation workflow on this branch is read-only. It uses the exact candidate checkout, checks the recorded verifier hashes, reconstructs the proposal via the existing `production_review.py inspect` command, and compares its canonical digest to the rehearsal. It produces `review-input.json` and `expected.json` as review artifacts, not `approval.json`. Source-clone requirements and unresolved independent review are retained. The workflow never accesses the Cargo token, triggers qualification, or publishes crates.

To reproduce locally with Python 3.12 and full Git history, clone the release-control branch and the exact candidate separately:

~~~sh
git clone --branch release-control/alpha2-qualify-f8169b15 https://github.com/HMarcusWH/Riemann-Encabulator-2.git alpha2-control
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git alpha2-candidate
git -C alpha2-candidate -c core.autocrlf=false checkout --detach f8169b150b069919f16097961994059162c61d1e
python3 alpha2-control/release-control/prepare_alpha2.py --repo alpha2-candidate --output alpha2-review-inputs
~~~

For source byte review, add the existing inspector's `--source-repo HMarcusWH/zeta-23-lean=/absolute/path/to/full/research/checkout` argument. Review the exact expectation, source declarations, hypotheses, permissions, trusted workflow/verifier and evidence as required by [the qualification procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f8169b150b069919f16097961994059162c61d1e/verification/epochs/README.md#hosted-production-qualification-v1). Reviewers may reuse the recorded author-side technical evidence but must not claim independent E6 solely from it.

## Owner/reviewer-controlled approval

After actual scope and verifier review, the approving owner or independent reviewer records the decision in an attributable review channel, authenticates the exact reviewed scope digest, and serializes the four-field canonical approval using the helper. Replace the review reference and digest with those actually authenticated by the reviewer:

~~~sh
python3 alpha2-control/release-control/finalize_alpha2.py \
  --review-input alpha2-review-inputs/review-input.json \
  --reviewed-expected-sha256 REVIEWER_AUTHENTICATED_SCOPE_DIGEST \
  --review-ref ATTRIBUTABLE_COMPLETED_REVIEW_REFERENCE \
  --confirm-reviewed-scope --output alpha2-control/approval.json
git -C alpha2-control add approval.json
git -C alpha2-control commit -m "Record reviewed alpha.2 scope approval"
git -C alpha2-control push origin release-control/alpha2-qualify-f8169b15
git -C alpha2-control rev-parse HEAD
~~~

The serializer prints the SHA-256 of the canonical approval file. The owner/reviewer must authenticate that digest separately as specified by the release procedure. No claim of independent approval is supplied by the serializer itself.

## Qualification inputs

Run the existing [Production qualification v1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/production-qualification.yml) on protected main, only after the actual scope approval is committed and authenticated:

| Input | Value |
| --- | --- |
| candidate_commit | `f8169b150b069919f16097961994059162c61d1e` |
| predecessor_commit | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| trusted_commit | `f8169b150b069919f16097961994059162c61d1e` (subject to verifier review) |
| approval_repository | `HMarcusWH/Riemann-Encabulator-2` |
| approval_commit | Exact commit containing the approved root approval.json |
| approval_sha256 | Authenticated SHA-256 of those exact bytes |

The production run must succeed and the raw evidence must be replayed. Record independent E6 dispositions and the owner's decision separately. The [publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/publish-crates.yml) then takes candidate f8169b150b069919f16097961994059162c61d1e, staging run 49131014596 attempt 1, the actual successful production qualification run and attempt, and explicit release approval. Its secret is `CARGO_REGISTRY_TOKEN` (never place a token in this branch or chat).

No changes to protected main, verifier logic, qualification or publication gates are part of this branch.
