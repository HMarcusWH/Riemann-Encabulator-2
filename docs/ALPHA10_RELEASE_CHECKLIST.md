# Release Rust 2.0.0-alpha.10 and MCP 0.8.0

The [published prerelease](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.10) uses [`ad6b7a45`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee). See the [release record](RELEASE_STATUS.md#alpha10-release-evidence) for the staging, qualification, integration and publication runs. [Alpha.9](ALPHA9_RELEASE_CHECKLIST.md) has its own approvals and archive hashes.

## What changes

The [manifest](../verification/release-packages-alpha10.json) pins twelve Cargo packages. The [core proposal](../verification/scope_fragments/solver-bounded-core.json) adds four graded-complex contracts to the 202 in the predecessor. The [solver](SOLVER.md) is a private Rust dependency. The full MCP distribution includes its executable and the matching worker. The Python proof SDK, Node runtime and research sources have separate installation paths.

## Freeze the reader experience

1. Try the [first calculation](../README.md#try-a-result-in-one-command), the [local Rust example](GETTING_STARTED.md#install-from-a-local-checkout) and the [shared-witness example](GETTING_STARTED.md#check-a-composed-answer). Check the negative case in the [composition guide](SOLVER_COMPOSITION.md#one-witness-for-two-panels). A checked obstruction answers a decision question even when a positive objective remains unmet.
2. Check each GitHub README and the separate `CRATE.md` page selected by Cargo. The [registry checks](../verification/test_docs.py) require exact versions, imports, example commands and a pinned snapshot that already contains the matching guides. Freeze the guides before staging. Keep [original runs](../verification/measurements/pr64/README.md) at the measured revisions.
3. From a clean checkout with full history, run the [build checks](../INTEGRATED-BUILD.md) and [documentation checks](../CONTRIBUTING.md#check-the-proof-tools-and-documentation). Check the release manifest, Markdown links, proof receipts and offline rejection tests. [Rehearse all twelve archives](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) and inspect the packaged guides.

## Verify the MCP distribution

Run the [expanded qualification panel](../verification/measurements/workflows/README.md) against the staged wheel. Check the original and swapped pairs, the computational example for each subject, and the two installed journey scripts. Require the candidate and the working rollback installation to live in different directories. Save both manifests. Record unavailable runners and incomplete model experiments separately. Never infer approval from a successful rehearsal.

Build the sdist and wheel with `python -m build`. Follow the [MCP workflow](../.github/workflows/mcp.yml) to test the installed wheel and the [full installation](../companions/mcp/README.md#install-from-source). Run the installed client tests, rebuild the Linux bundle and install again outside the checkout. Compare the two installations with `install.py doctor --diff`. Confirm that all 156 full-profile examples pass and that the solver and composition profiles expose eight and ten tools respectively.

Install the wheel with base dependencies only. Set `BASE_PYTHON` to that environment’s Python interpreter and run the [independent MCP replay](../verification/measurements/pr64/README.md#reproduce) from the matching repository root.

```sh
"$BASE_PYTHON" -IB verification/measurements/pr64/closure.py --mcp
```

Expect 48 matching receipts over stdio, including the 22 obstructions. Each of the two runs uses the same 24 problem templates. Separate [Lean workflows](LEAN_CHECKS.md) cover specified propositions. The regression count does not count Lean theorems.

## Review a single protected main revision

Record `git rev-parse HEAD 'HEAD^{tree}'` on protected `main`. Retain the successful run IDs, attempt numbers, commits, provider digests and reviewed reports. Rebuild evidence for a new candidate after any edit or merge.

| Check | Evidence to compare |
| --- | --- |
| [Package staging](../.github/workflows/profile-packages.yml) | Linux, Windows and Intel macOS agree on package bytes, lockfiles, order and commit. Review all twelve archives, the [host summaries](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate) and `alpha10-dry-run.json`. |
| [Production qualification](../.github/workflows/production-qualification.yml) | Check the [new epoch](../verification/epochs/production-selection.json) against predecessor `d8aec001`. Compare the nine proposal files and 236 source references. Obtain independent authorization for the exact tree and scope before dispatch. Compare the [hosted verifier evidence](../verification/epochs/README.md#hosted-production-qualification-v1), recheck and staged core hash in `production-final.json`. |
| [Research integration](../.github/workflows/research-integration.yml) | Dispatch manually with the exact `candidate`, `staging_run` and `staging_attempt`. Compare the tree, all twelve archives, cases, refusals and policy bindings in `integration.json`. A new staging attempt requires a new integration run. |
| [MCP](../.github/workflows/mcp.yml) | Verify the wheel, source, installer ZIP and Linux x86-64 bundle ZIP from the same commit, including the bundle revision, inner hashes and fresh installation. |

## Publication and download checks

Report [independent review](END_TO_END.md#4-determine-what-qualifies-for-release) separately. Record the owner's decision on the exact candidate and three completed attempts before running the [manual publisher](../.github/workflows/publish-crates.yml). Supply each run ID and attempt number and set `release_approved` only after that decision. Technical scope approval covers qualification alone.

Verify crates.io downloads against the reviewed hashes, both installed commands, a registry-only consumer, docs.rs and the `v2.0.0-alpha.10` tag. Attach the four reviewed MCP downloads to the GitHub prerelease and recheck their public bytes. Update release records and live download links after verification. The Rust publisher leaves npm and PyPI untouched.
