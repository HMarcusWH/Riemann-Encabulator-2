# Alpha.5 technical review

**PR preview.** [PR #33](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/33) prepares the twelve `2.0.0-alpha.5` crates. This branch holds review inputs for the PR revision. Keep it separate from `main`. The protected release revision, independent approval and publication decision are pending.

| Review input | Identity |
| --- | --- |
| PR revision and proposed verifier | [`14e15e56b05b143dcc6ec417a43d47ead4a96d8d`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/14e15e56b05b143dcc6ec417a43d47ead4a96d8d) |
| Git tree | `023d969738b3e8ab5fdb8b76dfee6bfdd5a56b8f` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Proposed scope SHA-256 | `301ee4677ae4e23c6b4086425b0f26ed4d7fb54fa72448f4f77300b6f5b3ba6f` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |

## What changed

The [package manifest](verification/release-packages-alpha5.json) retains all twelve package names. Each manifest selects a dedicated `CRATE.md` for crates.io. The [core page](CRATE.md) is a new [package input](verification/scope_fragments/registry-readme.json). The [package replay](verification/replay_profile_packages.py) checks every page against the extracted bytes and runs its example with one direct dependency. The [Linux archive audit](release-control/local-linux-audit.json) records each PR archive checksum and the SHA-256 of its registry page. The [publisher](verification/publish_crates.py) verifies both README files and Cargo’s page selection for every crate before upload. A new publication must match the current protected `main` tip. Cargo records the commit inside each archive, so a merge requires new archives.

The [nine filter receipts](qa/integration/filter/receipts.json) now bind the verifier to the alpha.5 lockfile. Replacing just that fingerprint in each fresh receipt with its previous value reproduced all nine prior digests. The [quick replay test](verification/test_integration.py) now checks the pinned verifier against the checkout.

The selected mathematical graph is unchanged from alpha.4. The proposal covers 202 core contracts, 5,271 reference cases, 264 controls and 65 cookbook programs. The [review pins](release-control/alpha5-pins.json) identify the source revisions and workflow files. The [read-only workflow](.github/workflows/prepare-alpha5-review.yml) checks 86 local and 146 external source records. These checks establish file identity. Review the mathematical claims, scope and licensing independently.

## Reproduce the review

Use clean full checkouts named `candidate` and `control` and a Zeta-23 source checkout named `zeta` containing the two pinned commits and all referenced blobs. From their parent directory run the following in Bash with Python 3.12.

~~~sh
git -C candidate checkout --detach 14e15e56b05b143dcc6ec417a43d47ead4a96d8d
python3 -B -I control/release-control/prepare_alpha5.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" \
  --output "$PWD/alpha5-pr-review"
~~~

The helper writes `review-input.json` and `expected.json` into a fresh directory. The scope digest identifies the second file. An approval has its own identity and digest.

## After PR #33 merges

Confirm branch protection and the reviewed merge commit in GitHub. Fetch the new protected main revision, check out that exact commit and compare its tree with the one above. These commands create review inputs only if the tree is identical.

~~~sh
git -C candidate fetch origin main
revision=$(git -C candidate rev-parse refs/remotes/origin/main)
git -C candidate checkout --detach "$revision"
python3 -B -I control/release-control/prepare_alpha5.py --repo candidate \
  --main-commit "$revision" --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" \
  --output "$PWD/alpha5-main-review"
~~~

1. Review `main-pins.json` and the newly generated inputs against the protected commit. If the tree differs, prepare a fresh proposal and review its changes.
2. Stage the protected commit on all three hosts. Use the exact staging run and attempt for the manual [research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/research-integration.yml).
3. Obtain a fresh owner or independent reviewer decision for the exact technical scope and verifier. Record it on this separate branch and authenticate the resulting approval digest as described in the [qualification procedure](verification/epochs/README.md#hosted-production-qualification-v1).
4. Invoke [production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/production-qualification.yml) on the protected revision with the reviewed inputs. Follow the [alpha.5 checklist](docs/ALPHA5_RELEASE_CHECKLIST.md) for the final evidence review and separate publication decision.
