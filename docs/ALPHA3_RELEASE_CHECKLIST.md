# Alpha.3 release checklist

This checklist applies to the twelve `2.0.0-alpha.3` packages in the [release manifest](../verification/release-packages-alpha3.json). Use the final merged `main` commit for release evidence. Alpha.2 remains the [published release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.2). Use the [release status](RELEASE_STATUS.md) for recorded results and the [crate preparation guide](RUST_CRATE_PREPARATION.md) for the commands behind each check.

## Identify the candidate and evidence

| Record | Required identity and result |
| --- | --- |
| Candidate | Full commit and tree IDs from the final protected `main`, after all code and documentation changes. The publisher requires its own workflow revision to equal that commit. |
| Source checks | Passing [component tests](../INTEGRATED-BUILD.md) and [documentation checks](../CONTRIBUTING.md#check-the-proof-tools-and-documentation) for the selected revision. Test results from earlier checkpoints retain their original scope. |
| Twelve-package staging | One successful [staging workflow](../.github/workflows/profile-packages.yml) run and attempt for this commit. Its Linux, Windows and Intel macOS jobs must reconcile the twelve archives and the external consumer. |
| Archive review | Authenticated provider metadata and the matching summary artifact. Replay the [hosted candidate audit](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate) against the checkout and compare its output with the retained dry-run report. Preserve each archive's size and SHA-256. |
| Bounded-core qualification | One successful [production qualification](../.github/workflows/production-qualification.yml) run and attempt, identifying this candidate and the independently approved scope. Follow the [trusted-verifier and external-approval procedure](../verification/epochs/README.md#hosted-production-qualification-v1). |
| Independent evidence review (E6) | Attributable independent review dispositions for the selected scope and evidence, as required by the [production qualification procedure](../verification/epochs/README.md#hosted-production-qualification-v1). A successful hosted run still retains its blocked admission state until these dispositions and the owner's decision are recorded. |
| Owner decision | Explicit authorization to publish all twelve crates after reviewing this candidate and both recorded workflow attempts. Passing tests or merging a PR does not supply that decision. |

The staging and qualification reports cover different checks. The [publisher gate](../verification/publish_crates.py) authenticates both runs, checks their selected attempts and candidate identities, replays the staged archives, and matches the qualified core archive with the staged one. It does not itself supply the independent E6 dispositions. The authored checklist is not an approval or a qualification receipt.

## Publish the reviewed packages

The manual [Publish twelve Rust crates workflow](../.github/workflows/publish-crates.yml) accepts these inputs:

| Input | Value to retain in the release record |
| --- | --- |
| `candidate` | The full protected `main` commit ID reviewed above |
| `staging_run`, `staging_attempt` | The reviewed successful staging run and its exact attempt |
| `qualification_run`, `qualification_attempt` | The reviewed successful production qualification run and its exact attempt |
| `release_approved` | `true` only after the owner's publication decision |

The workflow publishes in manifest dependency order. For an already uploaded version, it requires the registry checksum to match the reviewed archive. It then tests a fresh registry consumer, installs both commands, checks all twelve docs.rs pages, and creates the matching tag and GitHub prerelease. A failed or partial run needs review of its actual results before any retry; the existing version's bytes must still match.

## Update the installation guides after publication

Keep the alpha.2 registry examples and alpha.3 source-candidate labels until the publication and post-upload checks succeed. Then update the README, source and profile guides, companion READMEs and [release status](RELEASE_STATUS.md) together, citing the successful run and checksums. The Python SDK and private Node runtime have independent versions and distribution paths.

The [historical 1.x checklist](RELEASE_CHECKLIST.md) preserves its own candidate and decision state. It is not the checklist for this release. Mathematical priority, external peer review and the scope of each formal proof remain separate from package publication; the [theorem registry](../THEOREMS.md) records those distinctions.
