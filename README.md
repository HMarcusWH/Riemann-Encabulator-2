# Riemann Encabulator 2.0

**Discover mathematics. Construct proofs. Verify independently. Accumulate knowledge.**

Riemann Encabulator is a mathematical discovery, exact computation and proof verification engine for AI-assisted research. It searches for hidden structure, generates conjectures and constructs proofs that a separate checker can verify.

## Mathematical research results

**How much can two ring lengths tell us about every ring?** The Encabulator recovered a known conservation law for Rule 14, a binary cellular automaton. Each update preserves the number of times a `1` is followed by a `0` around the ring. That observation led to a quantitative stability theorem.

Call a ring **critical** when half its adjacent pairs differ. Take any real function of four consecutive bits and average it around the ring. Suppose one update changes the average by at most $10^{-6}$ on every critical ring of length **20 or 52**. Then the frequency of `10` and the averages on the all-zero and alternating rings predict the average on **any** ring to within **0.000232**. [See the bound and proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/15da4294d2c847f01e7ae54331672c988ec06488/THEOREMS.md#rule-14-stability).

| Mathematical result | Verification and scope |
| --- | --- |
| [Rule 14 stability](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/51a77b4a07f8823d7fd74a91177deeafd22b4f1e/research/accumulation/lean/Improved.lean#L53) | Lean checked the original error bound $1950r\delta$ for window width $r\ge2$ and maximum tested one-step change $\delta$. |
| [Improved bound](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/51a77b4a07f8823d7fd74a91177deeafd22b4f1e/research/accumulation/lean/Optimize.lean#L51) | Lean checked $(985/17)r\delta$ using just two test lengths determined by $r$. |
| [Linear growth is necessary](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/51a77b4a07f8823d7fd74a91177deeafd22b4f1e/research/accumulation/lean/Obstruction.lean#L125) | Lean checked a family showing that even the best affine approximation needs a multiplier that grows at least linearly with width. |
| [Sharp single-period sampling theorem](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/51a77b4a07f8823d7fd74a91177deeafd22b4f1e/research/accumulation/ca/THEOREMS.md#c2-sharp-finite-single-period-sampling-of-arbitrary-local-observables) | Written proof and stress tests. If the mean of a width-$R$ observable is constant on the critical rings of one length $N$, it is affine in the frequency of `10` on every ring, provided $N$ is divisible by four and $N\ge2R$. This threshold is sharp for arbitrary observables of width $R\ge2$. |
| [Finite conservation test](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/15da4294d2c847f01e7ae54331672c988ec06488/THEOREMS.md#single-period-sampling) | Written corollary. For **any** binary cellular automaton of radius $d$, testing every critical word at one multiple of four $N\ge2(r+2d)$ suffices to certify exact conservation at all lengths for a width-$r$ observable. |
| [24 automatically generated integer-trajectory theorems](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/15da4294d2c847f01e7ae54331672c988ec06488/THEOREMS.md#integer-trajectories) | Lean checked each recurrence at every step under the stated model equations. These are part of the 50 results below. |
| [50 verified results across 71 blinded problems](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/15da4294d2c847f01e7ae54331672c988ec06488/THEOREMS.md#generated-laws-and-model-proofs) | Exact model checks established 31 sequence laws and 19 differential-equation results. Two laws repeated supplied claims. |

[**Theorem registry**](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/15da4294d2c847f01e7ae54331672c988ec06488/THEOREMS.md) · [Mathematical proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/51a77b4a07f8823d7fd74a91177deeafd22b4f1e/research/accumulation/ca/THEOREMS.md) · [Lean formalization](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/51a77b4a07f8823d7fd74a91177deeafd22b4f1e/research/accumulation/lean/README.md) · [Axiom audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/51a77b4a07f8823d7fd74a91177deeafd22b4f1e/research/accumulation/lean/checked.log)

**Research status.** The search selected Rules 12 and 14. AI-assisted analysis developed the general proofs. The quantitative bounds and sharp sampling theorem may be original. Historical priority and external peer review remain open. The draft research PRs contain the project’s Lean checks and evidence files. The published Rust crates do not include them.

## From discovery to reusable mathematics

```mermaid
flowchart TD
    A["#22 · Discover hidden structure"] --> B["#23 · Generate conjectures and prove laws"]
    B --> C["#24 · Strengthen and formalize Rule 14 bounds"]
    B --> D["#24 · Test reuse on unseen systems"]
    D --> E["#25 · Integrate recurrence methods in Rust"]
```

[PR #22](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/22) searched for smaller models that preserve an observable. [PR #23](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/23) proposed laws and checked them against the original equations. [PR #24](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/24) improved the stability proof and tested whether a method learned on one system could solve another. [PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25) lets a Rust application save verified laws, recheck them on reload and reuse their structure.

One [transfer chain](#reuse-a-result-on-an-unseen-system) worked across three systems. In the ten-generation experiment, the method-reuse search verified **34/50** unseen recurrences at generation ten. The conventional search verified **47/50**, and full Hankel and rational Berlekamp–Massey each verified **50/50**. The experiment demonstrates a specific case of knowledge transfer. It establishes neither general mathematical superiority nor unrestricted autonomous discovery.

## Try the engine

| Start here | What you get |
| --- | --- |
| [Install from crates.io](#quick-start) | **2.0.0-alpha.1** · [Eight published crates](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.1). Add two fractions and print `5/6`. |
| [Try the twelve-crate candidate](#try-the-twelve-crate-candidate) | **2.0.0-alpha.2** · [PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25) adds three recurrence libraries alongside the analytical checker. Learn a law, save it and check it again on reload. |
| [Audit a result in another language](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) | Construct a proof of an exact minimum in Node.js. Verify it in Rust and Python and watch both reject a changed goal. |

The core Cargo package is `riemann-encabulator-2`. Import it as `riemann_encabulator`. It uses caller-owned buffers, has no dependencies, supports `no_std` and forbids unsafe Rust. The core supports Rust 1.85. The examples use 1.85.1.

## Try the twelve-crate candidate

**What comes after 2, 5, 13, 35, 97, 275?** For the model $y_k=2^k+3^k$, the next value is **793**. The Rust example first learns that one component doubles. Subtracting twice each observation from the next leaves `1, 3, 9, 27, 81`. The remainder triples. Combining those two rules gives $y_{k+2}=5y_{k+1}-6y_k$.

The example saves the doubling rule and checks it on reload. It then proves the combined rule for every step of the supplied model. The six observations alone would allow many possible continuations.

Use Git, rustup, a host linker and Python 3.12. Start in an empty directory. The pinned checkout matters because earlier alpha.2 revisions contain only nine packages.

```sh
rustup toolchain install 1.85.1 --profile minimal
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git checkout --detach 78742b2311392f5046ca0cc94400d14b13d30992
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/replay_mathematical_companions.py
```

Look for `Validated 12 release manifests and locks` and `Debug and release passed`. The replay uses temporary files. To keep your own `laws.bin`, follow the [standalone Rust example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application).

| Optional Rust library | What it does |
| --- | --- |
| [`riemann-encabulator-2-discovery`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/companions/discovery/rust/README.md) | Find the smallest linear representation that preserves a chosen output for every starting state. |
| [`riemann-encabulator-2-theorems`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/companions/theorems/README.md) | Fit a law to samples, then check whether it holds for a particular model and whether a shorter law exists. |
| [`riemann-encabulator-2-accumulation`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/companions/accumulation/README.md) | Save verified laws, recheck them against the source models and reuse their filters or nonzero powers. |

These libraries use the standard library and checked `i128` arithmetic. Your application controls storage. Each new problem requires a fresh check. [Rust imports and limits](docs/API.md#working-with-recurrences) · [Test all twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/INTEGRATED-BUILD.md#test-all-twelve-rust-packages)

## Here is what you can do with it

### Find an exact answer with incomplete inputs

Suppose three measurements constrain four unknowns. You need one number after twelve matrix operations. In the [worked example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs), infinitely many inputs fit the measurements. The proof shows that every one gives **5,952**.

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
| Audit an optimizer's answer | [Constrained quadratic minimum](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) | Rust and Python accept the minimum `−9/2` at `(1, 2)`. Change the claim to `−4` and both reject it. |
| Compute a determinant beyond native capacity | [32 × 32 Hilbert matrix](docs/PERFORMANCE.md#p24-capacity-checks) | The wide calculation returns an exact fraction with numerator 1 and a 1,966-bit denominator. |
| Bound rank when only summaries survive | [Hidden rank from measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/INTEGRATED-BUILD.md#rank-from-measurements-or-from-factors) | A 266-byte certificate proves the smallest feasible rank is 999,900 in dimension one billion using only scalar data. |

### Check a calculation from a research paper

In the [Zeta-23 spectral study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/docs/ZETA23_CASE_STUDY.md), 2,048 rational inequalities reduced to 86 small optimization problems. The Encabulator certified every block and two further cost estimates. The largest row ratio was below **22.351106**. Run `python3 -B verification/replay_zeta23.py` from the checkout with Python 3.12 and Node.js 22 to reproduce all 88 certificates and test a false claim against each. The passage from these finite bounds to spectral positivity uses separate paper arguments.

See the [version comparison](docs/PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs) for measured times and the cases where extra work buys more verified answers.

### Reuse a result on an unseen system

In the [three-system replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/MATHEMATICAL_COMPANIONS.md#replay-the-research-result), a degree-12 filter turns a later problem into a degree-two fit. The solver combines them into a degree-14 law, then uses only its pattern of powers to find fresh coefficients for an unseen system. The checker verifies each result against its original model.

The same replay checks **50 supplied laws** and rejects **50 altered laws**. In the separate ten-generation search study, the method-reuse run found **34 of 50** at generation ten. [Compare the search strategies and the replay](docs/PERFORMANCE.md#discovery-versus-replay).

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
| Find additional domains and their bounds | [Mathematical profiles and build status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/docs/EXPANSION_BUILD_STATUS.md) |
| Identify which claims have been checked in Lean | [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) |
| Determine a finite Fourier gap or the minimum feasible rank | [Rust analytic core and CLI](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/analytic-core) |
| Learn a law from a sequence and check its minimum order | [Rust recurrence APIs](docs/API.md#working-with-recurrences) · [How to interpret the result](docs/LIMITATIONS.md#recurrence-proofs-and-memory) |
| Search for an exact quotient, witness or reusable composition | [Discovery](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/c91525273a62c5541fa90553a212ef8df736f86f/companions/discovery) · [Strategy guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/strategy/GUIDE.md) |
| Replay hidden-rank, spectral or analytical certificates | [Analytical companion](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/discovery/analysis) |

## Quick start

This example uses the **published alpha.1 core**. Start in an empty directory with rustup and a host linker. To use alpha.2, follow the [local checkout instructions](docs/GETTING_STARTED.md#install-from-a-local-checkout).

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
| [Architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/ARCHITECTURE.md) | Which component constructs, checks and records each result |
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

[PR #19](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/19) introduced the analytical checker. [PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25) expands the [candidate manifest](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/verification/release-packages-alpha2.json) to twelve crates.

At [`78742b2`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/78742b2311392f5046ca0cc94400d14b13d30992), the local Linux run passed **544 Rust tests in debug and 544 in release**, including doctests. The archive audit covered all twelve packages, the external Rust application and both installed commands. The [release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/RELEASE_STATUS.md#what-has-been-tested) records the scope and outstanding checks. Publication requires [three-host reconciliation and protected qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/RUST_CRATE_PREPARATION.md#review-a-hosted-candidate) for the final commit.

<details>
<summary>Earlier release evidence and the 1.x package</summary>

The 3 December rehearsal at [`cce95268`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/cce9526816dc9e84fabfca98d345925a9939372e) passed 28 jobs across nine workflows. Its bounded-core proposal covers 202 contracts, 5,271 exact cases and 264 controls. The release rehearsal built the staged Cargo package on Linux, Windows and macOS and compared the archive bytes. Check the commit attached to each run when evaluating another revision. [Scope report](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005642) · [Release rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199)

The earlier `riemann-encabulator 1.0.0-rc.1` is available on crates.io. The new root package has a distinct registry identity, `riemann-encabulator-2`. [1.0.0-rc.1 package](https://crates.io/crates/riemann-encabulator/1.0.0-rc.1) · [1.x publication run](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469)

</details>

## Development and research

Encabulator originated in the [Zeta23 / RHRC research programme](https://github.com/HMarcusWH/zeta-23-lean), which developed mathematical methods for the Riemann Hypothesis. The software extracts reusable finite mathematics from that programme and extends it into constructive computation and portable proof verification. A finite Encabulator certificate does not establish the Riemann Hypothesis. The [independent spectral route](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/docs/ZETA23_CASE_STUDY.md) remains open. The historical record below concerns other proof compositions in the separate research project.

<details>
<summary>Five earlier proof compositions in Zeta-23 and external replay records</summary>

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

</details>

## License and citation

Apache-2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE), [citation](CITATION.cff), [provenance](docs/PROVENANCE.md) and [changelog](CHANGELOG.md). Cite the exact source revision.
