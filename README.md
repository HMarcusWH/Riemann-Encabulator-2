# Riemann Encabulator 2.0

**Find a mathematical pattern, check the evidence and reuse the method.** RE2 helps researchers, developers and AI agents test conjectures on exact inputs. Keep the original question alongside the proof or counterexample so another person can replay it.

[Try a result](#try-a-result-in-one-command) · [Connect an AI agent](#run-as-an-mcp-server) · [Use Rust](#quick-start) · [Benchmarks](#which-benchmark-answers-your-question) · [Guides by task](docs/README.md) · **[All documents](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DOCUMENT_INDEX.md)**

**Candidate · [Rust 2.0.0-alpha.15 and MCP 0.13.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15)** · [What changed](#new-in-this-checkout) · [Release status and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha15-release-evidence)

Use the [Alpha 15 source](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15.md#select-the-source) to try the examples. Registry commands and versioned downloads require publication. Keep the server, worker and solver on [matching versions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15.md#compatible-components).

## Try a result in one command

How much of a hidden signal can you recover from a few measurements? Run this from the repository root with Python 3.12. It uses only the standard library.

```sh
python3 -IBS research/kits/spectral/replay.py
```

### Minimum rank in a billion dimensions

Look for `original_billion 999900`, `leak_billion 980001` and `Mutations rejected 28`. In a billion dimensions, the minimum rank falls from **999,900** to **980,001** when you allow one extra unit of positive spectral mass outside the disturbance’s 100 largest eigenvalues. The script also checks that 28 altered inputs fail.

[See why both bounds are attainable](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DISCOVERY_EXAMPLES.md#minimum-rank-in-a-billion-dimensions) · [Follow the argument from research to code](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md)

## Choose a starting point

| I want to… | Start here | Check my result |
| --- | --- | --- |
| Connect a Model Context Protocol client | [Install MCP](#run-as-an-mcp-server) | [Try a complete prompt](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md#give-an-agent-a-research-problem) |
| Write a Rust program | [Build locally](docs/GETTING_STARTED.md#install-from-a-local-checkout) or [use crates.io](#quick-start) | [Add two fractions](#your-first-exact-calculation) |
| Solve a problem at the command line | [Build the solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15.md#select-the-source) | [Recover a sharp interval](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA13.md#recover-the-sharp-sum) |
| Verify someone else’s work | [Replay a proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) | [Interpret the verdict](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/READING-RESULTS.md) |

## New in this checkout

[Alpha 15](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15.md) pairs MCP 0.13.0 with a rebuilt worker, solver and proof SDK. It adds a repeatable Linux build and retains the CI evidence for the exact revision tested before merge. The [Alpha 14 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.14) stays available for earlier cases.

The [post-Alpha 14 review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15.md#post-release-corrections) tightens independent replay, handles three intermediate overflows and clarifies the hypotheses for coefficient, spectral and observation certificates. Build from the current source for these corrections.

How many terms are needed to fill a cycle over a larger field? The two examples in issue 84 each admit five terms over the original field. An exhaustive check of 16,646 nonzero cycles up to sign and a separate lower bound establish **B₈(81) = 5**. [Replay the proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ISSUE-84.md) or [try one of six examples in MCP](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/LINEAR.md#projective-support-examples).

[Alpha 14](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA14.md) also supports filtered lifts over prime fields through 65,521 on up to 36 generators. It raises limits for integral presentations and Schur compression and speeds up sparse Smith replay. See the [input limits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15.md#check-the-input-limits) and [changelog](CHANGELOG.md).

<a id="try-the-engine"></a>

## Run as an MCP server

For the full installation, use Linux x86-64 or WSL2 with Python 3.12, pip, venv, a C linker and internet access. From the repository root, run

```sh
python3 -I companions/mcp/install.py --full
```

The default profile exposes **157 tools** and checks one example per tool. Append `--codex` for Codex CLI registration or [connect your client](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#connect-a-client) with the generated configuration. The [installation guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) also covers a Linux bundle and a 60-tool Python base for Windows, macOS and Linux.

### Continue a research campaign

Call `engine_status` with `{"guide":"start"}` to see available workflows. Save the original question, proof and tool versions together. [Choose a workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md) · [Resume a saved case](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md#continue-a-research-campaign) · [Check a linked proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md#try-a-negative-decision-then-a-linked-proof)

## Quick start

For a path dependency, follow the [local build](docs/GETTING_STARTED.md#install-from-a-local-checkout). To use the [Rust core](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.15) from crates.io after publication, install rustup and a host linker, then create an application.

```sh
rustup toolchain install 1.100.1 --profile minimal
cargo +1.100.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Add this line to the existing `[dependencies]` table in `Cargo.toml`. For a local checkout, follow the [path dependency example](docs/GETTING_STARTED.md#install-from-a-local-checkout). In Rust, import the library as `riemann_encabulator`.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.15"
```

### Your first exact calculation

<details>
<summary>Add two fractions and check the reduced result</summary>

Save this as `src/main.rs`. The `?` operator propagates a domain or overflow error.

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
cargo +1.100.1 generate-lockfile
cargo +1.100.1 fetch --locked
cargo +1.100.1 run --offline --locked
```

Initial setup requires network access. Next, try a [matrix certificate](docs/COOKBOOK.md) or find the [right crate and Rust import](docs/API.md#rust-packages-and-entry-points).

</details>

<a id="what-the-rust-crates-do"></a>

The [core library](CRATE.md) supports `no_std` and uses caller-owned buffers. [Choose among all twelve crates](docs/API.md#rust-packages-and-entry-points) for [arithmetic profiles](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/OPTIONAL_PROFILE_PACKAGES.md), analytical checks, verification or recurrence discovery. The [solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/solver/README.md) and MCP worker build separately.

<a id="scientific-evaluation"></a>
<a id="which-recurrence-solver-should-i-use"></a>
<a id="rust-performance"></a>

## Which benchmark answers your question?

Across [17 matched questions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md#seventeen-matched-questions), RE2 and the independent implementations agreed on 13. RE2 gave tighter tail bounds on two and left two open. The specialized Python implementation ran faster on these tasks. The comparison separates calculation, proof construction, replay and MCP delivery.

[Alpha 13 results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md) · [Reproduce the comparisons](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/alpha13-comparisons/README.md) · [Rust benchmarks](docs/PERFORMANCE.md#rust-benchmarks) · [Research benchmarks](docs/PERFORMANCE.md#research-benchmarks) · [Earlier studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BENCHMARK_GUIDE.md)

<a id="check-a-calculation-from-a-research-paper"></a>

## What the repository adds

A root Cargo build compiles the core alone. The [full repository](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) includes [seven research kits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/README.md), a solver, a planner and separate checkers. You can [run four studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#replay-the-research-kits) with the Python standard library.

<details>
<summary>Check a filter optimum in the alpha.15 checkout</summary>

In a source checkout, run the last two commands. To start from a published tag, run all four.

```sh
git clone --branch v2.0.0-alpha.15 https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
python3 -B companions/discovery/strategy_cli.py qa/integration/filter/tie.json --policy research --write-evidence tie.proof.json
python3 -B companions/discovery/strategy_check.py qa/integration/filter/tie.json tie.proof.json
```

Look for `verified` and then `accepted` with value **1**. Keep the proof and [change the input](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/RESEARCH_METHODS.md#check-the-wrong-problem) to see the checker reject it.

</details>

### What changes when you reuse a method?

A saved recurrence can suggest which calculation to try first. A new input still needs its own check. [Compare a successful transfer with a failed one](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DISCOVERY_EXAMPLES.md#what-changes-when-you-reuse-a-method).

### Research applications

The [research studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_APPLICATIONS.md) trace results in recurrence discovery, cellular automata and graph Lie algebras. Each entry describes the original question and the checks performed.

## Limits and open questions

The checker evaluates the supplied claim under its stated assumptions. A valid proof can establish a negative answer. A search can exhaust its budget and leave the question open. At [level 307](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA13.md#what-level-307-establishes), the finite action is checked and complete spectral positivity remains open. See [known limits](docs/LIMITATIONS.md) and [open questions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ROADMAP.md).

<a id="choose-a-task"></a>
<a id="explore-the-engine"></a>
<a id="here-is-what-you-can-do-with-it"></a>
<a id="use-the-right-mathematical-object"></a>

## Documentation

[Guides by task](docs/README.md) · **[Complete document index](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DOCUMENT_INDEX.md)** · [Capabilities](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md)

| Need | Read |
| --- | --- |
| Learn by example | [First calculations](docs/README.md#learn-by-task) · [Rust cookbook](docs/COOKBOOK.md) · [Mathematical examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DISCOVERY_EXAMPLES.md#mathematics-in-action) |
| Follow a workflow | [Agent examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md) · [Reuse a method](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DISCOVERY_EXAMPLES.md#what-changes-when-you-reuse-a-method) · [End-to-end verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) |
| Look up a detail | [Rust API](docs/API.md) · [Solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) · [MCP tools](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) · [Numerics](docs/NUMERICS.md) |
| Understand the mathematics | [Foundations](docs/MATHEMATICAL_FOUNDATIONS.md) · [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md) · [Research applications](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_APPLICATIONS.md) |
| Contribute or get help | [Report an issue](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues) · [Contributing](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CONTRIBUTING.md) · [Architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) · [Build and test](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) |

<a id="license-and-citation"></a>

### Release status and evidence

[Check releases and upgrades](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) · [Review evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/AUDIT.md) · [Cite a revision](CITATION.cff) · [Provenance](docs/PROVENANCE.md) · [Apache-2.0](LICENSE) · [Notice](NOTICE)

## Acknowledgements and Third-Party Contributions

Thank you to **Julien Menet**, creator of [nilplie](https://github.com/rrtrytcg/nilplie), for the architectural ideas and mathematical foundations that informed RE2. RE2 adapts and extends selected primitives. Credit for the originals remains with Julien Menet. The nilplie project uses the MIT License. Copyright © 2026 Julien Menet.
