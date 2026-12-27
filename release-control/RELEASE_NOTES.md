# Riemann Encabulator 2.0.0-alpha.9 and MCP 0.7.0

[Source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff) · [Changes since alpha.8](https://github.com/HMarcusWH/Riemann-Encabulator-2/compare/v2.0.0-alpha.8...d6bd63f748196c6728807f4a00d954a2ed86b5ff) · [Benchmark data and original replay instructions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d6bd63f748196c6728807f4a00d954a2ed86b5ff/verification/measurements/alpha9/README.md)

The arbitrary-precision library gains divided powers and faster sparse reductions. The verifier adds `negativeGramCoordinate`. Refresh verifier and policy pins before upgrading. MCP adds `exact_arithmetic_batch`, `linear_program_batch` and `native_plan_recurrence_batch`. The [distribution record](mcp-distribution.json) binds the wheel, source, installer and Linux bundle to this revision.

The recurrence fallback recovered all 1,400 models. The span policy found 1,770 of 3,456 held-out answers at 600 units, up from 1,554. It took more work. The original blind results are preserved alongside the disclosed-input replays.

## Reviewed Rust archives

| Package | SHA-256 |
| --- | --- |
| `riemann-encabulator-2` | `2016795ffb2eddb0757e23ae91493fbbe41ae1f713825dba8585344ab9410d4c` |
| `riemann-encabulator-2-integer-lattice` | `c6cc8ca3665e2844528e727a2c0b17e2415d0613b0608104a891e0cf5c49f22b` |
| `riemann-encabulator-2-arbitrary-precision` | `2588eb12ed3da72610c52bb54e98106b901be37b00188867642ac6967b10b532` |
| `riemann-encabulator-2-exact-complex` | `4960b40eaa262602690fba01f24a3eac57c2abccba8cb77b00d3790530735075` |
| `riemann-encabulator-2-finite-combinatorics` | `beccb46fa44023bb587b381ae0e4f9418cfdfdacbc818d0a279848d59797b188` |
| `riemann-encabulator-2-multivariate` | `4c83d115695c0529713b48c55e32c23c466aa837889dcc3862c583d650f4dc7d` |
| `riemann-encabulator-2-validated-real` | `22d41f5b50ee733eec779de580d13ebfa79499f9b7411390788b407dc5cdee84` |
| `riemann-encabulator-2-proof-verifier` | `b68845072b20842d51dfb78a4dd73e3afe744049f43ca2408c8f5f289e718542` |
| `riemann-encabulator-2-analytic-core` | `0abd6da6d822e348a5f26a9fd73dd5667493626879913605da68a184b247b02a` |
| `riemann-encabulator-2-discovery` | `c43b938cd27d18569b8e2237ab70617a92c41a6fb1dc5ba258ccd55e281a96c9` |
| `riemann-encabulator-2-theorems` | `48d662aab7831263d91fbc1f61d03f08deb507c6532ff7b42b3b5ca8402d20e0` |
| `riemann-encabulator-2-accumulation` | `356be9dc774f15cbaa2aedeb9dfd37b055d2c4981b1e01b86da48b97cf72e7bd` |
