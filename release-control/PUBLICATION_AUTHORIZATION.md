# Release decision for 2.0.0-alpha.12 and MCP 0.10.0

The owner directed shipment of the merge of [PR #77](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/77) on 30 December 2026. This record limits that instruction to [9f10857a](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c), tree `607fd89a741feb6d2c576e540e3da3b396fd8574`, its twelve Rust packages, the GitHub prerelease, MCP 0.10.0, the solver SDK and checksums. The release agent reviewed the following attempts under that direction.

| Workflow | Attempt |
| --- | --- |
| Three-host staging | [52642437061 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642437061/attempts/1) |
| Protected production qualification | [52644061176 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52644061176/attempts/1) |
| Research integration against staging | [52643713141 / 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52643713141/attempts/1) |

[Publisher inputs](publisher-inputs.json) · [Scope](SCOPE_AUTHORIZATION.md) · [Reproduced report](production-verification.json) · [Distribution hashes](mcp-distribution.json) · [Workflow results](final-checks.json)

The original macOS MCP job was cancelled before it ran. The [supplemental run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52644255707/attempts/1) tested that installation on Intel macOS with Python 3.13 and ran the separate Linux lift and resume cases. The three release gates above retain their original platform requirements. Independent E6 review remains pending.
