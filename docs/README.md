# Riemann Encabulator documentation

[Project home](../README.md) · **[Complete document index](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DOCUMENT_INDEX.md)** · [Downloads and archives](#studies-and-downloads) · [Release evidence](#release-and-qualification)

| I need… | Start here |
| --- | --- |
| A first example | [Run a calculation](#learn-by-task) · [Check a sharp sum](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA13.md#recover-the-sharp-sum) |
| Instructions for a task | [Choose a workflow](#choose-a-reader-path) · [Connect an AI agent](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md) · [Pick a Rust crate](#what-the-rust-crates-do) |
| A reference | [Rust API](API.md) · [Solver operations](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER_CALCULUS.md) · [Benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BENCHMARK_GUIDE.md) · [More references](#look-up-a-detail) |
| An explanation | [How methods transfer](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DISCOVERY_EXAMPLES.md) · [Research applications](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_APPLICATIONS.md) · [How to read a verdict](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/READING-RESULTS.md) |

> Use the [Alpha 15 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ALPHA15.md#select-the-source) to test locally. For versioned downloads and registry installs, check [publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha15-release-evidence) first. [Alpha 13 downloads](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence) remain available.

**Rust 2.0.0-alpha.15 and MCP 0.13.0** · [Release walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ALPHA15.md) · [Alpha 13 benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/verification/measurements/alpha13/README.md) · [Publication checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ALPHA15_RELEASE_CHECKLIST.md)

Start with a question and decide what would count as an answer. You can [check two rank bounds](../README.md#try-a-result-in-one-command) with Python alone, [connect an agent](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#install-from-source) or [use Rust locally](GETTING_STARTED.md#install-from-a-local-checkout). Build from one source revision until the twelve crates and MCP distribution are published.

## Choose a reader path

| What are you trying to do? | Start here | Check the result |
| --- | --- | --- |
| Use a Model Context Protocol client | [Install the server and connect a client](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) | [Check a recurrence or reject an altered proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#try-a-mathematical-workflow) |
| Check projective fillings | [Reproduce the census](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ISSUE-84.md#reproduce-the-result) · [Try six MCP examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/LINEAR.md#projective-support-examples) | Verify both five-term fillings and the lower bound over extensions. |
| Require one witness across several steps | [Run a complete example](GETTING_STARTED.md#check-a-composed-answer) · [Choose an MCP profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/END_TO_END.md#check-a-solver-connection) | Replay the selected derivation against the original request, then check `objective_met`. |
| Work with filtered complexes | [Select a convergence criterion](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN-THEOREMS.md) · [Compress over the integers](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) | Distinguish preservation of the obstruction groups from proof that they vanish. [Lean checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md#filtered-complexes-and-convergence) |
| Couple successive periods or work with torsion | [Causal compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CAUSAL-COMPRESSION.md) · [Presented maps and cyclic towers](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_COMPOSITION.md#compare-three-integral-questions) | Compare a certified claim, an obstruction and an undecided convergence question. |
| Integrate a Rust library | [Test alpha.15 locally](GETTING_STARTED.md#install-from-a-local-checkout) · [Pick a package](API.md#rust-packages-and-entry-points) | [Add two fractions](../README.md#your-first-exact-calculation) and compare the result with `5/6`. |
| Run a solver from the terminal | [Install a command](GETTING_STARTED.md#install-a-command) | Check a [minimum rank of 999,900](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DISCOVERY_EXAMPLES.md#minimum-rank-in-a-billion-dimensions). |
| Find and check a recurrence | [Choose a solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RECURRENCE_SOLVERS.md) · [Build a Rust app](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) | Distinguish a prefix fit, a law on one orbit and a law for [every starting state](API.md#working-with-recurrences). |
| Review a case without an AI client | [Python-only replay](GETTING_STARTED.md#replay-a-case-from-current-source) · [Set an objective](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#decide-what-the-calculation-must-establish) | Check what was established, which premises remain and whether the result meets the original request. |
| Continue someone else’s work | [Move a case and a method](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md#continue-a-research-campaign) · [Resume a run](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#recover-incomplete-work) | Replay the saved evidence, change the target and [compare the two routes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/PLANNER.md). |
| Reproduce a checkout example | [Select the source](GETTING_STARTED.md#install-from-a-local-checkout) · [First filter](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_METHODS.md#first-result-in-three-commands) | Check the exact value and [reject a changed input](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_METHODS.md#check-the-wrong-problem). |
| Compare performance | [Current results](PERFORMANCE.md#current-checkout) · [Solver samples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/results/closure.json) · [Rust](PERFORMANCE.md#rust-benchmarks) · [Repository](PERFORMANCE.md#research-benchmarks) | Identify the baseline, timed operation, tested revision and refusals. |
| Check a mathematical claim | [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md) · [Lean evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) | Compare the hypotheses and proof status with the [limits](LIMITATIONS.md) of each computation. |

The core Cargo archive includes this index and the finite mathematics guides. GitHub links open the wider repository. Use the [release checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ALPHA15.md#select-the-source) for new work. Reproduce earlier experiments at the precise revisions named in their reports.

The [latest comparison](PERFORMANCE.md#current-checkout) separates coverage, time and the kind of answer checked. On the recurrence panel, direct solving and screening with fallback both verified all 1,400 models. On the discovery panel, [extra search](PERFORMANCE.md#search-coverage-and-computational-cost) found 216 more answers at higher total cost. For repeated small requests, use the [batch timings](PERFORMANCE.md#request-stages-and-batching).

## Install or explore

[Replay all 48 solver proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs) · [Published alpha.9 results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) · [Reproduce alpha.9 and earlier studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#which-version-ran)

[Build the alpha.15 core](GETTING_STARTED.md#install-from-a-local-checkout) · [Try an alpha.15 profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/OPTIONAL_PROFILE_PACKAGES.md#use-one-profile-from-a-checkout) · [Install a command](GETTING_STARTED.md#install-a-command)

[Rust packages](API.md#rust-packages-and-entry-points) · [45 topic guides](#learn-by-task) · [65 programs](COOKBOOK.md) · [Research](#research-and-reproduction) · [Release](#release-and-qualification)

[Absolute shtuka finite models and replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/shtuka/KIT.md)

[Alpha.12 finite replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/docs/ALPHA12.md#check-a-compressed-tower) · [Historical alpha.11 replay of 240 questions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha11/README.md) · [Historical end-to-end audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md) · [One goal](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) · [Composed proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_COMPOSITION.md) · [Boardman convergence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN.md) · [Integral compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) · [Solver measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER_PERFORMANCE.md)

Use a [current checkout](GETTING_STARTED.md#replay-a-case-from-current-source) for the research planner and portable cases. Use the earlier [alpha.11 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.11) to replay the previous release with MCP 0.9.0. The [package table](API.md#rust-packages-and-entry-points) maps each Cargo package to its Rust import. The [capability catalogue](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md) lists supported inputs, outputs and limits.

| Component | Next step |
| --- | --- |
| Finite Rust core | Pick a [guide by task](#learn-by-task) or a [complete program](COOKBOOK.md). |
| Six optional Rust profiles | [Choose a profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/OPTIONAL_PROFILE_PACKAGES.md) for a specific numerical or algebraic domain. |
| Three recurrence companions | [Run the example](GETTING_STARTED.md#run-the-recurrence-demonstration) and [inspect the stored law](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md). |
| Portable proofs | Construct a proof in the [Node runtime](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-runtime), then replay it with the [Rust or WebAssembly verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-verifier) or the [Python SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/python-sdk). |
| Analytical checks | [Check a finite Fourier gap](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/END_TO_END.md#check-an-analytical-result) or replay [88 exact optimization problems](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md). |
| Research experiments | [Check a filter certificate](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_METHODS.md#recreate-an-optimum), [recover an answer from partial inputs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs) or [run the screened search](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_METHODS.md#screened-recurrence-search). |

## What the Rust crates do

The registry links select alpha.15. Use the [local packages](GETTING_STARTED.md#install-from-a-local-checkout) for a source build. The [solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/solver/README.md) and native MCP worker build separately from the twelve crates.

| Install | Use it for |
| --- | --- |
| [Core](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.15) | The [core library](../CRATE.md) handles exact fractions, matrices, polynomials, finite trees and certificates. It supports `no_std`, uses caller-owned buffers, has no external dependencies and forbids unsafe code. |
| [Six arithmetic profiles](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/OPTIONAL_PROFILE_PACKAGES.md) | [Integer lattices](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/integer-lattice/README.md), [Gaussian rationals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/exact-complex/README.md), [combinatorics](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/finite-combinatorics/README.md), [multivariate polynomials](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/multivariate/README.md) and [validated real intervals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/validated-real/README.md) support `no_std`. [Arbitrary precision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/arbitrary-precision/README.md) uses heap storage and explicit budgets, and certifies rank, kernels and solutions of large sparse rational matrices. |
| [Two libraries with commands](GETTING_STARTED.md#install-a-command) | [`analytic-core`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/analytic-core/README.md) checks Fourier and rank constraints. [`encabulator-proof-verifier`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/README.md) checks a supplied proof against your goal and policy. |
| [Three recurrence libraries](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md) | [Discover a law](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/rust/README.md) from a model, [verify minimality](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/theorems/README.md), then [save and reuse it](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/accumulation/README.md) on another model. |

[Four native APIs in alpha.8](API.md#native-research-apis-in-alpha8) bring signed Möbius sums, polynomial-ratio forecasts, stored-law screening and an opt-in filter policy to existing crates. All four run directly in Rust.

## Research and reproduction

| Need | Read | Reproduce or inspect |
| --- | --- | --- |
| A proof method to generalize | [Sixth Zeta-23 route](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/sixth-route-investigation.md) · [Beilinson–Soulé](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/beilinson-soule-investigation.md) | [Common lifts, gain bounds and flags](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/tensor-transfer.md) · [Arithmetic costs](PERFORMANCE.md#current-checkout) |
| A case to hand off | [Independent expectations](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md) · [Offline proposals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASE-PROPOSALS.md) | [Acceptance tests and results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/research-continuity.md) |
| An experiment to extend | [Six research kits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/README.md) · [Proofs and conjectures](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#research-kits) | [Check a witness, rerun discovery and save a receipt](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/END_TO_END.md#replay-the-research-kits) |
| An experiment with matched baselines | [Solver comparison](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) | [Six drivers](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/README.md) · [Measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha4/README.md) |
| The research corpus | [Research index](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/research/README.md) · [Study protocols](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/research/PROTOCOLS.md) | [Cellular automata and reuse](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/research/PROTOCOLS.md#learning-and-reuse) |
| A source argument translated into code | [Extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_EXTRACTION_MAP.md) · [Novelty](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) | [Spectral case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) · [Design records](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/adr/README.md) |
| An independent check | [Architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ARCHITECTURE.md#which-checks-are-independent) | [Verification guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/verification/README.md) · [41 integration groups](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/qa/integration/README.md) |

## Follow a result from input to evidence

1. **Write down the question.** Choose the input representation and bounds in [Numerics](NUMERICS.md). Keep your own copy of the expected goal and the verification policy.
2. **Construct a candidate.** Use the [proof planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-runtime) or [discovery tools](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/discovery). Exhausting a search budget leaves the question open.
3. **Choose the checker.** A proof of a model's recurrence needs the original transition matrix and output row. A portable proof needs a goal and a policy. An analytical receipt needs its [source records](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/discovery/analysis). The [architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ARCHITECTURE.md) explains the differences.
4. **Check the connection.** If the conclusion depends on another result, require a [checked inference](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#check-the-relationship-between-results). Two valid results alone do not prove the implication between them.
5. **Preserve the evidence.** Record the inputs, result, witness, remaining assumptions and the output of `git rev-parse HEAD` for a checkout. Compare the [worked examples](MATHEMATICAL_FOUNDATIONS.md#worked-examples) with the [research sources](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_EXTRACTION_MAP.md#from-source-to-replay) before generalizing a finite result.

## Learn by task

Browse all 45 finite core guides below. For runnable examples grouped by subject, use the [cookbook](COOKBOOK.md).

### First calculations

| I want to… | Read |
| --- | --- |
| Add fractions or bound the range of a quotient | [1. Arithmetic and intervals](guide/01-arithmetic-and-intervals.md) |
| Use a borrowed matrix or multiply two matrices | [2. Matrices](guide/02-matrices.md) |
| Measure a weighted energy or compute a Gram determinant | [3. Gram and energy](guide/03-gram-and-energy.md) |
| Understand what a certificate establishes | [4. Certificates](guide/04-certificates.md) |
| Reconstruct a polynomial or change coordinates | [5. Polynomials and coordinates](guide/05-polynomials-and-basis.md) |
| Check a supplied Schur identity | [6. Blocks and Schur complements](guide/06-blocks-and-schur.md) |
| Check thresholds on a tree | [7. Finite trees](guide/07-finite-trees.md) |
| Allocate scratch space and handle a failed operation | [8. Errors and resources](guide/08-errors-and-resources.md) |

### From a calculation to a witness

Each numbered chapter starts with a problem. The related guides cover more specific inputs and show how to check the resulting witnesses.

| Walkthrough | Related guides |
| --- | --- |
| [9. Moments and jets](guide/09-moments-and-jets.md) | [Centered moment filtration](guide/centered-moment-filtration.md) · [Physical moment metrics](guide/centered-moment-metric.md) |
| [10. Linear systems](guide/10-linear-systems.md) | [Exact elimination](guide/exact-elimination.md) · [Gram least squares](guide/gram-least-squares.md) · [Regular prefixes](guide/regular-shell-ledger.md) |
| [11. Canonical Schur operations](guide/11-canonical-schur.md) | [Signed Gram witnesses](guide/gram-witness.md) · [Codimension-one completion](guide/codimension-one-completion.md) · [Two-translate blocks](guide/two-translate-witness.md) |
| [12. Finite arithmetic](guide/12-finite-arithmetic.md) | [Divisor defects](guide/divisor-defects.md) · [Product kernels](guide/product-kernel.md) · [Symbolic prime weights](guide/symbolic-prime-weights.md) |
| [13. Weighted finite forms](guide/13-weighted-finite-forms.md) | [Periodic Abel tails](guide/periodic-abel-tail.md) · [Laurent prefixes](guide/laurent-prefixes.md) |
| [14. Piecewise energy and Laplace](guide/14-piecewise-energy-and-laplace.md) | [Higher poles](guide/higher-poles.md) · [Finite energy budgets](guide/finite-energy-budgets.md) |
| [15. Residual iteration](guide/15-residual-iteration.md) | [Residual enclosures](guide/residual-enclosures.md) · [Physical metric adjoints](guide/algebra-certificates.md) |
| [16. Constructive certificates](guide/16-construct-and-check.md) | [Wide rational factors](guide/wide-factors.md) · [Stopping witnesses](guide/stopping-tree-witnesses.md) · [Population ledgers](guide/population-ledger.md) |

### Spectral questions

| Question | Guides |
| --- | --- |
| Which directions are visible from a particular start? | [Krylov spans](guide/krylov-starts.md) · [Whole-complement shifts](guide/whole-complement-shift.md) |
| How can I bracket a ground level or check a collision? | [Ground pencils](guide/ground-pencils.md) · [Generalized Sylvester certificates](guide/generalized-sylvester.md) · [Transport at a tie](guide/spectral-transport.md) |
| How do I check an energy or norm bound? | [Shifted Gram radius](guide/spectral-source-bounds.md) · [Window energies](guide/signed-window-exchange.md) · [Centered-index norm](guide/centered-index-poincare.md) |
| How do I evaluate a signed response? | [Resolvent and Abel sum](guide/signed-spectral-abel.md) |

## Learn and reuse a law

For clean sequences with a known order bound, start with ordinary Hankel search or Berlekamp–Massey. For varying coefficients or a law that must hold across all initial states, compare [what each method can verify](PERFORMANCE.md#recurrence-solvers-on-matched-inputs).

Use the [example application](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) to combine a known doubling rule with an unknown component. For your own data, [choose a numerical representation](NUMERICS.md#integer-recurrences), [check the model and scope](LIMITATIONS.md#recurrence-proofs-and-memory) and keep the original model alongside the saved law. The [package reference](API.md#working-with-recurrences) explains which calls accept a finite prefix and which need the full model.

## Look up a detail

- The [cookbook](COOKBOOK.md) indexes complete Rust programs and their expected output.
- The [API reference](API.md) covers the twelve Rust packages and the inherited API. Use the [Rustdoc instructions](API.md#generate-rustdoc) to inspect each package separately.
- The [specification](SPEC.md), [numerical model](NUMERICS.md) and [limitations](LIMITATIONS.md) explain mathematical domains, capacities and error conditions.
- The [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) maps the 63 inherited contracts to their sources. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) tracks declarations, audits, proof instances and soundness results for the successor. The [provenance guide](PROVENANCE.md) explains attribution.
- The [performance guide](PERFORMANCE.md) describes the fixed benchmark inputs and how to reproduce them. The [campaign results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md) compare how many goals each search strategy verified under the same budget.

For the core alone, run `cargo +1.100.1 doc --lib --offline --locked --no-deps` at the root of the checkout or extracted crate. With the default target directory, open `target/doc/riemann_encabulator/index.html`.

## Studies and downloads

<details>
<summary>Seven research kits, study reports and offline dashboards</summary>

Choose a kit to reproduce a result or extend it with a new input.

[Absolute shtuka](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/shtuka/README.md) · [Recurrences](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/archive/README.md) · [Rule 90](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/README.md) · [Graph stacks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/graphs/README.md) · [Hidden rank](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/spectral/README.md) · [Finite stability](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/finite/README.md) · [All-length stability](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/stability/README.md)

Download the HTML files from GitHub to use them offline.

- **Structure discovery** · [Study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/README.md) · [PDF](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/Encabulator-Discovery.pdf) · [Dashboard](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/Encabulator-Discovery.html)
- **Theorem discovery** · [Study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/README.md) · [PDF](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/Encabulator-Theorems.pdf) · [Dashboard](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/Encabulator-Theorems.html) · [AI comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/AI.md)
- **Accumulation** · [Study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/README.md) · [PDF](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/Encabulator-Accumulation.pdf) · [Dashboard](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/Encabulator-Accumulation.html)
- **Rule 90** · [Row intersections](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/README.md) · [Offline explorer](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/explorer.html) · [Time multipliers](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/multipliers.md) · [Stern identities](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/stern.md)
- **Spectral mathematics** · [Certified analysis](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/README.md) · [Weil directions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/WEIL.md) · [The hidden-rank argument](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) · [Zeta-23 certificates](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md)

</details>

<details>
<summary>Release procedures, source audits and archives</summary>

- **Current qualification** · [Alpha.15 checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ALPHA15_RELEASE_CHECKLIST.md) · [Production checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md) · [Expansion status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md)
- **Historical evidence** · [Development archive](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/HISTORY.md) · [P18a Lean source audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/p18a/source.md) · [1.x review template](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INDEPENDENT_REVIEW.md) · [1.0 checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_CHECKLIST.md)

</details>

## Release and qualification

[Alpha 15 evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha15-release-evidence) · [Alpha 15 checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA15_RELEASE_CHECKLIST.md) · [Alpha 13 evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence) · [Published versions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/HISTORY.md) · [Alpha.12 evidence and downloads](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha12-release-evidence) · [Alpha.12 release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/docs/ALPHA12_RELEASE_CHECKLIST.md) · [Historical alpha.10 checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha10-release-evidence) · [Upgrade a Rust application](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#upgrading-a-rust-application) · [Roadmap](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ROADMAP.md)

The [integrated build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) walks through the repository replay. The [2.0 release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) tracks the bounded-core selection and its qualification. The [expansion build status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md) lists the optional mathematics and proof packages. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) links the checked propositions and their pinned kernel receipts.

The predecessor `riemann-encabulator 1.0.0-rc.1` was published from the original repository. Its installation instructions and release evidence apply to that version. [Published 1.x crate](https://crates.io/crates/riemann-encabulator/1.0.0-rc.1) · [Publication and consumer verification](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469)

## For contributors and independent reviewers

Packaged core guides use relative links to files in the Cargo archive. Links to the proof tools and release procedures open the development repository. For reproducible review, browse those pages at the same commit as the package. Start with the [contributor checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CONTRIBUTING.md) and the [production qualification procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md#hosted-production-qualification-v1).

[Back to the README](../README.md)
