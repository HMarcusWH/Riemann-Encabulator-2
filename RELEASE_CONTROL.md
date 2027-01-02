# Alpha 15 and MCP 0.13.0 published

The [protected publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53226121280) released [Riemann Encabulator 2.0.0-alpha.15 and MCP 0.13.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15) from [`516c0ddc`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/516c0ddca8cbd3c64a26b61930420b1e7869f54f). The [public installation check](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53226167455) verified all twelve registry packages and all seven GitHub downloads against the reviewed hashes.

[SHA256SUMS](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.15/SHA256SUMS) · [Published digests and sizes](release-control/published-downloads.json) · [Release authorization](release-control/owner-release.json) · [Technical scope](release-control/scope-authorization.json) · [Checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/516c0ddca8cbd3c64a26b61930420b1e7869f54f/docs/ALPHA15_RELEASE_CHECKLIST.md)

## End-to-end results

The [final review](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53225687358) reconciled all 13 validation workflows on both PR 89 and protected main, plus the four manual MCP jobs. The [full MCP run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53209073728) validated 18,795 observations across seven profiles. The 50 load measurements completed all 3,136 requests including retries. All 532 Linux tests completed. The Windows profile recorded 355 complete tests, one partial test and 176 expected skips. The platform scope covers Linux and Windows.

The [solver run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53208702614) passed the 480-case calculus campaign. For all 372 variants and 108 composition cases the inputs, proof hashes, results and replay costs matched the pre-merge records. The deterministic solver SDK matched all 438 manifest entries. The seven Linux programs matched independent builds in separate directories.

A second download from the public release reproduced all 19 archives and checksum files. Fresh Linux bundle and wheel installations passed the client checks, including independent verification and rejection of a changed recurrence. The projective census reproduced the source result of $B_8(81)=5$. Rebuilding the public source distribution reproduced all 545 wheel files.

## Source and scope

[PR 89](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/89) and the main merge have the same tree `06e485e1fd80f9b9d2a3372e311c1b3082ded65d`. All 14 PR workflows passed, including the [retained CI receipt](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53197365962).

## Technical evidence

The [scope review](release-control/SCOPE_AUTHORIZATION.md) and [input digests](release-control/review-inputs.json) bind this review to PR 89 and the resulting protected merge. A separate local build reproduced both hosted archives for each of the twelve crates and the consumer lock. Replaying the staged package summary reproduced the exact dry run. The [research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53209213704/attempts/1) verified five lanes against [that same staging attempt](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53208702615/attempts/1).

The [technical qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/53209665151/attempts/1) covered 207 contracts, 5,276 reference cases, 269 negative controls and 65 recipes. The independent replay of both host reports reproduced the final report byte for byte. The qualification report retains its blocked mathematical release state. Independent human E6 review remains pending.
