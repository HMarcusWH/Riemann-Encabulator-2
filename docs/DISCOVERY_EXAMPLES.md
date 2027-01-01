# How RE2 finds and reuses a mathematical argument

[Project](../README.md) · [Guides by task](README.md) · [Complete document index](DOCUMENT_INDEX.md)

Start with a [pairwise consistency problem](#can-every-pair-work-while-the-triple-fails), [predict a reading](#can-you-predict-a-signal-without-knowing-the-full-state) or [bound a hidden rank](#minimum-rank-in-a-billion-dimensions). The [agent examples](AGENT_EXAMPLES.md) show how to try the same questions in a client.

## Why build the Encabulator?

**Can solving one mathematical problem change how we solve the next?**

A proof can tell you which variables matter, which assumptions you can weaken or which cases you never need to enumerate. To use that insight elsewhere, you need to know why it worked and which parts of the argument survive a change of problem.

The Encabulator grew out of [research on the Riemann Hypothesis](PROVENANCE.md). The same workflow now applies to [recurrences, graph counts and other problems](#mathematics-in-action). The [research results](RESEARCH_APPLICATIONS.md#research-applications) link each claim to its source and review status.

[Interactive mathematics](https://allfatherbi.com/research/riemann-encabulator/mathematics.html) · [From research papers to code](RESEARCH_EXTRACTION_MAP.md) · [Results and proofs](../THEOREMS.md)

<a id="from-discovery-to-reusable-mathematics"></a>
<a id="reuse-a-result-on-an-unseen-system"></a>

## How discovery accumulates

The [architecture](ARCHITECTURE.md) separates search from verification. Python and Rust workers search for reductions and laws. The [Node.js planner](../companions/proof-runtime/planner.mjs) constructs proofs for 11 supported families. Callers can check portable proofs against a separately supplied goal using [Python](../companions/python-sdk/README.md) or [Rust and WebAssembly](../companions/proof-verifier/README.md). [Lean checks](LEAN_CHECKS.md) cover specific propositions.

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

A counterexample refutes a claim. A failed proof attempt leaves it open. The [proof graph](../companions/discovery/analysis/proof_graph.py) carries unresolved assumptions into every conclusion that depends on them.

The project supports three kinds of reuse.

1. **Reuse a result.** Save a verified recurrence with its source model. The [law bank](../companions/mcp/LAWS.md#save-reload-and-transfer-a-result) rechecks validity and minimality on reload. The client keeps the models and snapshot between calls.
2. **Learn a search method.** In the [accumulation experiment](../research/accumulation/learn.py), the engine turns a verified law into a filter or a pattern of powers to try elsewhere. It tests each instruction on a fresh synthetic system before admitting it. The [search policy](../research/accumulation/policy.py) uses past outcomes to rank later attempts.
3. **Implement a new capability.** Researchers and AI agents generalize an argument, identify the inputs it needs and implement a solver and checker. The [spectral case study](SPECTRAL_LINEAGE_CASE_STUDY.md) follows this process from the source inequality to a replayable certificate.

**A saved method changes what the engine tries. Every new target still needs its own evidence.**

**A successful check can still leave the question open.** In the [signed reconstruction walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8f62b8da511d9404dcdd9f0f69584643a788719/docs/RESEARCH_METHODS.md#does-the-evidence-answer-the-question), a reviewer verifies a 557-term chain against 1,796 rows. Change the request to require a direct witness and the same evidence leaves that objective unmet. A research campaign can record both facts and continue from the missing step.

### What changes when you reuse a method?

Take a system with two coordinates. One doubles at each step and the other triples. Start both at 1 and observe their sum. Give the [recurrence planner](../companions/mcp/PLANNER.md) just three terms for fitting, `2, 5, 13`, and keep the system itself for verification.

| Experiment | What happens |
| --- | --- |
| Fit directly | Three terms are insufficient for the direct solver to determine a second-order law. |
| Reuse doubling | Subtract twice each term from the next. The residual `1, 3` suggests tripling. The model check proves $y_{n+2}=5y_{n+1}-6y_n$ and establishes minimality for this starting state. |
| Start the first coordinate at zero | The old law still holds. With eight terms the planner rejects it as nonminimal and verifies the shorter $y_{n+1}=3y_n$. |
| Repeat the changed problem | The saved history tells the planner to try the direct fit first. The new answer still has to pass verification. |

[Run the demonstration](AGENT_EXAMPLES.md#continue-a-research-campaign) to move the case to a reviewer, recover the method and repeat the experiment. The three observations alone cannot establish the infinite law.

## What the Encabulator can do

| Research question | What the engine can return |
| --- | --- |
| Can I discard variables without changing the answer? | A [minimal linear quotient](../companions/discovery/discover.py) that preserves selected outputs, or a [reduced polynomial system](../companions/discovery/strategy/poly.py) with identities checked in the original coordinates. |
| Do my observations determine the quantity I want? | A [certificate](../companions/discovery/verify.py) giving the forced value, a direction along which it varies, or a contradiction in the observations. |
| Which strategy fits the problem? | The [strategy engine](../companions/discovery/strategy/engine.py) can split systems into blocks, exploit matrix structure, reuse a reduction or try direct elimination under a work budget. |
| Can I avoid enumerating every case? | A [checked sum of ordered operator products](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/RESEARCH_METHODS.md#replay-a-million-ordered-words) or a [finite argument covering every stack height](#can-every-pair-work-while-the-triple-fails). |
| Does a pattern continue? | A [candidate law from samples](../companions/mcp/src/encabulator_mcp/discovery.py), a proof for one trajectory or a minimal recurrence for every starting state of a supplied linear model. |
| How sharp is a bound? | [Optimization certificates](../companions/proof-runtime/domains/linear-program.mjs) for an optimum, infeasibility or unboundedness, and [checked intervals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/RESEARCH_METHODS.md#replay-intervals-independently) when a filter optimum remains unresolved. |
| Can I combine several results into one argument? | A [graph of analytical claims](../companions/discovery/analysis/GRAPH.md) with dependencies and outstanding premises, or a [portable proof](../companions/proof-runtime/README.md) checked against a separately supplied goal. |
| Can another researcher pick up where I stopped? | A [portable case](../companions/discovery/CASES.md) separates verified results, unmet objectives and open premises. An [interrupted run](../companions/discovery/CASES.md#recover-incomplete-work) can resume after rechecking saved evidence. |
| What if a calculation exceeds capacity? | For supported cases, the [recovery logic](../companions/mcp/src/encabulator_mcp/fallbacks.py) checks whether an alternative exact calculation applies and tells the caller what it can establish. |

### Mathematical domains

The full [Model Context Protocol (MCP) server](../companions/mcp/README.md) in this checkout exposes **157 tools**. Through `domain_call` alone, an agent can invoke **149 operations across 37 JavaScript domains**. The [analytical companion](../companions/discovery/analysis/analysis_cli.py) handles **20 analytical profiles**. The Rust core has **207 documented contracts**. These counts overlap.

<details>
<summary>Explore the mathematics by field</summary>

| Field | Examples and implementation |
| --- | --- |
| Algebra and number theory | [Real root isolation](../companions/proof-runtime/domains/algebra.mjs), [Gröbner basis construction and ideal membership checks](../companions/proof-runtime/domains/ideal.mjs), [Dirichlet convolution](../src/dirichlet.rs) and [Möbius sums](../profiles/finite-combinatorics/README.md). |
| Linear algebra and tensors | [Smith and Hermite forms](../profiles/integer-lattice/README.md), [Schur complements](../src/schur_construct.rs), [tensor transformations, decomposition checks and rank bounds](../companions/proof-runtime/domains/tensors.mjs). |
| Algebraic topology | [Rational cycle classification and homology bases](../companions/proof-runtime/domains/homology.mjs), [integral homology and torsion](../profiles/integer-lattice/src/homology.rs) for finite chain complexes. |
| Graphs and combinatorics | [Maximum flow](../companions/proof-runtime/domains/maximum-flow.mjs), [spanning trees](../companions/proof-runtime/domains/spanning-trees.mjs), [matching](../companions/proof-runtime/domains/graph-construction.mjs) and [cellular automata](../research/kits/overlap/README.md). |
| Probability and geometry | [Markov absorption, stationary distribution checks, convex hulls and intersections](../companions/proof-runtime/domains/finite.mjs). |
| Spectral analysis | [Eigenvalue bounds and inertia](../companions/discovery/analysis/SPECTRAL.md), [Delayed observations and causal error bounds](../companions/discovery/analysis/LAPLACE.md), [Weil directions](../companions/discovery/analysis/WEIL.md) and [exact complex arithmetic](../profiles/exact-complex/README.md). |
| Dynamics and validated numerics | [Invariant boxes and contractions](../profiles/validated-real/src/dynamics.rs), [interval enclosures](../profiles/validated-real/README.md) and [polynomial first integrals and Lyapunov functions in the ODE study](../research/theorems/verify.py). |

Use `domain_catalog` to inspect available operations and example inputs. Use `core_contracts` to look up a Rust operation’s domain, errors, tests and mathematical sources.

[Capability catalogue](../CAPABILITIES.md) · [Domain manifest](../companions/mcp/src/encabulator_mcp/domains.json) · [Arithmetic limits](NUMERICS.md)

</details>

## Mathematics in action

### Can every pair work while the triple fails?

Build a stack of 11-vertex cycles. At each gap, choose one of three edge patterns, encoded by the masks `5`, `199` and `341`. Let $Z$ be the number of even-sized independent sets minus the number of odd-sized ones.

Allow any two patterns, in any order, with repetitions. For each of the three pairs, the engine certifies $Z=1$ **at every height**. Allow all three and the sequence `199, 5, 341, 199` gives a five-layer stack with **$Z=23$**.

The [graph kit](../research/kits/graphs/README.md) proves the positive cases by finding a smaller space of states that preserves the count. It checks the counterexample separately by counting on the original layers.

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

Change just the last update to $4z$. Now the next reading is $24+z_0$. Initial states $(1,4,0)$ and $(1,3,1)$ give the same first two readings, followed by 24 and 25 respectively. The [observable checker](../companions/mcp/src/encabulator_mcp/composition.py) can certify both the forced answer in the first model and the ambiguity in the second. [Reproduce both cases](AGENT_EXAMPLES.md#give-an-agent-a-research-problem).

### Which integers can follow 730?

Consider `2, 6, 19, 45, 110, 282, 730, …`. Assume the sequence obeys a monic linear recurrence with constant integer coefficients from the start, and that its minimum order over the rationals is four.

One valid rule predicts **1,860**. The [complete set of possibilities](../research/kits/archive/README.md#next-value-theorem) is $1860 + 231k$ for integer $k$. So **1,861 is impossible** and **2,091 is possible**. [Try another value](https://allfatherbi.com/research/riemann-encabulator/mathematics.html).

<a id="mathematics-that-eliminates-computation"></a>
<a id="find-an-exact-answer-with-incomplete-inputs"></a>

### Minimum rank in a billion dimensions

A positive semidefinite signal $A$ with trace at most 100 is hidden in a sum $S=A+B$. The disturbance $B$ is Hermitian and has at most 100 positive eigenvalues. The sum has trace at least 100 and squared Frobenius norm at most $1/100$.

By Cauchy–Schwarz, $S$ needs at least $100^2/(1/100)=1{,}000{,}000$ positive eigenvalues. The positive index of a sum is at most the sum of the positive indices. Since $B$ contributes at most 100, $A$ must have rank at least **999,900**. A diagonal example attains the bound. A [266-byte certificate](SPECTRAL_LINEAGE_CASE_STUDY.md#6-construct-and-replay-the-python-certificate) lets you check the result.

Allow the positive eigenvalues of $B$ beyond the largest 100 to sum to at most one. That single unit lowers the [minimum possible rank](../research/kits/spectral/README.md#measurements-and-examples) to **980,001**. The actual signal may have higher rank in either case.

<details>
<summary>Run the Rust calculation and check the Python certificate</summary>

Run the [local example](GETTING_STARTED.md#install-a-command) or install the analytic core with [Rust 1.100.1](GETTING_STARTED.md#prerequisites) as shown below. Both routes print `999900`.

```sh
cargo +1.100.1 install --locked --version "=2.0.0-alpha.15" riemann-encabulator-2-analytic-core
analytic-core hidden-rank 1000000000 100 100 100 1/100
```

[Construct the Python proof and reject an altered witness](SPECTRAL_LINEAGE_CASE_STUDY.md#6-construct-and-replay-the-python-certificate). For both cases, run `python3 -IB research/kits/spectral/replay.py` from the root of a current `main` checkout.

</details>

### Can a law from one field help solve a problem in another?

In a [recorded experiment](../research/accumulation/README.md#how-to-read-the-results), the search used an order-12 recurrence as a filter and found an order-14 law for a dynamical system. Its polynomial contained only even powers. The search kept those powers, fitted different coefficients and solved a held-out counting problem.

Removing either the filter or the learned pattern caused the search to miss that solution. The [two-step replay](../companions/mcp/LAWS.md#reproduce-the-archived-transfer) checks both new laws for validity and minimality. The [benchmark guide](BENCHMARK_GUIDE.md#which-benchmark-answers-your-question) compares the search with conventional solvers on all 50 held-out systems.

## Changes across recent releases

[Alpha 13](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/ALPHA13.md) adds 62 operations across 16 [calculus families](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/SOLVER_CALCULUS.md) and 18 compositions. Six moments on [0, 5] now suffice to certify an attainable interval of width **1/777** for a weighted infinite sum. [Replay both endpoints](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/ALPHA13.md#recover-the-sharp-sum) and inspect the altered-input controls.

* For a lagged recurrence, the extremal prefix and a separate tail calculation lower the upper bound by **43.74%** on the benchmark input. The general estimate remains available.
* A level-307 replay checks the full and positive energy separately and applies a structured operator to 34,423 coordinates. The two complete physical parity certificates remain open.
* MCP 0.11.0 adds W71–W88 and J09–J11. Use [the version table](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/ALPHA15.md#compatible-components) when moving a proof between installations.

**[Alpha.12](ALPHA12.md)** adds 50 finite absolute shtuka operations through one MCP tool. You can compare a tower before and after Schur compression, inspect the Boardman conditions and replay the evidence on a second installation. The result identifies any convergence assumptions that remain open.

[Alpha.12 benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/README.md) compare separate calls, batches and shared work. On 24 blocks the window returned 293,105 bytes against 402,120 separately, with identical expanded witnesses. [Earlier alpha.11 evidence](../verification/measurements/alpha11/README.md) covers a separate 240-question Lean campaign.

**One question can constrain several calculations.** In [this example](GETTING_STARTED.md#check-a-composed-answer), solving $u+v=1$ gives one possible answer, $(1,0)$. Add $v=1$ and only $(0,1)$ works for both. The planner finds a common witness and the checker tests it against both equations.

**[End-to-end results, 28 December 2026](../verification/measurements/pr64/README.md)** · RE2 decided **48 of 48** generated requests across 24 templates. The 26 positive certificates and 22 checked obstructions matched their independent calculations. Both installed MCP and offline review reproduced every receipt. These two parameter sets exercise the same families. The result measures regression coverage within those families. [Replay the proofs with Python alone](../verification/measurements/pr64/README.md#replay-the-48-proofs). The [Rust comparison](../verification/measurements/pr64-rust/RESULTS.md) covers the 19 core and 29 profile calls shared with alpha.9.

The [single-goal solver](SOLVER.md) can also show that a shared solution is impossible. A checked obstruction answers a decision question. A request for a positive witness remains unmet.

Call `engine_status` with `{"guide":"start"}` for the workflows in your session. Use `{"guide":"workflows"}` to browse 88 mathematical workflows, eight fallback guides and eleven linked sequences. For example, `{"guide":"workflow:W12"}` walks through finding a conflict and checking a repair against the original labels. For one goal, use `goal_plan`, then `goal_solve` and `case_replay`. The 70 routes for 57 goal kinds include joint flags, finite page ranks, signed elliptic grids, finite Zeta experiments, graded complexes, K-theory coordinates, bounded operad actions, spectral pages and [Boardman convergence for presented infinite families](BOARDMAN.md). Use the [matching MCP installation](../README.md#run-as-an-mcp-server) for these workflows.

For a question with several premises, use the [automatic composition planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/SOLVER_COMPOSITION.md). It checks that the pieces use the same mathematical objects and witnesses. The optional `solver-composition` MCP profile adds `composition_plan`, `composition_solve` and `linked_review` in this checkout. An [offline Lean example](COMPOSITION-LEAN.md) starts from a filtered complex with no uniform last page and verifies strong convergence degree by degree.

<details>
<summary>Filtered complexes, torsion and infinite families</summary>

For which weights does a shift on a direct sum have a filtered inverse? The [condition discovery example](CONDITION-DISCOVERY.md) derives $ab=0$ on a two-state cycle. It also checks why changing the support to a product changes the answer. Use `{"guide":"condition:parametric"}` in the composition profile to try it.

The [integral compression workflow](INTEGRAL-COMPRESSION.md) finds cancellable pairs in filtered integer cochains and retains torsion. For a finite complex or an indexed family, the offline verifier can rebuild the submitted maps in Lean and check the induced isomorphisms on spectral pages and both Boardman obstruction groups.

For [interacting periods](CAUSAL-COMPRESSION.md), try `engine_status` with `{"guide":"composition:causal_complex"}`. The example reduces an infinite differential to twice the right shift. Its inverse step works on a completed product but sends a single impulse outside the direct sum. On the direct sum, a separate projection proves the target incomplete. The solver can also discover a block pivot, undo polynomial shears, [check maps of presented groups](../companions/solver/examples/composition/presented_map.json) and [compute periodic tower obstructions](../companions/solver/examples/composition/integral_tower.json).

</details>
