# Technical qualification of Alpha 15

The owner requested the technical prerelease conditional on green checks. This decision applies to qualification of the [protected candidate](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/516c0ddca8cbd3c64a26b61930420b1e7869f54f) with tree `06e485e1fd80f9b9d2a3372e311c1b3082ded65d` and the verifier at that same revision. The [reviewed proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53208702620) uses predecessor `ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee`. A change in the candidate requires fresh evidence.

| Reviewed input | SHA-256 |
| --- | --- |
| Canonical expected scope | `c9efda38c55aa8cfa6fcda01f958392f85c8e6a237e3d818a77de4189a0f302e` |
| Contract graph | `4528aee70098b2cf0802e66ef2702f0419ea318f4bea00f409ca85427a686416` |
| Hosted proposal archive | `f21ab39c15d6a2393e246020177ebb748287df49b8eaaca36838d31c885de6c9` |

[PR 89](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/89), the protected merge and the independently rebuilt proposal agree. The hosted proposal and all nine registries matched byte for byte. The review verified the source bytes for 91 local references and 146 pinned external references.

Compared with Alpha 14 the selection retains 207 contracts. Five corrections to the summaries of P23B, X05 and X08 agree with the declared errata. The 23 automated checks now refer to the current production qualification procedures, including host reconciliation on Linux and Windows. The seven human review checks and the release gates are unchanged. The review covered the change to the trusted production scope verifier and retained the digest of the scope generator. See the [46 pinned review inputs and two verifier hashes](alpha15-pins.json) and the [reproduction script](prepare_alpha15.py).

The owner’s release request authorizes this technical qualification. Independent human E6 review remains pending. Publication requires a separate decision after verification of the full MCP run, protected branch checks, staged packages, production qualification and research integration.
