# Executable capabilities

[Alpha 15](docs/ALPHA15.md) adds [projective support examples](companions/mcp/LINEAR.md#projective-support-examples) and expands [finite field and integral calculations](docs/ALPHA15.md#check-the-input-limits). The [Alpha 13 guide](docs/ALPHA13.md) covers certified calculus and 18 compositions. For earlier source proofs see [composition coverage](docs/ALPHA11-COVERAGE.md). The tables distinguish native construction, independent arithmetic review and per-instance Lean support. A model can start with one filtered complex and [derive its convergence question](docs/ALPHA11.md).

The [solver guide](docs/SOLVER.md) covers the 70 methods in the current checkout, corresponding scopes and the executable replay test. Start with `goal_plan` to see which method can answer a question. See [Boardman convergence](docs/BOARDMAN.md) for towers, crossing differentials and whole-plane obstructions.

Choose the result you need first. The tables below describe the inputs, the implementation to run and the evidence to keep.

| I want to… | Start here |
| --- | --- |
| Call Encabulator from an MCP client | [Install the server](companions/mcp/README.md) · [Tools and their execution requirements](companions/mcp/README.md#tool-reference) |
| Choose a workflow without resource access | Call `engine_status` with `{"guide":"start"}` and select a [profile-specific example](companions/mcp/README.md#get-guidance-inside-a-client). |
| Check whether a verified calculation meets my objective | [Reconstruct a signed chain and change the request](docs/RESEARCH_METHODS.md#does-the-evidence-answer-the-question) |
| Find one proof that satisfies several requirements | [Solver composition](docs/SOLVER_COMPOSITION.md) · [MCP workflow](companions/mcp/README.md#compose-several-checked-steps) |
| Review a result, recover work or reuse a method | [Research cases](#portable-research-cases) · [Worked handoff](docs/AGENT_EXAMPLES.md#continue-a-research-campaign) |
| Calculate with exact data or verify a portable proof | [Core, profiles and proof tools](#exact-libraries-and-portable-proofs) |
| Decide a finite Fourier gap or bound a hidden rank | [Native analytical decisions](#native-analytical-decisions) |
| Find a recurrence, prove it or reuse it | [Discovery and memory](#discovery-recurrence-proofs-and-memory) · [Which recurrence solver should I use?](docs/RECURRENCE_SOLVERS.md) |
| Check a spectral claim or combine several bounds | [Analytical evidence](#analytical-reasoning-and-composition) |
| Optimize a filter, replay a weighted sum or investigate a failed construction | [Research methods in this checkout](#research-methods-in-this-checkout) |
| Trace a result to its assumptions or prior art | [Research results](#research-results-and-their-implementation-status) · [Theorem registry](THEOREMS.md) · [Novelty](NOVELTY.md) |

**Rust crates.** For alpha.15, use a [local checkout](docs/GETTING_STARTED.md#install-from-a-local-checkout) and choose the [smallest set of packages](docs/API.md#rust-packages-and-entry-points) your application needs. [Rust benchmarks](docs/PERFORMANCE.md#rust-benchmarks) separate direct library calls from mixed workloads.

**Repository.** The [current checkout](docs/GETTING_STARTED.md#replay-a-case-from-current-source) adds search policies, independent oracles, [research benchmarks](docs/PERFORMANCE.md#research-benchmarks), data and Lean proofs. Follow a [worked filter problem](docs/RESEARCH_METHODS.md#first-result-in-three-commands) from search to rejection of a changed goal.

## Exact libraries and portable proofs

| Surface and domain | Input | Output | What checks the claim | Availability and entry point |
| --- | --- | --- | --- | --- |
| Bounded finite core | Integers, exact rationals, matrix views, polynomial coefficients, finite trees and caller-owned buffers | Exact values; constructed Gram, Schur and stopping witnesses; rank, solution or inconsistency certificates | Separate checker calls establish the specified finite identities or inequalities. Each operation has its own shape, arithmetic and resource contract. | Core Cargo library; [API](docs/API.md#core-operations), [construct and check](docs/guide/16-construct-and-check.md), [cookbook](docs/COOKBOOK.md) |
| Exact complex profile | Gaussian rational coordinates and Hermitian matrices | Exact complex arithmetic and finite Hermitian calculations | Checked arithmetic and the stated matrix predicates; no approximate eigenvalue inference | Separate Cargo library; [guide](profiles/exact-complex/README.md) |
| Integer lattice profile | Integer matrices, systems and transformation logs | Smith/Hermite data, integer solutions and finite homology calculations | Replay of transformations against the original matrix and operation-specific checks | Separate Cargo library; [guide](profiles/integer-lattice/README.md) |
| Factor-free modular algebra | Linear conditions over a composite modulus, incidence arrays and scalar pairs, a geometric progression, rank data from a list of measurements, a residue with a claimed multiplicative order, and an exponent held as digits with two multiplicity estimates | A solution module and its index, a generator of the unit ideal, a localizing divisor, a rank-one pinning verdict, a structured lift of the evaluation matrix storing a shape's perimeter rather than its area, which measurement is guaranteed to reach half a two-sided rank, whether an order holds in every residue field or else the divisor to split the modulus on, and an exponent shifted into the central digit window with every digit certified to lie there | Independent Python references answering each question a different way, exhaustive sweeps of the pinning criterion at modulus two and of the rank floor at small parameters, the lift's binomial identity verified over the integers, the order criterion checked against orders computed in the residue fields by factoring the modulus — which nothing in the library does — and the digit shift's window algebra exhausted at split 64 and its end-around carry exhausted at split 4 against exact integer arithmetic. No factorization of a working modulus or primality test is performed or required | Same library; [guide](profiles/integer-lattice/README.md#factor-free-modular-algebra), [contracts](docs/API.md#factor-free-modular-algebra-in-alpha8) |
| Finite combinatorics profile | Ordered nodes or bounded integer sphere specifications | Threshold determinants, interlacing decisions and bounded enumeration | Exact finite comparisons and enumeration limits | Separate Cargo library; [guide](profiles/finite-combinatorics/README.md) |
| Multivariate profile | Sparse rational polynomials, points and prime-power residue data | Evaluations and exact finite algebra operations | Original coefficients, residue-domain checks and explicit capacity limits | Separate Cargo library; [guide](profiles/multivariate/README.md) |
| Validated real profile | Rational interval data and supported source records | Enclosures, interval-system results and source-bound evidence | Interval identities and the corresponding source replay; an enclosure is meaningful under its recorded premises | Separate Cargo library; [guide](profiles/validated-real/README.md) |
| Arbitrary precision profile | Owned integers/rationals with selected magnitude and work limits | Exact arithmetic within those limits | Checked operations and explicit budget failures; adding this crate does not widen other crates' fixed-width arithmetic | Separate Cargo library using Num; [guide](profiles/arbitrary-precision/README.md) |
| Portable proof construction | A supported exact problem or typed goal | A `riemann-encabulator/proof-v1` document, or an open search | The document is a proposal until replayed against the independently retained goal | Checkout Node.js 22+ planner; [runtime](companions/proof-runtime/README.md) and [walkthrough](docs/END_TO_END.md) |
| Portable proof verification | Canonical proof bytes, an independent goal or conditional sequent, and a policy | Receipt for an established conclusion or a conditional implication, with input identities | Rust replays allowed rules and witnesses. Conditional replay records the hypotheses used. `inspect` only checks structure. | Cargo library and CLI, native or WASI; [rules](companions/proof-verifier/RULES.md), [conditional interface](companions/proof-verifier/CONDITIONAL.md) |

The bounded core has no dependencies, uses `no_std`, forbids unsafe code and allocates no heap memory. The six profiles have separate resource models. Proof replay uses allocation and explicit input, arithmetic and work limits. The [Python SDK](companions/python-sdk/README.md) invokes a caller-supplied native Rust verifier; the [standalone Python proof-v1 checker](verification/check_proof_v1.py) is a separate implementation for closed proofs. WASI runs the same Rust mathematics in another execution environment. [Architecture](docs/ARCHITECTURE.md#which-checks-are-independent)

## Native analytical decisions

`analytic-core` supplies a Rust library and a CLI using checked signed 128-bit rational arithmetic. **Its CLI returns an integer decision or bound; it does not emit the Python analytical certificate format.** The [spectral lineage case study](docs/SPECTRAL_LINEAGE_CASE_STUDY.md) connects the native minimum-rank decision with the separately constructed and replayed certificate.

| Operation | Exact domain and input | Result | Premises and verification boundary |
| --- | --- | --- | --- |
| `signed-comb` / `signed_comb_feasible` | Inverse spacing $m\in\{4,8\}$, integer gap $m\le g\le m^2/2$ | CLI `1` for existence and `0` for impossibility in the supported finite Fourier profile | Python separately constructs coefficients or checks the root-count obstruction. A continuous lift has additional analytical premises. |
| `hidden-rank` / `minimum_rank` | $1\le n\le10^9$, positive-index cap $0\le p\le n$, rational budgets $a,F\ge0$ and $T\in\mathbb Q$ for the specified Hermitian pair; $F$ bounds the squared Frobenius norm | Least attainable rank of the PSD component; CLI `-1` if no pair meets the aggregate constraints | The native operation has no eigenvalue multiplicity constraint. Python certificates reconstruct an attaining diagonal pair and a strict exclusion of lower ranks. The full Hermitian-to-scalar reduction is a written argument. |
| `trace-rank` / `trace_rank` | Two exact traces, squared Frobenius norm, positive-index cap and supplied relative weight $\lambda\ge1$ | Conditional rank lower bound | Rust evaluates the given weight and basic consistency. Matrix realization remains a premise. The Python profile can compute source moments, check factor data and choose a weight. |
| `psd-budget` / `psd_budget` | Shift $\varepsilon>0$, whole-complement norm bound $0\le\eta<\varepsilon$ and core lower bound $\gamma\ge0$ | CLI `1` is sufficient for shifted positivity; `0` is inconclusive | The operator, projection and norm/core bounds are caller-supplied mathematical premises. A scalar success does not measure them. |

For formulas, error codes, batch limits and the Rust/Python comparison harness, see the [analytical core guide](companions/analytic-core/README.md). Invalid input and arithmetic exhaustion leave the requested decision unresolved. The 207 bounded-core source bindings do not include these separately inventoried companion operations.

## Discovery, recurrence proofs and memory

**For a clean sequence with a known order bound**, start with ordinary Hankel or Berlekamp–Massey. If the bound is $d$ and a constant-coefficient recurrence holds from the start, $2d$ exact terms suffice. The Rust theorem library uses Hankel equations for integer fits. The [solver guide](docs/RECURRENCE_SOLVERS.md) compares that route with restricted fits, ratio laws and direct model reduction.

**For a supplied model**, decide whether the result must cover one starting state or every starting state. On the [paired systems](research/recurrence-benchmarks/universal/README.md), two machines emit identical observations forever from one start. Their minimum laws across all starts differ. That distinction determines which checker to call.

| Surface | Input | Output and scope | Check or replay | Availability |
| --- | --- | --- | --- | --- |
| Observable reduction | Integer transition matrix and output row | Minimal linear representation of that output for every starting state | `discover`, `replay` and `Reduction::verify` check the reduction against the original model | Alpha.8 Rust [discovery](companions/discovery/rust/README.md); dimensions through 128 |
| Recurrence fitting | Finite integer observations, optionally selected powers | Proposed monic integer recurrence fitting those windows | A successful fit remains a conjecture about later observations | Alpha.8 Rust [theorems](companions/theorems/README.md); up to 4,096 observations and degree 64 |
| Model-based recurrence proof | Integer matrix, output row, starting state and proposed coefficients | Law valid at every nonnegative time on that orbit; optional minimality over the rationals | `verify` checks the law; `verify_minimal` also excludes shorter laws. The supplied model is a premise. | Same theorem library; model dimension through 64 |
| Knowledge and method reuse | Source identifiers, accepted coefficients and a caller-supplied verifier | Stored laws, filters, nonzero-power supports and versioned snapshots | Admission and reload invoke the caller's verifier. A filter or support proposes a new law requiring a fresh check on the new model. | Alpha.8 Rust [accumulation](companions/accumulation/README.md); the application owns models, persistence and recovery |
| Rational discovery | Observations, rational operators and operator words | Common quotient, forced value or obstruction | `verify.py` checks evidence against the original problem; `replay.py` checks a report | Checkout [Python discovery](companions/discovery/README.md), Python 3.11+ |
| Structured search | Polynomial maps, metrics, observations and a bounded search policy | Candidate decomposition, invariant structure or exact consequence | `strategy_check.py` checks accepted evidence, including the original equations and full-field cross terms where required | Checkout [strategy engine](companions/discovery/strategy/GUIDE.md), Python 3.11+ |

The [three-library example](docs/MATHEMATICAL_COMPANIONS.md) connects discovery, storage, reload, filter transfer and model-based verification. Replaying all 50 supplied final-bank laws checks the implementation. In the [original search](research/accumulation/README.md), generation 10 verified 34/50 with method reuse, 29/50 with static search, 47/50 with conventional reuse and 50/50 each with full Hankel and rational Berlekamp–Massey. The [evaluation](docs/PERFORMANCE.md#discovery-versus-replay) distinguishes search from replay.

## Analytical reasoning and composition

These tools use the separate `encabulator/analysis/1` format in a full checkout with Python 3.12+. Construct with `analysis_cli.py prove` and replay with `analysis_cli.py verify`, supplying the original goal independently. Exact rational arithmetic, root isolation and validated enclosures support different kinds of claims.

| Mathematical task | Input | Checked result | Implementation and replay scope |
| --- | --- | --- | --- |
| Spectral classification | A supported symmetric univariate polynomial matrix family, rational interval and optional metric/sectors | Inertia at endpoints, exceptional points and intervening cells; supported interval positivity | [Spectral profiles](companions/discovery/analysis/SPECTRAL.md) and [supported requests](companions/discovery/analysis/README.md#supported-requests). Singular points are classified separately. |
| Singular operators and local behavior | Supported rational matrix germs and kernel/range data | Canonical Schur response or obstruction, local orders and series | [Spectral Schur germs](companions/discovery/analysis/SPECTRAL.md); pointwise range conditions and local-series statements have distinct meanings |
| Energy and analytical bounds | Delayed jets, supported exponential Volterra data, uncertainty sets or scalar compression shells | Lower and upper energy/error bounds and supported attainment witnesses | [Laplace profiles](companions/discovery/analysis/LAPLACE.md) and [analysis scope](companions/discovery/analysis/README.md#verification-scope); the linked formal proofs cover specified general principles |
| Feasibility from aggregate information | One-sided trace/norm bounds, positive-index limits and optional supported multiplicity constraints | Least feasible hidden rank or infeasibility, with attainment/exclusion evidence | [Hidden rank](companions/discovery/analysis/OPTIMALITY.md); the native Rust subset is narrower |
| Finite arithmetic source reconstruction | Supported literal-ramp windows or the specified canonical Weil channels | Exact interval source records, finite energies and a finite-matrix spectral bracket | [Power windows](companions/discovery/analysis/POWER-WINDOWS.md), [source reconstruction](companions/discovery/analysis/WEIL-SOURCE.md), [case study](docs/ZETA23_CASE_STUDY.md). These do not supply a uniform infinite tail. |
| Composition of analytical knowledge | Caller-supplied graph, leaf goals, evidence and explicit premises | Checked consequences with a dependency and unresolved-premise report | `proof_graph.py verify` and `scope`; [graph rules](companions/discovery/analysis/GRAPH.md). The composition theorem assumes sound local rules and valid implications along edges. |

A particular analytical claim can have a proof-v1 adapter. Exporting a shifted finite matrix's positive definiteness does not export every source enclosure or upper-bound witness used to derive its bracket. Choose the checker for the saved artifact. [Evidence paths](docs/ARCHITECTURE.md#discovery-and-analytical-evidence)

<a id="four-native-additions-in-the-alpha4-source"></a>

<a id="four-native-additions-in-alpha4"></a>

## Native research APIs in alpha.8

The [Rust API guide](docs/API.md#native-research-apis-in-alpha8) gives the input limits. Each addition runs independently of the Python and JavaScript research drivers.

| Operation | Existing crate | What the caller gets |
| --- | --- | --- |
| Signed Möbius cells | [Finite combinatorics](profiles/finite-combinatorics/README.md) | Exact open-interval sums and a storage and work estimate before allocation |
| Rational-ratio discovery | [Arbitrary precision](profiles/arbitrary-precision/README.md) | A fitted relation of degree at most three and exact rational forecasts |
| Reuse and fallback | [Theorems](companions/theorems/README.md) | A checked prefix fit and its route. Call `verify_minimal` for the supplied model |
| Exact optimum replay | [Proof verifier](companions/proof-verifier/README.md) | A two-rule opt-in policy for an independently supplied filter goal and proof |

## Solver composition in this checkout

The [composition registry](companions/solver/data/composition.json) specifies which ordered premises, coefficient domains, targets and scopes may be combined. Keep the original [request](companions/solver/examples/composition.json) before planning. The opt-in `solver-composition` profile adds `composition_plan`, `composition_solve` and `linked_review` to the nine-tool `solver` profile. The default `full` profile contains 157 tools. All three profiles expose `shtuka`.

| Task | Entry point | Evidence and scope |
| --- | --- | --- |
| Determine which rules can apply | `composition_plan` or `encabulator-solver compose-plan` | Admitted alternatives, missing obligations and cost estimates. Planning establishes no mathematical result. |
| Find a common rational witness | [Rational panels](companions/solver/examples/composition.json) | Verify a single coefficient vector on every row. A full-system obstruction can refute the requested existence claim. |
| Combine indexed convergence checks | [Boardman routes](docs/BOARDMAN.md) and [the filtered family](companions/solver/examples/composition/filtered_family.json) | The named direction, exact couple, cycle and obstruction checks belong to one presentation. Formal replay of the designated source family also requires Lean offline. |
| Reduce a filtered integral cochain complex | [Integral compression](docs/INTEGRAL-COMPRESSION.md) or `engine_status` with `{"guide":"composition:integral_schur"}` | Check the contraction, retained factors, and any image witness or obstruction. Offline Lean replay covers page and obstruction transport for finite complexes and supported blockwise families. |
| Eliminate interacting periods | [Causal complexes](docs/CAUSAL-COMPRESSION.md) | Select a scalar or block pivot and verify the Schur operator. Reversible shears can expose a delayed target. A direct-sum projection can establish incompleteness even when compression fails. |
| Check a quotient map | [Presented abelian groups](companions/solver/examples/composition/presented_map.json) | Distinguish membership, primitivity, surjectivity and existence of a section. Recover the kernel, image and cokernel. |
| Compute a derived-limit obstruction | [Periodic integral towers](companions/solver/examples/composition/integral_tower.json) | Check stabilized images or exhibit a nonzero class for the cofinal free tower. |
| Compose finite calculations | [Five cross-domain pilots](docs/COMPOSITION-PILOTS.md) | Page and target checks, model-specific zero tails, a finite matrix claim, a specified K₀ presentation and a bounded product calculation. Each uses its registered scope. |
| Verify the selected derivation against the original request | [`composition_solve` with `action="check"`](docs/SOLVER_COMPOSITION.md) | The independent Python verifier reconstructs the questions and dependencies. Keep the full proof, checked conclusion, scope, assumptions and `objective_met`. |

## Portable research cases

The [current checkout](docs/GETTING_STARTED.md#replay-a-case-from-current-source) provides **100 replay adapters**. Use `case_propose` for the [20 direct proposals](companions/discovery/CASE-PROPOSALS.md). The [solver catalogue](companions/solver/data/catalogue.json) adds 57 goal types across 70 methods. Use `goal_plan` to inspect prerequisites and `goal_solve` to construct and replay a result. Use `case_adapters` to inspect each input, runtime dependency and supported inference. A replay-only adapter needs a witness from another producer.

| Task | Entry point | What to keep |
| --- | --- | --- |
| Test a specific claim | [`case_replay` or `check --require-objectives`](companions/discovery/CASES.md#decide-what-the-calculation-must-establish) | The independently specified goal, requested scope, conclusion, permitted assumptions and replay report. |
| Use one result in another | [Inference rules](companions/discovery/CASES.md#check-the-relationship-between-results) | The expected parent and rule. Search hints and execution order supply no proof. |
| Recover or compare work | [`pack`, `resume`, `diff` and `next`](companions/discovery/CASES.md) | A completed case or a movable run directory with missing inputs and checked progress. |
| Try a learned method | [`native_plan_recurrence`](companions/mcp/PLANNER.md) | The reusable method, attempts, direct comparison and independent check on the new model. |
| Translate conventions | [`convert_convention`](companions/discovery/CASES.md#carry-mathematical-conventions-explicitly) | Labelled chronological slots or matrix words, monic taps or oldest-first coefficients. |

## Research methods in this checkout

Start with the [three-command filter example](docs/RESEARCH_METHODS.md#first-result-in-three-commands). A checker needs the original problem independently of the proposed witness.

| Task | Entry point | What success establishes |
| --- | --- | --- |
| Compare polynomial bounds on a progression | [Gain exclusion](docs/sixth-route-investigation.md) | Separation on a tail for the same model and costs. Excluding excess needs the cap implication. |
| Choose lifts for all scenarios at once | [Simultaneous lifts](docs/tensor-transfer.md#model-limits) | A common choice or a checked exhaustive refutation within the supplied options. |
| Enforce two ranks of flag constraints | [Flag descent](docs/beilinson-soule-investigation.md) | A filling or a dual separator in the given dictionary, conditional on its interpretation. |
| Integrate an exponential times a polynomial | [Divided powers](profiles/arbitrary-precision/src/divided_power.rs) | Rational coefficients solving $P'-kP=F$ for nonzero $k$, checked coefficient by coefficient. |
| Screen stored recurrence laws and retry a miss | [Screened worker](docs/RESEARCH_METHODS.md#screened-recurrence-search) | A sample-only request makes a proposal. A verified model request certifies a minimum positive-order law for the supplied orbit. The worker takes 32 observations and supports models of dimension 1 through 16. |
| Fit a first-order polynomial-coefficient law | [Ratio benchmark](research/recurrence-benchmarks/poly/README.md) | The worker tries polynomial ratios through degree three. A separate checker compares the proposed relation with a supplied rule. The experiment measures prediction on withheld terms separately. |
| Find a positive-real filter | [Tied constraints and both signs](docs/RESEARCH_METHODS.md#try-both-signs) · [Interval replay](docs/RESEARCH_METHODS.md#replay-intervals-independently) | An exact optimum or a rational enclosure for the given matrix and allowed signs. A strict interval leaves the exact optimum open. |
| Sum ordered operator products | [Slot weights](docs/RESEARCH_METHODS.md#replay-a-million-ordered-words) · [Correlated and dense weights](docs/RESEARCH_METHODS.md#use-correlated-or-dense-weights) | The strategy checker replays the ordered sum. Each demonstrated representation supports 1,048,576 words. A dense stream requires the original weight file. |
| Audit signed arithmetic or rounding | [Arithmetic examples](docs/RESEARCH_ARITHMETIC.md) | Exact finite sums, bounds or supplied coupling checks. Uniform estimates at arbitrarily large heights still need a separate argument. |
| Test a known obstruction | [Case inventory](qa/integration/README.md) · [Obstruction index](qa/integration/obstructions/index.json) | A counterexample rejects the stated inference. A review entry records an unresolved question. |

The [research index](research/README.md) separates reproducible studies from current source interfaces. The [Lean results](docs/RESEARCH_METHODS.md#what-lean-establishes) list hypotheses and formal coverage.

## Research results and their implementation status

| Research result | Available evidence | Relationship to executable machinery |
| --- | --- | --- |
| Rule 14 stability, sharper finite tests and coefficient bounds | Written arguments, exact finite certificates and scoped Lean developments indexed in [THEOREMS](THEOREMS.md#rule-14-stability) | Research-specific programs and proofs; no general-purpose Rule 14 theorem API in the twelve crates |
| Generated recurrence and ODE laws | 50 verified results from 71 tasks, including a 24-trajectory Lean subset; failures and abstentions retained in the [study](research/theorems/README.md) | Selected recurrence methods are exposed in Rust. The 24 Lean trajectories are included in, not added to, the verified results. |
| Uniform spectral diagonalization at fixed exterior rank | Written analytical proof for the specified divisor; two local Lean identities and separate finite Python checks in the [spectral study](research/theorems/spectral/README.md) | No integrated Rust implementation of the full analytic theorem. Constants depend on the actual divisor; the independent route's unbounded step remains open. |
| Cumulative method transfer and representation experiments | Archived protocols, exact target checks, intervention records and negative controls in [accumulation](research/accumulation/README.md) | Filters and supports can be reused within implemented languages. Sustained autonomous invention and integration of new operators or proof methods is not established by these experiments. |

## Run and interpret a result

Start with the [hidden-rank lineage walkthrough](docs/SPECTRAL_LINEAGE_CASE_STUDY.md), [portable proof walkthrough](docs/END_TO_END.md) or [recurrence application](docs/MATHEMATICAL_COMPANIONS.md). They preserve the original question and give a checker a concrete artifact to accept or reject. The [numerical model](docs/NUMERICS.md) defines exact representations and capacity failures.

An accepted certificate establishes the conclusion allowed by its rule and premises. An accepted fit establishes agreement with supplied samples. A conditional receipt preserves its assumptions. An inspected proof has unchecked witnesses. A search that stays open has not decided the proposition. A checked infeasibility certificate, such as a hidden-rank budget exclusion, is a successful mathematical result.

For a specialist review, follow [README](README.md) → [NOVELTY](NOVELTY.md) → [research extraction map](docs/RESEARCH_EXTRACTION_MAP.md). For integration, follow this page → [architecture](docs/ARCHITECTURE.md) → [API and contracts](docs/API.md). For evidence comparisons, use [performance](docs/PERFORMANCE.md) and the original experiment records linked there.
