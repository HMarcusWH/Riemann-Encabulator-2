# Technical scope authorization for 2.0.0-alpha.7

On 22 December 2026 the repository owner directed this release in the release review conversation: prepare the alpha.7 release branch in the same way as earlier releases and publish alpha.7 to crates.io. This record transcribes that decision for [this scope and verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b5252bfa25621cf441ddd35b95974896a2c1f8a6/RELEASE_CONTROL.md) on the separate release-control branch. The scope keeps the mathematical graph and contract membership of the [scope approved for alpha.6](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9240fd0da764ffa0b43a93f75c5ec103d7a62f2e/release-control/SCOPE_AUTHORIZATION.md).

The approval covers technical qualification of the exact candidate below. Independent review of the source claims, applicability, licensing and E6 remains pending. The owner's direction also covers publication and tagging, which follow only after production qualification and a read-only replay of all three attempts pass.

| Item | Approved identity |
| --- | --- |
| Candidate and verifier on main | [`5709710f768ff01bbba6d7d0d4af772b7ed46526`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/5709710f768ff01bbba6d7d0d4af772b7ed46526) |
| Git tree | `314d26c9dad90b935161dd1e98b535fc1e75be60` |
| Bounded-core predecessor | `f9c3d7afac9c94215509c7768f016b300a28c037` |
| Canonical expected scope SHA-256 | `e740443a30739939e69ea042f28852a53fe6d9a501b22a9cd5795d9e1401a70d` |
| Mathematical graph SHA-256 | `29470caa7d8bc344b9cf5ab267e1cf9dc33e2c98f1fc418fb8f9bf29934709e4` |
| Scope validator SHA-256 | `8a5172d261621dac5e1e72dcb3ef8e3086c667b3c1fbd2fb245d1ede1c279c70` |
| Generator SHA-256 | `9f5be1569af7c0120f028b8ec7a93fa5804931d77ab617ec24c4fbea6957792f` |

[Scope reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094862937/attempts/1) produced [artifact 17560284805](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51094862937/artifacts/17560284805) with ZIP SHA-256 `a26c167809855da0edc25fd95cf6be0f6725b2bc58333008e9996a8cad5b5e65`. Both files matched the local reconstruction byte for byte. All 232 source references matched their Git objects. The nine optional profile contracts retain their proposed status.
