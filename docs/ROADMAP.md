# Roadmap

The successor repository develops Riemann Encabulator 2.0. The published `2.0.0-alpha.3` release contains the core, analytical checker, profiles, proof verifier and [three mathematical libraries](MATHEMATICAL_COMPANIONS.md). The alpha.4 candidate adds [research methods](RESEARCH_METHODS.md). The historical `1.0.0-rc.1` candidate has its own immutable qualification epoch. [Integrated build](../INTEGRATED-BUILD.md)

## Current release work

The [alpha.4 build](RUST_CRATE_PREPARATION.md) stages twelve packages. Review the [manual publisher](../.github/workflows/publish-crates.yml) against the [manifest](../verification/release-packages-alpha4.json), including both CLIs, dependency order, archive identities and the registry-only consumer. Freeze the source and documentation, then collect new three-host staging, full integration and protected production evidence for the final `main` commit. Publication requires a separate release decision.

The bounded-core proposal selects 202 contracts. The six optional Rust profiles, two standalone tools and three mathematical libraries have separate package checks. A stable release also requires independent evidence review (E6) and a recorded decision from the owner. [Current release status](RELEASE_STATUS.md) · [Production epoch procedure](../verification/epochs/README.md) · [Expansion status](EXPANSION_BUILD_STATUS.md)

## 1.x scope freeze and future research

The separate 1.x repository retains the original bounded scope and its
historical receipts. A correction to a preserved contract requires an
explicitly reviewed successor scope and fresh candidate evidence.

Any future additional operation needs a separately specified mathematical domain, error and resource contract, source correspondence or independent justification, exact references and adversarial controls. Prioritize actual consumer needs, not a larger API for its own sake.

The [1.x exclusion register](DEFERRED_OPERATIONS.md) records that historical package's boundary. The [2.0 limitations](LIMITATIONS.md) describe the successor core. Opt-in companions have their own manifests, resource contracts,
qualification lanes and independent admission decisions.

## History

The original milestone roadmap and all dated evidence remain available in [development history](HISTORY.md). They are not current execution receipts.
