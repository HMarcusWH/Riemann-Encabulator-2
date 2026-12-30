# Alpha 13 technical replay

The current candidate is [d24974c1](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d24974c1dbf8c2d926fb1fb29f3c1a84b1feef5b) from #81, including the Linux and Windows checks from #82. The branch name retains the original SHA for continuity.

- [Candidate inputs](release-control/candidate.json) bind the new commit and tree. The submitted proposal digest is `7ed9a962bcad448b5043dc350cd3ce9bb2f663d614bbe911ad96d663d0dfbf1f`.
- The canonical proposal digest is `ec58b0be236e881214e967d031aa517000b036ebe583767c9c1e27c605eb5490`. The preflight checks the original decision digest, confirms that only JSON key order changed and compares every value to Git before dispatch.
- [Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52837597030) must complete before the independent archive replay and research dispatch. The MCP campaign runs separately.
- [Scope draft](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52837596891) is specific to the new candidate. [Technical authorization](release-control/SCOPE_AUTHORIZATION.md) and [approval inputs](release-control/scope-authorization.json) bind this candidate. The workflow rechecks the proposal against Git before dispatch.
- Publication, tagging and public uploads remain disabled. Independent E6 review remains pending.

## Archived review for 8db83659

See the [original record and files](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/2be411fda5b1c4803889917784ecd177181b03da/RELEASE_CONTROL.md) for historical receipts. Current branch files supersede the relative links below.

# Rust 2.0.0-alpha.13 and MCP 0.11.0

**Release preparation only.** This branch holds evidence outside the candidate. Keep it separate from main. [Draft release notes](release-control/RELEASE_NOTES.md) · [Checklist](docs/ALPHA13_RELEASE_CHECKLIST.md) · [Release manifest](verification/release-packages-alpha13.json)

The candidate is [PR #79](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/79) merged at [8db83659](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/8db836592627b65b2084b1e029b9b1c022356c88). The merge and its second parent share tree `3a2d85bd48ac518824c11dddfaeeaf0b5dc83b25`. Any change to main before publication requires a fresh candidate review.

## Release checks

[Follow the final review](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52813041703). On success, the Actions artifact `alpha13-candidate-52813041703-1` contains the push and manual receipts, verification reports, seven proposed files under `delivery/assets/` and publisher inputs with approval disabled. Check the workflow conclusion before using any output. An incomplete review never supplies publication inputs.

| Check | Evidence |
| --- | --- |
| Technical scope | [Owner decision](release-control/SCOPE_AUTHORIZATION.md) · [Authenticated file identity](release-control/scope-authorization.json) · [Protected run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52812499643/attempts/1) |
| Bounded-core rehearsal | [Three hosts](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466186/attempts/1) · [Rehearsal summary](release-control/p24-rehearsal.json) |
| Crates | [Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466098/attempts/1) · [Linux and Windows comparison](release-control/staging-comparison.json) · [Three-host replay and research dispatch](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52812118575) |
| MCP | [Installed clients](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810465930/attempts/1) · [Manual campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52811263474/attempts/1) · [Local inventory](release-control/local-mcp.json) |
| Companion checks | [Solver and Rust SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466290/attempts/1) · [Proof verifier and Python SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466288/attempts/1) |

## Scope for technical qualification

The [scope proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466114/attempts/1) matched the checkout across all nine materialized files. The [review inputs](release-control/alpha13-pins.json) bind the proposed verifier, predecessor, selection, source pins and packaging scripts. The production-3 graph and both scope verifier digests match Alpha 12. The bounded core still covers 207 contracts, 5,276 reference cases, 269 controls and 65 recipes.

The [two implementation changes](verification/scope_fragments/bounded-loop-maintenance.json) affect four contracts. Counting odd parameters with `div_ceil` avoids the addition before division. Iterating over matrix prefixes preserves the order of the Schur products and skips the factored block only during the solve. The host checks now require Apple Silicon and enforce Clippy without the two previous allowances.

The scope reconstruction matched all 91 local references and 146 references from two pinned Zeta-23 commits. Its expected scope SHA-256 is `02a3af93741251a8f2f73de0888ca853f97652d575ecc9889547a0bd3dc0e42b`. This digest identifies the proposal. The owner authorized [technical qualification](release-control/SCOPE_AUTHORIZATION.md) for this scope only. Independent E6 review remains pending.

Run the following from this branch with a clean candidate checkout and a Zeta-23 clone containing both pinned commits. Choose a new output directory outside the checkout.

```sh
python3 -BI release-control/prepare_alpha13.py --repo "$CANDIDATE_DIR" \
  --source-repo "HMarcusWH/zeta-23-lean=$ZETA_DIR" --output "$REVIEW_DIR"
```

## Local replay

The [MCP inventory](release-control/local-mcp.json) matched all 533 files in the local wheel, installed package and checkout. The solver workflow's separately built wheel had the same payload. The [operation replay](release-control/operation-replay.json) checked all 372 cases for 62 operations with the paired native solver. Its six-moment example reproduced the attainable interval from 122/21 to 215/37. The composition campaign is tracked separately in the solver workflow.

Using the Linux proof-verifier artifact, the installed Python SDK passed 27 unit tests, matched 201 batch requests against one-shot calls and recovered from timeout. Rechecking the 528 test IDs on each of the first two available MCP providers gave 498 complete and 30 skipped on Apple Silicon, and 352 complete, one partial and 175 skipped on Windows. The separate manual campaign must still satisfy its own inventory.

## Review the staged files

The [staging replay](release-control/replay_staging.py) verifies the provider digests and compares three host reports, all crate archives, normalized locks, registry pages and the dry run. Successful reconciliation requests the research replay against that staging attempt. A push-only research preview cannot substitute for this run.

The [final review](release-control/verify_candidate.py) checks the 13 main workflows, manual MCP suite, integration receipt and production reports. The [download builder](release-control/prepare_downloads.py) keeps the GitHub Actions installer ZIP and Linux bundle unchanged, extracts the matching wheel and sdist, checks a separately built solver SDK and prepares the checksum file. The Python proof SDK has a separate verification receipt. Use the same candidate, runs and attempts throughout. A changed attempt requires fresh review.

Publication requires a separate owner decision after staging, qualification and staging-bound research integration. Keep `release_approved` false. Do not reuse the previous release's downloads or checksums.
