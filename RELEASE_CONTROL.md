# Rust 2.0.0-alpha.10 and MCP 0.8.0 release control

**[Published 28 December 2026](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.10).** The [protected publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52365185722/attempts/1) verified all twelve registry checksums, the registry-only consumer, both installed commands and the hosted Rust documentation. The [download check](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52365736825/attempts/1) fetched all twelve public crate archives and four MCP downloads without credentials and matched their SHA-256 digests to the reviewed files.

[Owner decision](release-control/PUBLICATION_AUTHORIZATION.md) · [Verified downloads](release-control/published-downloads.json) · [Checksums and release notes](release-control/RELEASE_NOTES.md) · [Tagged source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.10)

This branch holds review evidence outside the candidate. [PR #66](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/66) merged at [ad6b7a45](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee) with the tested tree. A new revision requires a new review. See the [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/docs/ALPHA10_RELEASE_CHECKLIST.md).

## Technical review

All nine registry files in the [main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815383/attempts/1) match the candidate and the reconstructed proposal. [Pinned inputs](release-control/alpha10-pins.json) bind 90 local and 146 external source references, the verifier and the review workflows. The verifier and generator digests match alpha.9. The graph changed. Four contracts for graded complexes, signed actions, chain maps and filtered maps bring the bounded core to 206 contracts, 5,275 cases and 268 controls. Source hashes confirm file identity. Independent assessment of applicability, licensing and E6 remains separate.

To reconstruct the review, use a clean checkout of the candidate and a local Zeta-23 clone containing the two pinned commits.

```sh
python3 -B -I release-control/prepare_alpha10.py --repo /path/to/clean-candidate \
  --source-repo HMarcusWH/zeta-23-lean=/path/to/zeta-23-lean --output /path/to/new-results
```

[Local Linux package audit](release-control/local-linux-audit.json) · [Measured solver runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/measurements/pr64/README.md) · [Workflow evaluations](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/measurements/workflows/README.md)

## Completed technical checks

| Workflow | Attempt 1 | Result |
| --- | --- | --- |
| Package staging | [52353815553](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815553/attempts/1) | All twelve archives, lockfiles, consumer, registry guides and the dry run matched on Linux, Windows and Intel macOS. |
| Production qualification | [52355276915](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52355276915/attempts/1) | The three hosts and the final compiler check agreed on the reviewed production scope and core archive. |
| Research integration | [52356550633](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52356550633/attempts/1) | All six jobs and the combined receipt matched the staged packages, 41 distinct registered cases and their policy. |
| Independent download and replay | [52357254612](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52357254612/attempts/1) | GitHub run identity, job status, archive hashes, reported bytes, and source and package bindings matched. |

The [owner's scope decision](release-control/SCOPE_AUTHORIZATION.md) and [approval digest](release-control/scope-authorization.json) cover technical qualification. The [production evidence](release-control/production-verification.json) records the technical result and retains the independent review boundary. Its publication flag is always false. See the [provider archive checksums](release-control/artifact-digests.json).

The [hosted MCP distribution](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815371/attempts/1) came from [Linux job 161927994537](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815371/job/161927994537). Windows also passed. GitHub cancelled the first macOS job before it ran any steps. The [MCP verification record](release-control/mcp-distribution.json) covers the exact two ZIPs, 420 wheel records, source distribution, 3,576 bundled source files and seven executables. Fresh Linux installations replayed all 48 original receipts and passed the full, solver and composition profiles. The [post-merge checks](release-control/post-merge.json) repeated the two solver seeds and verified all seven installation profiles. They do not measure live-model accuracy.

## Final checks before publication

All [15 workflows](release-control/final-checks.json) succeeded on the candidate. The latest job results contain 58 passes and one skip. The manual-only lift scan does not run on push. Running the same three commands locally with `RE2_BS_FULL=1` passed 16 coverage tests, nine scan and resume tests and three research-case tests.

The [macOS MCP install](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815371/job/161949561547) passed on attempt 3. The distribution still uses the two original Linux artifacts, whose IDs and digests remained unchanged. [P24 attempt 3](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815468/attempts/3) reran all three hosts together after a single-host retry could not provide a complete set for attempt 2. A local replay of all three attempt 3 reports produced the identical [summary](release-control/p24-rehearsal.json). No runner waiver was needed for the final candidate.

[Release notes and all 16 checksums](release-control/RELEASE_NOTES.md)
