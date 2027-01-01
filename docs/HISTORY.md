# Development and research archive

For current installation instructions see [Getting started](GETTING_STARTED.md). For the current package set see [Release status](RELEASE_STATUS.md). Each record below describes the revision it names.

## From alpha.14 to alpha.15

[Alpha 15](ALPHA15.md) includes the replay and arithmetic corrections from [PR 88](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/88), updates the component pins and adds reproducible Linux build checks. The [Alpha 14 tag](RELEASE_STATUS.md#alpha14-release-evidence) preserves the original implementation.

## From alpha.13 to alpha.14

[Alpha 14](ALPHA14.md) pairs MCP 0.12.0 with six projective examples, larger filtered and integral cases and explicit size errors. [Issue 84](ISSUE-84.md) records the exact filling bounds and the scope of the Lean and Python checks.

## From alpha.12 to alpha.13

[Alpha 13](ALPHA13.md) added 62 calculus operations and 18 compositions. The [public installation record](RELEASE_STATUS.md#alpha13-release-evidence) covers the twelve crates and MCP 0.11.0.

## From alpha.11 to alpha.12

The [release](ALPHA12.md) pairs twelve Rust packages with MCP 0.10.0. The [new measurements](../verification/measurements/alpha12/README.md) compare independent calls, batches and shared windows. See [release status](RELEASE_STATUS.md) for publication and earlier versions.

## From alpha.10 to alpha.11

The [kernel projection check](adr/kernel-projection.md) brings the core to 207 contracts. A [separate solver SDK](ALPHA11.md#external-rust-client) provides a locked Rust example for construction and independent Lean review.

## From alpha.9 to alpha.10

Four [bounded graded-complex operations](API.md) joined the Rust core. The private [solver](SOLVER.md) combines those operations with research methods. [Composition](SOLVER_COMPOSITION.md) and [linked investigations](LINKED-WORKFLOWS.md) connect several calculations while retaining the premises and witnesses needed to check the answer.

<a id="after-alpha8"></a>

## From alpha.8 to alpha.9

The [sixth-route study](sixth-route-investigation.md) and [Beilinson–Soulé investigation](beilinson-soule-investigation.md) led to new operations and a way to replay the reasoning between results. The [continuity work](research-continuity.md) made those cases portable. The [end-to-end audit](../verification/end-to-end-audit.md) tightened the checks and reduced repeated work. [Measurements after the merge](../verification/measurements/2026-12-27/README.md) retain the earlier baselines so that each change can be evaluated separately.

## Published 2.0 prereleases

| Release | Rust packages | What changed | Reproduce |
| --- | ---: | --- | --- |
| [alpha.12](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.12) | 12 | MCP 0.10.0 adds 50 finite shtuka operations, condition discovery, Boardman checks and Schur compression. | [Run a compressed tower](ALPHA12.md#check-a-compressed-tower) · [Publication](RELEASE_STATUS.md#alpha12-release-evidence) |
| [alpha.11](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.11) | 12 | MCP 0.9.0 adds source-bound convergence proofs, automatic pivot retries and linked review. | [Replay the panels](../verification/measurements/alpha11/README.md) · [Publication](RELEASE_STATUS.md#alpha11-release-evidence) |
| [alpha.10](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.10) | 12 | Added four bounded-core contracts. MCP 0.8.0 supports 39 solver goals, 52 methods and an opt-in composition profile. | [Replay the workflows](../verification/measurements/workflows/README.md) · [Publication](RELEASE_STATUS.md#alpha10-release-evidence) |
| [alpha.9](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.9) | 12 | Added divided powers, checked sparse reductions and `negativeGramCoordinate`. MCP 0.7.0 adds three batch tools. | [Replay the benchmarks](../verification/measurements/alpha9/README.md) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52132798950/attempts/1) |
| [alpha.8](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.8) | 12 | Added block quotients and batch reductions to the arbitrary-precision profile, `classify` to the theorems crate and a sparse linear route to the verifier. | [Archive checks](ALPHA8_RELEASE_CHECKLIST.md) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52016555629/attempts/1) |
| [alpha.7](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.7) | 12 | Added certified linear algebra to the arbitrary-precision profile and proof policy version 2 to the verifier. | [Archive checks](ALPHA7_RELEASE_CHECKLIST.md) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51111413996/attempts/1) |
| [alpha.6](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.6) | 12 | Added factor-free modular algebra to the integer-lattice profile. | [Archive checks](ALPHA6_RELEASE_CHECKLIST.md) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50154865640) |
| [alpha.5](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.5) | 12 | Added versioned registry pages and checked their packaged examples. | [Archive checks](ALPHA5_RELEASE_CHECKLIST.md) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49708157785) |
| [alpha.4](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.4) | 12 | Added signed Möbius sums, polynomial ratios, stored-law screening and an opt-in optimum policy. | [Archive checks](ALPHA4_RELEASE_CHECKLIST.md) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49690945892/attempts/1) |
| [alpha.3](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.3) | 12 | Refreshed the proof verifier dependency and source identity. | [Archive checks](ALPHA3_RELEASE_CHECKLIST.md) |
| [alpha.2](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.2) | 12 | Added the analytical checker and three recurrence libraries. | [Archive checks](ALPHA2_RELEASE_CHECKLIST.md) |
| [alpha.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.1) | 8 | Published the successor core, six profiles and proof verifier. | [Source at 488b503](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa) |

## Design and planning archive

For current work, use the [roadmap](ROADMAP.md) and [design records](adr/README.md). The [extraction plan](NEXT_EXTRACTION_PLAN.md) and [optimization audit](OPTIMIZATION_AUDIT_FOLLOW_UP.md) explain earlier engineering choices. The [issue 48 plan](ISSUE_48_PLAN.md) records how MCP 0.5.0 met the Beilinson–Soulé requests. The [foundational qualification procedure](FOUNDATION_QUALIFICATION.md) and [documentation plan](RELEASE_DOCUMENTATION_PLAN.md) preserve earlier review criteria.

## Original project and source records

| Record | Preserved source |
| --- | --- |
| Original humorous technical demonstration and research overview | [Original README](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/README.md) — original Git blob 3cee75ab7a09303fb2f3f633c05f411876b7435a |
| Detailed development sequence and historical CI observations | [Historical roadmap](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/ROADMAP.md) |
| Audited development specification | [BUILD_PLAN v1.3](BUILD_PLAN.md) — frozen bytes and path |
| Foundation migration and successive historical qualification counts | [Original foundation qualification record](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/FOUNDATION_QUALIFICATION.md) |
| Historical source-level API review | [Original API audit](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/API.md) |
| Historical assurance audit | [Adversarial audit](ADVERSARIAL_AUDIT.md) |
| Candidate milestones | [Changelog](../CHANGELOG.md) |
| Original and updated RH manuscripts | [Mathematical foundations](MATHEMATICAL_FOUNDATIONS.md) |

Keep the exact originals accessible through their immutable Git identities. Do not use a historical green run, paper version or proof-source link as a fresh receipt for a different candidate. The selected Rust library is independent of the scientific admission status of RH.
