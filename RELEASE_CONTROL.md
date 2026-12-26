# Riemann Encabulator 2.0.0-alpha.8 release control

This branch holds review evidence for [main at d15cdbbc](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4), the merge of [PR #54](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/54). Keep it separate from main. A new candidate requires fresh evidence.

## Technical review

The [scope inputs](release-control/alpha8-pins.json) identify the exact candidate, verifier, predecessor, two research revisions and reviewed files. The approved scope has SHA-256 `d0bee7c47730762b6d9eb41c6659d0c5d417b6e91298772fc250cc9cd4e8caa4`. All 86 candidate references and 146 pinned source references matched.

Compared with the [approved alpha.7 scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/23cae95c8790ce8e0576171ae2a8be0ae26514ee/approval.json), the mathematical graph (`29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4`), contract membership, fragments, package paths, scope epoch and bounded-core predecessor are unchanged. The version, the tree, the release scope registry entry, the selection digest and the digests of the files changed since alpha.7 differ. The scope validator and generator match alpha.7. The core's Rust source is identical to alpha.7.

New library code is confined to the arbitrary-precision, theorems and proof-verifier packages. The bounded-core scope does not cover it. Package staging and the research replay test those packages separately. `theorems::verify_minimal` returns `Ok(true)` for some inputs where alpha.7 returned `Err(Overflow)`.

Run [prepare_alpha8.py](release-control/prepare_alpha8.py) with a clean candidate checkout and both pinned research commits available. The [review workflow](.github/workflows/prepare-alpha8-review.yml) also reconstructs both JSON inputs on GitHub.

## Packaging and remaining decisions

[Staging attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52010524272/attempts/1) produced the same 12 archives on Linux, Windows and Intel macOS. The [Linux package audit](release-control/local-linux-audit.json) reproduced all 12 byte for byte from a clean checkout of the candidate and checked each registry page. The [hosted scope reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52010652311/attempts/1) matched the local reconstruction byte for byte. [P24](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52010524213/attempts/1) is a rehearsal. [Research integration attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52013983987/attempts/1) passed all six lanes against the staged archives, and the publisher's integration check accepts its receipt.

The owner [approved this scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/86b60bd05a5d1744cc6d3b607eb77d108dbf6b83/release-control/SCOPE_AUTHORIZATION.md) for technical qualification. The [approval file](approval.json) passed the external scope check. Its SHA-256 is `a4f1079d81c4d8e6e330f29abc1ecb5ce72b07ecfcaf644503a371a9b41c1ca7`. The [qualification inputs](release-control/qualification-inputs.json) bind that approval to the candidate. [Production qualification attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52014630131/attempts/1) passed on Linux, Windows and macOS and in the final reconciliation. The [read-only verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52015704895/attempts/1) checked all four provider ZIPs, rechecked compiler evidence and matched the core archive, all twelve packages and the integration receipt. Its [report](release-control/production-verification.json) is kept here. The [publisher inputs](release-control/publisher-inputs.json) select the three verified attempts and leave `release_approved` false. Independent E6 review and explicit permission to publish remain separate.

[Draft notes and staged checksums](release-control/RELEASE_NOTES.md) · [Artifact digests](release-control/artifact-digests.json) · [Publisher inputs](release-control/publisher-inputs.json)
