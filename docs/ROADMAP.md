# Roadmap

The successor repository develops Riemann Encabulator 2.0. The published finite core preview is `2.0.0-alpha.1`. The integrated alpha.2 candidate adds analytical certificates and a scalar Rust checker. The historical `1.0.0-rc.1` candidate has its own immutable qualification epoch. [Integrated build](../INTEGRATED-BUILD.md)

## Current release work

The [alpha.2 build](RUST_CRATE_PREPARATION.md) stages nine packages. The [publisher](../.github/workflows/publish-crates.yml) still targets the eight-package alpha.1 release. Before publishing alpha.2, review the publisher against the nine-package manifest, including both CLIs, dependency order, archive identities and a registry-only consumer. Freeze the final source and documentation, then collect new staging and production evidence on that commit.

The bounded-core proposal selects 202 contracts. The six optional Rust profiles and the proof tools have separate package checks. The remaining stable-release work is to authenticate the selected scope independently, qualify the exact candidate from a protected verifier revision, complete E6 review and record the owner's release decision. [Current release status](RELEASE_STATUS.md) · [Production epoch procedure](../verification/epochs/README.md) · [Expansion status](EXPANSION_BUILD_STATUS.md)

## 1.x scope freeze and future research

The separate 1.x repository retains the original bounded scope and its
historical receipts. A correction to a preserved contract requires an
explicitly reviewed successor scope and fresh candidate evidence.

Any future additional operation needs a separately specified mathematical domain, error and resource contract, source correspondence or independent justification, exact references and adversarial controls. Prioritize actual consumer needs, not a larger API for its own sake.

The [1.x exclusion register](DEFERRED_OPERATIONS.md) records that historical package's boundary. The [2.0 limitations](LIMITATIONS.md) describe the successor core. Opt-in companions have their own manifests, resource contracts,
qualification lanes and independent admission decisions.

## History

The original milestone roadmap and all dated evidence remain available in [development history](HISTORY.md). They are not current execution receipts.
