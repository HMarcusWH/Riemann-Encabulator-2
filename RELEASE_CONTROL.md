# Riemann Encabulator 2.0.0-alpha.9 release control

**[Published on 27 December 2026](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.9).** The [protected publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52132798950/attempts/1) verified registry consumers, both installed commands and the hosted documentation. All twelve registry downloads, index checksums and release hashes match the approved archives. The [MCP upload](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52133208310/attempts/1) attached the wheel, sdist and two distribution ZIPs. All four public downloads matched the tested bytes.

[Owner decision](release-control/PUBLICATION_AUTHORIZATION.md) · [Verified downloads](release-control/published-downloads.json) · [Tagged source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.9)

This branch holds evidence for [PR #60](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/60) as merged at [`d6bd63f7`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff). Keep it separate from main. A new candidate requires new evidence.

## Technical review

The [scope inputs](release-control/alpha9-pins.json) bind the candidate, verifier, bounded-core predecessor, two source revisions and workflow definitions. All 86 candidate and 146 pinned source references matched their Git objects. All nine files in the [main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129472334/attempts/1) match the candidate. The expected scope SHA-256 is `9f450cf5668ec7d7cf0a808a9947575a46ea7e9c4b1653bb9cd48690b0059559`.

The [alpha.8 approval](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/58f06ab603836addbf1831cfff925788485176f9/approval.json) has the same 202 contracts, mathematical graph (`29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4`), predecessor, generator and validator. The Rust source of the bounded core is unchanged. The arbitrary-precision and verifier changes are outside that scope and undergo separate package and integration testing. Optional profile contracts remain proposed. Independent source review and E6 remain pending.

Use `python3 -B -I release-control/prepare_alpha9.py --repo /path/to/clean-candidate --source-repo HMarcusWH/zeta-23-lean=/path/to/zeta-23-lean --output /path/to/new-results` to reconstruct the review inputs. The helper checks file hashes and exact Git revisions. It grants no authorization.

[Release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d6bd63f748196c6728807f4a00d954a2ed86b5ff/docs/ALPHA9_RELEASE_CHECKLIST.md) · [Benchmark comparison and original runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d6bd63f748196c6728807f4a00d954a2ed86b5ff/verification/measurements/alpha9/README.md)

[Technical authorization](release-control/SCOPE_AUTHORIZATION.md) was conditional on the PR tree landing unchanged. The merge satisfied this condition.

## Reviewed workflow attempts

The [local rehearsal](release-control/local-linux-audit.json) and [staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129472476/attempts/1) match on all twelve archives, including lockfiles and registry pages. [Qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129957282/attempts/1) checked 5,271 reference cases, 264 controls and 65 recipes. [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52131586014/attempts/1) used these same archives. The [read-only replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52132187064/attempts/1) verified the provider attempts, all four qualification artifacts and the core package against staging.

The [MCP 0.7.0 distribution](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129472381/attempts/1) includes the wheel, source distribution, installer and full Linux bundle. Both installation paths passed in fresh environments. All 154 tool self-tests passed on the full installation. The PR's ARM64 macOS job timed out in the queue. The owner directed the merge with this exception. [Intel macOS](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52128642324/attempts/1) passed against the original PR commit.

[Release notes and archive checksums](release-control/RELEASE_NOTES.md) · [MCP distribution](release-control/mcp-distribution.json) · [Artifact digests](release-control/artifact-digests.json) · [Production verification](release-control/production-verification.json) · [Publisher inputs](release-control/publisher-inputs.json)
