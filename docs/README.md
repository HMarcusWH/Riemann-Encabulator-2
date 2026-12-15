# Documentation

Start with the research contribution, then choose the mathematical claim or executable operation you want to inspect. Five pages provide distinct entry points.

| Page | Question it answers |
| --- | --- |
| [README](../README.md) | What is the engine, where did its mathematics come from, and what can it demonstrate? |
| [NOVELTY](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) | What was inherited, extracted, adapted or added, and what would require a priority review? |
| [CAPABILITIES](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md) | What can I run, with which inputs, outputs, proof obligations and implementation limits? |
| [Architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) | How do research extraction, discovery, verification, composition and reuse fit together? |
| [Research extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_EXTRACTION_MAP.md) | Which mathematical source supports a contract, and where can I inspect or replay its evidence? |

For a complete example, read the [spectral lineage case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md): source inequality → generalization → Rust decision → synthetic application → attainment and exclusion certificate → separate replay. The [theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md) records general results and their proof status. [Performance](PERFORMANCE.md) evaluates structural reductions, search coverage, reuse and runtime as separate questions.

## Choose a reader path

| Reader | Suggested path |
| --- | --- |
| Mathematician reviewing a contribution | NOVELTY → spectral lineage case study → theorem registry → pinned source or proof |
| Researcher planning an experiment | CAPABILITIES → performance and original protocol → replay command → retained inputs and evidence |
| Developer integrating the engine | CAPABILITIES → architecture → installation → API and numerical contracts |
| Reviewer checking a claim | Research extraction map → operation contract → checker and altered-input controls → exact source revision |

## Install or explore

The registry release is **2.0.0-alpha.3**. For the candidate proof verifier, [build from source](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/README.md#install-the-verifier). For the **2.0.0-alpha.4 candidate**, [select the twelve-package checkout](GETTING_STARTED.md#install-from-a-local-checkout) before running the examples. Earlier alpha.2 research checkpoints may have fewer packages. The [package and API guide](API.md) maps Cargo names to Rust imports. Record the checkout commit with `git rev-parse HEAD` when you share a result.

| What do you want to do? | Start here |
| --- | --- |
| Inspect the mathematical results | [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md) · [Rule 14 proofs and axiom audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#rule-14-stability) · [All 24 generated trajectory proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#integer-trajectories) |
| Try an exact calculation with an ambiguous input | [Recover the output from incomplete inputs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs) |
| Run the three new libraries together | [Replay the study](GETTING_STARTED.md#run-the-recurrence-demonstration) · [Read the discovery and replay scores](PERFORMANCE.md#discovery-versus-replay) |
| Learn, verify and reuse a recurrence in Rust | [Mathematical companions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md) |
| Check a research calculation against an altered claim | [Zeta-23 spectral case study and 88 exact optimization problems](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md) |
| Compare the two versions on the same inputs | [Measured performance and reproduction commands](PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs) |
| Use the core from a Rust application | [Quick start](../README.md#quick-start) · [Installation and troubleshooting](GETTING_STARTED.md) |
| Build from a clean checkout and verify an answer | [End-to-end walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) |
| Construct a portable certificate or a typed goal | [Node proof runtime](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-runtime) |
| Verify a proof in an application | [Rust and WebAssembly verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-verifier) · [Python SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/python-sdk) |
| Choose one of the six optional Rust profiles | [Supported operations and package replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/OPTIONAL_PROFILE_PACKAGES.md) |
| Check which mathematics has been formalized | [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) |
| Replay the integrated analysis or prepare its Rust packages | [Integrated build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) |

## Follow a result from input to evidence

1. **Specify the question.** Choose the exact input representation and bounds in [Numerics](NUMERICS.md). Keep your own copy of the goal and the verification policy. For a first example use the [affine minimum walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md).
2. **Construct a candidate.** Use the [proof planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-runtime) for a supported portable rule. The [discovery tools](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/discovery) can search for additional witnesses. Exhausting a search budget leaves the question open.
3. **Choose the checker for the artifact.** For a proposed recurrence, use [`verify` or `verify_minimal`](API.md#working-with-recurrences) with the original model and starting state. A portable proof goes to the [proof verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-verifier). A source-bound analytical receipt goes to the [analytical checker](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/discovery/analysis). The [architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) shows where those paths meet.
4. **Report the scope.** Preserve the inputs, result, witness, version and any remaining assumptions. Compare the [worked examples](MATHEMATICAL_FOUNDATIONS.md#worked-examples) with the [research sources and replay instructions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_EXTRACTION_MAP.md#from-source-to-replay) before generalizing a finite result.

## Learn by task

| Guide | Topics |
| --- | --- |
| [1. Arithmetic and intervals](guide/01-arithmetic-and-intervals.md) | Integer accumulators, reduced rationals, interval operations |
| [2. Matrices](guide/02-matrices.md) | Views, shapes, transposes, products and quadratic forms |
| [3. Gram and energy](guide/03-gram-and-energy.md) | Signed weights, ordered minors, finite energy |
| [4. Certificates](guide/04-certificates.md) | Strict PD, witnesses, inconclusive results |
| [5. Polynomials and coordinates](guide/05-polynomials-and-basis.md) | Coefficients, interpolation, derivatives, exact constraints and metrics |
| [6. Blocks and Schur complements](guide/06-blocks-and-schur.md) | Assembly, extraction and supplied equations |
| [7. Finite trees](guide/07-finite-trees.md) | Topology, delay, cover and high-path predicates |
| [8. Errors and resources](guide/08-errors-and-resources.md) | Result states, buffer sizes, overflow and no_std integration |
| [9. Moments and jets](guide/09-moments-and-jets.md) | Centered projection, normalized jets and repeated-node interpolation |
| [10. Linear systems](guide/10-linear-systems.md) | Verified rank, solve, complete nullspace and inconsistency |
| [11. Canonical Schur operations](guide/11-canonical-schur.md) | Canonical symmetric response and full target witnesses |
| [12. Finite arithmetic](guide/12-finite-arithmetic.md) | Dirichlet convolution, Möbius sums and moment compression |
| [Divisor defects](guide/divisor-defects.md) | Defect energy and exact squarefree omission certificates |
| [Product kernels](guide/product-kernel.md) | Signed alias terms, rank-one correction and corner compensation |
| [13. Weighted finite forms](guide/13-weighted-finite-forms.md) | Laguerre moments, finite Jordan mass and real signed Pick forms |
| [Laurent prefixes](guide/laurent-prefixes.md) | Signed exponents, unknown tails, inversion and affine correction |
| [Symbolic prime weights](guide/symbolic-prime-weights.md) | Exact Dirichlet inversion and finite prime-log expressions |
| [14. Piecewise energy and Laplace](guide/14-piecewise-energy-and-laplace.md) | Cell integrals, Laplace determinants, and guarded powers |
| [Higher poles](guide/higher-poles.md) | Exact real pole jets and checked squared-radius isolation |
| [15. Residual iteration](guide/15-residual-iteration.md) | Metric adjoints, checked finite descent and obstruction floors |
| [Population ledger](guide/population-ledger.md) | Complete fingerprint bins, verified removal and survivor budgets |
| [16. Constructive certificates](guide/16-construct-and-check.md) | Gram witnesses, codimension-one completion and ordinary cubic Schur response |
| [Algebra certificates](guide/algebra-certificates.md) | Signed selection, exact inertia and physical metric adjoints |
| [Krylov spans](guide/krylov-starts.md) | Exact cyclicity and explicit starting power |
| [Wide rational factors](guide/wide-factors.md) | Checked rational accumulation and exact scaled-factor certificates |

## Learn and reuse a law

Start with the [example application](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) to combine a known doubling rule with an unknown component. For your own data, [choose a numerical representation](NUMERICS.md#integer-recurrences), [check the model and scope](LIMITATIONS.md#recurrence-proofs-and-memory) and keep the original model alongside the saved law. The [package reference](API.md#working-with-recurrences) explains which calls accept a finite prefix and which need the full model.

## Look up a detail

- The [cookbook](COOKBOOK.md) indexes complete Rust programs and their expected output.
- The [API reference](API.md) covers the twelve Rust packages and the inherited API. Use the [Rustdoc instructions](API.md#generate-rustdoc) to inspect each package separately.
- The [specification](SPEC.md), [numerical model](NUMERICS.md) and [limitations](LIMITATIONS.md) explain mathematical domains, capacities and error conditions.
- The [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) maps the 63 inherited contracts to their sources. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) tracks declarations, audits, proof instances and soundness results for the successor. The [provenance guide](PROVENANCE.md) explains attribution.
- The [performance guide](PERFORMANCE.md) describes the fixed benchmark inputs and how to reproduce them. The [campaign results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md) compare how many goals each search strategy verified under the same budget.

For the core alone, run `cargo +1.85.1 doc --lib --offline --locked --no-deps` at the root of the checkout or extracted crate. With the default target directory, open `target/doc/riemann_encabulator/index.html`.

## Release and qualification

The [2.0 release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) tracks the bounded-core selection and its qualification. The [expansion build status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md) lists the optional mathematics and proof packages. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) links the checked propositions and their pinned kernel receipts.

The predecessor `riemann-encabulator 1.0.0-rc.1` was published from the original repository. Its installation instructions and release evidence apply to that version. [Published 1.x crate](https://crates.io/crates/riemann-encabulator/1.0.0-rc.1) · [Publication and consumer verification](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469)

## For contributors and independent reviewers

Packaged core guides use relative links to files in the Cargo archive. Links to the proof tools and release procedures open the development repository. For reproducible review, browse those pages at the same commit as the package. Start with the [contributor checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CONTRIBUTING.md) and the [production qualification procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md#hosted-production-qualification-v1).

[Back to the README](../README.md)
