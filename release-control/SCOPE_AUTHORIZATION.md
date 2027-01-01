# Technical qualification of Alpha 14

The owner requested the technical prerelease conditional on green checks. This decision applies to qualification of the [protected candidate](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/0d59ed87895fb329713e264f4d50cfa929e2a611) with tree `7cd4dc295933332635fdd459163e9eebe3398ff7` and the verifier at that same revision. The [reviewed proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53096444883) uses predecessor `ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee`. A change in the candidate requires fresh evidence.

| Reviewed input | SHA-256 |
| --- | --- |
| Canonical expected scope | `9b43bcdb176aed012fd535ab42864908e5f554189b4e9faefa1f2246c4659e7a` |
| Contract graph | `9a5ed0db576c5204c596cb92fc6c1f302bec23fc3e9cbd976173220cc0c8a94e` |
| Hosted proposal archive | `647ee081968a3e6d8a27be248abb10b7bfd27f6b1e49b8f98ab397d07cbe514d` |

Independent reconstructions from the PR and protected main agree on the scope. The 146 external and 91 local source references, 207 contracts, graph, membership and trusted scope verifiers match the previous release. The version, source tree, selected input hashes and generated release registry have changed. The [pinned review inputs](alpha14-pins.json) and [reproduction script](prepare_alpha14.py) allow another checkout to verify these identities.

This decision permits the protected technical run only. Independent E6 review remains pending. Publication requires all release checks and the separate staging, qualification and research receipts.
