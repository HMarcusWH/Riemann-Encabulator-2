# Alpha.11 release control

[PR #68](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/68) merged to [main at 33286cb3](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/33286cb36dc2f90e27dacb76e0f907ab80747d94). The owner approved [technical qualification](release-control/SCOPE_AUTHORIZATION.md) for the unchanged tree and expected scope. The [owner's separate release decision](release-control/PUBLICATION_AUTHORIZATION.md) applies to these reviewed packages and workflow attempts. See the [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/ALPHA11_RELEASE_CHECKLIST.md).

## Published 29 December 2026

[Rust 2.0.0-alpha.11 and MCP 0.9.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.11) use the reviewed commit [33286cb3](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/33286cb36dc2f90e27dacb76e0f907ab80747d94). The [protected publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52441174545/attempts/1) checked all twelve public crates, built a registry consumer, installed both command-line programs and verified the documentation on docs.rs.

The [download check](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52441740537/attempts/1) fetched the twelve crates and all seven release files without credentials. It matched [the public checksums](release-control/published-downloads.json), built a clean consumer and passed all 156 MCP self-tests. It also checked the SDK manifest, ran the external Rust client offline and verified F2 in Lean 4.37.1 with the separately installed reviewer.

[Release notes](release-control/RELEASE_NOTES.md) · [Verification program](release-control/deliver_alpha11.py) · [Workflow at delivery](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/1189d6ef77481d682c0e4040c448431dd0384077/.github/workflows/deliver-alpha11.yml)

## Technical review

All nine files in the [main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254791/attempts/1) match both the candidate and the reconstructed proposal. The [pinned inputs](release-control/alpha11-pins.json) bind 91 candidate source references and 146 Zeta-23 source references at two revisions. The verifier and generator digests match alpha.10. The new [kernel projection](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/adr/kernel-projection.md) brings the bounded scope to 207 contracts, 5,276 reference cases and 269 controls. This check confirms source identities. Independent review of applicability, licensing and E6 remains separate.

Use a clean checkout of the exact candidate and a local Zeta-23 clone containing both pinned revisions. Write the report outside the checkout.

```sh
python3 -B -I release-control/prepare_alpha11.py --repo /path/to/clean-candidate \
  --source-repo HMarcusWH/zeta-23-lean=/path/to/zeta-23-lean --output /path/to/new-results
```

[Measured solver runs and seed history](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/33286cb36dc2f90e27dacb76e0f907ab80747d94/verification/measurements/alpha11) · [Formal coverage](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/ALPHA11-COVERAGE.md)

## Completed checks

| Workflow | Verified result |
| --- | --- |
| [Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254859/attempts/1) | All twelve package archives and the consumer lock were identical across Linux, Intel macOS and Windows. Each archived source and registry guide matched the candidate. |
| [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52434098386/attempts/1) | Replaying the three original host reports reproduced the protected [final report](release-control/production-verification.json). The approved scope and core archive matched [the rehearsal](release-control/p24-rehearsal.json). |
| [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52434377424/attempts/1) | Six lanes and 63 case records passed against the exact staging attempt. |
| [Solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254838/attempts/1) | Both proof archives passed independent Lean replay. The offline Rust client verified F2. A clean SDK build from the candidate reproduced the 315-entry ZIP byte for byte. |
| [MCP](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254772/attempts/2) | The first attempt produced the Linux archives. The macOS job was cancelled before it ran, then passed on attempt 2. Linux passed 473 tests and all 156 full installation probes. The separate manual lift, resume and coverage checks passed 28 tests locally. |
| [Installed source distribution](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52437763521/attempts/1) | The rebuilt wheel matched all 451 contents. An isolated producer made 240 plans and 240 solves. A separate reviewer reproduced all 192 decisive Lean receipts. All 48 expected stops remained open. The schema rejected 128 forbidden assumptions and certificate review rejected 640 altered proofs. [Panel digests](release-control/installed-replay.json) |
| [Analytical integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254876/attempts/3) | Linux, Windows and macOS 15 passed. GitHub cancelled the first two macOS jobs before assignment. Attempt 3 completed the original macOS 15 job. The same candidate also passed on [two additional Mac runners](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52439397190/attempts/1) using Apple silicon and Intel. |

The [full job inventory](release-control/final-checks.json) records the successful attempts and skipped jobs. [Artifact digests](release-control/artifact-digests.json) pin the archives used here. The expected scope digest identifies the reviewed proposal. The final report's scope digest identifies the selection file.

### Reproducing the distribution comparison

The PR and main wheel contents, source distribution files and bundled sources matched. Six of seven Linux programs were byte-identical. The native MCP worker embeds the temporary Cargo output directory for the generated cookbook. That path, its layout changes and the build identifier accounted for the differences. Both workers returned identical bytes on the recipe index, 65 recipe calls, 240 plans, 240 solves and 192 native checks. These [738 comparisons](release-control/mcp-distribution.json) measure behavior on those inputs. The installed replay used the original main worker.

[Publisher inputs](release-control/publisher-inputs.json) · [MCP and SDK checksums](release-control/RELEASE_NOTES.md#reviewed-files) · [Archive audit](release-control/local-linux-audit.json)

Independent E6 remains pending. This is a technical prerelease.
