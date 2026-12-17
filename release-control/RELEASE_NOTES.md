# Riemann Encabulator 2.0.0-alpha.6

**Prerelease draft** · [Source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/61e94ffd0626c1974032a2c32d9204a851f1d602) · [Changes since alpha.5](https://github.com/HMarcusWH/Riemann-Encabulator-2/compare/v2.0.0-alpha.5...61e94ffd0626c1974032a2c32d9204a851f1d602)

This candidate adds factor-free modular algebra to the optional integer-lattice crate. It includes checks for modular systems, rank bounds and structured matrix lifts. Several work estimates and early exits have been corrected. The bounded core retains the same mathematical scope as alpha.5.

The five new evidence records cover nine proposed profile contracts. Each record has a Python reference check. Their status remains `PROPOSED` pending independent review. See the [changelog](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/61e94ffd0626c1974032a2c32d9204a851f1d602/CHANGELOG.md) and [integer-lattice guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/61e94ffd0626c1974032a2c32d9204a851f1d602/profiles/integer-lattice/README.md#factor-free-modular-algebra).

## Staged Rust packages

The table gives the upload order and SHA-256 of each reviewed archive. This release covers Cargo packages only. The npm and Python companions are outside the upload.

| Order | Package | Bytes | Staged SHA-256 |
| ---: | --- | ---: | --- |
| 1 | `riemann-encabulator-2` | 567,343 | `5ef511100f99007821646f9ee23eb9ac99ed41dece66b4b559c2b282ff2ea018` |
| 2 | `riemann-encabulator-2-integer-lattice` | 122,761 | `75f75b27fb0a181d09ed10fdd0b99800d9e0e6a85cb88723d1250f837a7be0c9` |
| 3 | `riemann-encabulator-2-arbitrary-precision` | 19,513 | `ca4862688ca45868e37e451f10acfad7ffa3e8948ab8687e8043543eefe044bd` |
| 4 | `riemann-encabulator-2-exact-complex` | 29,826 | `16b4ac6d7a7e6bee61cc065a75890b8c7f5eb12d2dc13318ffd177b0a6d421f2` |
| 5 | `riemann-encabulator-2-finite-combinatorics` | 27,710 | `3098987544659d29653f4b2ce2d2593c04ff792b31dc0287ffb840aafb482d23` |
| 6 | `riemann-encabulator-2-multivariate` | 24,813 | `a56d9e4da0bc9f9e69e6ffc92d8a23ac098f270d29ce1952a464e7c20d943890` |
| 7 | `riemann-encabulator-2-validated-real` | 33,418 | `add472178f226e3e2aba03891baea84d82800cf4211929bf2b1d68afa363be7c` |
| 8 | `riemann-encabulator-2-proof-verifier` | 58,547 | `877daec6b97dc88af9dbd1b9cdf7fe6ef928b606a84dfb5737d9e803633ce5fc` |
| 9 | `riemann-encabulator-2-analytic-core` | 16,889 | `846dfa7665d4fae2fd63314c6a41a2070ab9357572ecd0c2f07398d383b83779` |
| 10 | `riemann-encabulator-2-discovery` | 12,089 | `c044d5b7f70896484e3ec49d9a0bbe5d84e65733393f94a7471d840d5063619f` |
| 11 | `riemann-encabulator-2-theorems` | 15,929 | `dd9962a2c114c278d1a841ad8ee86e7c7cbcd0d893e1c6ec8a4358d139076bdb` |
| 12 | `riemann-encabulator-2-accumulation` | 13,475 | `a04b1115f29c3874bb5fcc8c0bb8cca1f12c606c134c6988327be40d74cefac7` |

[Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361465/attempts/1) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50132892315/attempts/1) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50135121216/attempts/1) · [Release review](../RELEASE_CONTROL.md)

The protected publisher creates the GitHub prerelease after registry verification. Technical qualification has passed. Independent E6 review and owner authorization remain pending.
