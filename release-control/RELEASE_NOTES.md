# Riemann Encabulator 2.0.0-alpha.7

**Prerelease draft** · [Source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/5709710f768ff01bbba6d7d0d4af772b7ed46526) · [Changes since alpha.6](https://github.com/HMarcusWH/Riemann-Encabulator-2/compare/v2.0.0-alpha.6...5709710f768ff01bbba6d7d0d4af772b7ed46526)

This candidate adds certified sparse linear algebra to the optional arbitrary-precision crate. The new `linear` module certifies sparse ranks, kernels, solutions and gaps over the rationals, ranks modulo a prime, Smith forms and LLL reductions. A separate checker in the same crate replays each certificate. The proof verifier adds policy version 2, which accepts linear rules with up to 1,024 variables. The Rust, Node.js and Python verifiers agree on this limit. The other ten crates change only their version and documentation. The core's source is identical to alpha.6, and its packaged `rust-toolchain.toml` now names Rust 1.100.1. The bounded core retains the same mathematical scope as alpha.6.

See the [changelog](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5709710f768ff01bbba6d7d0d4af772b7ed46526/CHANGELOG.md), the [arbitrary-precision guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5709710f768ff01bbba6d7d0d4af772b7ed46526/profiles/arbitrary-precision/README.md#certify-linear-algebra) and the [policy rules](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5709710f768ff01bbba6d7d0d4af772b7ed46526/companions/proof-verifier/RULES.md#linear-policy-version-2).

## Staged Rust packages

The table gives the upload order and SHA-256 of each reviewed archive. This release covers Cargo packages only. The npm and Python companions are outside the upload.

| Order | Package | Bytes | Staged SHA-256 |
| ---: | --- | ---: | --- |
| 1 | `riemann-encabulator-2` | 582,974 | `799c144a80daf994fe5c7c0d26b7fa71e89090040a61410439f87b9464e8bd8b` |
| 2 | `riemann-encabulator-2-integer-lattice` | 122,899 | `d05ea8155189676f366ac0e02426883c99369317b1d7e3d99206415aabf02e56` |
| 3 | `riemann-encabulator-2-arbitrary-precision` | 45,282 | `418025c5aabb5b6dca9c795baa34951ccfe315f63ac827ec8333c7f951f59bed` |
| 4 | `riemann-encabulator-2-exact-complex` | 29,816 | `0132989d3fe6f803fcc171baae09b1ede1e50ac5c9d8567793229910d9e1b7a4` |
| 5 | `riemann-encabulator-2-finite-combinatorics` | 27,728 | `0b2bfc3f427e471a7b38138a91a0cf0d905196df29db8f457354ad54bda016c6` |
| 6 | `riemann-encabulator-2-multivariate` | 24,877 | `aa4c1e60120a281ea8731beb7f1dc05a2873e43fae705823e540f24bd29d0cbd` |
| 7 | `riemann-encabulator-2-validated-real` | 33,476 | `bf96b653c73cfef116b0cc585365dab4b68f7feace1ebd75a777d7c3e5741008` |
| 8 | `riemann-encabulator-2-proof-verifier` | 61,185 | `021c21c1b4d1eb6c748e5f5dc0e9c416b698ba54b4659f59638d70991cf2d016` |
| 9 | `riemann-encabulator-2-analytic-core` | 16,912 | `56c345759851f0ef6eb2ae0c5ba16c5929510127f4bbe2c39cce931160bedf72` |
| 10 | `riemann-encabulator-2-discovery` | 12,123 | `9a1521044e600c1548d7edfb1aefaac888f95aa49dd91bac1e0225ecc8c61ece` |
| 11 | `riemann-encabulator-2-theorems` | 15,950 | `f7e99c29cb44d9851eccb639cd77f2171d4147f88f0cfe0ad1a28788a65c6f36` |
| 12 | `riemann-encabulator-2-accumulation` | 13,499 | `44d83110a01973f1d3b832b1bbd62362a1c56dd4bd37f8b1d309962bb6b5aab7` |

[Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094293617/attempts/1) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51097768842/attempts/1) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51099773677/attempts/1) · [Release review](../RELEASE_CONTROL.md)

The protected publisher creates the GitHub prerelease after registry verification. Technical qualification has passed and the owner directed publication. Independent E6 review remains pending.
