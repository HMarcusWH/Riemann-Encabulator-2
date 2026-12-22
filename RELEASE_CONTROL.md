# Riemann Encabulator 2.0.0-alpha.7 release control

This branch holds review evidence for [main at d82dd206](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994). Keep it separate from main. A new candidate requires fresh evidence.

It replaces [candidate 5709710f](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/release-control/alpha7-qualify-5709710f/RELEASE_CONTROL.md). That candidate's publisher run stopped before any upload, because Cargo 1.100.1 moved the dry-run archive. [PR #51](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/51) fixed the publisher, and this merge commit gets fresh evidence.

## Technical review

The [scope inputs](release-control/alpha7-pins.json) identify the exact candidate, verifier, predecessor, two research revisions and reviewed files. The proposed scope has SHA-256 `eeae923c77d863c243b0480be156704c3d69e4dc52a18fde3d7503c35ba05d89`. All 86 candidate references and 146 pinned source references matched.

Compared with the [approved alpha.6 scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9240fd0da764ffa0b43a93f75c5ec103d7a62f2e/approval.json), the mathematical graph (`29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4`), contract membership, fragments, package paths, scope epoch and bounded-core predecessor are unchanged. The version, the tree, the release scope registry entry and the digests of the files changed since alpha.6 differ. The scope validator and generator match alpha.6.

Run [prepare_alpha7.py](release-control/prepare_alpha7.py) with a clean candidate checkout and both pinned research commits available. The [review workflow](.github/workflows/prepare-alpha7-review.yml) also reconstructs both JSON inputs on GitHub.

## Packaging and remaining decisions

[Staging attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512598/attempts/1) produced the same 12 archives on Linux, Windows and Intel macOS. The [Linux package audit](release-control/local-linux-audit.json) reproduced all 12 byte for byte from a clean checkout of the candidate and checked each registry page. The [hosted scope reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105835797/attempts/1) matched the local reconstruction byte for byte. [P24](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512778/attempts/1) is a rehearsal. The [replay request](.github/workflows/dispatch-alpha7-integration.yml) runs the six research lanes against the staged archives.

Owner or reviewer authorization of the exact scope and verifier is pending. Production qualification requires that decision. Independent E6 review and explicit permission to publish remain separate.
