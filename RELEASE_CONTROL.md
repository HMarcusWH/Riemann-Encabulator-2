# Alpha 15 and MCP 0.13.0 release checks

The owner requested a technical prerelease after successful checks. This branch records evidence separately from the [protected candidate](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/516c0ddca8cbd3c64a26b61930420b1e7869f54f) and cannot change the contents of the release.

[PR 89](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/89) and the main merge have the same tree `06e485e1fd80f9b9d2a3372e311c1b3082ded65d`. All 14 PR workflows passed, including the [retained CI receipt](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53197365962).

## Technical evidence

The [scope review](release-control/SCOPE_AUTHORIZATION.md) and [input digests](release-control/review-inputs.json) bind this review to PR 89 and the resulting protected merge. A separate local build reproduced both hosted archives for each of the twelve crates and the consumer lock. Replaying the staged package summary reproduced the exact dry run. The [research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53209213704/attempts/1) verified five lanes against [that same staging attempt](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53208702615/attempts/1).

The [technical qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53209665151/attempts/1) covered 207 contracts, 5,276 reference cases, 269 negative controls and 65 recipes. The independent replay of both host reports reproduced the final report byte for byte. The qualification report retains its blocked mathematical release state. Independent human E6 review remains pending.

The [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/516c0ddca8cbd3c64a26b61930420b1e7869f54f/docs/ALPHA15_RELEASE_CHECKLIST.md) also requires the protected main workflows, [manual MCP run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53209073728/attempts/1), reviewed installations and a publication decision for this technical prerelease.
