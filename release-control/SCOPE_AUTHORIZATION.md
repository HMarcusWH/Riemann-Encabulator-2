# Technical scope authorization for 2.0.0-alpha.7

On 22 December 2026 the repository owner directed this release in the release review conversation: prepare the alpha.7 release branch in the same way as earlier releases and publish alpha.7 to crates.io. This record transcribes that decision for [this scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/4e2cebbebe367ec58d343db6cbff69efd5a4f6c0/RELEASE_CONTROL.md) on the separate release-control branch. The direction covers this candidate, which replaces [candidate 5709710f](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/release-control/alpha7-qualify-5709710f/RELEASE_CONTROL.md) after [PR #51](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/51) fixed the publisher. The scope keeps the mathematical graph and contract membership of the [scope approved for alpha.6](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9240fd0da764ffa0b43a93f75c5ec103d7a62f2e/release-control/SCOPE_AUTHORIZATION.md).

The approval covers technical qualification of the exact candidate below. Independent review of the source claims, applicability, licensing and E6 remains pending. The owner's direction also covers publication and tagging, which follow only after production qualification and a read-only replay of all three attempts pass.

| Item | Approved identity |
| --- | --- |
| Candidate and verifier on main | [`d82dd20609d5e47e27e48c5f14e6cf6b3fd72994`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994) |
| Git tree | `bb13563c301d9fbb9f6481474fb758498299d63f` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Canonical expected scope SHA-256 | `eeae923c77d863c243b0480be156704c3d69e4dc52a18fde3d7503c35ba05d89` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |
| Scope validator SHA-256 | `8a5172d261621dac5e1e72dcb3ef8e3086c667b3c1fbd2fb245d1ede1c279c70` |
| Generator SHA-256 | `9f5be1569af7c0120f028b8ec7a93fa5804931d77ab617ec24c4fbea6957792f` |

[Scope reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105835797/attempts/1) produced [artifact 17565724042](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105835797/artifacts/17565724042) with ZIP SHA-256 `cab80c93aebf75d22d7b4210dd18264a4c9bb19ed0a9f4d896262b80e7f14301`. Both files matched the local reconstruction byte for byte. All 232 source references matched their Git objects. The nine optional profile contracts retain their proposed status.
