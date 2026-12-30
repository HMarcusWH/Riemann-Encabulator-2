# Rust 2.0.0-alpha.13 and MCP 0.11.0

**Release preparation only.** This branch holds evidence outside the candidate. Keep it separate from main. [Draft release notes](release-control/RELEASE_NOTES.md) · [Checklist](docs/ALPHA13_RELEASE_CHECKLIST.md) · [Release manifest](verification/release-packages-alpha13.json)

The candidate is [PR #79](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/79) merged at [8db83659](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/8db836592627b65b2084b1e029b9b1c022356c88). The merge and its second parent share tree `3a2d85bd48ac518824c11dddfaeeaf0b5dc83b25`. Any change to main before publication requires a fresh candidate review.

## Scope for technical qualification

The [scope proposal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466114/attempts/1) matched the checkout across all nine materialized files. The [review inputs](release-control/alpha13-pins.json) bind the proposed verifier, predecessor, selection, source pins and packaging scripts. The production-3 graph and both scope verifier digests match Alpha 12. The bounded core still covers 207 contracts, 5,276 reference cases, 269 controls and 65 recipes.

The [two implementation changes](verification/scope_fragments/bounded-loop-maintenance.json) affect four contracts. Counting odd parameters with `div_ceil` avoids the addition before division. Iterating over matrix prefixes preserves the order of the Schur products and skips the factored block only during the solve. The host checks now require Apple Silicon and enforce Clippy without the two previous allowances.

The scope reconstruction matched all 91 local references and 146 references from two pinned Zeta-23 commits. Its expected scope SHA-256 is `02a3af93741251a8f2f73de0888ca853f97652d575ecc9889547a0bd3dc0e42b`. This digest identifies the proposal. An [owner or independent reviewer](verification/epochs/README.md#hosted-production-qualification-v1) supplies a separate authenticated approval for qualification. Independent E6 review remains pending.

Run the following from this branch with a clean candidate checkout and a Zeta-23 clone containing both pinned commits. Choose a new output directory outside the checkout.

```sh
python3 -BI release-control/prepare_alpha13.py --repo "$CANDIDATE_DIR" \
  --source-repo "HMarcusWH/zeta-23-lean=$ZETA_DIR" --output "$REVIEW_DIR"
```

## Verification

- [Three-host staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466098) must reconcile the full package set and the consumer lock before the staging-bound research run.
- [Installed MCP](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810465930) and [manual MCP checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52811263474) have distinct jobs. The latter includes the 18,795 planned interactions. [Local wheel audit](release-control/local-mcp.json)
- [Solver and SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52810466290) provide the matching external Rust application. The solver and native worker remain private crates.

Publication requires a separate owner decision after staging, qualification and staging-bound research integration. Keep `release_approved` false. Do not reuse the previous release's downloads or checksums.
