# Riemann Encabulator 2.0.0-alpha.7

**Superseded before upload.** The [publisher run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51101692712/attempts/1) for this candidate passed its gate, then stopped before uploading any package: Cargo 1.100.1 writes the dry-run archive to `package/tmp-crate/`, and the publisher only looked in `package/`. crates.io kept 2.0.0-alpha.6 and no tag was created. [PR #51](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/51) fixes the publisher. Its merge commit is a new candidate and gets fresh evidence on a new release-control branch. The evidence below remains a record of this candidate.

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
| Production qualification | [51099773677 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51099773677/attempts/1) | [17565291227](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51099773677/artifacts/17565291227) | `a8c77d94053b7b9a382294aeb1707058a0e63919d41d56279effd518e3df3cf6` |
| Completed run verification | [51101025943 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51101025943/attempts/1) | [17566205575](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51101025943/artifacts/17566205575) | `54989aa29c69b9f0fc94d4bcc24a63ab7755ef4265f2691ce20daa73ad5d7fa0` |

- Both hosted scope files matched the local reconstruction exactly. All 86 candidate and 146 pinned research source references matched their Git objects. File identity alone does not establish mathematical applicability or licensing.
- The [Linux archive audit](release-control/local-linux-audit.json) reproduced all twelve staged archives from a clean checkout of the candidate. The core matches the three-host rehearsal at 582,974 bytes. The two README files and Cargo's registry page selection were checked for each package.
- Reassembling the six lane reports reproduced the integration receipt byte for byte. The publisher's archive and integration checks matched the candidate, tree, staging attempt, twelve sizes and checksums, and all 63 research case groups.
- Linux, Windows and macOS returned the same core archive. The [completed run verification](release-control/production-verification.json) checked all three host ZIPs and the final ZIP against GitHub's digests, rechecked compiler evidence, and reproduced the final report exactly. Local replay against the archived evidence produced the same report byte for byte. The [read-only workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/79870e13ddb82b816bc104519b4b03b155c1a5d6/.github/workflows/dispatch-alpha7-replay.yml) preserves the exact commands.
- The [qualification inputs](release-control/qualification-inputs.json) use [approval commit `26662f25`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/26662f2531a8b2a14928cbe0dc8f4993ad2a3acb). The [approval file](approval.json) passed the external scope check. Its SHA-256 is `db507e11e917f66a5bed9e0a0dc340b821a4f0f87f6709006d0cfab2ec1c0dec`. The [authorization record](release-control/scope-authorization.json) binds it to the decision. The [original pins](release-control/alpha7-pins.json) describe the proposal before approval.

## Remaining decisions

1. Complete [independent E6 review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5709710f768ff01bbba6d7d0d4af772b7ed46526/docs/END_TO_END.md#4-determine-what-qualifies-for-release) for this candidate and record the disposition of the mathematical claims, assumptions, resource limits, source applicability, controls and licensing. The technical report retains `release_state = BLOCKED` and `publication_authorized = false`.
2. The owner directed publication of all twelve packages. The [publish request](.github/workflows/dispatch-alpha7-publish.yml) rechecks main and the three selected attempts, then starts the [manual publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/publish-crates.yml) with `release_approved` set.
3. Keep this release-control branch separate from main. A new candidate needs fresh staging and qualification. Repeating staging also requires a new research replay. The publisher checks the current main revision and latest attempts again, uploads crates in dependency order, verifies registry consumers and documentation, then creates the tag and GitHub prerelease.

## Reproduce the scope inputs

Use a clean checkout named `candidate`, this branch in `control`, and a Zeta-23 checkout in `zeta` with both [pinned revisions](release-control/alpha7-pins.json) available. Run from their parent directory.

~~~sh
git -C candidate checkout --detach 5709710f768ff01bbba6d7d0d4af772b7ed46526
python3 -B -I control/release-control/prepare_alpha7.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" --output "$PWD/alpha7-review"
sha256sum alpha7-review/expected.json alpha7-review/review-input.json
~~~
