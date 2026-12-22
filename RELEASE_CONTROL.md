# Riemann Encabulator 2.0.0-alpha.7

**Technical scope approved.** The owner [authorized this scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/caf9421aafdd30e75004c605d557bbd3e597e2f8/release-control/SCOPE_AUTHORIZATION.md) for production qualification and directed publication once qualification passes. Independent E6 review remains open.

[Draft notes and staged checksums](release-control/RELEASE_NOTES.md) · [Review pins](release-control/alpha7-pins.json) · [All artifact digests](release-control/artifact-digests.json) · [Release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5709710f768ff01bbba6d7d0d4af772b7ed46526/docs/ALPHA7_RELEASE_CHECKLIST.md)

## Candidate

| Input | Value |
| --- | --- |
| Candidate and approved verifier on main | [`5709710f768ff01bbba6d7d0d4af772b7ed46526`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/5709710f768ff01bbba6d7d0d4af772b7ed46526) |
| Git tree | `314d26c9dad90b935161dd1e98b535fc1e75be60` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Approved scope SHA-256 | `e740443a30739939e69ea042f28852a53fe6d9a501b22a9cd5795d9e1401a70d` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |

The verifier files and mathematical graph match alpha.6. The approved technical scope contains 202 contracts, 5,271 reference cases, 264 negative controls and 65 recipes, the same membership as the [approved alpha.6 scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9240fd0da764ffa0b43a93f75c5ec103d7a62f2e/approval.json). The version, the tree, the release scope registry entry and the digests of the files changed since alpha.6 differ. The core's source is identical to alpha.6.

## Reproduced evidence

| Check | Run / attempt | Artifact | GitHub ZIP SHA-256 |
| --- | --- | --- | --- |
| Three-host staging | [51094293617 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094293617/attempts/1) | [17563196869](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094293617/artifacts/17563196869) | `e4dd03afb4fd388b72ca041c59804a320cdb79432a78f339caff4ca53a7233cc` |
| Core rehearsal | [51094293668 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094293668/attempts/1) | [17561823152](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094293668/artifacts/17561823152) | `4af033e6c59b09ef0cff100a655c2f1dee4c915b1fa7a8f0eb5904f05c158aea` |
| Scope reconstruction | [51094862937 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094862937/attempts/1) | [17560284805](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094862937/artifacts/17560284805) | `a26c167809855da0edc25fd95cf6be0f6725b2bc58333008e9996a8cad5b5e65` |
| Archive replay | [51097768842 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51097768842/attempts/1) | [17563811684](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51097768842/artifacts/17563811684) | `0c8d52f408f2f5ad6abd4b7d8c843c4db16d419e16f19fb6baf54815e33cb80d` |

- Both hosted scope files matched the local reconstruction exactly. All 86 candidate and 146 pinned research source references matched their Git objects. File identity alone does not establish mathematical applicability or licensing.
- The [Linux archive audit](release-control/local-linux-audit.json) reproduced all twelve staged archives from a clean checkout of the candidate. The core matches the three-host rehearsal at 582,974 bytes. The two README files and Cargo's registry page selection were checked for each package.
- Reassembling the six lane reports reproduced the integration receipt byte for byte. The publisher's archive and integration checks matched the candidate, tree, staging attempt, twelve sizes and checksums, and all 63 research case groups.

## Remaining decisions

1. The [approval file](approval.json) passed the external scope check. Its SHA-256 is `db507e11e917f66a5bed9e0a0dc340b821a4f0f87f6709006d0cfab2ec1c0dec`. The [authorization record](release-control/scope-authorization.json) binds it to the approved decision and verified inputs. The [original pins](release-control/alpha7-pins.json) preserve the proposal before approval.
2. Complete the [qualification inputs](release-control/qualification-inputs.json) with the approval commit and digest. Run [production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/production-qualification.yml) on this exact main revision. Follow the [hosted replay procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5709710f768ff01bbba6d7d0d4af772b7ed46526/verification/epochs/README.md#hosted-production-qualification-v1) for the three host receipts and final reconciliation. The rehearsal alone is insufficient.
3. Insert the verified qualification run and attempt into the [publisher inputs](release-control/publisher-inputs.json). Null fields mark outstanding evidence. Leave `release_approved` false until the owner's explicit decision on all twelve packages and three attempts.
4. Keep this control branch separate from main. A new candidate needs fresh staging and qualification. Repeating staging also requires a new research replay. The [manual publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/publish-crates.yml) handles upload, registry and documentation checks, tagging and GitHub prerelease creation in that order.

## Reproduce the scope inputs

Use a clean checkout named `candidate`, this branch in `control`, and a Zeta-23 checkout in `zeta` with both [pinned revisions](release-control/alpha7-pins.json) available. Run from their parent directory.

~~~sh
git -C candidate checkout --detach 5709710f768ff01bbba6d7d0d4af772b7ed46526
python3 -B -I control/release-control/prepare_alpha7.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" --output "$PWD/alpha7-review"
sha256sum alpha7-review/expected.json alpha7-review/review-input.json
~~~
