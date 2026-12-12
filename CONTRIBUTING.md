# Contributing to Riemann Encabulator 2

The bounded core is a dependency-free `no_std` Rust library with caller-owned storage. The optional arithmetic profiles, proof runtime, offline verifier and Python SDK have their own manifests, dependencies and test commands. Use the [architecture](docs/ARCHITECTURE.md) and [build status](docs/EXPANSION_BUILD_STATUS.md) to find the component you are changing.

## Check the finite core

Use a full Git checkout with its history, Git, rustup, a host linker and Python 3.12. The commands below run from the repository root in Bash. On Windows with Git Bash, use `python` if that is the Python 3 command. Install the toolchain and components before running offline checks.

```sh
rustup toolchain install 1.85.1 --profile minimal --component rustfmt --component clippy
cargo +1.85.1 fmt --all -- --check
cargo +1.85.1 clippy --offline --locked --all-targets -- -D warnings
cargo +1.85.1 test --offline --locked --all-targets
cargo +1.85.1 test --offline --locked --release --all-targets
cargo +1.85.1 test --offline --locked --doc
RUSTDOCFLAGS="-D warnings" cargo +1.85.1 doc --offline --locked --no-deps
```

For the packaged consumer path, run the finite-core preview below on Linux, Windows or macOS. It reads the pinned predecessor from Git history, extracts the Cargo package, builds an external consumer, and checks the cookbook's programs and expected output in debug and release. A successful run writes `target/production-preview.json`. [Hosted preview](.github/workflows/production-preview.yml)

```sh
python3 -B verification/run_production_preview.py
```

## Check the proof tools and documentation

After changing a guide, run the navigation check from the repository root. It checks tracked Markdown paths, anchors, current-repository links and the files available in the packaged guides. Stage newly added files first so they enter the tracked inventory.

```sh
python3 -B verification/check_markdown_links.py
python3 -B verification/test_markdown_links.py
python3 -B verification/test_docs.py
```

For proof runtime guides, use Python 3.12, Bash and Node.js 22 with npm. From the repository root, run these checks before compiling Rust. They pack the local runtime offline, replay each JavaScript domain example from the checkout and an isolated consumer, and check that broken imports and incorrect results fail.

```sh
python3 -B verification/replay_documentation_examples.py --runtime
python3 -B verification/test_documentation_examples.py
```

After building the native verifier and SDK wheel in [step 3 of the end-to-end guide](docs/END_TO_END.md#3-test-the-checkout-and-extracted-packages), include the delivered artifacts in the local build check. This exercises the documented proof and installation commands on Linux.

```sh
python3 -B check_build.py --tests --native-delivery "$work/native"
```

| Change | Check |
| --- | --- |
| Proof rules, planner, canonical goal or SDK | Follow the [end-to-end guide](docs/END_TO_END.md) for checkout, extracted-verifier and installed-wheel replay. Include a valid goal and a deliberately altered goal. |
| Optional Rust profile | Build the [external profile consumer](docs/OPTIONAL_PROFILE_PACKAGES.md) and run the profile's operation and resource controls. |
| Lean evidence or source bindings | Regenerate the [Lean registry](docs/LEAN_CHECKS.md) and run the pinned kernel or source replay for the evidence being changed. |
| Core example or guide | Run the packaged consumer preview above. Preserve the cookbook's recipe ID, marked Rust program and expected stdout together. |
| Release scope or qualification tooling | Follow the [production epoch procedure](verification/epochs/README.md#hosted-production-qualification-v1). The [1.x qualification record](docs/COMPLETE_QUALIFICATION.md) describes the inherited baseline. |

## Change a mathematical contract

State the proposition, input domain, arithmetic and storage limits, and error behavior. Supply independent exact cases and rejection tests. Update the owning scope fragment, source bindings, public API inventory and external probes affected by the change. Preserve frozen historical inputs and their recorded identities. [Scope and qualification](verification/epochs/README.md)

Keep accepted proofs tied to the caller's target, rules and policy. A change to the candidate source or package creates a new revision to qualify. Follow the [release status](docs/RELEASE_STATUS.md) for independent review and the owner's decision.
