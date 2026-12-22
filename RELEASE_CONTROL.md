# Riemann Encabulator 2.0.0-alpha.7

**Technical scope approved.** The owner [authorized this scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5b07d28f1980a7efdfad12b2c843cc09ebd3203a/release-control/SCOPE_AUTHORIZATION.md) for production qualification and directed publication once qualification passes. Independent E6 review remains open.

This candidate replaces [candidate 5709710f](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/release-control/alpha7-qualify-5709710f/RELEASE_CONTROL.md). That candidate's publisher run stopped before any upload, because Cargo 1.100.1 moved the dry-run archive. [PR #51](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/51) fixed the publisher, and this merge commit gets fresh evidence.

[Draft notes and staged checksums](release-control/RELEASE_NOTES.md) · [Review pins](release-control/alpha7-pins.json) · [All artifact digests](release-control/artifact-digests.json) · [Release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994/docs/ALPHA7_RELEASE_CHECKLIST.md)

## Candidate

| Input | Value |
| --- | --- |
| Candidate and approved verifier on main | [`d82dd20609d5e47e27e48c5f14e6cf6b3fd72994`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994) |
| Git tree | `bb13563c301d9fbb9f6481474fb758498299d63f` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Approved scope SHA-256 | `eeae923c77d863c243b0480be156704c3d69e4dc52a18fde3d7503c35ba05d89` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |

The verifier files and mathematical graph match alpha.6. The approved technical scope contains 202 contracts, 5,271 reference cases, 264 negative controls and 65 recipes, the same membership as the [approved alpha.6 scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9240fd0da764ffa0b43a93f75c5ec103d7a62f2e/approval.json). The version, the tree, the release scope registry entry and the digests of the files changed since alpha.6 differ. The core's source is identical to alpha.6.

## Reproduced evidence

| Check | Run / attempt | Artifact | GitHub ZIP SHA-256 |
| --- | --- | --- | --- |
| Three-host staging | [51105512598 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512598/attempts/1) | [17568670407](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512598/artifacts/17568670407) | `065bdb421c2280e5942f30a29047af802f697699cef8f3781ea0c5f095962939` |
| Core rehearsal | [51105512778 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512778/attempts/1) | [17566278419](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512778/artifacts/17566278419) | `a9fcc78d2d951bc302f3c40b45668156b8a0c2de916d58f91e51f48db9608462` |
| Scope reconstruction | [51105835797 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105835797/attempts/1) | [17565724042](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105835797/artifacts/17565724042) | `cab80c93aebf75d22d7b4210dd18264a4c9bb19ed0a9f4d896262b80e7f14301` |
| Archive replay | [51107332223 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51107332223/attempts/1) | [17567154881](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51107332223/artifacts/17567154881) | `5764575eec17a9a85e071abaf729614768cf33cabcb4488fff0563802468a9ac` |

- Both hosted scope files matched the local reconstruction exactly. All 86 candidate and 146 pinned research source references matched their Git objects. File identity alone does not establish mathematical applicability or licensing.
- The [Linux archive audit](release-control/local-linux-audit.json) reproduced all twelve staged archives from a clean checkout of the candidate. The core matches the three-host rehearsal at 583,040 bytes. The two README files and Cargo's registry page selection were checked for each package.
- Reassembling the six lane reports reproduced the integration receipt byte for byte. The publisher's archive and integration checks matched the candidate, tree, staging attempt, twelve sizes and checksums, and all 63 research case groups.

## Remaining decisions

1. The [approval file](approval.json) passed the external scope check. Its SHA-256 is `7c1e809a2df3f962c702322ea451eb971dd325af64efe0322a6e768f9702fc45`. The [authorization record](release-control/scope-authorization.json) binds it to the approved decision and verified inputs. The [original pins](release-control/alpha7-pins.json) preserve the proposal before approval.
2. Complete the [qualification inputs](release-control/qualification-inputs.json) with the approval commit and digest. Run [production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/production-qualification.yml) on this exact main revision. Follow the [hosted replay procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994/verification/epochs/README.md#hosted-production-qualification-v1) for the three host receipts and final reconciliation. The rehearsal alone is insufficient.
3. Insert the verified qualification run and attempt into the [publisher inputs](release-control/publisher-inputs.json). Null fields mark outstanding evidence. Leave `release_approved` false until the owner's explicit decision on all twelve packages and three attempts.
4. Keep this control branch separate from main. A new candidate needs fresh staging and qualification. Repeating staging also requires a new research replay. The [manual publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/publish-crates.yml) handles upload, registry and documentation checks, tagging and GitHub prerelease creation in that order.

## Reproduce the scope inputs

Use a clean checkout named `candidate`, this branch in `control`, and a Zeta-23 checkout in `zeta` with both [pinned revisions](release-control/alpha7-pins.json) available. Run from their parent directory.

~~~sh
git -C candidate checkout --detach d82dd20609d5e47e27e48c5f14e6cf6b3fd72994
python3 -B -I control/release-control/prepare_alpha7.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" --output "$PWD/alpha7-review"
sha256sum alpha7-review/expected.json alpha7-review/review-input.json
~~~
