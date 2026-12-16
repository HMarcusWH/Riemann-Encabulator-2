# Riemann Encabulator 2.0

**Exact mathematics with independently checkable results.** Compute a rank bound without building the matrix, find a recurrence in a sequence or verify an optimization certificate against the original problem.

[Quick start](#quick-start) · [Choose a solver](#which-recurrence-solver-should-i-use) · [Cookbook](docs/COOKBOOK.md) · [API](docs/API.md) · [Benchmarks](docs/PERFORMANCE.md) · [Release status](#release-status-and-evidence)

| Start here | What you get |
|---|---|
| **[Install 2.0.0-alpha.3](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.3)** | Twelve published Rust crates. The dependency-free `no_std` core uses caller-owned buffers and forbids unsafe Rust. Six arithmetic profiles and five companions have separate manifests. |
| **[Try 2.0.0-alpha.4 from source](docs/GETTING_STARTED.md#install-from-a-local-checkout)** | [Four new Rust APIs](docs/API.md#native-additions-in-alpha4) generate signed Möbius sums, fit exact polynomial ratios, screen stored recurrences and select a filter verification policy. The research worker and Python checks still run separately. |

The engine separates finding an answer from checking it. Each checker has a specific claim, input domain and resource limit. A search can fail to find an answer even when one exists. [How to interpret results](docs/LIMITATIONS.md) · [Arithmetic limits](docs/NUMERICS.md)

## Quick start

The published core works without external Rust dependencies. With rustup and a host linker installed, create a small application.

```sh
rustup toolchain install 1.85.1 --profile minimal
cargo +1.85.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Add this line to the existing `[dependencies]` table in `Cargo.toml`. In Rust, import the library as `riemann_encabulator`.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.3"
```

### Your first exact calculation

Save this as `src/main.rs`. The result is a reduced fraction. The `?` operator propagates a domain or overflow error.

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

Fetch once and keep the lockfile for subsequent offline runs.

```sh
cargo +1.85.1 generate-lockfile
cargo +1.85.1 fetch --locked
cargo +1.85.1 run --offline --locked
```

Initial setup requires network access. Next, try a [matrix certificate](docs/COOKBOOK.md) or find the [right crate and Rust import](docs/API.md#rust-packages-and-entry-points).

## Mathematics that eliminates computation

**What is the lowest possible rank of a signal in a billion dimensions?** Suppose a positive-semidefinite matrix $A$ has trace at most 100. A Hermitian nuisance term $B$ has at most 100 positive eigenvalues. Their sum has trace at least 100 and squared Frobenius norm at most $1/100$.

The minimum rank of $A$ is **999,900**. For this input the trace cap is inactive, so the exact reduction gives

$$
r_{\min}=\left\lceil\frac{100^2}{1/100}\right\rceil-100=999\,900.
$$

A diagonal construction attains the bound. A separating inequality rules out every smaller rank. The archived example uses **266 bytes of proof data**, with a separate goal and checker. The solver works from the aggregate constraints without reading a billion-by-billion matrix.

From the [source checkout](docs/GETTING_STARTED.md#install-from-a-local-checkout), run the Rust decision at the repository root.

```sh
cargo +1.85.1 run --quiet --manifest-path companions/analytic-core/Cargo.toml \
  --target-dir target/analytic-core --release --locked --offline -- \
  hidden-rank 1000000000 100 100 100 1/100
```

The command prints `999900`. The [spectral case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) shows how the separate Python constructor and checker handle the certificate, an altered witness and cases where the trace cap matters.

## Which recurrence solver should I use?

The Encabulator includes Hankel search. If your data satisfy a constant-coefficient recurrence of order at most $d$ from the start, $2d$ clean terms suffice. A fit alone cannot tell you whether the assumption holds.

| Your problem | Start with | What happened in the comparison |
|---|---|---|
| A clean constant-coefficient sequence | Direct Hankel or Berlekamp–Massey | Both verified **200/200**. With proof, Hankel took **584 ms**, BM **619 ms** and the full worker with fallback **1,304 ms** per batch. |
| The ratio changes with the index, as in $n!$ | Sequence search or direct rational interpolation | Both predicted all 48 hidden terms on **100/100** shifted examples. Both scalar solvers fitted every prefix and missed term 33 every time. |
| A minimum law that holds for every starting state | Direct discovery from the transition matrix and output row | Both full-model methods verified **200/200**. Direct discovery took **11.07 ms** and generating an informative trace followed by Hankel took **24.43 ms**, including replay. |
| Too few terms, with a related model and known coefficient positions | Refit on those positions, then check against the model | Both the engine and a conventional solver given those positions verified **250/250** compatible cases. Reuse alone covered **250/500** when the pattern could change. |

For factorials, the relation $a_{n+1}=(n+1)a_n$ works for every nonnegative index. No fixed-order linear recurrence with constant coefficients can express it. The [worked example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/RESEARCH_METHODS.md#try-a-factorial-prefix) explains why and shows both predictions.

On the 100 shifted examples, median fit times were **0.634 ms** for direct rational interpolation, **2.127 ms** for the engine's sequence search, **2.274 ms** for BM and **2.411 ms** for Hankel. Direct interpolation is a good choice when the ratio family is already known. The examples come from four related families. The times describe the measured implementations on a shared Linux host.

[Solver guide and counterexamples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/RECURRENCE_SOLVERS.md) · [Full timing tables](docs/PERFORMANCE.md#recurrence-solvers-on-matched-inputs) · [Reproduce the six comparisons](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/research/recurrence-benchmarks/README.md)

<a id="try-the-engine"></a>
**Using the alpha.4 Rust libraries?** Try `screened_conjecture` when you have stored laws. For a changing ratio, `ratio::discover_ratio` predicted every held-out term on [107 archived inputs](docs/PERFORMANCE.md#native-ratio-replay). The timings above describe the original comparison drivers. A finite fit needs independent evidence before you use it as a theorem.

<a id="choose-a-task"></a>
<a id="documentation"></a>

## Explore the engine

| I want to… | Start here |
|---|---|
| Learn the API through examples | [45 topic guides](docs/README.md#learn-by-task) · [65 cookbook programs](docs/COOKBOOK.md) |
| Check a minimum against a separately supplied goal | [End-to-end proof and rejection example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) |
| Store a law, reload it and test it on a new model | [Three Rust companions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/MATHEMATICAL_COMPANIONS.md) · [Screened research worker](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/RESEARCH_METHODS.md#screened-recurrence-search) |
| Verify a finite filter bound or a million ordered products | [Research methods](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/RESEARCH_METHODS.md) · [Signed arithmetic and rounding](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/RESEARCH_ARITHMETIC.md) |
| See which claims have executable checks or formal proofs | [Capabilities](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/CAPABILITIES.md) · [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/THEOREMS.md) · [Lean evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/LEAN_CHECKS.md) |
| Build, benchmark or contribute | [Integrated build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/INTEGRATED-BUILD.md) · [Performance](docs/PERFORMANCE.md) · [Contributing](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/CONTRIBUTING.md) |

<a id="here-is-what-you-can-do-with-it"></a>
<a id="find-an-exact-answer-with-incomplete-inputs"></a>
<a id="check-a-calculation-from-a-research-paper"></a>
<a id="use-the-right-mathematical-object"></a>
<a id="from-discovery-to-reusable-mathematics"></a>

## Two research cycles

The engine grew out of the [Zeta-23 research programme](https://github.com/HMarcusWH/zeta-23-lean). Researchers extract algorithms from mathematical arguments. The [extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/RESEARCH_EXTRACTION_MAP.md) traces **202 core contract bindings** to their sources, including upstream work. It counts 23 direct specializations, 105 adaptations and 74 supporting operations.

Within a supported family, the engine can also discover a law, check it, retain it and try it on another problem. Each new use needs a fresh check. The [architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/ARCHITECTURE.md) explains what the checker trusts and what the search records.

<a id="mathematical-research-results"></a>

## Selected contributions

- **From incomplete inputs to a unique result.** A constrained calculation gives [one forced answer of 5,952](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs).
- **Rule 14 stability.** Lean checks the quantitative bound $(985/17)r\delta$ and a lower-bound family. The sharp single-period sampling threshold has a separate [written proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/THEOREMS.md#rule-14-stability).
- **Spectral separation.** The [analytical theorem](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/THEOREMS.md#spectral-research) has explicit hypotheses. Local Lean identities and finite checks cover parts of the argument. Full formalization remains open.
- **Generated laws.** The [71-task study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/THEOREMS.md) accepted 31 sequence laws and 19 differential-equation results under supplied models. Two repeated supplied claims. The [novelty review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/NOVELTY.md) separates original proposals from established techniques.

## Scientific evaluation

At a fixed search budget, one observable-search policy verified **1,554/3,456** held-out goals against **1,233/3,456** for its baseline, but verified **10.7% fewer goals per CPU hour**. [Campaign and ablation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/EXACT_UPGRADES.md#decision)

<a id="reuse-a-result-on-an-unseen-system"></a>

In the [original transfer study](docs/PERFORMANCE.md#discovery-versus-replay), method reuse found **34/50** laws at generation ten. Conventional reuse found **47/50** and full Hankel and rational BM each found **50/50**. In the later [1,400-case experiment](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/research/recurrence-benchmarks/learning/README.md), retrained search found **1,286** before fallback and **1,400** with it. These are separate workloads. Verifying supplied laws measures a different operation from discovering them.

<a id="try-the-twelve-crate-candidate"></a>

## Release status and evidence

[2.0.0-alpha.3](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.3) is the published twelve-crate release. **2.0.0-alpha.4 is a source candidate.** Its default verifier retains 28 rules. Portable positive-real filter conclusions require explicit opt-in. The [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/ALPHA4_RELEASE_CHECKLIST.md) covers the exact staged packages, independent qualification, integration replay and publication decision.

From the candidate checkout with Python 3.12 and Rust 1.85.1, validate the package inventory and run the Rust recurrence example.

```sh
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/replay_mathematical_companions.py
```

Look for `Validated 12 release manifests and locks` and `Debug and release passed`. See [release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/RELEASE_STATUS.md) for historical results.

<a id="development-and-research"></a>

### Five earlier proof compositions in Zeta-23

The [provenance record](docs/PROVENANCE.md#five-earlier-proof-compositions-in-zeta-23) preserves the five terminal compositions, hosted kernel checks, external reproduction and limitations. The [independent spectral route](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/8ea586ba5918ff47fc48a3158bf0f0e2e5ba98f8/docs/ZETA23_CASE_STUDY.md) includes 88 exact finite certificates and a separate open unbounded estimate.

<a id="license-and-citation"></a>

**Apache-2.0** · [License](LICENSE) · [Notice](NOTICE) · [Citation](CITATION.cff) · [Changelog](CHANGELOG.md)

Cite the exact source revision and the applicable result or certificate.
