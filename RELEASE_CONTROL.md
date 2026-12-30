# Alpha 13 and MCP 0.11.0 published

[Technical prerelease](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) · [Published checksums](release-control/published-downloads.json) · [Owner decision](release-control/owner-release.json)

The [protected publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52857948288) published twelve crates and tagged `d24974c1dbf8c2d926fb1fb29f3c1a84b1feef5b`. The [download workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52858109002) uploaded seven files and verified their checksums. Its final install step rejected the runner's default Python. The [read-only verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52858657268) downloaded the same seven files, verified their checksums and passed the full Linux bundle and Python wheel installation checks on Python 3.12.

Independent E6 review remains pending. macOS was untested. The historical qualification records below retain their original scope. The later owner decision authorized the technical prerelease.

## Earlier technical replay

The current candidate is [d24974c1](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d24974c1dbf8c2d926fb1fb29f3c1a84b1feef5b) from #81, including the Linux and Windows checks from #82. The branch name retains the original SHA for continuity.

- [Candidate inputs](release-control/candidate.json) bind the new commit and tree. The submitted proposal digest is `7ed9a962bcad448b5043dc350cd3ce9bb2f663d614bbe911ad96d663d0dfbf1f`.
- The canonical proposal digest is `ec58b0be236e881214e967d031aa517000b036ebe583767c9c1e27c605eb5490`. The preflight checks the original decision digest, confirms that only JSON key order changed and compares every value to Git before dispatch.
- [Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52837597030) must complete before the independent archive replay and research dispatch. The MCP campaign runs separately.
- [Scope draft](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52837596891) is specific to the new candidate. [Technical authorization](release-control/SCOPE_AUTHORIZATION.md) and [approval inputs](release-control/scope-authorization.json) bind this candidate. The workflow rechecks the proposal against Git before dispatch.
- Publication, tagging and public uploads were disabled during qualification. Independent E6 review remains pending.

## Review the new attempts

These links identify the requested runs. Check each conclusion and artifact before relying on it.

- [MCP campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52838848759/attempts/1)
- [Protected qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52840108575/attempts/1)
- [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52840216914/attempts/1) using staging attempt 1
- [Independent package replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52838037855) and [scope verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52839589319)

## Archived review for 8db83659

The [previous record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/2be411fda5b1c4803889917784ecd177181b03da/RELEASE_CONTROL.md) and its downloads, operation counts, staging comparison, local MCP results and P24 reports apply only to the old revision. The prior download preparation and candidate verification scripts still refer to historical inputs. Do not use them to publish this candidate.
