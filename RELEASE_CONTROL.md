# Riemann Encabulator 2.0.0-alpha.6

**Technical scope approved.** The owner [authorized this scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/a74b44e3e1b35be3099d3fb309aa4dc89cccbf33/release-control/SCOPE_AUTHORIZATION.md) for production qualification. Independent E6 review and publication authorization remain open.

[Draft notes and staged checksums](release-control/RELEASE_NOTES.md) · [Review pins](release-control/alpha6-pins.json) · [All artifact digests](release-control/artifact-digests.json) · [Release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/61e94ffd0626c1974032a2c32d9204a851f1d602/docs/ALPHA6_RELEASE_CHECKLIST.md)

## Candidate

| Input | Value |
| --- | --- |
| Candidate and approved verifier on main | [`61e94ffd0626c1974032a2c32d9204a851f1d602`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/61e94ffd0626c1974032a2c32d9204a851f1d602) |
| Git tree | `11abd180691427749698978cbf5d73deea3605bd` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Approved scope SHA-256 | `bb2e176515c1616be8c78d4c71f70ef1887e0f7b152a1eb1441c8c97d8e82deb` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |

The verifier files and mathematical graph match alpha.5. The approved technical scope contains 202 contracts, 5,271 reference cases, 264 negative controls and 65 recipes. Nine optional integer-lattice contracts retain their proposed status.

## Reproduced evidence

| Check | Run / attempt | Artifact | GitHub ZIP SHA-256 |
| --- | --- | --- | --- |
| Three-host staging | [50126361465 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361465/attempts/1) | [17148879068](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361465/artifacts/17148879068) | `824446a79ed1c29521630f7c27903418e1a8bbbcd450ba69a3b8c9962cff0c84` |
| Core rehearsal | [50126361282 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361282/attempts/1) | [17150996706](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361282/artifacts/17150996706) | `2ac494dda93f9d220ddb3e9b99d143493e501b70102ed30bcc1243562fad12f4` |
| Scope reconstruction | [50132778737 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50132778737/attempts/1) | [17152028388](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50132778737/artifacts/17152028388) | `6afd9473100b30d87de6afa1c8e803cd34ab21f9f7bbda0b104f4360e717405b` |
| Archive replay | [50132892315 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50132892315/attempts/1) | [17153246153](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50132892315/artifacts/17153246153) | `b28e4e690f998c9086c424ab75f4c5f81c6d6cdbac95edc943280d36e01d823b` |

- Both hosted scope files matched the local reconstruction exactly. All 86 candidate and 146 pinned research source references matched their Git objects. File identity alone does not establish mathematical applicability or licensing.
- The [Linux archive audit](release-control/local-linux-audit.json) reproduced all twelve staged archives. The core matches the three-host rehearsal at 567,343 bytes. The two README files and Cargo's registry page selection were checked for each package. One [integer-lattice guide link](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/61e94ffd0626c1974032a2c32d9204a851f1d602/profiles/integer-lattice/CRATE.md#L43) resolves on main and can change with it.
- Reassembling the six lane reports reproduced the integration receipt byte for byte. The publisher's archive and integration checks matched the candidate, tree, staging attempt, twelve sizes and checksums, and all 41 research groups. The delivery lane includes 63 arithmetic panels.

## Remaining decisions

1. The [approval file](approval.json) passed the external scope check. Its SHA-256 is `2ba50cfea2035e3921f83f11d0620fbb571727ddf9e26521a1d3275deb23502d`. The [authorization record](release-control/scope-authorization.json) binds it to the approved decision and verified inputs. The [original pins](release-control/alpha6-pins.json) preserve the proposal before approval.
2. Complete the [qualification inputs](release-control/qualification-inputs.json) with the approval commit and digest. Run [production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/production-qualification.yml) on this exact main revision. Follow the [hosted replay procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/61e94ffd0626c1974032a2c32d9204a851f1d602/verification/epochs/README.md#hosted-production-qualification-v1) for the three host receipts and final reconciliation. The rehearsal alone is insufficient.
3. Insert the verified qualification run and attempt into the [publisher inputs](release-control/publisher-inputs.json). Null fields mark outstanding evidence. Leave `release_approved` false until independent [E6 review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/61e94ffd0626c1974032a2c32d9204a851f1d602/docs/END_TO_END.md#4-determine-what-qualifies-for-release) and the owner's explicit decision on all twelve packages and three attempts.
4. Keep this control branch separate from main. A new candidate needs fresh staging and qualification. Repeating staging also requires a new research replay. The [manual publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/publish-crates.yml) handles upload, registry and documentation checks, tagging and GitHub prerelease creation in that order.

## Reproduce the scope inputs

Use a clean checkout named `candidate`, this branch in `control`, and a Zeta-23 checkout in `zeta` with both [pinned revisions](release-control/alpha6-pins.json) available. Run from their parent directory.

~~~sh
git -C candidate checkout --detach 61e94ffd0626c1974032a2c32d9204a851f1d602
python3 -B -I control/release-control/prepare_alpha6.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" --output "$PWD/alpha6-review"
sha256sum alpha6-review/expected.json alpha6-review/review-input.json
~~~
