# Owner decision on the alpha.4 technical scope

On 16 December 2026 the repository owner authorized recording the proposed bounded-core scope and verifier for technical qualification of the twelve alpha.4 crates. The owner selected “Approve and record the technical scope and verifier” in response to the question referring to the [exact review material](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5b89bbf5970b894909f93dfd06bbc16973194512/RELEASE_CONTROL.md). ChatGPT recorded this direction on the release-control branch.

The decision covers production qualification only. Independent review of source claims, applicability, licensing and E6 remains separate. Uploading crates and creating the release tag require a later publication decision.

| Item | Reviewed value |
| --- | --- |
| Candidate and verifier on protected main | [`b2b979a2404fc66a3c281906887bddf491bec16a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/b2b979a2404fc66a3c281906887bddf491bec16a) |
| Candidate tree | `c9592a5ec516a79991d614bf16a98f5b45e3f6f8` |
| Predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Canonical expected scope SHA-256 | `609eaf9330664252570dbb2ddf8763beb6491c7a075a99d23aacc9f6d41fe76d` |
| Graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |
| Scope validator SHA-256 | `8a5172d261621dac5e1e72dcb3ef8e3086c667b3c1fbd2fb245d1ede1c279c70` |
| Scope generator SHA-256 | `9f5be1569af7c0120f028b8ec7a93fa5804931d77ab617ec24c4fbea6957792f` |

The [hosted review run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49686912725/attempts/1) prepared [artifact 16949162306](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49686912725/artifacts/16949162306) with digest `sha256:27c8cedc168650a6f9975abac034b3b1c6f3f366f975dac004725014e6cd85d2`. The two extracted files matched the local reconstruction byte for byte. All 232 source references matched their Git objects.

The approval file will refer to this record at its immutable commit. Supply the separate approval file digest when running qualification. Keep this branch separate from main.
