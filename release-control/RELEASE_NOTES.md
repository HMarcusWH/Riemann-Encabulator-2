# Riemann Encabulator 2.0.0-alpha.10 and MCP 0.8.0

[Source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee) · [Changes since alpha.9](https://github.com/HMarcusWH/Riemann-Encabulator-2/compare/v2.0.0-alpha.9...ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee) · [Workflow catalogue](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/docs/workflows/RE2_workflows.json) · [Verification record](../RELEASE_CONTROL.md)

The solver can now derive scoped conditions for integral towers, reuse shared computations and select a proof strategy within a budget. The opt-in completion-first planner reduced missed affordable answers from five to zero on the 21-case challenge. It returned ten proofs and six checked obstructions. Two cases remained unknown, two results were withheld and one input was invalid.

The two preserved seeds cover 24 problem templates each. All 48 answers matched across the CLI and MCP, with 26 certifications and 22 checked obstructions. The checkers rejected every altered answer and every substituted problem. The [original studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/measurements/pr64/README.md) and [workflow evaluation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/measurements/workflows/README.md) explain what these results measure. A controlled comparison across live model families and independent E6 remain separate.

Pair the native solver with MCP 0.8.0. The full profile exposes 156 tools. The focused solver and composition profiles expose eight and ten tools respectively. The 71 guides cover 63 standalone routes and eight linked investigations. For installation details, see the [MCP guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md).

## Reviewed files

| Download | SHA-256 |
| --- | --- |
| `riemann-encabulator-2-2.0.0-alpha.10.crate` | `cb08d4480f98e28174ef0f567b29cf687d9ddc29a39b5b7a1b554667ee923b79` |
| `riemann-encabulator-2-integer-lattice-2.0.0-alpha.10.crate` | `04034d86e5b27487b07df6c2d8188b3f33858f90305ec84535280d8d207f026c` |
| `riemann-encabulator-2-arbitrary-precision-2.0.0-alpha.10.crate` | `b57105302e86a20af105b0520d0a02968c751df9c1b0412c27c2722e2b4fbd8f` |
| `riemann-encabulator-2-exact-complex-2.0.0-alpha.10.crate` | `18603d9211837d597eb0d77753d72a3e082420853947bbcbb7e666db55f450bf` |
| `riemann-encabulator-2-finite-combinatorics-2.0.0-alpha.10.crate` | `831f0c8e49b0f42ca2e2c3e023d0a080cb70c41d2e2316974db403a66768294f` |
| `riemann-encabulator-2-multivariate-2.0.0-alpha.10.crate` | `387f869308bb183ed4491b0950cc4d832f1baef90fd480bee15d3c0bb9d9c8b6` |
| `riemann-encabulator-2-validated-real-2.0.0-alpha.10.crate` | `fadb175ea3043a1ce898a755c46d2428d079d34030ca77a0963c2dffb430cc41` |
| `riemann-encabulator-2-proof-verifier-2.0.0-alpha.10.crate` | `ffed6e9ecab86792c965abc3b6b9731ce0c81a1c099eccc2546df13a45faea48` |
| `riemann-encabulator-2-analytic-core-2.0.0-alpha.10.crate` | `0b9a793035da16f2dc0f4b9ca741dc191d4ac123dd6599bc4063de9abb6ba558` |
| `riemann-encabulator-2-discovery-2.0.0-alpha.10.crate` | `0263d34cba208076b3c9a0254f420bc82cdfa696896dec05ddf63b32251ad487` |
| `riemann-encabulator-2-theorems-2.0.0-alpha.10.crate` | `0174afe884b246a6ff146a50106e699fd2a8ba2d804e908a0d8f188a48d57207` |
| `riemann-encabulator-2-accumulation-2.0.0-alpha.10.crate` | `fd35edfc26ce874429d36b2c28daa06895b7c4b82e0205e001fe9e4cf672ecaf` |
| `riemann_encabulator_mcp-0.8.0-py3-none-any.whl` | `6e547611a65d6d6d1c9b57ed6a425992b8e5adbb2c11a1e14cdf806273a8e2dd` |
| `riemann_encabulator_mcp-0.8.0.tar.gz` | `9cb2c04c1cf91f3c5186508ff5fe0b41e10510b581d2edd8b2e6ed1a0a2dada2` |
| `encabulator-mcp-0.8.0.zip` | `1f667b7fac49f5a6ed779b5c74cd725a07a9c4c7b080fd36cccaf1a5ae537562` |
| `encabulator-full-linux-x86_64-0.8.0.zip` | `c01abd461efce9d130a571aaa33a03180b193d2b07ecb438e30c3217d26ff084` |
