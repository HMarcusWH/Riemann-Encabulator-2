# Riemann Encabulator 2.0

Riemann Encabulator computes with exact finite mathematical objects. Add fractions, solve a rational system or check a witness for a matrix inequality. For portable results, construct a certificate and have a second program check it against the goal you supplied.

| What you need | Where to start | What to expect |
| --- | --- | --- |
| A Rust application using crates.io | [Quick start](#quick-start) | The [published 2.0.0-alpha.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.1) core prints `5/6`. Six profiles and a proof verifier are also available. |
| The integrated 2.0.0-alpha.2 candidate | [Install from source](docs/GETTING_STARTED.md#install-from-a-local-checkout) · [Integrated build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) | The twelve Rust packages include an analytical checker and three libraries for discovering, proving and reusing recurrences. |
| An independently checked result | [End-to-end walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) | Construct a proof of an exact minimum, verify it in Rust and Python, then see the checkers reject a changed goal. |

The core Cargo package is `riemann-encabulator-2`. Import it as `riemann_encabulator`. It supports Rust 1.85, uses caller-owned buffers, has no dependencies, runs under `no_std` and forbids unsafe Rust. The examples use Rust 1.85.1. A Rust compiler and host linker suffice for the core.

## Here is what you can do with it

**Find an exact answer even if you cannot recover the input.** Suppose three measurements constrain four unknowns. You need one number after twelve matrix operations. In the [worked example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs), infinitely many inputs fit the measurements. The proof shows that every one gives **5,952**.

Try it from the alpha.2 repository root in Bash with Python 3.12. A fresh directory keeps the proof separate from the question.

```sh
d=companions/discovery
goal="$d/examples/observable-word.json"
out=$(mktemp -d)
python3 -B "$d/strategy_cli.py" "$goal" --policy quotient-auto \
  --max-work 300 --max-bits 4096 --write-evidence "$out/proof.json"
python3 -B "$d/strategy_check.py" "$goal" "$out/proof.json"
```

Look for `verified` in the first report and `accepted` in the second. Both give `{"kind": "forced", "value": "5952"}`. The search used 274 work units. Checking the proof used another 438 under a separate budget. With the default search policy and the same 300-unit limit, the question stays open.

| If you need to… | Try this example | What you can check |
| --- | --- | --- |
| Reuse a mathematical result | [Learn a recurrence in Rust](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md) | Use a degree-12 recurrence to find a degree-14 law, then reuse its pattern of powers on a third problem. |
| Audit an optimizer's answer | [Constrained quadratic minimum](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) | Rust and Python accept the minimum `−9/2` at `(1, 2)`. Change the claim to `−4` and both reject it. |
| Compute a determinant beyond native capacity | [32 × 32 Hilbert matrix](docs/PERFORMANCE.md#p24-capacity-checks) | The wide calculation returns an exact fraction with numerator 1 and a 1,966-bit denominator. |
| Bound rank when only summaries survive | [Hidden rank from measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md#rank-from-measurements-or-from-factors) | A 266-byte certificate proves the smallest feasible rank is 999,900 in dimension one billion using only scalar data. |

**Check a calculation from a research paper.** In the [Zeta-23 spectral study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md), 2,048 rational inequalities reduced to 86 small optimization problems. The Encabulator certified every block and two further cost estimates. The largest row ratio was below **22.351106**. Run `python3 -B verification/replay_zeta23.py` from the checkout with Python 3.12 and Node.js 22 to reproduce all 88 certificates and test a false claim against each. The passage from these finite bounds to spectral positivity uses separate paper arguments.

See the [version comparison](docs/PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs) for measured times and the cases where extra work buys more verified answers.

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
| Determine a finite Fourier gap or the minimum feasible rank | [Rust analytic core and CLI](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/analytic-core) |
| Search for an exact quotient, witness or reusable composition | [Discovery](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/discovery) · [Strategy guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/strategy/GUIDE.md) |
| Replay hidden-rank, spectral or analytical certificates | [Analytical companion](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/discovery/analysis) |

## Quick start

To use the published alpha.1 release, create an edition-2021 application with a host linker and rustup installed. The source installation instructions cover the alpha.2 candidate. [Install from a local checkout](docs/GETTING_STARTED.md#install-from-a-local-checkout)

```sh
rustup toolchain install 1.85.1 --profile minimal
cargo +1.85.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Add the following entry to the existing `[dependencies]` table of the application's `Cargo.toml`, then save the example below as `src/main.rs`. The package exports the Rust library `riemann_encabulator`.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.1"
```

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

Generate the consumer lockfile, fetch the exact release, then run the program.

```sh
cargo +1.85.1 generate-lockfile
cargo +1.85.1 fetch --locked
cargo +1.85.1 run --offline --locked
```

The initial registry lookup, fetch and toolchain installation require network access. Keep the consumer lockfile for subsequent offline runs. [Source installation and using both generations](docs/GETTING_STARTED.md)

## Documentation

| Guide | Purpose |
| --- | --- |
| [Documentation home](docs/README.md) | Task guides and how to interpret a verified result |
| [Architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) | Which component constructs, checks and records each result |
| [Cookbook](docs/COOKBOOK.md) | Complete Rust recipes by problem |
| [API reference](docs/API.md) | Find package names, Rust imports, entry points and local API documentation |
| [Mathematical specification](docs/SPEC.md) and [numerics](docs/NUMERICS.md) | Exact domains, representation and behavior |
| [Mathematical foundations](docs/MATHEMATICAL_FOUNDATIONS.md) | Worked examples, assumptions and sources for the inherited contracts |
| [Performance](docs/PERFORMANCE.md) | Reproduce benchmarks and distinguish work counts from elapsed time |
| [Provenance](docs/PROVENANCE.md) | Attribution and source history |
| [Limitations](docs/LIMITATIONS.md) | Supported inputs, arithmetic bounds and claim scope |

## Use the right mathematical object

Legacy rational values have reduced i64 components. The 2.0 finite
core adds an i128 rational profile and an explicit fixed 2,048-bit determinant
for larger exact workloads. Operations can reject unrepresentable
intermediates. New code can allocate its work buffers in the calling application
or supply fixed slices on embedded targets.

For example, the [finite Fourier decision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/COMB.md) applies to an explicitly supported grid. A successful check leaves any proposed extension to a continuous function open. Similarly, a conditional proof records which assumptions the conclusion still needs. See [limitations](docs/LIMITATIONS.md) before applying a result outside its stated domain.

## Release status and evidence

[PR #19](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/19) integrated the analytical candidate into `main`. To review a build, start with the [release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) and [twelve-package replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RUST_CRATE_PREPARATION.md). Match the commit on the archive to the commit in the verification report.

The 3 December rehearsal at [`cce95268`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/cce9526816dc9e84fabfca98d345925a9939372e) passed 28 jobs across nine workflows. Its bounded-core proposal covers 202 contracts, 5,271 exact cases and 264 controls. The release rehearsal built the staged Cargo package on Linux, Windows and macOS and compared the archive bytes. Check the commit attached to each run when evaluating another revision. [Scope report](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005642) · [Release rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199)

The earlier `riemann-encabulator 1.0.0-rc.1` is available on crates.io. The new root package has a distinct registry identity, `riemann-encabulator-2`. [1.0.0-rc.1 package](https://crates.io/crates/riemann-encabulator/1.0.0-rc.1) · [1.x publication run](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469)

## Development and research

Encabulator originated in the [Zeta23 / RHRC research programme](https://github.com/HMarcusWH/zeta-23-lean), which developed mathematical methods for the Riemann Hypothesis. The software extracts reusable finite mathematics from that programme and extends it into constructive computation and portable proof verification. A finite Encabulator certificate does not establish the Riemann Hypothesis. The [independent spectral route](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md) remains open. The historical record below concerns other proof compositions in the separate research project.

### Five earlier proof compositions in Zeta-23

As of 3 December 2026, the separate research programme has five terminal proof compositions whose conclusion is Mathlib's exact `RiemannHypothesis` proposition. At the pinned revisions below, each passed stock Lean and separate Nanoda verification, including fresh independent stock replay. The three hosted qualification workflows passed all 25 jobs (counting shared workflows only once). Two compositions have additionally been reproduced externally on a separate machine and account.

| Proof composition | Exact Lean terminal (pinned source) | Hosted qualification | Dual-kernel log | Review packet |
| --- | --- | --- | --- | --- |
| P1 — Compact/Perron | [`riemannHypothesis_compact_literal_ramp_candidate`](https://github.com/HMarcusWH/zeta-23-lean/blob/75c200a9c90f96c5b67e468afd1d8a3afeda4188/Zeta23/RHReference/CompactEnergyAdapter.lean) (`75c200a`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728/job/140664677837) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728/artifacts/15236109332) |
| F2 — Compact spectral | [`riemannHypothesis_compact_windows`](https://github.com/HMarcusWH/zeta-23-lean/blob/699ae49d3838f555eeb4f687d1e083fa3cd5208c/Zeta23/RHReference/CompactWindowAdapter.lean) (`699ae49`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/job/141050981340) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/artifacts/15293082779) |
| F3 — Compact displacement | [`riemannHypothesis_compact_displacement`](https://github.com/HMarcusWH/zeta-23-lean/blob/699ae49d3838f555eeb4f687d1e083fa3cd5208c/Zeta23/RHReference/CompactDisplacementAdapter.lean) (`699ae49`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/job/141050981297) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/artifacts/15293082779) |
| P2 — Native spectral | [`riemannHypothesis_native_direct_windows`](https://github.com/HMarcusWH/zeta-23-lean/blob/4af99494c5c7d40c04aefe7dc41e4f2b0c0a05af/Zeta23/RHReference/NativeDirectWindowAdapter.lean) (`4af9949`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557727543) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/artifacts/15504387118) |
| P3 — Native displacement | [`riemannHypothesis_native_direct_displacement`](https://github.com/HMarcusWH/zeta-23-lean/blob/4af99494c5c7d40c04aefe7dc41e4f2b0c0a05af/Zeta23/RHReference/NativeDirectDisplacementAdapter.lean) (`4af9949`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557727694) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/artifacts/15503403338) |

All five terminal theorems are in the namespace `Zeta23.RHReference`. The compact/Perron route combines the programme's native spectral construction with credited arithmetic from Levent Alpöge's work with Claude and Anthropic. F2 and F3 use the compact/Perron window supplier with different terminal consumers; P2 and P3 share a native literal-window supplier and use the spectral and displacement consumers respectively. The routes share mathematical dependencies and credited arithmetic; five checked compositions do not establish five mathematically independent proofs.

Fresh stock-kernel reproduction logs: [P1](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728/job/140585794162), [F2 and F3](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/job/141050981312), [P2](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557727615), [P3](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557728153). See also the [pinned P1 reproduction instructions](https://github.com/HMarcusWH/zeta-23-lean/blob/75c200a9c90f96c5b67e468afd1d8a3afeda4188/verification/opica-strict-step4/README.md#reproduction).

#### External independent reproduction (F2 and F3)

Michael Bueltmann, working with Claude, independently reproduced the compact spectral and compact displacement verification procedure on 29–30 November 2026 on a separate machine and account. The external run checked research commit [`e8626e4`](https://github.com/HMarcusWH/zeta-23-lean/commit/e8626e4f5545951d74d32d2efa1f8032b25b5b74), not the earlier hosted F2/F3 revision. Both exact Mathlib RH challenge statements were accepted by Lean and Nanoda under the permitted axioms `propext`, `Classical.choice` and `Quot.sound`. All phases exited successfully; the aggregate reported `COMPACT_WINDOW_FORMAL_VALIDATION_PASS`.

- [Independent reproduction release](https://github.com/bueltmmj/zeta-23-lean/releases/tag/v1.0-compact-window-reproduction)
- [Full external reproduction report, methodology and limitations](https://github.com/bueltmmj/zeta-23-lean/blob/v1.0-compact-window-reproduction/independent-reproduction/README.md)
- [External aggregate review packet](https://github.com/bueltmmj/zeta-23-lean/blob/v1.0-compact-window-reproduction/independent-reproduction/aggregate/REVIEW_PACKET.json)
- [External receipts and checker logs](https://github.com/bueltmmj/zeta-23-lean/tree/v1.0-compact-window-reproduction/independent-reproduction/receipts) · [SHA-256 inventory](https://github.com/bueltmmj/zeta-23-lean/blob/v1.0-compact-window-reproduction/independent-reproduction/SHA256SUMS)

This is independent reproduction of machine checking, not independent mathematical derivation or human peer review. Independent human mathematical review and formal project admission remain pending. The published external receipts omit ten large dependency-edge files for size, so the complete aggregate check cannot be rerun from those retained receipt files alone; the external report records that the check passed on the complete directories.

This research evidence is distinct from the scope of Encabulator's finite certificates, software qualification and implementation soundness. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) distinguishes a source citation from a kernel-checked instance or a soundness proof. The project also preserves the [original demonstration](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/README.md).

## License and citation

Apache-2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE), [citation](CITATION.cff), [provenance](docs/PROVENANCE.md) and [changelog](CHANGELOG.md). Cite the exact source revision.
