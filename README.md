# Riemann Encabulator 2.0

Compute exact results, discover recurrence laws and check mathematical certificates. [**2.0.0-alpha.6 registry page**](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.6) · [Core crate README](CRATE.md) · [Release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/RELEASE_STATUS.md)

| Start here | What you can do | Measurements |
| --- | --- | --- |
| [Connect an AI client over MCP](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) | Run 121 tools across the core, six profiles, discovery, proofs, Lean and research. The Python base covers 42. | [Run a checked example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#try-a-mathematical-workflow) |
| [Use Rust](#quick-start) | Install the libraries you need or run either command. Start with a [rank calculation](#minimum-rank-in-a-billion-dimensions) or [exact fractions](#your-first-exact-calculation). | [Rust benchmarks](docs/PERFORMANCE.md#rust-benchmarks) |
| [Replay six research kits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/README.md) | Try a Rule 90 intersection, a graph counterexample or an exact rank threshold. Use the current source checkout. | [Proofs and limits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#research-kits) |
| [Run the repository](#what-the-repository-adds) | Search for witnesses, test counterexamples and replay experiments with the original inputs. | [Research benchmarks](docs/PERFORMANCE.md#research-benchmarks) |

[Documentation](docs/README.md) · [Research applications](#research-applications) · [Choose a crate](docs/API.md#rust-packages-and-entry-points) · [Choose a solver](#which-recurrence-solver-should-i-use) · [Capabilities](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md) · [Release evidence](#release-status-and-evidence)

<a id="mathematics-that-eliminates-computation"></a>

## Minimum rank in a billion dimensions

A positive semidefinite signal matrix has trace at most 100. A Hermitian disturbance has at most 100 positive eigenvalues. Their sum has trace at least 100 and squared Frobenius norm at most `1/100`. How small can the signal's rank be?

Check the [release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.6) for package checksums or reproduce the [source build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#1-check-out-the-candidate-and-build-the-core). With [Rust 1.85.1 installed](docs/GETTING_STARTED.md#prerequisites), install and run the command.

```sh
cargo +1.85.1 install --locked --version "=2.0.0-alpha.6" riemann-encabulator-2-analytic-core
analytic-core hidden-rank 1000000000 100 100 100 1/100
```

The command prints `999900`. The minimum rank is **999,900**. The command takes five numbers. It never reads a billion-by-billion matrix. A diagonal construction attains the bound, and an inequality rules out smaller ranks. The [repository walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) checks a separate 266-byte proof against the original goal and rejects an altered witness.

## What the Rust crates do

| Install | Use it for |
| --- | --- |
| [Core](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.6) | Exact fractions, matrices, polynomials, finite trees and certificates. The `no_std` core uses caller-owned buffers, has no external dependencies and forbids unsafe code. |
| [Six arithmetic profiles](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/OPTIONAL_PROFILE_PACKAGES.md) | Integer lattices, Gaussian rationals, combinatorics, multivariate polynomials and validated real intervals support `no_std`. Arbitrary precision uses heap storage and explicit budgets. |
| [Two libraries with commands](docs/GETTING_STARTED.md#install-a-command) | `analytic-core` checks Fourier and rank constraints. `encabulator-proof-verifier` checks a supplied proof against your goal and policy. |
| [Three recurrence libraries](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/MATHEMATICAL_COMPANIONS.md) | Discover a law from a model, verify minimality, save it and check it again on a different model. |

[Four native APIs in alpha.6](docs/API.md#native-research-apis-in-alpha6) bring signed Möbius sums, polynomial-ratio forecasts, stored-law screening and an opt-in filter policy to existing crates. All four run directly in Rust.

## Quick start

The core has no external Rust dependencies. With rustup and a host linker installed, create a small application.

```sh
rustup toolchain install 1.85.1 --profile minimal
cargo +1.85.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Add this line to the existing `[dependencies]` table in `Cargo.toml`. In Rust, import the library as `riemann_encabulator`.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.6"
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

## Rust performance

On 200 structured systems, both Rust methods verified a minimum law valid for **every starting state**. Direct elimination took **11.07 ms** and generating an informative trace followed by Hankel took **24.43 ms**. These totals sum per-system medians, including replay. Python prepared the matrices.

The [alpha.4 release comparison](docs/PERFORMANCE.md#published-source-versus-alpha3) found little change versus alpha.3 across 19 existing core workloads (+0.12% time) and 29 profile workloads (−0.04%). A separate [correctness replay](docs/PERFORMANCE.md#native-ratio-replay) matched **5,136/5,136** withheld terms on 107 sequences.

<a id="try-the-engine"></a>

## What the repository adds

A checkout supplies Python searches, Rust workers, a Node proof planner, WASI replay, datasets and selected Lean proofs. See [Research applications](#research-applications) for the studies and their evidence. Each workflow lists its own tools. Building at the repository root builds the Rust core alone.

For the [research kits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/README.md), use a checkout containing `research/kits/`. Run `python3 -IB research/kits/replay.py --stdlib` with Python 3.12 to check four studies or follow the [full replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#replay-the-research-kits) to include both stability studies. These experiments were added after the release tag used below.

Try a **filter optimum** with Git and Python 3.12 in a fresh directory.

```sh
git clone --branch v2.0.0-alpha.6 https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
python3 -B companions/discovery/strategy_cli.py qa/integration/filter/tie.json --policy research --write-evidence tie.proof.json
python3 -B companions/discovery/strategy_check.py qa/integration/filter/tie.json tie.proof.json
```

Look for `verified` and then `accepted` with value **1**. Keep the proof and [change the input](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/RESEARCH_METHODS.md#check-the-wrong-problem) to see the checker reject it. In the [63-case arithmetic panel](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/RESEARCH_METHODS.md#replay-intervals-independently), 40 optima are exact. The other 23 have strict bounds.

## Run as an MCP server

For the **full engine** on Linux or WSL2, use Python 3.12 with pip, venv and a C linker. From a current [main checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main), run one command.

```sh
python3 -I companions/mcp/install.py --full
```

Look for **121 tools listed. 121 self-tests passed.** Append `--codex` to register automatically with Codex CLI, or [connect your client](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#connect-a-client) using a snippet from `.mcp-local`. Ask the client to call `engine_status`, then `core_replay` with `{"contract_id":"all"}` to run the mapped tests for all 202 core contracts.

To check a full installation through the generated client configuration, run `python3 -IB companions/mcp/tests/full_client.py --dest .mcp-local` from the checkout root. It tests a change of observation that raises a recurrence from order three to four and checks both laws with Lean.

The [installation guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) includes one command without a checkout, a prebuilt Linux bundle, and a lighter Python installation for Windows, macOS and Linux. The alpha.6 Rust tag predates MCP. Use the current source for the service.

## Which recurrence solver should I use?

| Your input and goal | Start with | What the comparison showed |
| --- | --- | --- |
| Enough clean terms for a constant-coefficient law | Hankel or Berlekamp–Massey | Each verified 200/200. With proof, batch times were 584 ms and 619 ms. Screened search with fallback took 1,304 ms. |
| A ratio that varies with the index | Rational interpolation for a known family, or sequence search | Both forecast all 48 hidden terms on 100/100 cases. Scalar Hankel and BM matched the prefixes and missed the first unseen term in every case. |
| A law for every starting state | Direct discovery using the matrix and output row | One trace hid a mode in half the examples. Both full-model methods passed all 200. |

[Inputs, times and controls](docs/PERFORMANCE.md#recurrence-solvers-on-matched-inputs) · [Solver guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/RECURRENCE_SOLVERS.md) · [Reproduce the studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/README.md)

<a id="choose-a-task"></a>
<a id="documentation"></a>
<a id="here-is-what-you-can-do-with-it"></a>
<a id="find-an-exact-answer-with-incomplete-inputs"></a>
<a id="check-a-calculation-from-a-research-paper"></a>
<a id="use-the-right-mathematical-object"></a>
<a id="from-discovery-to-reusable-mathematics"></a>
<a id="two-research-cycles"></a>
<a id="mathematical-research-results"></a>
<a id="selected-contributions"></a>
<a id="scientific-evaluation"></a>
<a id="reuse-a-result-on-an-unseen-system"></a>

## Explore the engine

| Goal | Next steps |
| --- | --- |
| Learn the API | [45 topic guides](docs/README.md#learn-by-task) · [65 runnable programs](docs/COOKBOOK.md) · [Arithmetic limits](docs/NUMERICS.md) |
| Follow a proof | [Construction and rejection](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) · [Rule 14 stability](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#rule-14-stability) |
| Reproduce research or evaluate a claim | [Research applications](#research-applications) |

## Research applications

The Riemann Encabulator supports exact computation, mathematical discovery, proof construction and certificate verification. The studies below include work maintained here and campaigns published in separate repositories.

### Research within this repository

| Research area | Description |
| --- | --- |
| [Mathematical results and proof registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md) | Find the hypotheses and proof status of results in spectral analysis, cellular dynamics, recurrence discovery, stability, exact constants, representation reduction and method transfer. |
| [Six research kits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/README.md) | Replay witnesses and counterexamples for recurrence laws, cellular automata, graph constructions, spectral rank and finite stability. |
| [Original research studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/README.md#read-the-original-studies) | Inspect the experiments, controls and computational evidence for structure discovery, generated laws and method accumulation. |
| [Spectral rank case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) | Follow a spectral theorem from its statement to an executable decision procedure with independently checkable certificates. |
| [Zeta-23 case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md) | The original Riemann Hypothesis research programme used 88 portable certificates for 2,048 rational inequalities and two finite Fourier estimates. The unbounded estimate remains open. |
| [Recurrence discovery benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/README.md) | Compare minimal laws, incomplete observations, structural sparsity and transfer between models under controlled conditions. |
| [Research methods](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_METHODS.md) | Reproduce exact filter optimization, ordered products, screened recurrence search and portable proof verification. |
| [Research arithmetic](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_ARITHMETIC.md) | Explore exact signed divisor correlations, covariance, simultaneous choices, inequality programs and arithmetic reconstruction. |

**Research evidence** · [Lean verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) · [Research benchmarks](docs/PERFORMANCE.md#research-benchmarks) · [Study protocols](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/PROTOCOLS.md) · [Novelty and attribution](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) · [Known obstructions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/qa/integration/README.md) · [Limitations](docs/LIMITATIONS.md)

### Research in external repositories

These projects apply the Encabulator to published papers, externally supplied problems and existing mathematical constructions. Each ↗ link opens a separate GitHub repository.

| Research project | Description |
| --- | --- |
| [Menet Reproducibility Benchmark ↗](https://github.com/HMarcusWH/encabulator-menet-benchmark) | Reproduces and extends results from two papers on graph Lie algebras and Ramsey theory. The project records 4,922 Encabulator tool calls, 686 compiled Lean exports and independently checkable certificates. |
| [Menet Mathematical Discovery Challenge ↗](https://github.com/HMarcusWH/encabulator-menet-round-1) | Julien Menet’s unsealed key matched the H1 theorem, all 7 H2 dimensions and Smith forms, all 25 H3 dimensions and all 4 H4 classifications. |
| [Norrell Stabilizer Rank Benchmark ↗](https://github.com/HMarcusWH/norrell-stabilizer-rank) | Extends Chris Hunt's work on product stabilizer rank for the qutrit Norrell state. The campaigns give improved finite-copy upper bounds, reusable tensor constructions, exact identities and independently replayable certificates. |

A finite certificate covers its stated inputs and assumptions. A failed search leaves the question open. Consult each project's research records for problem definitions, methods, results, proof status, attribution, replay instructions and limitations.

### Julien Menet’s independent audit

On 20 December 2026 Menet reported that all four targets in
[the five-round submission](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/SUBMISSION.md)
matched his sealed reference answers. The released key matched the
[SHA-256 commitment](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/audit/manifest_check.txt).
The work combined [Encabulator 0.2.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/2892cf71cf63761d4708c6916f24db4555e79e42),
custom Python, mathematical reasoning and Lean.

Menet rebuilt the characteristic-2 decomposition proof in Lean. He accepted two generalizations as
**audited prose proofs (L3)** under MESHUGAH-1.2. The [H3 Block Theorem](https://github.com/HMarcusWH/encabulator-menet-round-1/tree/f483200/round-5/H3)
excludes modular dimension jumps at primes ≥ 5. [H4 Theorem C](https://github.com/HMarcusWH/encabulator-menet-round-1/tree/f483200/round-4/H4)
characterizes flattening-SNF rigidity by the threshold property for graphs without isolated vertices.
He reported zero P0 or P1 defects. The audit remains incomplete because the later Mathlib builds and
separate submission tarball were not independently reproduced.

In Track 1, our [counter-audit](https://github.com/HMarcusWH/encabulator-menet-round-1/tree/f483200/round-1/Track1)
replayed all ten research headlines on Linux. Menet accepted four findings about his mutation records,
including missing entries and placeholder hashes. We corrected the [Stern argument](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/stern.md)
at zero weight and removed a Unix statistics dependency from [Rule 35 replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/finite/README.md).
The original Windows audit could not run that case.

<a id="try-the-twelve-crate-candidate"></a>
<a id="development-and-research"></a>
<a id="five-earlier-proof-compositions-in-zeta-23"></a>
<a id="license-and-citation"></a>

## Release status and evidence

[Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.6) · [Release checks and upgrades](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/RELEASE_STATUS.md) · [Build and test](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/INTEGRATED-BUILD.md) · [Contribute](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Cite the [exact revision and result](CITATION.cff). [Provenance](docs/PROVENANCE.md#five-earlier-proof-compositions-in-zeta-23) · [Apache-2.0](LICENSE) · [Notice](NOTICE)
