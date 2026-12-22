# Riemann Encabulator 2.0.0-alpha.7

**Prerelease draft** · [Source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994) · [Changes since alpha.6](https://github.com/HMarcusWH/Riemann-Encabulator-2/compare/v2.0.0-alpha.6...d82dd20609d5e47e27e48c5f14e6cf6b3fd72994)

This candidate adds certified sparse linear algebra to the optional arbitrary-precision crate. The new `linear` module certifies sparse ranks, kernels, solutions and gaps over the rationals, ranks modulo a prime, Smith forms and LLL reductions. A separate checker in the same crate replays each certificate. The proof verifier adds policy version 2, which accepts linear rules with up to 1,024 variables. The Rust, Node.js and Python verifiers agree on this limit. The other ten crates change only their version and documentation. The core's source is identical to alpha.6, and its packaged `rust-toolchain.toml` now names Rust 1.100.1. The bounded core retains the same mathematical scope as alpha.6.

See the [changelog](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994/CHANGELOG.md), the [arbitrary-precision guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994/profiles/arbitrary-precision/README.md#certify-linear-algebra) and the [policy rules](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994/companions/proof-verifier/RULES.md#linear-policy-version-2).

## Staged Rust packages

The table gives the upload order and SHA-256 of each reviewed archive. This release covers Cargo packages only. The npm and Python companions are outside the upload.

| Order | Package | Bytes | Staged SHA-256 |
| ---: | --- | ---: | --- |
| 1 | `riemann-encabulator-2` | 583,040 | `00d91ed0eb4582b04b47b395324f3c777ae229db0fd8b3a48ac3ded870d732be` |
| 2 | `riemann-encabulator-2-integer-lattice` | 122,894 | `c2ae81342862df34f26361de32fd8c8c92d563df242f5be1097339c6ac1a759e` |
| 3 | `riemann-encabulator-2-arbitrary-precision` | 45,283 | `ef959770230249f8ef55b6b70d6c526f2f6dc31dee0fb28b4e34868e74a7b653` |
| 4 | `riemann-encabulator-2-exact-complex` | 29,813 | `f18fb9799b1c2fc26d8a4dc072c17f859047b47b3b718d0e4108b010d0823e56` |
| 5 | `riemann-encabulator-2-finite-combinatorics` | 27,725 | `1a5229cbb32a0467948d72191425d643359dd909af00a4e3a5049a4fce940f73` |
| 6 | `riemann-encabulator-2-multivariate` | 24,875 | `ec54a529e83acca98448b9fef6545a9712e4147a0a5e1ce4be104da32685d4ae` |
| 7 | `riemann-encabulator-2-validated-real` | 33,475 | `05c08df86504a9f7802af6c859fc4268b652fc509eaa6ea72ecd2a27fdf750cb` |
| 8 | `riemann-encabulator-2-proof-verifier` | 61,184 | `35b18bc172d2b3f0df3e0d7d08ca01151a86752f32f4c592bfc60079e76e566b` |
| 9 | `riemann-encabulator-2-analytic-core` | 16,912 | `89234105b0af02496a62c4ed15dcb56f6a8348606a2f2ff1ef0dcec067255281` |
| 10 | `riemann-encabulator-2-discovery` | 12,123 | `1787d64c9ee42c13e07e919f1b93070cdcbd6c00f5e71c91a4f77e1da533ec4e` |
| 11 | `riemann-encabulator-2-theorems` | 15,951 | `ab815dc55af0115da3041f19fa8a8efe0d66c81e264896ed6329e06ad433ae7d` |
| 12 | `riemann-encabulator-2-accumulation` | 13,498 | `8e5757d48a3b75aa459db2fcd03f7a9501f966d74d5bd8dba3b50371e2af4646` |

[Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512598/attempts/1) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51107332223/attempts/1) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51108832976/attempts/1) · [Release review](../RELEASE_CONTROL.md)

The protected publisher creates the GitHub prerelease after registry verification. Technical qualification has passed and the owner directed publication. Independent E6 review remains pending.
