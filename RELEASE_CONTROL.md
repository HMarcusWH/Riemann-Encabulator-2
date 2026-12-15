# Alpha.3 scope review

This branch holds review inputs for the twelve `2.0.0-alpha.3` crates. Keep it separate from `main`. It grants no scope approval, independent E6 disposition or publication authority.

| Item | Selected identity |
| --- | --- |
| [PR #30](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/30) merge | [`c30854aaafbf9f6f29304fc752734cf9ab77c053`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/c30854aaafbf9f6f29304fc752734cf9ab77c053) |
| Candidate tree | `b944e3e9215308fbb8b763179218689cb375c06d` |
| Scope predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Proposed verifier | Same protected main revision, subject to review |
| Expected proposal SHA-256 | `6b354f2d5dbbea8624bde3533a27733c2d8633c30f0c38a5a844fd0cb0ca556b` |
| Scope graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |

## Reproduce the review inputs

The [read-only workflow](.github/workflows/prepare-alpha3-review.yml) checks out the selected commit with its history. It reads the pinned theorem map and loads only the referenced paths from two public Zeta revisions. The candidate's own `production_review.py inspect` reconstructs the proposal and checks the Git objects for 86 candidate and 146 research source records. Comparing Git objects leaves the mathematical statements, applicability and licensing for the reviewers to assess.

The [review pins](release-control/alpha3-pins.json) bind the proposed scope and verifier files. The expected digest was calculated from the candidate tree and matched the [PR rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49424978022). Compare it with the [main rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434893973) and [scope draft](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434893948). Use the [main package staging run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434894026) for release archive sizes and hashes. The PR used a different checkout commit.

For local review use the helper from this branch, a clean full checkout of the candidate, and a Zeta checkout with both referenced commits and their source blobs present. The output must be a new directory outside the checkouts.

```sh
python3 -B -I control/release-control/prepare_alpha3.py \
  --repo candidate --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" \
  --output "$PWD/alpha3-review-inputs"
```

The output contains `review-input.json` and `expected.json`. These files are proposed review material. The [approval procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c30854aaafbf9f6f29304fc752734cf9ab77c053/verification/epochs/README.md#hosted-production-qualification-v1) requires a separately controlled review record, approval commit and authenticated digest of the actual approval file. The proposal hash is a different value.

## Evidence from protected main

All [ten main workflows](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/c30854aaafbf9f6f29304fc752734cf9ab77c053) passed on attempt 1, covering 36 jobs. The [evidence record](release-control/alpha3-evidence.json) includes the twelve package sizes and checksums, workflow attempts and archive digests. The control branch remains separate from the candidate.

| Evidence | What was verified |
| --- | --- |
| [Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434894026/attempts/1) · [summary](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434894026/artifacts/16831306272) | The three host ZIPs reproduced all twelve archive files and both reports from the summary. Compared with PR staging, the changes are the commit in Cargo metadata and updated internal package checksums in four packaged lockfiles. |
| [P24 rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434893973/attempts/1) | All three host reports reproduced the hosted summary. The 5,271 cases, 264 negative controls and 65 recipes cover the proposed scope. Staging and rehearsal matched the core archive at 530,118 bytes and SHA-256 `5f856864b4f3d73a25ca44bd7d6e17b925d4fc7334159602e5e68df33d0d89d4`. |
| [Scope draft](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434893948/attempts/1) | The nine generated files matched the reviewed Git tree. The observation covered 3,305 API entries, 202 contracts and 271 package paths. Normal and optimized Python reference outputs matched. |
| [Scope reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49435639833/attempts/1) · [review inputs](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49435639833/artifacts/16830672320) | The [preparation commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/cbc859dd430b1a9dba77b68cca94d110c9933aad) reconstructed the same 4,946,113 bytes of expected scope. The inspector matched 86 local source records and 146 at the two research commits. The workflow recorded independent review as pending. |
| [Rust](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434894016/attempts/1) and [WebAssembly](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434894155/attempts/1) | All three native hosts and the Wasm module matched the packaged verifier source SHA-256 `a1c52791c71e129d6adf63b98ce85678ff0d2c6118598289f5e11dd04e0a18f4`. The WASI run matched 88 native Zeta receipts and rejected 88 altered goals. |

The expected scope file SHA-256 above is the digest to compare before authorizing technical qualification. The review ZIP SHA-256 is `30e0c026f279f566ba5278fe638a19b92bb51a3f75bac492d1fe3990f7694e81`. Neither is an approval file digest.

## Remaining decisions

Follow the [alpha.3 checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c30854aaafbf9f6f29304fc752734cf9ab77c053/docs/ALPHA3_RELEASE_CHECKLIST.md). Reconcile all twelve staged archives and retain the exact attempt. After scope approval, run production qualification, independently replay its three hosts and final report, and match the core bytes to staging. Record independent E6 findings and the owner's decision on the exact staging and qualification attempts before any publication. This workflow has read-only repository access and cannot publish.
