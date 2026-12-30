# Riemann Encabulator 2.0

> **Release candidate.** Use the [Alpha 13 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md#select-the-source) for testing. The registry and download commands apply after [publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence). [Alpha 12](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#published-downloads) remains available.

**[Rust 2.0.0-alpha.13 and MCP 0.11.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13)** · [Install Rust packages](docs/GETTING_STARTED.md#install-from-cratesio) · [Install MCP](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) · [Downloads and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#published-downloads)

[What changed](#new-in-this-checkout) · [Measured results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md) · [Release evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence)

**An open-source engine for cumulative, AI-assisted mathematical discovery.**

RE2 helps researchers and AI agents find a pattern, construct a proof or counterexample and reuse the method on a new problem. Keep the original question. Another researcher can check the answer against it and see which assumptions remain open.

[Try a case](docs/GETTING_STARTED.md#replay-a-case-from-current-source) · [Connect an AI agent](#run-as-an-mcp-server) · [Use Rust](#quick-start) · [What’s new](#new-in-this-checkout) · [Benchmarks](#which-benchmark-answers-your-question) · [All guides](docs/README.md)

## Try a result in one command

How much of a hidden signal can you recover from a few measurements? An inequality from the [Riemann Hypothesis research](docs/PROVENANCE.md) gives a sharp lower bound on the signal’s rank. In a billion dimensions, the minimum is **999,900**. Allow one extra unit of positive spectral mass outside the disturbance’s 100 largest eigenvalues and the minimum drops to **980,001**.

From the [alpha.13 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md#select-the-source), run this with Python 3.12 and its standard library.

```sh
python3 -IBS research/kits/spectral/replay.py
```

Look for `original_billion 999900`, `leak_billion 980001` and `Mutations rejected 28`. The [worked example](#minimum-rank-in-a-billion-dimensions) explains why both bounds are attainable. The [research case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) follows the argument into a reusable solver and an independent checker. The calculation establishes the rank bounds under the stated assumptions. The Riemann Hypothesis has a [separate research record](#research-applications).

[Twelve Rust packages](#what-the-rust-crates-do) · [Local Rust example](docs/GETTING_STARTED.md#install-from-a-local-checkout) · [MCP setup and checks](#run-as-an-mcp-server)

[Try a compressed tower](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA12.md#check-a-compressed-tower) · [Review the proof boundary](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRATED-48.md#proof-boundary)

### Try a negative decision, then a linked proof

Two panels require the same rational coefficient to equal 1 and 2. Subtract the first row from the second. The left side is zero and the right side is one. That contradiction **completes a decision** about existence. A request to exhibit a common coefficient remains unmet. [Read the four possible objectives](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/READING-RESULTS.md).

With the MCP 0.11.0 wheel installed, run `python -IB verification/measurements/workflows/tasks.py` from the repository root. It also checks an all-level result for a two-state weighted shift, then changes one coefficient to confirm that the original proof no longer applies. For a linked derivation, [follow J01](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LINKED-WORKFLOWS.md) and require the same vector on both panels. [Browse the 107 workflow resources](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#get-guidance-inside-a-client) or ask `engine_status` for `find:one vector for all panels`.

## Why build the Encabulator?

**Can solving one mathematical problem change how we solve the next?**

A proof can tell you which variables matter, which assumptions you can weaken or which cases you never need to enumerate. To use that insight elsewhere, you need to know why it worked and which parts of the argument survive a change of problem.

The Encabulator grew out of [research on the Riemann Hypothesis](docs/PROVENANCE.md). The same workflow now applies to [recurrences, graph counts and other problems](#mathematics-in-action). The [research results](#research-applications) link each claim to its source and review status.

[Interactive mathematics](https://allfatherbi.com/research/riemann-encabulator/mathematics.html) · [From research papers to code](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_EXTRACTION_MAP.md) · [Results and proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md)

<a id="from-discovery-to-reusable-mathematics"></a>
<a id="reuse-a-result-on-an-unseen-system"></a>

## How discovery accumulates

Researchers and AI agents formulate the question and choose a model. Within the supported problem types, the engine can search for structure, compare strategies, construct a witness and check it against the original question.

```mermaid
flowchart TD
    A["State the claim"] --> B["Search for a reduction or witness"]
    B --> C{"What does the check establish?"}
    C -->|Proved| D["Save method and evidence"]
    C -->|Refuted| E["Inspect the counterexample"]
    C -->|Unresolved| F["Record open obligations"]
    D -->|New problem| A
    E -->|Revise the claim| A
```

A counterexample refutes a claim. A failed proof attempt leaves it open. The [proof graph](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/proof_graph.py) carries unresolved assumptions into every conclusion that depends on them.

The project supports three kinds of reuse.

1. **Reuse a result.** Save a verified recurrence with its source model. The [law bank](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/LAWS.md#save-reload-and-transfer-a-result) rechecks validity and minimality on reload. The client keeps the models and snapshot between calls.
2. **Learn a search method.** In the [accumulation experiment](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/learn.py), the engine turns a verified law into a filter or a pattern of powers to try elsewhere. It tests each instruction on a fresh synthetic system before admitting it. The [search policy](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/policy.py) uses past outcomes to rank later attempts.
3. **Implement a new capability.** Researchers and AI agents generalize an argument, identify the inputs it needs and implement a solver and checker. The [spectral case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) follows this process from the source inequality to a replayable certificate.

**A saved method changes what the engine tries. Every new target still needs its own evidence.**

**A successful check can still leave the question open.** In the [signed reconstruction walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8f62b8da511d9404dcdd9f0f69584643a788719/docs/RESEARCH_METHODS.md#does-the-evidence-answer-the-question), a reviewer verifies a 557-term chain against 1,796 rows. Change the request to require a direct witness and the same evidence leaves that objective unmet. A research campaign can record both facts and continue from the missing step.

### What changes when you reuse a method?

Take a system with two coordinates. One doubles at each step and the other triples. Start both at 1 and observe their sum. Give the [recurrence planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/PLANNER.md) just three terms for fitting, `2, 5, 13`, and keep the system itself for verification.

| Experiment | What happens |
| --- | --- |
| Fit directly | Three terms are insufficient for the direct solver to determine a second-order law. |
| Reuse doubling | Subtract twice each term from the next. The residual `1, 3` suggests tripling. The model check proves $y_{n+2}=5y_{n+1}-6y_n$ and establishes minimality for this starting state. |
| Start the first coordinate at zero | The old law still holds. With eight terms the planner rejects it as nonminimal and verifies the shorter $y_{n+1}=3y_n$. |
| Repeat the changed problem | The saved history tells the planner to try the direct fit first. The new answer still has to pass verification. |

[Run the demonstration](#continue-a-research-campaign) to move the case to a reviewer, recover the method and repeat the experiment. The three observations alone cannot establish the infinite law.

## New in this checkout

[Alpha 13](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md) adds 62 operations across 16 [calculus families](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/SOLVER_CALCULUS.md) and 18 compositions. Six moments on [0, 5] now suffice to certify an attainable interval of width **1/777** for a weighted infinite sum. [Replay both endpoints](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md#recover-the-sharp-sum) and inspect the altered-input controls.

* For a lagged recurrence, the extremal prefix and a separate tail calculation lower the upper bound by **43.74%** on the benchmark input. The general estimate remains available.
* A level-307 replay checks the full and positive energy separately and applies a structured operator to 34,423 coordinates. The two complete physical parity certificates remain open.
* MCP 0.11.0 adds W71–W88 and J09–J11. Use [the version table](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md#compatible-components) when moving a proof between installations.

**[Alpha.12](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA12.md)** adds 50 finite absolute shtuka operations through one MCP tool. You can compare a tower before and after Schur compression, inspect the Boardman conditions and replay the evidence on a second installation. The result identifies any convergence assumptions that remain open.

[Alpha.12 benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/README.md) compare separate calls, batches and shared work. On 24 blocks the window returned 293,105 bytes against 402,120 separately, with identical expanded witnesses. [Earlier alpha.11 evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha11/README.md) covers a separate 240-question Lean campaign.

**One question can constrain several calculations.** In [this example](docs/GETTING_STARTED.md#check-a-composed-answer), solving $u+v=1$ gives one possible answer, $(1,0)$. Add $v=1$ and only $(0,1)$ works for both. The planner finds a common witness and the checker tests it against both equations.

**[End-to-end results, 28 December 2026](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md)** · RE2 decided **48 of 48** generated requests across 24 templates. The 26 positive certificates and 22 checked obstructions matched their independent calculations. Both installed MCP and offline review reproduced every receipt. These two parameter sets exercise the same families. The result measures regression coverage within those families. [Replay the proofs with Python alone](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs). The [Rust comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64-rust/RESULTS.md) covers the 19 core and 29 profile calls shared with alpha.9.

The [single-goal solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) can also show that a shared solution is impossible. A checked obstruction answers a decision question. A request for a positive witness remains unmet.

Call `engine_status` with `{"guide":"start"}` for the workflows in your session. Use `{"guide":"workflows"}` to browse 88 mathematical workflows, eight fallback guides and eleven linked sequences. For example, `{"guide":"workflow:W12"}` walks through finding a conflict and checking a repair against the original labels. For one goal, use `goal_plan`, then `goal_solve` and `case_replay`. The 70 routes for 57 goal kinds include joint flags, finite page ranks, signed elliptic grids, finite Zeta experiments, graded complexes, K-theory coordinates, bounded operad actions, spectral pages and [Boardman convergence for presented infinite families](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN.md). Use the [matching MCP installation](#run-as-an-mcp-server) for these workflows.

For a question with several premises, use the [automatic composition planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/SOLVER_COMPOSITION.md). It checks that the pieces use the same mathematical objects and witnesses. The optional `solver-composition` MCP profile adds `composition_plan`, `composition_solve` and `linked_review` in this checkout. An [offline Lean example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/COMPOSITION-LEAN.md) starts from a filtered complex with no uniform last page and verifies strong convergence degree by degree.

<details>
<summary>Filtered complexes, torsion and infinite families</summary>

For which weights does a shift on a direct sum have a filtered inverse? The [condition discovery example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CONDITION-DISCOVERY.md) derives $ab=0$ on a two-state cycle. It also checks why changing the support to a product changes the answer. Use `{"guide":"condition:parametric"}` in the composition profile to try it.

The [integral compression workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) finds cancellable pairs in filtered integer cochains and retains torsion. For a finite complex or an indexed family, the offline verifier can rebuild the submitted maps in Lean and check the induced isomorphisms on spectral pages and both Boardman obstruction groups.

For [interacting periods](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CAUSAL-COMPRESSION.md), try `engine_status` with `{"guide":"composition:causal_complex"}`. The example reduces an infinite differential to twice the right shift. Its inverse step works on a completed product but sends a single impulse outside the direct sum. On the direct sum, a separate projection proves the target incomplete. The solver can also discover a block pivot, undo polynomial shears, [check maps of presented groups](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/solver/examples/composition/presented_map.json) and [compute periodic tower obstructions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/solver/examples/composition/integral_tower.json).

</details>

## What the Encabulator can do

| Research question | What the engine can return |
| --- | --- |
| Can I discard variables without changing the answer? | A [minimal linear quotient](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/discover.py) that preserves selected outputs, or a [reduced polynomial system](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/strategy/poly.py) with identities checked in the original coordinates. |
| Do my observations determine the quantity I want? | A [certificate](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/verify.py) giving the forced value, a direction along which it varies, or a contradiction in the observations. |
| Which strategy fits the problem? | The [strategy engine](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/strategy/engine.py) can split systems into blocks, exploit matrix structure, reuse a reduction or try direct elimination under a work budget. |
| Can I avoid enumerating every case? | A [checked sum of ordered operator products](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#replay-a-million-ordered-words) or a [finite argument covering every stack height](#can-every-pair-work-while-the-triple-fails). |
| Does a pattern continue? | A [candidate law from samples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/src/encabulator_mcp/discovery.py), a proof for one trajectory or a minimal recurrence for every starting state of a supplied linear model. |
| How sharp is a bound? | [Optimization certificates](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/linear-program.mjs) for an optimum, infeasibility or unboundedness, and [checked intervals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#replay-intervals-independently) when a filter optimum remains unresolved. |
| Can I combine several results into one argument? | A [graph of analytical claims](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/GRAPH.md) with dependencies and outstanding premises, or a [portable proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/README.md) checked against a separately supplied goal. |
| Can another researcher pick up where I stopped? | A [portable case](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md) separates verified results, unmet objectives and open premises. An [interrupted run](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#recover-incomplete-work) can resume after rechecking saved evidence. |
| What if a calculation exceeds capacity? | For supported cases, the [recovery logic](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/src/encabulator_mcp/fallbacks.py) checks whether an alternative exact calculation applies and tells the caller what it can establish. |

### Mathematical domains

The full [Model Context Protocol (MCP) server](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) in this checkout exposes **157 tools**. Through `domain_call` alone, an agent can invoke **149 operations across 37 JavaScript domains**. The [analytical companion](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/analysis_cli.py) handles **20 analytical profiles**. The Rust core has **207 documented contracts**. These counts overlap.

<details>
<summary>Explore the mathematics by field</summary>

| Field | Examples and implementation |
| --- | --- |
| Algebra and number theory | [Real root isolation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/algebra.mjs), [Gröbner basis construction and ideal membership checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/ideal.mjs), [Dirichlet convolution](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/src/dirichlet.rs) and [Möbius sums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/finite-combinatorics/README.md). |
| Linear algebra and tensors | [Smith and Hermite forms](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/integer-lattice/README.md), [Schur complements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/src/schur_construct.rs), [tensor transformations, decomposition checks and rank bounds](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/tensors.mjs). |
| Algebraic topology | [Rational cycle classification and homology bases](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/homology.mjs), [integral homology and torsion](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/integer-lattice/src/homology.rs) for finite chain complexes. |
| Graphs and combinatorics | [Maximum flow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/maximum-flow.mjs), [spanning trees](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/spanning-trees.mjs), [matching](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/graph-construction.mjs) and [cellular automata](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/README.md). |
| Probability and geometry | [Markov absorption, stationary distribution checks, convex hulls and intersections](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/finite.mjs). |
| Spectral analysis | [Eigenvalue bounds and inertia](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/SPECTRAL.md), [Delayed observations and causal error bounds](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/LAPLACE.md), [Weil directions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/WEIL.md) and [exact complex arithmetic](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/exact-complex/README.md). |
| Dynamics and validated numerics | [Invariant boxes and contractions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/validated-real/src/dynamics.rs), [interval enclosures](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/validated-real/README.md) and [polynomial first integrals and Lyapunov functions in the ODE study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/verify.py). |

Use `domain_catalog` to inspect available operations and example inputs. Use `core_contracts` to look up a Rust operation’s domain, errors, tests and mathematical sources.

[Capability catalogue](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md) · [Domain manifest](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/src/encabulator_mcp/domains.json) · [Arithmetic limits](docs/NUMERICS.md)

</details>

## Mathematics in action

### Can every pair work while the triple fails?

Build a stack of 11-vertex cycles. At each gap, choose one of three edge patterns, encoded by the masks `5`, `199` and `341`. Let $Z$ be the number of even-sized independent sets minus the number of odd-sized ones.

Allow any two patterns, in any order, with repetitions. For each of the three pairs, the engine certifies $Z=1$ **at every height**. Allow all three and the sequence `199, 5, 341, 199` gives a five-layer stack with **$Z=23$**.

The [graph kit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/graphs/README.md) proves the positive cases by finding a smaller space of states that preserves the count. It checks the counterexample separately by counting on the original layers.

Run both cases from the repository root with Python 3.12.

```sh
python3 -IB research/kits/graphs/replay.py --alphabet 11 5 341
python3 -IB research/kits/graphs/replay.py --alphabet 11 5 199 341
```

### Can you predict a signal without knowing the full state?

You observe only $x$ in a three-variable system. Each step sends $(x,y,z)$ to $(2x+y+z,3y,3z)$. The first two readings are 1 and 6.

The initial values of the hidden variables satisfy $y_0+z_0=4$. Their sum triples at each step, so the next reading must be **24**. The engine finds a two-dimensional model and verifies the shortest recurrence that works for every starting state.

$$
x_{t+2}=5x_{t+1}-6x_t
$$

Change just the last update to $4z$. Now the next reading is $24+z_0$. Initial states $(1,4,0)$ and $(1,3,1)$ give the same first two readings, followed by 24 and 25 respectively. The [observable checker](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/src/encabulator_mcp/composition.py) can certify both the forced answer in the first model and the ambiguity in the second. [Reproduce both cases](#give-an-agent-a-research-problem).

### Which integers can follow 730?

Consider `2, 6, 19, 45, 110, 282, 730, …`. Assume the sequence obeys a monic linear recurrence with constant integer coefficients from the start, and that its minimum order over the rationals is four.

One valid rule predicts **1,860**. The [complete set of possibilities](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/archive/README.md#next-value-theorem) is $1860 + 231k$ for integer $k$. So **1,861 is impossible** and **2,091 is possible**. [Try another value](https://allfatherbi.com/research/riemann-encabulator/mathematics.html).

<a id="mathematics-that-eliminates-computation"></a>
<a id="find-an-exact-answer-with-incomplete-inputs"></a>

### Minimum rank in a billion dimensions

A positive semidefinite signal $A$ with trace at most 100 is hidden in a sum $S=A+B$. The disturbance $B$ is Hermitian and has at most 100 positive eigenvalues. The sum has trace at least 100 and squared Frobenius norm at most $1/100$.

By Cauchy–Schwarz, $S$ needs at least $100^2/(1/100)=1{,}000{,}000$ positive eigenvalues. The positive index of a sum is at most the sum of the positive indices. Since $B$ contributes at most 100, $A$ must have rank at least **999,900**. A diagonal example attains the bound. A [266-byte certificate](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md#6-construct-and-replay-the-python-certificate) lets you check the result.

Allow the positive eigenvalues of $B$ beyond the largest 100 to sum to at most one. That single unit lowers the [minimum possible rank](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/spectral/README.md#measurements-and-examples) to **980,001**. The actual signal may have higher rank in either case.

<details>
<summary>Run the Rust calculation and check the Python certificate</summary>

Run the [local example](docs/GETTING_STARTED.md#install-a-command) or install the analytic core with [Rust 1.100.1](docs/GETTING_STARTED.md#prerequisites) as shown below. Both routes print `999900`.

```sh
cargo +1.100.1 install --locked --version "=2.0.0-alpha.13" riemann-encabulator-2-analytic-core
analytic-core hidden-rank 1000000000 100 100 100 1/100
```

[Construct the Python proof and reject an altered witness](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md#6-construct-and-replay-the-python-certificate). For both cases, run `python3 -IB research/kits/spectral/replay.py` from the root of a current `main` checkout.

</details>

### Can a law from one field help solve a problem in another?

In a [recorded experiment](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/README.md#how-to-read-the-results), the search used an order-12 recurrence as a filter and found an order-14 law for a dynamical system. Its polynomial contained only even powers. The search kept those powers, fitted different coefficients and solved a held-out counting problem.

Removing either the filter or the learned pattern caused the search to miss that solution. The [two-step replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/LAWS.md#reproduce-the-archived-transfer) checks both new laws for validity and minimality. The [benchmark guide](#which-benchmark-answers-your-question) compares the search with conventional solvers on all 50 held-out systems.

<a id="mathematical-research-results"></a>
<a id="selected-contributions"></a>
<a id="mathematical-results"></a>
<a id="what-the-research-shows"></a>

## Research applications

### Research within this repository

| Study | Finding | Evidence and scope |
| --- | --- | --- |
| [Structure discovery](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/README.md) | The search certified minimal linear representations for all 72 original inputs. | It achieved 46 of 61 possible reductions under the original scoring rule. A disagreement about operator order affected 17 controls. |
| [Conjecture generation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/README.md) | The search produced recurrence laws, polynomial first integrals and Lyapunov functions. | [Independent checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/verify.py) test the proposed identities. [Lean proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#integer-trajectories) cover 24 of the sequence laws. |
| [Method transfer](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#reusing-a-learned-method) | A learned filter and a pattern of powers both contributed to a later solution. | [Intervention runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/analysis/controls.csv) test how the search found it. The target model supplies the evidence for the final law. |
| [Cellular automata](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#single-period-sampling) | For a translation-invariant binary rule of radius one and a width-four observable, testing all 1,848 labelled rings of length 12 with six changes between adjacent bits can establish conservation at every length. | The general sampling argument is a written proof. Separate [Rule 14 stability bounds](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#rule-14-stability) have Lean proofs. |

[Proof registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md) · [Prior work and attribution](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) · [Lean checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) · [Limitations](docs/LIMITATIONS.md)

<a id="julien-menets-independent-audit"></a>

### Research in external repositories

These projects combine the Encabulator with mathematical reasoning and project-specific code. The [prior-work review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) treats historical priority separately from verification.

| Project | Result | What was checked |
| --- | --- | --- |
| [Norrell stabilizer rank](https://github.com/HMarcusWH/norrell-stabilizer-rank#what-changed-in-each-round) | For 12 copies of the qutrit Norrell state, the best construction in the catalogue went from **252 to 231 to 230 terms**. | [Exact witnesses](https://github.com/HMarcusWH/norrell-stabilizer-rank#try-the-benchmark) establish finite upper bounds. The bound on the asymptotic exponent did not change. |
| [Sealed graph Lie algebra challenge](https://github.com/HMarcusWH/encabulator-menet-round-1#unsealed-results-and-independent-audit) | The submission matched all four targets, H1–H4. The H3 and H4 proofs extend beyond the supplied graphs. | Julien Menet rebuilt the H1 decomposition in Lean and accepted the H3 and H4 arguments as audited prose proofs. The formal audit remains incomplete. |
| [Graph Lie algebras and Ramsey theory](https://github.com/HMarcusWH/encabulator-menet-benchmark) | The earlier public study reproduced and extended results from two papers. | Its 4,922 tool calls and 686 compiled Lean exports belong to that reproduction study, separate from the sealed challenge. |
| [Zeta-23](https://github.com/HMarcusWH/zeta-23-lean) | The research reduced a spectral estimate to 2,048 rational inequalities and two finite Fourier estimates. | [Replay of 88 portable certificates](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md) checks those finite claims and rejects altered goals. The unbounded estimate for this spectral route remains open. |
| [Zeta-23, sixth route](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/sixth-route-investigation.md) | A comparison works when the bounds apply to the same witness, prices and scales. | RE2 checks the abstract argument and polynomial examples. Applying it to exclude excess still requires the upper bound for that model. |
| [Beilinson–Soulé](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/beilinson-soule-investigation.md) | Two ranks of flags can be checked in one rational system. | A filling or a separating witness answers the question for the supplied dictionary. The geometric identifications remain assumptions. |

[Replay three examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/tensor-transfer.md#run-the-three-cases) to see a single choice that works across several scenarios and two results that depend on explicit assumptions.

<a id="two-research-cycles"></a>
<a id="how-one-saved-term-becomes-four"></a>

<details>
<summary>How one saved term becomes four</summary>

Chris Hunt’s formula gives 256 terms at 12 copies. Combining known blocks gives 252. The two campaigns reduced the count to 231 and then 230.

The [14-copy result](https://github.com/HMarcusWH/norrell-stabilizer-rank/blob/d57f1269714f03c1fa3c5a92d1127ddb7dac2e89/round%202/block_search/tensor_envelope_final.csv) shows how reuse works. Round 2 cut the 11-copy construction from 139 terms to 138. Taking its tensor product with a four-term construction for three copies lowered the bound from **139 × 4 = 556** to **138 × 4 = 552**.

Across the [full catalogue](https://github.com/HMarcusWH/norrell-stabilizer-rank/tree/d57f1269714f03c1fa3c5a92d1127ddb7dac2e89/results), Round 2 lowered the Round 1 upper bound for **59 of the first 100** copy counts and **659 of the first 1,000**. Many improvements follow from the same few constructions. The constructions leave optimality open.

[Check the published witnesses](https://github.com/HMarcusWH/norrell-stabilizer-rank#try-the-benchmark) · [See which identities Lean checks](https://github.com/HMarcusWH/norrell-stabilizer-rank#software-roles-and-proof-scope) · [Replay the campaigns](https://github.com/HMarcusWH/norrell-stabilizer-rank#replay-the-original-campaigns)

</details>

<details>
<summary>What the sealed challenge established and what remains unchecked</summary>

On 20 December 2026, the [audit summary](https://github.com/HMarcusWH/encabulator-menet-round-1#unsealed-results-and-independent-audit) reported agreement with the [five-round submission](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/SUBMISSION.md) on the H1 decomposition, seven H2 dimensions and four Smith forms, 25 H3 dimensions and four H4 classifications. The released key matched the [prior SHA-256 commitment](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/audit/manifest_check.txt).

- **[H3 Block Theorem](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/H3/README.md).** The block decomposition leads to Theorem J. For every finite simple graph $G$, the dimension of $H^2(\mathfrak{n}_G,\mathfrak{n}_G)_{-2}$ can jump only in characteristics 2 and 3.
- **[H4 Theorem C](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-4/H4/README.md).** For a finite simple graph without isolated vertices, the associated integral Lie algebra is flattening-SNF rigid exactly when the whole graph is a threshold graph. Two disjoint edges [refuted](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-3/H4/README.md#the-witnesses) the [original conjecture](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-2/H4/README.md), which tested components separately.

The review covered the Git commit and accepted both arguments at level L3 under MESHUGAH-1.2. A fresh Mathlib build for rounds 4–5 and verification of the separate tarball remain outstanding. The [campaign](https://github.com/HMarcusWH/encabulator-menet-round-1#re-running) used [Encabulator MCP 0.2.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/2892cf71cf63761d4708c6916f24db4555e79e42), custom Python, mathematical reasoning and Lean.

In [Track 1 of the exchange](https://github.com/HMarcusWH/encabulator-menet-round-1/tree/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-1/Track1), the Linux replay checked all ten headline claims. The reviewer accepted four findings about the mutation records. The project corrected the [Stern argument](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/overlap/stern.md) at zero weight. A Windows replay failure also led to the removal of a Unix statistics dependency from [Rule 35 replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/finite/README.md).

</details>

<a id="scientific-evaluation"></a>
<a id="which-recurrence-solver-should-i-use"></a>
<a id="rust-performance"></a>

## Which benchmark answers your question?

[Alpha 13 comparison experiments](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/alpha13-comparisons/README.md) use SymPy, FLINT/Arb, Z3 and the Python MCP SDK to reproduce three workflows. The [matched comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md#seventeen-matched-questions) covers 17 questions. The two implementations agree on 13, RE2 gives tighter tail bounds on two, and RE2 leaves two open. The external implementation records a missing premise and a search with no hit for those two inputs. The specialized Python implementation is faster on these tasks. The comparison separates proof construction, independent replay and delivery through MCP.

[Rust benchmarks](docs/PERFORMANCE.md#rust-benchmarks) · [Research benchmarks](docs/PERFORMANCE.md#research-benchmarks)

### Current solver

[Alpha.12 benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/README.md) cover native Rust, installed tool calls and deterministic discovery. On 72 held-out cases adaptive selection decided 45 against 36 for the standard route. It used 84 attempts against 72 and left 27 cases unresolved. On the 50-target recurrence panel, direct planning with replay was slightly faster than automatic batching.

### Earlier solver studies

The [alpha.10 development benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/workflows/README.md) keep the original 48 questions separate from 21 budget and scope challenges. The opt-in completion-first planner decided **16 of 21** compared with 11 under the original policy. Two searches stayed open, two lacked required evidence and one input was invalid.

| Question | Measured result |
| --- | --- |
| [Did the solver decide the original questions?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs) | **48/48** across 24 templates. The 26 positive certificates and 22 obstructions matched the independent answers. The earlier run decided 40. |
| [Did the methods work with different parameters?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#additional-parameter-checks) | **327/327** additional distinct inputs, including 192 interacting complexes. These use the same templates and are counted separately. |
| [Could a second MCP client check the answers?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs) | **48/48** receipts matched without native workers. The reviewer rejected all 48 modified proofs and all 48 substitutions onto other requests. |
| [What did a solve cost?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#current-solver-and-transport-clocks) | On the primary panel the median was 12.28 ms offline and 244.93 ms over MCP. Independent review took 2.26 ms offline and 241.59 ms over MCP. |

From the repository root, run `python -IBS verification/measurements/pr64/closure.py` to check the original requests and their stored proofs with the Python standard library. The results are computational certificates. The [Lean workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CAUSAL-COMPRESSION.md) covers a narrower set of objectives.

### Published alpha.9 benchmarks

The [alpha.9 replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md) runs the earlier workloads against Rust `2.0.0-alpha.9` and MCP `0.7.0`. The [tables](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) give the timings, denominators and controls. The [replay guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#which-version-ran) pairs each original study with its alpha.9 replay. All times come from a shared Linux host.

| Question | Alpha.9 result | Comparison |
| --- | --- | --- |
| [Can RE2 recover a minimum recurrence?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#recurrence-and-request-timing) | **1,400/1,400** with exact fallback | Screening alone verified 1,171. Direct Hankel and Berlekamp–Massey each verified all 1,400. |
| [Does more search help?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#coverage-and-proof-outcomes) | **1,770/3,456** held-out goals at 600 units | The default found 1,554. Opt-in span search kept every hit and spent 7.9% more aggregate work. Both found 3,456 at 100,000 units. |
| [Do duplicate LP columns matter?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#coverage-and-proof-outcomes) | **96/96** certificates with two solves | PR 58 certified 26/96 with reduction. Full columns certified 1/96 in both runs. |
| [Can the planner prove the collinear Gram case?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/proof.json) | **4/4** routes established the claim | Each route rejected both wrong goals. Three routes still stopped at the single-unit budget. |
| [How much faster is sparse replay?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#sparse-replay-against-pr-58) | **62.26–70.60×** for 512 sparse directions in two runs | At 16 directions the range was 2.46–2.61×. The dense control measured 1.02–1.06×. |
| [What does a fresh process cost?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#workflow-comparisons) | Rank-six replay sped up **8.66–8.78×** in process | With a fresh process per certificate the speedup was 4.17–4.51×. |
| [How does Rust compare with alpha.8?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#rust-calls) | Median paired change of **−0.73%** across 19 core calls and **−0.51%** across 29 profile calls | Use the individual workload rows. These small shifts do not establish an overall speedup. |
| [Should I batch requests?](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#recurrence-and-request-timing) | Transfer-first search over 50 targets took **2.650 s** with replay in a batch and **2.998 s** separately | All four methods verified all 50. Batched automatic selection took 2.438 s and direct fitting took 2.634 s. |

For a mathematical claim, start with the [proof or witness](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md). The [research studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/README.md) distinguish reruns of disclosed tasks from original blind evaluations. The [campaign records](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#research-outcomes) preserve the cases where a route missed, stopped or abstained.

<details>
<summary>Why the theorem study reports both 50/71 and 51/71</summary>

Recursive Rust and a Python implementation of the same strategy using SymPy returned identical proposals. An independent checker verified **50 results** (31 sequence laws and 19 differential-equation results). The [24 Lean proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#integer-trajectories) cover a subset of those 31 laws.

The [extra proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/data/predictions.json) came from an order-11 recurrence. Single-pass Rust tried higher orders directly. The hybrid method recovered the same law through a generating function. Both reached **51/71** on the [same blinded tasks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/theorems/README.md#findings).

</details>

[Study protocols](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/PROTOCOLS.md) · [Original experiments and controls](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/README.md#read-the-original-studies)

[Solver guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RECURRENCE_SOLVERS.md) · [Matched inputs](docs/PERFORMANCE.md#recurrence-solvers-on-matched-inputs) · [Ratio replay](docs/PERFORMANCE.md#native-ratio-replay) · [Release comparison](docs/PERFORMANCE.md#published-source-versus-alpha3) · [Reproduce the comparisons](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/README.md)

<a id="try-the-engine"></a>

## Run as an MCP server

For the planner, research cases and full MCP catalogue, [select the alpha.13 source](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md#select-the-source). Use Linux x86-64 or WSL2 with Python 3.12, pip, venv, a C linker and internet access. Run this from the repository root.

```sh
python3 -I companions/mcp/install.py --full
```

A successful full installation passes every listed tool’s example. Append `--codex` for Codex CLI registration or [connect your client](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#connect-a-client) using the generated configuration. The [installation guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) also covers a Linux bundle and a 60-tool Python base for Windows, macOS and Linux.

### Choose a workflow from the connected client

Start with `engine_status` and no arguments to check which backends are available. For a smaller response, call it with the arguments below. A client with resource support can also read `encabulator://guide`.

| Task | Arguments to `engine_status` | What to do next |
| --- | --- | --- |
| Find a workflow | `{"guide":"start"}` | Choose a task in the active profile and inspect its review step. |
| Check whether the same coefficients solve two blocks | `{"guide":"solver:q_sparse"}` | Keep the returned `arguments`. Send them unchanged to `goal_plan` and `goal_solve`. The example verifies a negative answer. |
| Try the automatic fallback | `{"guide":"solver:auto_chain_exact"}` | Keep the goal unchanged. One attempt leaves the example open. A second attempt certifies a gap. |
| Compress filtered cochains | `{"guide":"composition:integral_schur"}` | With `--profile solver-composition`, plan, solve and check the full proof against the retained request. One pair cancels and the order-two obstruction survives. |
| Check a compressed tower | `{"guide":"shtuka:compressed_tower"}` | Keep the arguments, solve and check the evidence. Compare both schedules and inspect outstanding obligations. |

In the current checkout, call `engine_status` with `{"guide":"shtuka:compressed_tower"}` to run a [finite absolute shtuka comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#finite-absolute-shtukas). The `shtuka` tool connects the filtered page schedule to condition discovery, integral Schur compression and translated Boardman towers. Build the matching wheel and native binary from this checkout.

The default profile has 157 tools. The [composition profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#compose-several-checked-steps) has twelve, including `composition_plan`, `composition_solve` and `linked_review`. Start it with `./.mcp-local/venv/bin/encabulator-mcp --profile solver-composition` or append `"--profile", "solver-composition"` to the generated client arguments. A review-only installation can check a computational proof even without the Rust producer. For a Lean certificate, follow the [offline workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md#run-and-replay).

### Give an agent a research problem

The graph experiment works with either installation. Paste this into a connected client.

> Call `engine_status`. Use `graph_stack` at width 11 to test each pair of masks from `[5, 199, 341]`. Before testing all three, state the conjecture suggested by the pair results. Then test the triple. If it fails, give the exact sequence of masks, the number of layers and the signed count. Remove each mask in turn and explain the scope of each positive result. Save the inputs, outputs and the claim that survived.

[Compare your result](#can-every-pair-work-while-the-triple-fails) · [Browse the tool reference](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#tool-reference)

<details>
<summary>Reproduce the hidden-state experiment</summary>

> Call `discover_quotient` with the input below. Keep the original problem and pass it with the returned `evidence` to `check_quotient`. Call `discover_recurrence` with the operator as `matrix` and the target as `output`, omitting `initial`. Report the smallest recurrence valid for every start.
>
> `{"problem":{"kind":"observable","dimension":3,"operators":[[["2","1","1"],["0","3","0"],["0","0","3"]]],"rows":[["1","0","0"],["2","1","1"]],"rhs":["1","6"],"target":["1","0","0"],"word":[0,0]},"route":"quotient"}`
>
> Change only the bottom-right matrix entry from `"3"` to `"4"` and repeat. If the third observation becomes ambiguous, use the returned point and direction to construct two compatible initial states with different predictions.

</details>

<details>
<summary>Classify every possible next integer after 730</summary>

> Call `prefix_continuations` with `{"prefix":[2,6,19,45,110,282,730],"taps":[-4,-2,0,-2,1],"target":1861}`. Repeat with target 2091. Report the full set of possible next integers and explain both verdicts.

[Check the answer](#which-integers-can-follow-730)

</details>

<details>
<summary>Transfer a law to another model with the full installation</summary>

> Call `engine_status`. Then call `native_transfer` with the following input. Explain what the doubling law removes from the target sequence. Report the new factor, the verified recurrence and whether it is minimal for this starting state.
>
> `{"taps":["-2","1"],"target":{"matrix":[["2","0"],["0","3"]],"output":["1","1"],"initial":["1","1"]},"method":"filter","count":6,"max_order":1}`

The target is $y_n=2^n+3^n$. It begins `2, 5, 13, 35, …`. Subtracting twice each term from the next leaves `1, 3, 9, …`. This cancels $2^n$. The tool finds the tripling factor `["-3","1"]` and verifies the minimal law $y_{n+2}=5y_{n+1}-6y_n$ on this orbit.

</details>

[Try a Python-only workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#try-a-mathematical-workflow) · [Check a changed observation with Lean](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#exercise-the-full-installation) · [Current tool reference](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#tool-reference) · [Recorded examples for MCP 0.3.0](https://allfatherbi.com/research/riemann-encabulator/)

### Continue a research campaign

After the [full installation](#run-as-an-mcp-server), run the [doubling and tripling experiment](#what-changes-when-you-reuse-a-method) from the repository root. No AI client is needed.

```sh
./.mcp-local/venv/bin/python -IB companions/mcp/tests/continuity_demo.py
```

Look for `planner_only`, a complete replay of the moved case, `nonminimal` on the changed target and `prior_miss_on_same_input` on the repeat. To test a separate reviewer installation, append `--reviewer /path/to/base/bin/python`. The [handoff guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/research-continuity.md) explains the checks.

1. **Keep the original goal.** Set the [scope, conclusion and allowed premises](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#decide-what-the-calculation-must-establish) before searching.
2. **Generate and check evidence.** Discover the available routes with `case_adapters`. Use `case_propose` where supported and `case_replay` with your goal. Inspect `objectives.complete` and the remaining assumptions. A conditional result can meet a conditional objective.
3. **Check the argument.** Distinguish a [checked inference](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#check-the-relationship-between-results) from a search hint. Change a premise and see which conclusions survive.
4. **Preserve the case.** [Move or resume it offline](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#hand-off-a-case-and-the-next-experiment), compare revisions with `diff` and use `next` to identify outstanding work. Save the method separately to try it on another model.

<a id="check-a-calculation-from-a-research-paper"></a>

## What the repository adds

The [architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) separates search from verification. Python and Rust workers search for reductions and laws. The [Node.js planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/planner.mjs) constructs proofs for 11 supported families. Callers can check portable proofs against a separately supplied goal using [Python](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/python-sdk/README.md) or [Rust and WebAssembly](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/README.md). [Lean checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) cover specific propositions.

The [source checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) includes datasets, study runners and seven research kits. The [twelve Rust crates](#what-the-rust-crates-do) are versioned separately from MCP. A [build at the repository root](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#1-check-out-the-release-and-build-the-core) compiles the Rust core alone.

**Replay the research.** From the root of a current checkout with Python 3.12, run `python3 -IB research/kits/replay.py --stdlib` for four studies. The [full replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#replay-the-research-kits) adds both stability studies on Linux with NumPy and SciPy. [Browse all seven kits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/README.md) and their [proofs and limits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#research-kits).

<details>
<summary>Check a filter optimum in the alpha.13 checkout</summary>

From the [release checkout](docs/GETTING_STARTED.md#install-from-a-local-checkout), run the two Python commands below. The clone and change of directory are for a fresh checkout.

```sh
git clone --branch v2.0.0-alpha.13 https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
python3 -B companions/discovery/strategy_cli.py qa/integration/filter/tie.json --policy research --write-evidence tie.proof.json
python3 -B companions/discovery/strategy_check.py qa/integration/filter/tie.json tie.proof.json
```

Look for `verified` and then `accepted` with value **1**. Keep the proof and [change the input](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#check-the-wrong-problem) to see the checker reject it. In the [63-case arithmetic panel](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#replay-intervals-independently), the checker established 39 optimum proofs, one interval with equal endpoints and 23 strict intervals. [Refinement](docs/PERFORMANCE.md#proof-construction-and-filter-bounds) narrowed all 23, reducing the largest relative gap from 9.97 × 10⁻⁸ to 1.09 × 10⁻¹⁵.

</details>

## Limits and open questions

Search is bounded by the supported input types, arithmetic limits and work budget. The learning experiment generates instructions from an existing set of operations. Adding a new operation still requires research and engineering. [Proof scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md#which-checks-are-independent) varies by method.

**How much does live tool access help an AI research agent?** The eight-task study supplied fixed proposals. A controlled comparison would give the same agent equal budgets on unseen tasks, vary only live access to the Encabulator and have independent reviewers score the work blind.

Other [open questions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ROADMAP.md) include how to choose a solver efficiently, prove that a recurrence has the fewest nonzero terms and locate a bad observation under a stated error model.

[Known limitations](docs/LIMITATIONS.md) · [Recorded obstructions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/qa/integration/obstructions/index.json) · [Prior work and attribution](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md)

## Quick start

For a source build, follow the [local Rust example](docs/GETTING_STARTED.md#install-from-a-local-checkout) with the alpha.13 source. The commands below use the [Rust core](CRATE.md) from crates.io. For research, start with the [MCP installer](#run-as-an-mcp-server) or [research kits](#what-the-repository-adds).

With rustup and a host linker installed, create a small application.

```sh
rustup toolchain install 1.100.1 --profile minimal
cargo +1.100.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Add this line to the existing `[dependencies]` table in `Cargo.toml`. For a local checkout, follow the [path dependency example](docs/GETTING_STARTED.md#install-from-a-local-checkout). In Rust, import the library as `riemann_encabulator`.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.13"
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

<a id="choose-a-task"></a>
<a id="explore-the-engine"></a>
<a id="here-is-what-you-can-do-with-it"></a>
<a id="use-the-right-mathematical-object"></a>

## Documentation

[Documentation index](docs/README.md) · [Capabilities and limits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md) · [Release evidence](#release-status-and-evidence)

| I want to… | Start here | Go deeper |
| --- | --- | --- |
| Connect an AI agent | [Install and connect](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md) | [Tool reference](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#tool-reference) · [Save, transfer and recheck laws](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/LAWS.md) |
| Write a Rust program | [Getting started](docs/GETTING_STARTED.md) · [All twelve crates](#what-the-rust-crates-do) | [45 topic guides](docs/README.md#learn-by-task) · [65 runnable programs](docs/COOKBOOK.md) · [API](docs/API.md) |
| Check mathematical assumptions | [Foundations](docs/MATHEMATICAL_FOUNDATIONS.md) · [Specification](docs/SPEC.md) | [Numerics](docs/NUMERICS.md) · [Limits](docs/LIMITATIONS.md) · [Deferred operations](docs/DEFERRED_OPERATIONS.md) |
| Start a research project | [Seven kits](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/README.md) · [Research methods](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md) | [Discovery tools](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/README.md) · [Strategy guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/strategy/GUIDE.md) · [Research arithmetic](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_ARITHMETIC.md) |
| Continue a research case | [Walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/research-continuity.md) · [Portable cases](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md) | [Offline proposals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASE-PROPOSALS.md) · [Recurrence planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/PLANNER.md) · [Transfer studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/tensor-transfer.md) |
| Trace a result to its proof | [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md) · [Lean checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) | [From paper to code](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_EXTRACTION_MAP.md) · [Prior work](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) · [Provenance](docs/PROVENANCE.md) |
| Build and check a certificate | [End-to-end replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) · [Proof domains](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/domains/README.md) | [Node planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-runtime/README.md) · [Python SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/python-sdk/README.md) · [Rust and WASI verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/README.md) |
| Compare methods | [Experiments](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/README.md) · [Protocols](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/PROTOCOLS.md) | [Solver selection](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RECURRENCE_SOLVERS.md) · [Reproduction scripts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/README.md) · [Performance](docs/PERFORMANCE.md) |
| Extend the engine | [Architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) · [Design decisions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/README.md) | [Integrated build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) · [Verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/README.md) · [Integration tests](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/qa/integration/README.md) · [Roadmap](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ROADMAP.md) |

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

- **Current qualification** · [Alpha.13 checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13_RELEASE_CHECKLIST.md) · [Production checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md) · [Expansion status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md)
- **Historical evidence** · [Development archive](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/HISTORY.md) · [P18a Lean source audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/p18a/source.md) · [1.x review template](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INDEPENDENT_REVIEW.md) · [1.0 checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_CHECKLIST.md)

</details>

### What the Rust crates do

The registry links select alpha.13. Use the [local packages](docs/GETTING_STARTED.md#install-from-a-local-checkout) for a source build. The [solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/solver/README.md) and native MCP worker build separately from the twelve crates.

| Install | Use it for |
| --- | --- |
| [Core](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.13) | The [core library](CRATE.md) handles exact fractions, matrices, polynomials, finite trees and certificates. It supports `no_std`, uses caller-owned buffers, has no external dependencies and forbids unsafe code. |
| [Six arithmetic profiles](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/OPTIONAL_PROFILE_PACKAGES.md) | [Integer lattices](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/integer-lattice/README.md), [Gaussian rationals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/exact-complex/README.md), [combinatorics](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/finite-combinatorics/README.md), [multivariate polynomials](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/multivariate/README.md) and [validated real intervals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/validated-real/README.md) support `no_std`. [Arbitrary precision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/arbitrary-precision/README.md) uses heap storage and explicit budgets, and certifies rank, kernels and solutions of large sparse rational matrices. |
| [Two libraries with commands](docs/GETTING_STARTED.md#install-a-command) | [`analytic-core`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/analytic-core/README.md) checks Fourier and rank constraints. [`encabulator-proof-verifier`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/README.md) checks a supplied proof against your goal and policy. |
| [Three recurrence libraries](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/MATHEMATICAL_COMPANIONS.md) | [Discover a law](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/rust/README.md) from a model, [verify minimality](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/theorems/README.md), then [save and reuse it](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/accumulation/README.md) on another model. |

[Four native APIs in alpha.8](docs/API.md#native-research-apis-in-alpha8) bring signed Möbius sums, polynomial-ratio forecasts, stored-law screening and an opt-in filter policy to existing crates. All four run directly in Rust.

<a id="try-the-twelve-crate-candidate"></a>
<a id="development-and-research"></a>
<a id="five-earlier-proof-compositions-in-zeta-23"></a>
<a id="license-and-citation"></a>

### Release status and evidence

[Release checks and upgrades](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) · [Build and test](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) · [Contribute](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Cite the [exact revision and result](CITATION.cff). [Provenance and the six Zeta-23 routes](docs/PROVENANCE.md#current-research-reading-list) · [Apache-2.0](LICENSE) · [Notice](NOTICE)

## Acknowledgements and Third-Party Contributions

Special thanks to **Julien Menet**, creator of [nilplie](https://github.com/rrtrytcg/nilplie), for architectural ideas and mathematical foundations that informed the development of the Encabulator.

Selected architectural primitives inspired by nilplie have been adapted and extended within our own research and computational framework.

Credit for the original contributions remains with their respective author.

The nilplie project is distributed under the MIT License.

Copyright © 2026 Julien Menet.
