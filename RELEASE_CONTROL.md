# Riemann Encabulator 2.0.0-alpha.9 release control

This branch holds evidence for [PR #60](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/60) as merged at [`d6bd63f7`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff). Keep it separate from main. A new candidate requires new evidence.

## Technical review

The [scope inputs](release-control/alpha9-pins.json) bind the candidate, verifier, bounded-core predecessor, two source revisions and workflow definitions. All 86 candidate and 146 pinned source references matched their Git objects. All nine files in the [main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129472334/attempts/1) match the candidate. The expected scope SHA-256 is `9f450cf5668ec7d7cf0a808a9947575a46ea7e9c4b1653bb9cd48690b0059559`.

The [alpha.8 approval](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/58f06ab603836addbf1831cfff925788485176f9/approval.json) has the same 202 contracts, mathematical graph (`29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4`), predecessor, generator and validator. The Rust source of the bounded core is unchanged. The arbitrary-precision and verifier changes are outside that scope and undergo separate package and integration testing. Optional profile contracts remain proposed. Independent source review and E6 remain pending.

Use `python3 -B -I release-control/prepare_alpha9.py --repo /path/to/clean-candidate --source-repo HMarcusWH/zeta-23-lean=/path/to/zeta-23-lean --output /path/to/new-results` to reconstruct the review inputs. The helper checks file hashes and exact Git revisions. It grants no authorization.

[Release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d6bd63f748196c6728807f4a00d954a2ed86b5ff/docs/ALPHA9_RELEASE_CHECKLIST.md) · [Benchmark comparison and original runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d6bd63f748196c6728807f4a00d954a2ed86b5ff/verification/measurements/alpha9/README.md)

[Technical authorization](release-control/SCOPE_AUTHORIZATION.md) was conditional on the PR tree landing unchanged. The merge satisfied this condition.
