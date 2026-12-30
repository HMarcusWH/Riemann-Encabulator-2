# Technical qualification of 2.0.0-alpha.12

On 30 December 2026 the repository owner directed shipment of the merge of [PR #77](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/77). This record applies that instruction to the merged tree only. The release agent performed the comparisons below. The owner did not separately attest to these digests.

The [protected main proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642437127/attempts/1) matches the nine files in the clean candidate. Reconstruction from the alpha.10 predecessor and comparison with the [previously reviewed production-3 scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/490fd6e53abedf55276d7ab29ea78db040a16de6/release-control/SCOPE_AUTHORIZATION.md) found identical contract membership, graph, source pins, verifier and generator. Both the selection file and release scope differ from alpha.11 only in the candidate version. The tree and input hashes are new.

| Item | Exact identity |
| --- | --- |
| Merged candidate and trusted verifier | `9f10857a158088fe0bf6ec92f1fdf58dbdb9749c` |
| Tree shared by the merge and PR head | `607fd89a741feb6d2c576e540e3da3b396fd8574` |
| Production-3 predecessor | `ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee` |
| Reconstructed expected scope SHA-256 | `2bb6fe67829d1c099a2844be6f045c66b3bc1e717546cb8a391ede6f7c1acfca` |
| Mathematical graph SHA-256 | `9a5ed0db576c5204c596cb92fc6c1f302bec23fc3e9cbd976173220cc0c8a94e` |
| verification/production_scope.py | `8a5172d261621dac5e1e72dcb3ef8e3086c667b3c1fbd2fb245d1ede1c279c70` |
| verification/generate_scope.py | `9f5be1569af7c0120f028b8ec7a93fa5804931d77ab617ec24c4fbea6957792f` |

The [review pins](alpha12-pins.json) and [reproduction script](prepare_alpha12.py) bind 207 contracts, 5,276 reference cases, 269 controls and 65 recipes. All 91 local references and 146 Zeta-23 references matched Git blobs. Independent E6 review remains pending. Scope qualification alone grants no permission to publish.
