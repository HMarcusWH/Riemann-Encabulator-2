# Owner decision on the alpha.5 technical scope

On 16 December 2026 the repository owner approved the [reviewed scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/334ba04c2a1d461de3250146329df728e8239cc4/RELEASE_CONTROL.md) and directed ChatGPT to record that decision on the separate release-control branch and proceed with production qualification.

This approval covers technical qualification only. Independent review of source claims, applicability, licensing and E6 remains separate. Crate publication and release tagging require a separate decision.

| Item | Reviewed value |
| --- | --- |
| Candidate and verifier on protected main | [`0887421903128b3a03965522a1a6e8b303800f9d`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/0887421903128b3a03965522a1a6e8b303800f9d) |
| Candidate tree | `023d969738b3e8ab5fdb8b76dfee6bfdd5a56b8f` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Canonical expected scope SHA-256 | `301ee4677ae4e23c6b4086425b0f26ed4d7fb54fa72448f4f77300b6f5b3ba6f` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |
| Scope validator SHA-256 | `8a5172d261621dac5e1e72dcb3ef8e3086c667b3c1fbd2fb245d1ede1c279c70` |
| Generator SHA-256 | `9f5be1569af7c0120f028b8ec7a93fa5804931d77ab617ec24c4fbea6957792f` |

The [hosted review run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49705910109/attempts/1) produced [artifact 16957875896](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49705910109/artifacts/16957875896) with digest `sha256:68fd24fef7d3114d7a89376063cf39f569ddb73e2ad9beb23a7b4c5c85c5b870`. Both extracted files matched the local reconstruction byte for byte. All 86 candidate source references and 146 pinned Zeta-23 source references matched their Git objects.
