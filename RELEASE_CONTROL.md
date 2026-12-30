# Alpha.12 release record

**[Rust 2.0.0-alpha.12 and MCP 0.10.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.12)** · [Release notes](release-control/RELEASE_NOTES.md) · [Verified downloads](release-control/published-downloads.json)

The release uses the merge of [PR #77](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/77) at [9f10857a](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c). The [scope record](release-control/SCOPE_AUTHORIZATION.md) and [publication record](release-control/PUBLICATION_AUTHORIZATION.md) apply to the exact release tree. This branch stores the inputs and results outside the tagged source.

| Check | Result |
| --- | --- |
| [Package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642437061/attempts/1) | Linux, Windows and Intel macOS matched across twelve archives. A [clean local build](release-control/local-linux-audit.json) reproduced each archive byte for byte. |
| [Qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52644061176/attempts/1) | The three hosts covered 207 contracts, 5,276 reference cases, 269 controls and 65 recipes. The [replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52646112623/attempts/1) verified all provider digests and reproduced the final report. [Reconciliation](release-control/production-verification.json) · [P24 rehearsal](release-control/p24-rehearsal.json) |
| [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52643713141/attempts/1) | Six lanes and 63 case records used the selected staging attempt. |
| [Solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642437142/attempts/1) | All 50 finite shtuka examples solved and replayed separately. The checker rejected 100 negative controls. The 344-entry SDK matched a fresh build byte for byte. |
| [MCP](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642436998/attempts/1) | Linux passed all 513 tests and 157 default tool probes. Windows passed its portable suite. GitHub cancelled the initial default macOS job before execution. [Intel macOS and the manual Linux checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52644255707/attempts/1) passed. |
| [Protected publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52646914099/attempts/1) | The publisher checked the [three attempts](release-control/publisher-inputs.json), staged bytes, crates.io packages, two installed commands and hosted Rust documentation. |
| [Public checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52647451087/attempts/1) | Anonymous clients verified all seven files and twelve packages. A fresh consumer used the registry. A source rebuild matched all 476 wheel entries. All seven profiles passed, covering 160 distinct tools. The external Rust client verified F2 in Lean 4.37.1 offline using a separate reviewer. |

[Original job inventory](release-control/final-checks.json) · [Artifact digests](release-control/artifact-digests.json) · [Distribution hashes](release-control/mcp-distribution.json) · [Delivery workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/68e0a5c9b9bff24e129ff46a1cbdb04502bc2078/.github/workflows/deliver-alpha12.yml) · [Verification program](release-control/deliver_alpha12.py)

## Reproduce the scope review

Use a clean checkout of the tagged commit and a Zeta-23 clone containing both [pinned revisions](release-control/alpha12-pins.json). Choose a new output directory outside both checkouts.

~~~sh
python3 -B -I release-control/prepare_alpha12.py --repo /path/to/clean-candidate \
  --source-repo HMarcusWH/zeta-23-lean=/path/to/zeta-23-lean --output /path/to/new-results
~~~

The 91 local references and 146 external references matched their Git blobs. The production-3 graph and membership are unchanged from alpha.11. Independent E6 review remains pending. The [research benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/README.md) report results for the measured revision.
