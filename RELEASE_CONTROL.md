# Riemann Encabulator 2.0.0-alpha.7

**Published on 22 December 2026.** [Publisher run 51111413996](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51111413996/attempts/1) uploaded all twelve packages in dependency order. Each crates.io index checksum equals the reviewed archive in the [release notes](release-control/RELEASE_NOTES.md), and docs.rs built all twelve. The publisher tagged [v2.0.0-alpha.7](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.7) on d82dd206 and created the GitHub prerelease. Independent E6 review remains pending.

**Technical qualification passed.** The owner [approved the scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5b07d28f1980a7efdfad12b2c843cc09ebd3203a/release-control/SCOPE_AUTHORIZATION.md) and directed publication of alpha.7. All three hosts and the final reconciliation passed. The [publisher inputs](release-control/publisher-inputs.json) select the three verified attempts. Independent E6 review remains open.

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
| Production qualification | [51108832976 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51108832976/attempts/1) | [17568434741](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51108832976/artifacts/17568434741) | `6bbea2b06da3db77fe24da1999a7440c770b26079e202e740973662169bad779` |
| Completed run verification | [51110615674 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51110615674/attempts/1) | [17567054270](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51110615674/artifacts/17567054270) | `47c6f6828df650942c444055e265f2bf969de0fa6205f86cf1093d3f41792319` |

- Both hosted scope files matched the local reconstruction exactly. All 86 candidate and 146 pinned research source references matched their Git objects. File identity alone does not establish mathematical applicability or licensing.
- The [Linux archive audit](release-control/local-linux-audit.json) reproduced all twelve staged archives from a clean checkout of the candidate. The core matches the three-host rehearsal at 583,040 bytes. The two README files and Cargo's registry page selection were checked for each package.
- Reassembling the six lane reports reproduced the integration receipt byte for byte. The publisher's archive and integration checks matched the candidate, tree, staging attempt, twelve sizes and checksums, and all 63 research case groups.
- Linux, Windows and macOS returned the same core archive. The [completed run verification](release-control/production-verification.json) checked all three host ZIPs and the final ZIP against GitHub's digests, rechecked compiler evidence, and reproduced the final report exactly. Local replay against the archived evidence produced the same report byte for byte. The [read-only workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/fd009dde98ad252a6952c9fd1a0e1d35056ed13a/.github/workflows/dispatch-alpha7-replay.yml) preserves the exact commands.
- The [qualification inputs](release-control/qualification-inputs.json) use [approval commit `23cae95c`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/23cae95c8790ce8e0576171ae2a8be0ae26514ee). The [approval file](approval.json) passed the external scope check. Its SHA-256 is `7c1e809a2df3f962c702322ea451eb971dd325af64efe0322a6e768f9702fc45`. The [authorization record](release-control/scope-authorization.json) binds it to the decision. The [original pins](release-control/alpha7-pins.json) describe the proposal before approval.

## Remaining decisions

1. Complete [independent E6 review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994/docs/END_TO_END.md#4-determine-what-qualifies-for-release) for this candidate and record the disposition of the mathematical claims, assumptions, resource limits, source applicability, controls and licensing. The technical report retains `release_state = BLOCKED` and `publication_authorized = false`.
2. The owner directed publication of all twelve packages. The [publish request](.github/workflows/dispatch-alpha7-publish.yml) rechecks main and the three selected attempts, then starts the [manual publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/publish-crates.yml) with `release_approved` set.
3. Keep this release-control branch separate from main. A new candidate needs fresh staging and qualification. Repeating staging also requires a new research replay. The publisher checks the current main revision and latest attempts again, uploads crates in dependency order, verifies registry consumers and documentation, then creates the tag and GitHub prerelease.

## Reproduce the scope inputs

Use a clean checkout named `candidate`, this branch in `control`, and a Zeta-23 checkout in `zeta` with both [pinned revisions](release-control/alpha7-pins.json) available. Run from their parent directory.

~~~sh
git -C candidate checkout --detach d82dd20609d5e47e27e48c5f14e6cf6b3fd72994
python3 -B -I control/release-control/prepare_alpha7.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" --output "$PWD/alpha7-review"
sha256sum alpha7-review/expected.json alpha7-review/review-input.json
~~~
