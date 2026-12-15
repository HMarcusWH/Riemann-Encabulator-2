# Owner authorization for alpha.3 technical qualification

On 15 December 2026 the repository owner, HMarcusWH, approved the technical scope and authorized ChatGPT to commit the approval for the twelve `2.0.0-alpha.3` crates. ChatGPT recorded the owner's direction following the author-side technical review of [PR #30](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/30) and its merged candidate.

This decision covers the scope and verifier below for production qualification. Independent review of the source statements, licensing and E6 remains pending. Publishing crates or creating the release tag requires a separate owner decision after qualification.

| Reviewed item | Exact value |
| --- | --- |
| Candidate and selected verifier | [`c30854aaafbf9f6f29304fc752734cf9ab77c053`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/c30854aaafbf9f6f29304fc752734cf9ab77c053) |
| Tree | `b944e3e9215308fbb8b763179218689cb375c06d` |
| Predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Canonical expected scope SHA-256 | `6b354f2d5dbbea8624bde3533a27733c2d8633c30f0c38a5a844fd0cb0ca556b` |
| Graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |
| Scope validator SHA-256 | `8a5172d261621dac5e1e72dcb3ef8e3086c667b3c1fbd2fb245d1ede1c279c70` |
| Scope generator SHA-256 | `9f5be1569af7c0120f028b8ec7a93fa5804931d77ab617ec24c4fbea6957792f` |

The [preparation evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9d3d2e219595fcad175fc8a25d760fc9aac6c7e4/release-control/alpha3-evidence.json) preserves the state before this decision. [Scope reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49435639833/attempts/1) produced [artifact 16830672320](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49435639833/artifacts/16830672320). Its expected scope matched the [P24 rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434893973/attempts/1). The rehearsed core archive matched [staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49434894026/attempts/1).

The root approval file will refer to this record by immutable commit. Authenticate that file's SHA-256 separately before dispatching production qualification. Keep this release-control branch separate from protected main.
