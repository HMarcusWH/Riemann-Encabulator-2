# Contributing to Riemann Encabulator 2

The bounded core is a dependency-free `no_std` Rust library with caller-owned storage. The optional arithmetic profiles, proof runtime, offline verifier and Python SDK have their own manifests, dependencies and test commands. Use the [architecture](docs/ARCHITECTURE.md) and [build status](docs/EXPANSION_BUILD_STATUS.md) to find the component you are changing.

## Check the finite core

Use a full Git checkout with its history, Git, rustup, a host linker and Python 3.12. The commands below run from the repository root in Bash. On Windows with Git Bash, use `python` if that is the Python 3 command. Install the toolchain and components before running offline checks.

```sh
rustup toolchain install 1.100.1 --profile minimal --component rustfmt --component clippy
cargo +1.100.1 fmt --all -- --check
cargo +1.100.1 clippy --offline --locked --all-targets -- -D warnings \
  -A clippy::manual_div_ceil -A clippy::needless_range_loop
cargo +1.100.1 test --offline --locked --all-targets
cargo +1.100.1 test --offline --locked --release --all-targets
cargo +1.100.1 test --offline --locked --doc
RUSTDOCFLAGS="-D warnings" cargo +1.100.1 doc --offline --locked --no-deps
```

The two allowed lints match the [hosted preview](.github/workflows/production-preview.yml). They cover older loops whose reviewed source is kept unchanged.

After editing public documentation comments in any package, build its Rustdoc from that package's manifest. This catches links that would be broken on docs.rs. The staged profile workflow checks public Rustdoc for every manifest on Linux. Use code spans for private helpers mentioned in public documentation. The [profile source verifier](verification/profile_reference_source.py) reads historical snapshots at their recorded commits. The [evidence tests](verification/test_evidence.py) also compare selected source files with HEAD. When those bytes change, even for Rustdoc, commit the source first. Refresh the applicable code snapshot in a follow-up commit, preserving its contracts and fixtures. Retain the source commit in the merge history.

```sh
RUSTDOCFLAGS="-D warnings" cargo +1.100.1 doc --offline --locked --no-deps \
  --manifest-path profiles/arbitrary-precision/Cargo.toml
```

For the packaged consumer path, run the finite-core preview below on Linux, Windows or macOS. It reads the pinned predecessor from Git history, extracts the Cargo package, builds an external consumer, and checks the cookbook's programs and expected output in debug and release. A successful run writes `target/production-preview.json`. [Hosted preview](.github/workflows/production-preview.yml)

```sh
python3 -B verification/run_production_preview.py
```

## Check the proof tools and documentation

After changing a guide, run the navigation and package checks from the repository root. They check tracked Markdown paths, anchors, current-repository links and the files available in the packaged guides. Stage new paths first so they enter the tracked inventory. When you add, remove, rename or retitle a document, regenerate the [complete document index](docs/DOCUMENT_INDEX.md) with `python3 -B verification/document_index.py --write`. Include the updated index in your change. The two README pages link directly to the index. Each listed file must be reachable in one more click.

```sh
python3 -B verification/preview_preflight.py "$(git rev-parse HEAD)" core
python3 -B verification/document_index.py
python3 -B verification/check_markdown_links.py
python3 -B verification/test_markdown_links.py
python3 -B verification/test_docs.py
```

Before changing a guide, check the [theorem map](verification/theorem_map.json). Link to pinned mathematical sources from the index and keep their bytes intact. Each Rust package uses `CRATE.md` for crates.io. Update the install pin, package link, API link and example before staging a new version. [Check the packaged pages](docs/RUST_CRATE_PREPARATION.md#check-what-readers-receive).

Use relative links inside a package. For cross-package links to updated guides, first commit the guides, then link to that revision and update `GUIDE_REVISION` in [the navigation check](verification/check_markdown_links.py). This keeps a release's instructions available before merge and after later versions ship. Keep historical experiment references on their measured revisions.

Every Markdown page should be reachable from the [README](README.md). Link new guides from their subject index, such as [design decisions](docs/adr/README.md), [study protocols](research/PROTOCOLS.md) or [verification](verification/README.md). The navigation check follows relative links and GitHub links to `main`. Keep evidence for a specific historical run pinned to its original revision.

The core preview and P24 rehearsal check links against the proposed core package before running host jobs. Use relative links within the archive. For a checkout-only page, link to the public GitHub source and verify the target at the selected revision. Keep the published dependency and the source example separate. The package replay runs the ten standalone Rust examples from the unpacked profile and mathematical companion READMEs.

When changing a recurrence solver, keep the same input information and success criterion on both sides of each [comparison](docs/RECURRENCE_SOLVERS.md). Run the [record audit](research/recurrence-benchmarks/README.md#check-the-records-locally) before updating any numbers. Record fresh timings separately from historical inputs and explain every change to a mathematical outcome.

For the [benchmarks](docs/PERFORMANCE.md), run `python3 -B verification/test_alpha2_measurements.py` for the historical samples and README example, then `python3 -B verification/test_integration.py` to recalculate the paired summaries, including the [alpha.4 release comparison](verification/measurements/alpha4/README.md#rust-release-comparison). Keep inputs, checkout IDs, host, toolchain and paired samples with the [comparison](docs/PERFORMANCE.md#repeat-the-measurements). Use the same probe flags on both sides and separate timing from changes in what the solver can prove.

For the [post-merge benchmarks](verification/measurements/2026-12-27/README.md), run `python3 -IB verification/test_measured_main.py`. The combined command `python3 -B verification/run_benchmarks.py --p24-trials 5` uses the active compiler for both parts. Record new comparisons in their own dated directory. Preserve the earlier reports so readers can identify changes of toolchain, host and baseline.

For proof runtime guides, use Python 3.12, Bash and Node.js 22 with npm. From the repository root, run these checks before compiling Rust. They pack the local runtime offline, replay each JavaScript domain example from the checkout and an isolated consumer, and check that broken imports and incorrect results fail.

```sh
python3 -B verification/replay_documentation_examples.py --runtime
python3 -B verification/test_documentation_examples.py
```

To replay the core build and both path dependencies, use the Rust toolchain above and a full checkout. The command reads the core files from Git archives of `HEAD` and the [December 3 rehearsal](docs/END_TO_END.md#appendix-reproduce-the-december-3-rehearsal).

```sh
python3 -B verification/replay_documentation_examples.py --core
```

For the Linux package check, start at [step 2 of the end-to-end guide](docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) in a clean checkout. That step creates `$work`, fetches the verifier dependencies and generates the proof and both targets. Run the first command block in step 3 to build the staged verifier and wheel. In the same Bash session, exercise the documented proof and installation commands against that delivery.

```sh
: "${work:?Run steps 2 and 3 of the end-to-end guide first}"
python3 -B check_build.py --tests --native-delivery "$work/native"
```

| Change | Check |
| --- | --- |
| Proof rules, planner, canonical goal or SDK | Follow the [end-to-end guide](docs/END_TO_END.md) for checkout, extracted-verifier and installed-wheel replay. Include a valid goal and a deliberately altered goal. |
| WebAssembly verifier | Run `python3 -B verification/replay_documentation_examples.py --wasi` to exercise the verifier README and [compare the native and WASI receipts](docs/END_TO_END.md#replay-the-same-proof-through-wasi). |
| Analytical companion | Run the [integrated build](INTEGRATED-BUILD.md#run-the-build) and check a [finite negative decision](docs/END_TO_END.md#check-an-analytical-result). |
| Research example | Run `python3 -B verification/replay_zeta23.py` with Node.js 22 and Python 3.12 to replay the [Zeta-23 case study](docs/ZETA23_CASE_STUDY.md). Check both the intended and altered goals. Identify the mathematical steps supplied by the researcher. |
| Optional Rust profile | Build the [external profile consumer](docs/OPTIONAL_PROFILE_PACKAGES.md) and run the profile's operation and resource controls. |
| Lean evidence or source bindings | Regenerate the [Lean registry](docs/LEAN_CHECKS.md) and run the pinned kernel or source replay for the evidence being changed. |
| Core example or guide | Run the packaged consumer preview above. Preserve the cookbook's recipe ID, marked Rust program and expected stdout together. |
| Release scope or qualification tooling | Follow the [production epoch procedure](verification/epochs/README.md#hosted-production-qualification-v1). The [1.x qualification record](docs/COMPLETE_QUALIFICATION.md) describes the inherited baseline. |

## Check candidate packages

For changes to the twelve-package manifest, packaged guides, staging workflow or publisher, run these offline checks first. The publisher tests use simulated runs and archives.

```sh
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/replay_mathematical_companions.py
python3 -B verification/test_workflow_paths.py
python3 -B verification/test_reconcile_profile_packages.py
python3 -B verification/test_rehearse_alpha2.py
python3 -B verification/test_publish_crates.py
```

From a clean checkout of the proposed commit, [audit all twelve archives locally](docs/RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit). A change to a shipped guide can change archive checksums. Repeat [hosted staging](docs/RUST_CRATE_PREPARATION.md#review-a-hosted-candidate) for the final merged commit. Publication is a separate owner decision.

## Check verification regressions

Use a full Git checkout and Node.js 22 for these Python suites. The graph, frozen-evidence and historical final-join tests isolate the exact inherited commit and tree. The production-scope tests exercise the current additive selection. Keeping those inputs separate preserves the legacy validators' original source pins and package policy.

```sh
python3 -B -m unittest discover -s verification -p 'test_*.py'
```

Ordinary discovery generates temporary proof-v1 fixtures. The existing receipt replay also accepts an explicit fixture directory through `python3 -B verification/test_check_proof_v1.py <directory>`; that mode uses the supplied bundle. Missing historical commits or a failed fixture generator must fail the tests. Fetch the repository's full history before retrying a shallow checkout.

## Change a mathematical contract

State the proposition, input domain, arithmetic and storage limits, and error behavior. Supply independent exact cases and rejection tests. Update the owning scope fragment, source bindings, public API inventory and external probes affected by the change. Preserve frozen historical inputs and their recorded identities. [Scope and qualification](verification/epochs/README.md)

Keep accepted proofs tied to the caller's target, rules and policy. A change to the candidate source or package creates a new revision to qualify. Follow the [release status](docs/RELEASE_STATUS.md) for independent review and the owner's decision.
