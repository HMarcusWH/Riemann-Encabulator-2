# Alpha.5 technical review

[PR #33](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/33) merged after all 43 checks passed. The protected main commit has the same tree as the tested PR. The owner [approved technical qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/dbc33d02d452567b8474b4f2c942bf8b098beb4b/release-control/SCOPE_AUTHORIZATION.md) for this scope and verifier. Publication requires a separate decision.

| Review input | Identity |
| --- | --- |
| Protected main candidate and proposed verifier | [`0887421903128b3a03965522a1a6e8b303800f9d`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/0887421903128b3a03965522a1a6e8b303800f9d) |
| Git tree | `023d969738b3e8ab5fdb8b76dfee6bfdd5a56b8f` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Proposed scope SHA-256 | `301ee4677ae4e23c6b4086425b0f26ed4d7fb54fa72448f4f77300b6f5b3ba6f` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |

The verifier uses [production_scope.py](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/0887421903128b3a03965522a1a6e8b303800f9d/verification/production_scope.py) and [generate_scope.py](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/0887421903128b3a03965522a1a6e8b303800f9d/verification/generate_scope.py). Their SHA-256 digests appear in the [review pins](release-control/alpha5-pins.json).

## Approved qualification inputs

The [approval file](approval.json) passed the external scope check against the protected commit. Supply the immutable commit containing this file and the independently verified SHA-256 below to the production workflow. The [authorization record](release-control/scope-authorization.json) binds the decision to the candidate, verifier and predecessor. The original [review pins](release-control/alpha5-pins.json) describe the proposal before approval.

| Input | Value |
| --- | --- |
| Approval repository | §HMarcusWH/Riemann-Encabulator-2§ |
| Approval file SHA-256 | §0a688adcd8bc30ba47ba76f2f63b52cf0e0f70ee61501fb2cf78c41fbf9b499d§ |
| File size in bytes | 5029452 |
| Git blob | §ca82cf7a9ca31dec64f2e40793fb761068446a4a§ |

## What changed

The [package manifest](verification/release-packages-alpha5.json) retains all twelve package names. Each manifest selects a dedicated `CRATE.md` for crates.io. The [core page](CRATE.md) is a new [package input](verification/scope_fragments/registry-readme.json). The [package replay](verification/replay_profile_packages.py) checks every page against the extracted bytes and runs its example with one direct dependency. The [Linux archive audit](release-control/local-linux-audit.json) records each PR archive checksum and the SHA-256 of its registry page. The [publisher](verification/publish_crates.py) verifies both README files and Cargo’s page selection for every crate before upload. A new publication must match the current protected `main` tip. Cargo records the commit inside each archive, so a merge requires new archives.

The [nine filter receipts](qa/integration/filter/receipts.json) now bind the verifier to the alpha.5 lockfile. Replacing just that fingerprint in each fresh receipt with its previous value reproduced all nine prior digests. The [quick replay test](verification/test_integration.py) now checks the pinned verifier against the checkout.

The selected mathematical graph is unchanged from alpha.4. The proposal covers 202 core contracts, 5,271 reference cases, 264 controls and 65 cookbook programs. The [review pins](release-control/alpha5-pins.json) identify the source revisions and workflow files. The [read-only workflow](.github/workflows/prepare-alpha5-review.yml) checks 86 local and 146 external source records. These checks establish file identity. Review the mathematical claims, scope and licensing independently.

## Reproduce the review

Use clean full checkouts named `candidate` and `control` and a Zeta-23 source checkout named `zeta` containing the two pinned commits and all referenced blobs. From their parent directory run the following in Bash with Python 3.12.

~~~sh
git -C candidate checkout --detach 0887421903128b3a03965522a1a6e8b303800f9d
python3 -B -I control/release-control/prepare_alpha5.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" \
  --output "$PWD/alpha5-main-review"
~~~

The helper writes `review-input.json` and `expected.json` into a fresh directory. The scope digest identifies the second file. An approval has its own identity and digest.

## Qualification steps

1. Compare the generated scope with the proposal digest above and confirm the verifier digests. All 232 source records matched their pinned Git objects in the local review.
2. Check [three-host staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49705685893) for the protected commit. Use the successful staging attempt for the manual [research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/research-integration.yml).
3. Confirm the [owner decision](release-control/SCOPE_AUTHORIZATION.md) and authenticate the approval digest as described in the [qualification procedure](verification/epochs/README.md#hosted-production-qualification-v1).
4. Invoke [production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/production-qualification.yml) on the protected revision with the reviewed inputs. Follow the [alpha.5 checklist](docs/ALPHA5_RELEASE_CHECKLIST.md) for the final evidence review and separate publication decision.
