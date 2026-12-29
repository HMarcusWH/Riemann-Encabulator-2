## Source proofs and MCP 0.9.0

Start with [one filtered complex](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/ALPHA11.md#start-with-one-complex). The solver can derive a convergence result for the original source, try another eligible pivot when a reduction stalls, and resume a saved proof. A separate installation can check supported instances with Lean 4.37.1 and the original question.

The new [coverage table](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/ALPHA11-COVERAGE.md) maps 24 subjects to 31 strategies. It distinguishes proofs, computational checks and unsupported cases. On the [two benchmark panels](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/verification/measurements/alpha11/README.md), 144 requests were proved, 48 were refuted and 48 stopped at a stated rule or budget limit. All 768 altered requests were rejected. Independent E6 review remains pending.

Use the [Linux bundle](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/encabulator-full-linux-x86_64-0.9.0.zip) for the full installation or the [Python installer ZIP](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/encabulator-mcp-0.9.0.zip) for a base installation. The [standalone Rust SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/solver-sdk.zip) includes the [external client example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/docs/ALPHA11.md#external-rust-client). Keep the solver, MCP installation and reviewer on this release.

## Reviewed files

Check each download before extracting it. [SHA256SUMS](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/SHA256SUMS) covers the six other files in this table.

| Download | SHA-256 |
| --- | --- |
| [encabulator-mcp-0.9.0.zip](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/encabulator-mcp-0.9.0.zip) | `6e0c562bedf11a5abfc68da413a5cc34813fb28d33341e12c9e90fc910d331fe` |
| [encabulator-full-linux-x86_64-0.9.0.zip](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/encabulator-full-linux-x86_64-0.9.0.zip) | `a34b2cb2a11cf9316078002d7133ae1271c8d44b1f0f0b0da574be20c01ba706` |
| [riemann_encabulator_mcp-0.9.0-py3-none-any.whl](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/riemann_encabulator_mcp-0.9.0-py3-none-any.whl) | `941202dfc7c2b1d8b9159595be99de786e95bbaa6f848c7ac1d5a8c59dc8af73` |
| [riemann_encabulator_mcp-0.9.0.tar.gz](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/riemann_encabulator_mcp-0.9.0.tar.gz) | `d23e6538c716d7e56d7c0b544225fe0150bffe575aea4105a6aaa4c117b72dfd` |
| [solver-sdk.zip](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/solver-sdk.zip) | `4f4c7a9dc33e00e1fffcef1ba50b70b2c8f45454e83476a0ceea9dab23c5be92` |
| [solver-sdk.zip.sha256](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/solver-sdk.zip.sha256) | `f179e9bd067103f014f5ff5d882e111f80e5428af9caaf7c7e03b86683e9feda` |
| [SHA256SUMS](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/SHA256SUMS) | `ece201d07789459c51eea41c21b83fb86b83234fc61b7136213bda5a8ca80d75` |
