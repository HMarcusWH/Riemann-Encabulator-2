# Riemann Encabulator 2.0.0-alpha.8

**Prerelease draft** · [Source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4) · [Changes since alpha.7](https://github.com/HMarcusWH/Riemann-Encabulator-2/compare/v2.0.0-alpha.7...d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4)

Three crates gain library code.

- **Arbitrary precision.** The `linear` module adds block quotients, batch reductions, affine minimum support, compact exactness and growing windows.
- **Theorems.** `classify` reports validity and minimality separately.
- **Proof verifier.** An opt-in route checks sparse linear statements under its own policy.

**Changed result:** `theorems::verify_minimal` returns `Ok(true)` for some inputs where alpha.7 returned `Err(Overflow)`, because it tries a second prime. No alpha.7 signature changes.

The multivariate crate gains an example. The other eight crates change only their version and documentation. The core's Rust source is identical to alpha.7, and the bounded core keeps the same mathematical scope. The new library code is outside that scope.

See the [changelog](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4/CHANGELOG.md), the [API additions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4/docs/API.md#added-in-alpha8) and the [upgrade notes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4/docs/RELEASE_STATUS.md#upgrading-a-rust-application).

## Staged Rust packages

The table gives the upload order and SHA-256 of each reviewed archive. This release covers Cargo packages only. The npm and Python companions, including the MCP server, are outside the upload.

| Order | Package | Bytes | Staged SHA-256 |
| ---: | --- | ---: | --- |
| 1 | `riemann-encabulator-2` | 593,552 | `53a8fa43163dbfee36511acf99620cde9c6116b069f03abc79c6a853c849e8b8` |
| 2 | `riemann-encabulator-2-integer-lattice` | 122,888 | `2e82ab221ae1b505467a9e31561d49fcb36598bd0b43619fc2347190d4435adf` |
| 3 | `riemann-encabulator-2-arbitrary-precision` | 71,672 | `e323c6452be6bad11356bb4d657a2f3415891f6393b218a241dfe891d89d79a5` |
| 4 | `riemann-encabulator-2-exact-complex` | 29,812 | `2cb2110741f3b6e693137ff3793d7caab19cb6284a2211c055eae42bd35e2bb8` |
| 5 | `riemann-encabulator-2-finite-combinatorics` | 27,729 | `dd1fda1b941bc44c26b684b95e1266514a0af528e7ab832daeee3dd6b112223b` |
| 6 | `riemann-encabulator-2-multivariate` | 26,105 | `ac45e14cb4aacfc54574d7d2612b2cf4197e82074177f57b72f706cbdc51cb17` |
| 7 | `riemann-encabulator-2-validated-real` | 33,478 | `2325ab4a0261e7c24b25619048ee01573fc26da46e5e00453b4070ba364e4bfa` |
| 8 | `riemann-encabulator-2-proof-verifier` | 66,632 | `611cb2b339d9c841b64db93efb08b67af647713e1a233a5dc7a27000568a9c3e` |
| 9 | `riemann-encabulator-2-analytic-core` | 16,913 | `5038a2debae1dad5412f012f6d2cd8c4e50e4f49784601219c41e2dc4abc3750` |
| 10 | `riemann-encabulator-2-discovery` | 12,123 | `3da8d2bd50cd1ca6d6c603338bd37597d9244a35514f4263555de8335d9cb19e` |
| 11 | `riemann-encabulator-2-theorems` | 17,681 | `cc77a9da3be0b26178b7380ee0392feb1c0172846f4085d9adfb96996182493d` |
| 12 | `riemann-encabulator-2-accumulation` | 13,500 | `55acf6f0e4ae8fd717baefbc5d42a00a1cdf01d6931718fa392d2b426be60eb3` |

[Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52010524272/attempts/1) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52013983987/attempts/1) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52014630131/attempts/1) · [Release review](../RELEASE_CONTROL.md)

The protected publisher creates the GitHub prerelease after registry verification. Production qualification passed. Owner authorization is required before upload. Independent E6 review remains pending.
