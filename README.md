# Riemann Encabulator 2.0

Riemann Encabulator computes with exact finite mathematical objects and checks certificates for claims about them. The core is a dependency-free Rust library for arithmetic, linear algebra, polynomial calculations and finite witnesses. The optional profiles and proof tools support larger arithmetic, additional domains and independently replayable proofs.

**Version `2.0.0-alpha.1` is available from source.** The three-host release rehearsal passed for the pinned revision below. Stable release still requires independently authenticated scope approval, protected-verifier qualification, independent review and the owner's decision. [2.0 release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md)

To **run an exact calculation**, use the quick start below. To **construct and verify a proof**, follow the worked example from an independent goal through native Rust and Python replay. It includes a deliberately wrong goal that both checkers reject. [End-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md)

The core supports Rust 1.85 and uses 1.85.1 for development. It is `no_std`, forbids unsafe Rust and works with caller-owned buffers. Exact arithmetic reports invalid inputs and unrepresentable intermediate results through its return types. A Rust compiler and host linker suffice to use the core.

## Choose a task

| Task | Start here |
| --- | --- |
| Calculate with fractions or exact bounds | [Arithmetic and intervals](docs/guide/01-arithmetic-and-intervals.md) |
| Work with matrices and quadratic forms | [Matrices](docs/guide/02-matrices.md) |
| Compute weighted Gram forms or finite energies | [Gram and energy](docs/guide/03-gram-and-energy.md) |
| Verify a supplied positivity certificate or witness | [Certificates](docs/guide/04-certificates.md) |
| Interpolate, differentiate or check a polynomial | [Polynomials and coordinates](docs/guide/05-polynomials-and-basis.md) |
| Assemble blocks or check a Schur identity | [Blocks and Schur complements](docs/guide/06-blocks-and-schur.md) |
| Evaluate a static finite binary tree | [Finite trees](docs/guide/07-finite-trees.md) |
| Enforce centered moments or recover repeated-node jets | [Moments and jets](docs/guide/09-moments-and-jets.md) |
| Solve exact systems and verify nullspaces | [Linear systems](docs/guide/10-linear-systems.md) |
| Construct a canonical response and Schur witness | [Canonical Schur operations](docs/guide/11-canonical-schur.md) |
| Understand errors, memory and embedded use | [Errors and resources](docs/guide/08-errors-and-resources.md) |
| Construct a portable proof for a finite problem | [Node proof runtime and examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-runtime) |
| Replay a certificate against a caller-supplied goal | [Offline Rust verifier and WASI](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-verifier) · [Python SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/python-sdk) |
| Find additional domains and their bounds | [Mathematical profiles and build status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md) |
| Identify which claims have been checked in Lean | [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) |

## Quick start

Install Git, rustup and a working host linker. Run these commands from the directory in which you want to create two sibling folders. The example pins the 2.0 revision that passed the three-host rehearsal on 3 December 2026. [Tested revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/cce9526816dc9e84fabfca98d345925a9939372e) · [Rehearsal results](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199)

```sh
rustup toolchain install 1.85.1 --profile minimal
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
git -C Riemann-Encabulator-2 checkout --detach cce9526816dc9e84fabfca98d345925a9939372e
git -C Riemann-Encabulator-2 rev-parse HEAD
cargo +1.85.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Confirm that the printed commit matches the pin. Add this entry to the existing `[dependencies]` table in `encabulator-demo/Cargo.toml`.

```toml
riemann-encabulator = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.1" }
```

The manifest uses a hyphen in the package name. Rust imports use an underscore. Save the following program as `src/main.rs` in the consumer project.

### Your first exact calculation

Add two rational numbers without floating-point rounding.

<!-- recipe: first-calculation -->
```rust
use riemann_encabulator::{rational::Rational, Error};

fn main() -> Result<(), Error> {
    let a = Rational::new(1, 2)?;
    let b = Rational::new(1, 3)?;
    let sum = a.checked_add(b)?;
    assert_eq!(sum, Rational::new(5, 6)?);
    println!("{sum}");
    Ok(())
}
```

Expected output:

```text
5/6
```

Generate the consumer lockfile once, then run the program.

```sh
cargo +1.85.1 generate-lockfile --offline
cargo +1.85.1 run --offline --locked
```

The initial clone and toolchain installation require network access. The local-path build can then run offline. Keep the consumer lockfile. [Existing Rust applications, Git dependencies and troubleshooting](docs/GETTING_STARTED.md)

## Documentation

| Guide | Purpose |
| --- | --- |
| [Documentation home](docs/README.md) | Reading routes and the user guide |
| [Cookbook](docs/COOKBOOK.md) | Complete Rust recipes by problem |
| [API reference](docs/API.md) | Generate the full 2.0 Rust API and look up inherited contracts |
| [Mathematical specification](docs/SPEC.md) and [numerics](docs/NUMERICS.md) | Exact domains, representation and behavior |
| [Mathematical foundations](docs/MATHEMATICAL_FOUNDATIONS.md) | Original 1.x contract-to-source index and navigation to the current Lean evidence registry |
| [Performance](docs/PERFORMANCE.md) | Fixed benchmark examples and limitations |
| [Provenance](docs/PROVENANCE.md) | Attribution and source history |
| [Limitations](docs/LIMITATIONS.md) | Supported inputs, arithmetic bounds and claim scope |

## Use the right mathematical object

Legacy rational values have reduced i64 components. The 2.0 finite
core adds an i128 rational profile and an explicit fixed 2,048-bit determinant
for larger exact workloads. Operations can reject unrepresentable
intermediates. New code can allocate its work buffers in the calling application
or supply fixed slices on embedded targets. The finite certificates concern
the exact represented objects; this software does not itself establish the
Riemann Hypothesis. The underlying research programme's proof status is
documented separately below.

## Release status and evidence

The pinned 2.0 revision passed 28 jobs across nine workflows. Its bounded-core proposal covers 202 contracts, 5,271 exact cases and 264 controls. The release rehearsal built the staged Cargo package on Linux, Windows and macOS and compared the archive bytes. Check the commit attached to each run when evaluating another revision. [Scope report](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005642) · [Release rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199)

The earlier `riemann-encabulator 1.0.0-rc.1` is available on crates.io. The instructions above select this repository's 2.0 development line by Git revision. [1.0.0-rc.1 package](https://crates.io/crates/riemann-encabulator/1.0.0-rc.1) · [1.x publication run](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469)

## Development and research

Encabulator originated in the [Zeta23 / RHRC research programme](https://github.com/HMarcusWH/zeta-23-lean), which developed mathematical methods for the Riemann Hypothesis. The software extracts reusable finite mathematics from that programme and extends it into constructive computation and portable proof verification.

**Research status:** The separate research repository contains a formal proof of Mathlib's exact `RiemannHypothesis` proposition. The [compact/Perron terminal](https://github.com/HMarcusWH/zeta-23-lean/blob/75c200a9c90f96c5b67e468afd1d8a3afeda4188/Zeta23/RHReference/CompactEnergyAdapter.lean) combines the programme's native spectral construction with credited arithmetic from Levent Alpöge's work with Claude and Anthropic. At revision `75c200a9`, the proof passed stock Lean, fresh independent stock replay and the separate Nanoda checker. See the [verification workflow](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728) and [pinned reproduction instructions](https://github.com/HMarcusWH/zeta-23-lean/blob/75c200a9c90f96c5b67e468afd1d8a3afeda4188/verification/opica-strict-step4/README.md#reproduction). Independent human mathematical review and formal project admission remain pending. Other terminal routes have their own qualification records and may share arithmetic or source dependencies.

This research evidence is distinct from the scope of Encabulator's finite certificates, software qualification and implementation soundness. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) distinguishes a source citation from a kernel-checked instance or a soundness proof. The project also preserves the [original demonstration](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/README.md).

## License and citation

Apache-2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE), [citation](CITATION.cff), [provenance](docs/PROVENANCE.md) and [changelog](CHANGELOG.md). Cite the exact source revision.
