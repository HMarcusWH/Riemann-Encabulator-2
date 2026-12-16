# Technical review for the twelve alpha.4 crates

[PR #32](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/32) merged into protected main. This separate branch holds the inputs for owner or independent review of the proposed bounded-core scope. Keep it separate from main. The scope has no publication authority.

| Item | Proposed identity |
| --- | --- |
| Candidate and proposed verifier | [`b2b979a2404fc66a3c281906887bddf491bec16a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/b2b979a2404fc66a3c281906887bddf491bec16a) |
| Candidate tree | `c9592a5ec516a79991d614bf16a98f5b45e3f6f8` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Proposed scope SHA-256 | `609eaf9330664252570dbb2ddf8763beb6491c7a075a99d23aacc9f6d41fe76d` |
| Graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |

## What to review

The [validator and source pins](release-control/alpha4-pins.json) identify the proposed workflow, verifier, inputs and reference commits. The [scope draft](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49686030397/attempts/1) reproduced this candidate tree and graph. The proposal covers 202 core contracts, 5,271 exact cases, 264 controls and 65 recipes. The previous approved graph and scope validators are unchanged. The candidate commit, tree, version and proposal digest have changed.

The [read-only preparation workflow](.github/workflows/prepare-alpha4-review.yml) fetches two Zeta-23 revisions and checks the proposal against the pinned source objects. Local reproduction checked 86 candidate and 146 research source records. Git object checks establish identity. The reviewer assesses the actual claims, hypotheses, applicability and licensing.

To repeat, use a clean full checkout of the exact candidate and a Zeta checkout with both referenced commits and all referenced blobs. From the parent of the checkouts run the helper from this branch in `control`.

~~~sh
python3 -B -I control/release-control/prepare_alpha4.py --repo candidate \
  --source-repo "HMarcusWH/zeta-23-lean=$PWD/zeta" \
  --output "$PWD/alpha4-review-inputs"
~~~

The new directory contains `review-input.json` and `expected.json`. The [external review procedure](verification/epochs/README.md#hosted-production-qualification-v1) needs a separate review record and an authenticated digest of the actual approval file. The proposed scope digest above identifies only `expected.json`.

## Release evidence

- [Production rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49686030590/attempts/1) checks the proposal before qualification.
- [Package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49686030901/attempts/1) must reconcile the twelve archives on Linux, Windows and Intel macOS. The [local Linux audit](release-control/local-linux-audit.json) provides a separate checksum comparison.
- After successful staging, [research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/research-integration.yml) needs a manual run on the candidate and the exact selected staging attempt. A push preview alone is insufficient.
- [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/production-qualification.yml) uses the reviewed verifier and the separately authenticated approval. Follow the [release checklist](docs/ALPHA4_RELEASE_CHECKLIST.md) for evidence review and the final owner decision. Keep main fixed until the release sequence is complete.
