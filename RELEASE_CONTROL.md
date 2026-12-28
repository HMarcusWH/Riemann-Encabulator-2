# Rust 2.0.0-alpha.10 and MCP 0.8.0 release control

This branch holds review evidence outside the candidate. [PR #66](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/66) merged at [ad6b7a45](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee) with the tested tree. A new revision requires a new review. See the [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/docs/ALPHA10_RELEASE_CHECKLIST.md).

## Technical review

All nine registry files in the [main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815383/attempts/1) match the candidate and the reconstructed proposal. [Pinned inputs](release-control/alpha10-pins.json) bind 90 local and 146 external source references, the verifier and the review workflows. The verifier and generator digests match alpha.9. The graph changed. Four contracts for graded complexes, signed actions, chain maps and filtered maps bring the bounded core to 206 contracts, 5,275 cases and 268 controls. Source hashes confirm file identity. Independent assessment of applicability, licensing and E6 remains separate.

To reconstruct the review, use a clean checkout of the candidate and a local Zeta-23 clone containing the two pinned commits.

```sh
python3 -B -I release-control/prepare_alpha10.py --repo /path/to/clean-candidate \
  --source-repo HMarcusWH/zeta-23-lean=/path/to/zeta-23-lean --output /path/to/new-results
```

[Local Linux package audit](release-control/local-linux-audit.json) · [Measured solver runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/measurements/pr64/README.md) · [Workflow evaluations](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/measurements/workflows/README.md)
