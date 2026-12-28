# Closing the two generated panels

## Outcome

[Implementation `694bffb8`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/694bffb8a6d5a306c66a2c114a19982b545a2e49) decided all 48 requests. Each seed produced 13 positive certificates and 11 obstructions. All 16 finite controls agreed with alpha.9. The original cases and [proofs](../verification/measurements/pr64/results/proofs.json) can be [checked offline](../verification/measurements/pr64/README.md#replay-the-48-proofs).

## Local regression checks

The Linux run passed 805 Rust tests in each of debug and release across 16 manifests, both opt-in release stress tests, 787 verification tests and 432 tests on the installed MCP wheel. All seven profiles passed their full-install probes. The separate base installation reported construction unavailable and replayed all 48 stored proofs. The solver workflow also passed the historical catalogue checks, Lean translations, elliptic and Zeta replays, resume and offline delivery. These checks cover development source and local packages. Release qualification is separate.

## Acceptance plan

Start from the [original measurements](../verification/measurements/pr64/README.md#earlier-pr-64-run) at `10757671`. Keep both sets of 24 request hashes, the names, the expected answers, the alpha.9 finite controls and the earlier 40 decisions. The two seeds vary the same templates. The eight diagnostic rewrites are separate questions and earn no credit.

| Step | Implementation | Required evidence |
| --- | --- | --- |
| 1 | Freeze the original inputs and compare by request digest, including the control seed. | Reconstruct 48 distinct requests from the generator. Match every original oracle and reject a changed corpus. |
| 2 | Finish automatic pivot discovery in the Rust core. Preserve the scalar order and try larger unit minors in a fixed order. | Recover both missing compression certificates. Check nonleading rows and columns, direct-sum support and prefix coordinates. |
| 3 | Normalize a reduced operator with reversible causal row and column additions. | Recover two product decisions and two direct-sum decisions. Verify the entire polynomial identity and reject invalid or excessive operations. |
| 4 | After a failed finite-support inverse, look for a polynomial projection detecting a repeated cokernel. | Recover two negative strong decisions. Reject kernel-only evidence, a finite head alone and cancellation of only a prefix. Retain the failed pivot and withhold the original target invariants. |
| 5 | Bind new evidence to the same composition graph and verify it independently in Python. | Exercise native canonical replay and checker-only replay. Change the arithmetic, reseal the graph and require rejection. Bind each proof to its original question. |
| 6 | Update the installed MCP workflow and run the actual producer and reviewer over stdio. | Discover via `engine_status`, plan, solve and check. Validate schemas, status, receipt equality and negative controls for both seeds with no solver on the reviewer. |
| 7 | Rerun regressions, package checks and the measurement harness. | Require 26 positive certificates and 22 checked obstructions, zero unknowns and zero wrong decisions. Keep explicit unsupported examples. Record measured results separately from historical evidence. |

The algorithms operate on the original subjects without template labels. A positive answer always requires the requested objective. A checked negative requires evidence of the stated obstruction. Exhausting a search leaves the unsupported question open. These are bounded exact calculations. The existing Lean path covers its stated compression scope only.

See the [mathematical and wire contract](CAUSAL-COMPRESSION.md) for proof details.
