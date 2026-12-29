# Technical scope authorization for 2.0.0-alpha.11

On 29 December 2026 the repository owner selected “Merge #68 and approve technical qualification for this exact tree and scope” for [18d3db46](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/18d3db46ee43344db7f84a2e929b39a275c14287). This decision applied only if the resulting main commit retained the exact identities below. The [main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254791/attempts/1) and the [PR proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52429311830/attempts/1) match. Independent local reconstruction on both commits produced identical canonical expectations and source records.

| Item | Approved identity |
|---|---|
| Candidate and verifier on main | `33286cb36dc2f90e27dacb76e0f907ab80747d94` |
| Git tree | `c62c3a30247f20aa191a14a5df2fab054f6a47f9` |
| Production-3 predecessor | `ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee` |
| Expected scope SHA-256 | `7e5818284aa015c5ffae481520a331ee43ebcc986eb5533a36c624a00c3deccb` |
| Mathematical graph SHA-256 | `9a5ed0db576c5204c596cb92fc6c1f302bec23fc3e9cbd976173220cc0c8a94e` |
| verification/production_scope.py | `8a5172d261621dac5e1e72dcb3ef8e3086c667b3c1fbd2fb245d1ede1c279c70` |
| verification/generate_scope.py | `9f5be1569af7c0120f028b8ec7a93fa5804931d77ab617ec24c4fbea6957792f` |

This decision covers technical qualification only. Publication and tagging require the owner’s decision after the three successful workflow attempts. Independent E6 remains pending.
