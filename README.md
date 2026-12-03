# Riemann Encabulator

**Exact finite mathematics for Rust.** A small, dependency-free library for checked integer and rational arithmetic, finite linear algebra, polynomial calculations, and verification of supplied mathematical certificates.

**Status** · Unpublished 2.0.0-alpha.1 development snapshot. The exact finite core and its user examples are available for testing while the wider 2.0 contracts and release review proceed.

To construct a portable certificate, start with the [proof runtime and examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-runtime). To replay one offline against your own mathematical goal and policy, use the [standalone Rust verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-verifier). The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) identifies the exact propositions checked by the kernel. The [build status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md) tracks the bounded core, optional mathematical profiles and consumer packages.

- Rust 1.85 minimum; development toolchain pinned to 1.85.1.
- `no_std`, no unsafe Rust, zero external Rust dependencies, no required heap allocation in the core.
- Exact results on success; invalid inputs and unrepresentable intermediate results are rejected.
- No Lean, Python, research runtime, or solver required to consume the library.

## Choose a task

The [end-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) walks through building the core, constructing a proof, checking an independently supplied goal, testing the packaged verifier and reproducing release evidence.

| I want to… | Start here |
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

## Quick start

Install Rust with rustup, a working host linker and Git first. Clone the
[2.0 development repository](https://github.com/HMarcusWH/Riemann-Encabulator-2)
and check out the exact preview commit you want to test. Record its full commit
ID before adding the dependency. From the parent of the library directory:

```sh
rustup toolchain install 1.85.1 --profile minimal
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
git -C Riemann-Encabulator-2 checkout --detach "PREVIEW_COMMIT"
git -C Riemann-Encabulator-2 rev-parse HEAD
cargo +1.85.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Replace `PREVIEW_COMMIT` with the full commit hash of the snapshot.
Add this entry to the generated `[dependencies]` table:

```toml
riemann-encabulator = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.1" }
```

The manifest name contains a hyphen; the Rust import name contains an underscore. Save the following complete program as `src/main.rs`.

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

Generate the consumer lockfile once, then run:

```sh
cargo +1.85.1 generate-lockfile --offline
cargo +1.85.1 run --offline --locked
```

For an existing Rust application, a pinned Git dependency, and troubleshooting, see [Getting started](docs/GETTING_STARTED.md). First acquisition of the repository/toolchain requires network access; builds from the local source can be offline once the toolchain and linker are available. Keep the consumer lockfile.

## Documentation

| Guide | Purpose |
| --- | --- |
| [Documentation home](docs/README.md) | Reading routes and the user guide |
| [Cookbook](docs/COOKBOOK.md) | Complete Rust recipes by problem |
| [API reference](docs/API.md) | Public interface, errors and resource contracts |
| [Mathematical specification](docs/SPEC.md) and [numerics](docs/NUMERICS.md) | Exact domains, representation and behavior |
| [Mathematical foundations](docs/MATHEMATICAL_FOUNDATIONS.md) | Every selected operation's mathematical justification, pinned Lean sources, research papers and fixture IDs |
| [Performance](docs/PERFORMANCE.md) | Fixed benchmark examples and limitations |
| [Provenance](docs/PROVENANCE.md) | Attribution and source history |
| [Limitations](docs/LIMITATIONS.md) | When this library is not appropriate |

## Use the right mathematical object

Legacy rational values have reduced i64 components. The 2.0 finite
core adds an i128 rational profile and an explicit fixed 2,048-bit determinant
for larger exact workloads. Operations can reject unrepresentable
intermediates. New code can allocate its work buffers in the calling application
or supply fixed slices on embedded targets. The finite certificates concern
the exact represented objects and leave the Riemann hypothesis open.

## Release status and evidence

The selected 1.0 mathematics is feature-complete. The immutable [onboarding baseline](https://github.com/HMarcusWH/Riemann-Encabulator/tree/4988a726410124a037d005a7b83b5af9e299c7a8) passed [integrated technical qualification](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/46516158352) (13 jobs). This is historical evidence for that exact revision, not acceptance of another commit. Independent admission and publication remain pending; see the [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator/blob/4988a726410124a037d005a7b83b5af9e299c7a8/docs/RELEASE_CHECKLIST.md) and [independent review procedure](https://github.com/HMarcusWH/Riemann-Encabulator/blob/4988a726410124a037d005a7b83b5af9e299c7a8/docs/INDEPENDENT_REVIEW.md). The latest candidate's identity and results must be checked separately.

## Development and research

The source repository also contains qualification tooling, independent review procedures and the original humorous technical demonstration. See the [repository](https://github.com/HMarcusWH/Riemann-Encabulator-2) for maintainer navigation and [the preserved original demonstration](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/README.md).

The selected mathematical results are useful independently of the scientific admission status of the original RH research. Formal source correspondence, checked Rust execution and independent review are separate evidence.

## License and citation

Apache-2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE), [citation](CITATION.cff), [provenance](docs/PROVENANCE.md) and [changelog](CHANGELOG.md). Cite the exact source revision.
