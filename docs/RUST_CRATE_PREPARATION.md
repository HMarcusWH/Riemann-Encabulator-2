# Rust crate preparation

Prepare all twelve Rust packages at `2.0.0-alpha.15` together. Each uses `CRATE.md` for the registry and `README.md` for the repository. See the [package table](RELEASE_STATUS.md#rust-packages) and [release checklist](ALPHA15_RELEASE_CHECKLIST.md).

| What you want to test | Procedure | Evidence |
| --- | --- | --- |
| Source APIs and examples | [Test all twelve packages](../INTEGRATED-BUILD.md#test-all-twelve-rust-packages) | Cargo tests and doctests from each manifest |
| What a consumer receives | [Audit a clean checkout](#reproduce-the-local-archive-audit) | Twelve archives, two installed commands and an external Rust application on one host |
| Whether the same revision produced matching artifacts | [Review the hosted candidate](#review-a-hosted-candidate) | Reconciled archives and a replay for one run and attempt on Linux and Windows |

These checks require no registry credentials. The [release status](RELEASE_STATUS.md#what-has-been-tested) identifies the tested source and the limits of each result.

## Check what readers receive

The manifest check verifies the exact dependency, package URL, versioned API link and command installs. Staging compares the selected README in each extracted archive with the checkout and runs its example in an isolated application with a single direct dependency. The existing repository examples run separately. These checks cover what Cargo packages. After upload, open the twelve [registry links](RELEASE_STATUS.md#rust-packages) and check the rendered pages too.

Run these checks at the repository root before staging release archives. Add new guides to the Git index first so the link checker sees them.

~~~sh
python3 -B verification/check_markdown_links.py
python3 -B verification/test_markdown_links.py
python3 -B verification/test_docs.py
python3 -B verification/replay_profile_packages.py --check-manifest
~~~

A repository link can work on GitHub and break in a downloaded crate. The [core manifest](../Cargo.toml) ships selected guides alongside the README and changelog. Keep local links within the same package and check their heading anchors. For a checkout-only page such as the [research guide](RESEARCH_METHODS.md), use a full repository URL from packaged pages. Pin a commit when citing a measured result. The [finite-core preview](../.github/workflows/production-preview.yml) and [P24 rehearsal](../.github/workflows/production-rehearsal.yml) also inspect the extracted documentation.

## Package order and dependencies

The [alpha.15 release manifest](../verification/release-packages-alpha15.json) stages the packages in the order below. Each link opens the package's Cargo manifest. The core package is `riemann-encabulator-2`. The remaining names are suffixes after `riemann-encabulator-2-`.

| Package | Direct dependencies within this release |
| --- | --- |
| [Core](../Cargo.toml) | None |
| [integer-lattice](../profiles/integer-lattice/Cargo.toml) | None |
| [arbitrary-precision](../profiles/arbitrary-precision/Cargo.toml) | None |
| [exact-complex](../profiles/exact-complex/Cargo.toml) | Core |
| [finite-combinatorics](../profiles/finite-combinatorics/Cargo.toml) | Core |
| [multivariate](../profiles/multivariate/Cargo.toml) | Core and `integer-lattice` |
| [validated-real](../profiles/validated-real/Cargo.toml) | Core |
| [proof-verifier](../companions/proof-verifier/Cargo.toml) | None |
| [analytic-core](../companions/analytic-core/Cargo.toml) | None |
| [discovery](../companions/discovery/rust/Cargo.toml) | None |
| [theorems](../companions/theorems/Cargo.toml) | None |
| [accumulation](../companions/accumulation/Cargo.toml) | None |

Four profiles depend on the core. Their checkout manifests use local paths and pin each internal dependency to `=2.0.0-alpha.15`. Cargo removes the paths when packaging and retains the exact versions. The offline replay therefore stages the core before those four profiles and `integer-lattice` before `multivariate`.

## Prepare and verify

Only `arbitrary-precision` and `proof-verifier` require third-party crates. Fetch both sets of locked dependencies. Their lockfiles select different versions of `num-integer` and `autocfg`, so the [replay](../verification/replay_profile_packages.py) uses a separate Cargo directory source for the verifier.

The two replay commands exercise different artifacts.

- [Mathematical replay](../verification/replay_mathematical_companions.py) runs the three libraries' own tests, checks 50 supplied laws and their altered controls, and runs an example twice to reload a snapshot. It also checks that a truncated snapshot fails to load.
- [Package replay](../verification/replay_profile_packages.py) builds twelve archives with Cargo 1.100.1, records the commit and checksums, and tests both installed commands. The isolated application imports the six profiles, analytical library and three mathematical companions. It resolves the core through four dependent profiles. Both the application and the installed `analytic-core` command exercise all four analytical operations.

Both replays run the [three-system recurrence example](../verification/mathematical_consumer.rs). The runner checks the source data against the [study checksums](../research/accumulation/bank/BANK.sha256) before generating the consumer. Study data stays outside the crates. The hosted comparison checks the digest of the complete generated source, including the selected cases.

## Reproduce the local archive audit

Start at a clean candidate commit with Git, Python 3.12, rustup and a host linker. Run from the repository root in Bash. On Windows with Git Bash, use `python` if that is the Python 3 command and preserve LF line endings when checking out the source. Skip the installation and fetch steps if both toolchains, the embedded target and the locked dependencies are already available.

~~~sh
set -eu
changes=$(git status --porcelain --untracked-files=all)
if [ -n "$changes" ]; then
  printf 'Start from a clean checkout. Git reports these changes.\n%s\n' "$changes" >&2
  exit 1
fi
work=$(mktemp -d)
commit=$(git rev-parse HEAD)
rustup toolchain install 1.85.0 --profile minimal
rustup toolchain install 1.100.1 --profile minimal --target thumbv7em-none-eabi
cargo +1.100.1 fetch --locked --manifest-path profiles/arbitrary-precision/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path companions/proof-verifier/Cargo.toml
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/replay_mathematical_companions.py
python3 -B verification/replay_profile_packages.py --out "$work/archives"
python3 -B verification/rehearse_alpha2.py --local --artifacts "$work/archives" --commit "$commit" > "$work/audit.json"
printf 'Archive audit for %s saved in %s/audit.json\n' "$commit" "$work"
~~~

The `rehearse_alpha2.py` entry point retains its historical filename. This checkout targets alpha.15 and emits alpha.15-specific reports. The runner expects exactly twelve `.crate` files, `consumer.Cargo.lock`, `footprint.json` and `replay.json` in `$work/archives`. Keep `audit.json` outside that directory. It reports the commit, tree, checksums and dependency order. The consumer uses Rust 1.85.0 in debug and 1.100.1 in release. The embedded target covers the core and all profiles except `arbitrary-precision`.

The local command audits one of the three [supported hosts](../verification/reconcile_profile_packages.py). Its `encabulator-alpha15-local-audit-v1` report grants no publication authority. The hosted [staging workflow](../.github/workflows/profile-packages.yml) requires matching Linux and Windows archives before it creates the reconciliation report. A merge commit requires fresh archives.

## Pin the release guides

Keep cross-package links relative in the source snapshot so readers stay on the selected revision. Check the paths and headings there, then pin the registry links and `GUIDE_REVISION` in [the link checker](../verification/check_markdown_links.py) to that commit. The packaged Markdown must use absolute URLs when a destination is outside its archive. Run the document tests after pinning. They compare the registry destinations with the next links a reader follows in the source snapshot.

## Review a hosted candidate

Use the [staging workflow](../.github/workflows/profile-packages.yml) for the final commit on protected `main`. Record its full commit ID, numeric run ID and attempt. Verify all five jobs on the same attempt, including the manifest check, the Linux and Windows builds, the comparison job and the final validation job. Download the matching `optional-profile-summary-<commit>-<run>-<attempt>` artifact, verify its digest against the run and extract it to a new directory.

From a clean checkout of that same commit, set `summary` to the absolute path of the extracted directory and `run` and `attempt` to the two identifiers. Keep the downloaded files unchanged.

~~~sh
set -eu
commit=$(git rev-parse HEAD)
review=$(mktemp -d)
python3 -B verification/rehearse_alpha2.py \
  --artifacts "$summary" --commit "$commit" --run "$run" --attempt "$attempt" \
  > "$review/replay.json"
cmp "$summary/alpha15-dry-run.json" "$review/replay.json"
~~~

The comparison should succeed silently. The replay reads `profile-package-summary.json`, checks each archive against the checkout and lists all twelve packages in dependency order. A successful dry run reports `"publicationAuthorized": false`. It establishes agreement with the supplied summary. The reviewer must independently authenticate the run and its artifacts.

## Before changing the registry instructions

Take the reconciled archive identities and the staging run ID and attempt into the [alpha.15 checklist](ALPHA15_RELEASE_CHECKLIST.md). It covers protected production qualification, the full research integration replay against that staging attempt, independent review, the owner's decision and checks after upload.

A new commit changes the archive identity even if its Git tree is unchanged. Restage and requalify after a merge. If only the staging attempt changes, repeat the manual research integration against the new attempt.
