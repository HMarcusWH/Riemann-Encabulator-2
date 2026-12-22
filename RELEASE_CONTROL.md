# Riemann Encabulator 2.0.0-alpha.7 release control

This branch holds review evidence for [main at 5709710f](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/5709710f768ff01bbba6d7d0d4af772b7ed46526). Keep it separate from main. A new candidate requires fresh evidence.

## Technical review

The [scope inputs](release-control/alpha7-pins.json) identify the exact candidate, verifier, predecessor, two research revisions and reviewed files. The proposed scope has SHA-256 `e740443a30739939e69ea042f28852a53fe6d9a501b22a9cd5795d9e1401a70d`. All 86 candidate references and 146 pinned source references matched.

Compared with the [approved alpha.6 scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9240fd0da764ffa0b43a93f75c5ec103d7a62f2e/approval.json), the mathematical graph (`29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4`), contract membership, fragments, package paths, scope epoch and bounded-core predecessor are unchanged. The version, the tree, the release scope registry entry and the digests of the files changed since alpha.6 differ. The scope validator and generator match alpha.6.

Run [prepare_alpha7.py](release-control/prepare_alpha7.py) with a clean candidate checkout and both pinned research commits available. The [review workflow](.github/workflows/prepare-alpha7-review.yml) also reconstructs both JSON inputs on GitHub.

## Packaging and remaining decisions

Three-host staging of the candidate is running. The Linux archive audit, the research replay against the staged archives and production qualification follow on this branch.

Owner or reviewer authorization of the exact scope and verifier is pending. Production qualification requires that decision. Independent E6 review and explicit permission to publish remain separate.
