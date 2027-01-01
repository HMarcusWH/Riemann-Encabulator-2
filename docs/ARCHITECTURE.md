# Architecture

A solver proposes an answer. The caller keeps the original question and the applicable rules so a checker can assess that proposal independently. When a result is reused, the next problem gets its own check.

[Choose an execution path](#choose-an-execution-path) · [Recurrence search](#source-checkout-recurrence-search) · [Portable replay](#portable-proof-replay) · [Distribution](#distribution-boundary) · [Capabilities](../CAPABILITIES.md)

## Rust applications and research workflows

| Starting point | What runs | Where the result is checked |
| --- | --- | --- |
| [Rust application](API.md#rust-packages-and-entry-points) | A linked core, profile or companion crate. The two commands also run directly. | The caller checks the returned value or passes a witness to the appropriate checker. |
| [Recurrence experiment](RESEARCH_METHODS.md#screened-recurrence-search) | Python selects methods for a separate Rust worker. Native applications can call `screened_conjecture` themselves. | A fit covers the observed windows. The supplied model supports a separate minimality check. |
| [Filter experiment](RESEARCH_METHODS.md#first-result-in-three-commands) | The discovery helper shares the finite-combinatorics Möbius code. Python proposes and checks a witness. | The Rust library, CLI and WASI module replay the portable proof against an independent goal. The SDK calls the native verifier. |
| [Formal argument](LEAN_CHECKS.md) | Lean checks the named declarations, inputs and hypotheses. | Inspect the theorem statement to determine what generalizes beyond a finite example. |

[Build the components](../INTEGRATED-BUILD.md) · [Read the design records](adr/README.md) · [See the measured costs](PERFORMANCE.md)

## Two research cycles

```mermaid
flowchart TB
    subgraph outer[Research and engineering]
        R[Mathematical research] --> G[Generalization and proof]
        G --> I[Implementation and validation]
        I --> R
    end
    subgraph inner[Supported discovery and reuse]
        P[Problem and model] --> D[Structure or conjecture]
        D --> V[Certificate and replay]
        V --> K[Retained law or method]
        K --> P
    end
    I --> D
    V --> R
```

**The outer cycle expands the available mathematics.** The Zeta23 / RHRC programme supplied spectral, algebraic and analytical constructions. A finite extraction identifies the domain, assumptions and useful consequence. Implementation adds a bounded algorithm and, where supported, a constructive witness and checker. The [research extraction map](RESEARCH_EXTRACTION_MAP.md) records those source-to-contract correspondences. The [spectral lineage case study](SPECTRAL_LINEAGE_CASE_STUDY.md) follows one path from a rank inequality to aggregate optimization, a native decision and a separately replayed certificate.

This cycle currently involves mathematical research and human/AI-assisted engineering. Research-specific theorems and scripts are not automatically new public operators. The experiments do not establish sustained autonomous expansion of the engine's mathematical language, proof rules or implementation architecture.

**The inner cycle reuses what has already been implemented.** A supported input enters a bounded search. A proposed quotient, law or witness must pass its corresponding checker against the original problem. A checked recurrence can then become a filter, a learned support can suggest candidate powers and an analytical claim can supply a premise of a checked graph. The next target needs a new check. The [recurrence application](MATHEMATICAL_COMPANIONS.md) makes that admission, persistence, reload and transfer sequence executable.

The current search spaces and proof rules remain explicit. A retained discovery method changes which supported calculation is tried. The checker still decides whether the result holds. Reuse histories explain how a candidate was found, while the new model and witness justify its mathematics. The [accumulation study](../research/accumulation/README.md) reports both a successful transfer chain and the conventional baselines that solved more of its final bank.

## What travels with a research case

The [case format](../companions/discovery/CASES.md) connects the two cycles. A researcher can publish a bounded calculation, transfer the method and test it on a new question. The receiving researcher controls the expectation and the new target.

| Record | Owner | What the reviewer checks |
| --- | --- | --- |
| Expected statement | Reviewer | Goal digest, requested nodes, allowed premises and, when specified, scope, conclusion and inference edges. |
| Case | Producer | Reconstruct the claim from the original inputs and evidence. Check each declared inference against its rule and expected parents. |
| Progress directory | Search process | Recheck completed proposals before resuming. Keep independent work when another proposal remains open. Publish the final directory atomically. |
| Method and history | Calling application | Recheck the source law. Use the record to order searches, then verify every new candidate against its target. |

A hint can guide search and a scheduling dependency can order work. Only a [checked inference](../companions/discovery/CASES.md#check-the-relationship-between-results) establishes the requested mathematical relationship. For example, specializing an all-state law to one initial state preserves validity. A mode may vanish on that orbit, so a minimality request triggers a new check. The [handoff experiment](research-continuity.md#reproduce-the-handoff) exercises that distinction.

The [signed lift example](RESEARCH_METHODS.md#does-the-evidence-answer-the-question) separates three decisions. The manifest identifies the stored files. The checker rebuilds the signed chain from its projected parent and tests the full equations. The reviewer then compares that result with the independently specified objective. A valid reconstruction can leave a request for a direct witness unmet. Programs that need a particular result should supply the expectation and set `--require-objectives`.

## Choose an execution path

For a calculation in a Rust application, start with the [core or a profile](API.md#rust-packages-and-entry-points). For a claim you need to check in another process, keep an independent copy of the problem or goal and choose the checker for the evidence format below. [Build and replay an exact proof](END_TO_END.md)

| Need | Path through the architecture |
| --- | --- |
| Exact finite value or witness | Rust core/profile operation → operation-specific check |
| One solver goal | [Typed goal, objective and limits](SOLVER.md) → Rust method selection → checked answer → independent [case replay](../companions/discovery/CASES.md) |
| Several premises on one subject | [Composition request](SOLVER_COMPOSITION.md) → permitted rules and candidate bindings → full proof → independent replay against the original request |
| Portable proof | Planner or supplied document → independent goal and policy → native or WASI replay |
| Law to retain and reuse | Model → discovery or fitting → model-based proof → verified admission/reload → new target proof |
| Analytical consequence | Goal → analytical evidence → leaf replay → graph composition with unresolved premises retained |
| Additional mathematical capability | Research argument → explicit extraction contract → implementation and validation → supported operation |

These paths share mathematical ideas without sharing every wire format. The native analytical CLI returns scalar decisions. Python analytical evidence and portable proof-v1 documents have their own checkers.

### How the solver components fit together

The [four core modules](adr/solver-bounded-core.md) check graded indices, permutation signs, chain identities and filtration shifts on caller-owned data. The [solver library](../companions/solver/README.md) handles search, arbitrary-precision arithmetic and evidence construction on a host. The solver calls the standalone [Boardman library](../companions/boardman/README.md) for supported tower and exact-couple presentations. The [native bridge](../companions/mcp/native/Cargo.toml) depends on the solver through a local path. The core has no dependency on either.

The [composition coordinator](../companions/discovery/composition.py) can combine Rust and Python providers under an installed rule. A list of independently true premises can still fail if the tuples use different witnesses, directions, degrees or quantifiers. The [reviewer](../verification/check_composition.py) rebuilds the permitted graph from the original question and verifies the inference. The selected proof can be replayed without running the native constructor.

In the [integer example](INTEGRAL-COMPRESSION.md), Rust produces the Smith data, the contraction and the induced maps. Independent replay checks the integers and the map identities. A formal request additionally rebuilds the [Lean instance](LEAN_CHECKS.md#filtered-complexes-and-convergence) offline. Preserving an obstruction group permits reuse of a vanishing proof when one exists. Preservation alone leaves the vanishing question open.

The [MCP interface](END_TO_END.md#check-a-solver-connection) exposes the same request and evidence formats over stdio and local HTTP. The active profile determines which calls appear. The configured backends determine which actions can run. Check the replay action separately from the constructor.

For [coupled periods](CAUSAL-COMPRESSION.md), Rust computes polynomial data for the proposed inverse and Schur operator. The [reviewer](../verification/check_ic.py) uses a degree bound and exact determinant evaluations to verify these identities across all lags. A second calculation identifies a delayed residual and tests its target. A prefix is useful for inspecting the maps, while the polynomial identity controls the full tail.

## Runtime library

The [bounded core](../src/lib.rs) has no dependencies, forbids unsafe code and uses `no_std` without heap allocation. It borrows matrix data and uses caller-owned output and scratch buffers. The caller chooses the arithmetic representation. A capacity error can occur before cancellation even when the final answer would fit. [Numerical contracts](NUMERICS.md) · [Errors and workspace](guide/08-errors-and-resources.md)

The [six optional profiles](OPTIONAL_PROFILE_PACKAGES.md) are separate crates. Exact complex, finite combinatorics, multivariate and validated real use the core. Multivariate also uses the independent integer-lattice crate. Arbitrary precision uses owned Num values with explicit bit and optional work limits. Its `linear` module proposes each rank, kernel, solution, gap, Smith form and LLL basis by modular elimination and returns a certificate that a separate check replays over ℚ. Selecting it leaves the core's fixed-width operations unchanged.

The two host tools, [`encabulator-proof-verifier`](../companions/proof-verifier/README.md) and [`analytic-core`](../companions/analytic-core/README.md), each provide a library and an executable. Both build independently of the bounded core. The first replays proof documents. The second takes scalar arguments and returns a decision or bound.

## From a linear model to a reusable law

The [mathematical companions](MATHEMATICAL_COMPANIONS.md) exchange integer coefficient slices. Each builds independently and uses checked `i128` arithmetic.

1. [Discovery](../companions/discovery/rust/README.md) reduces a linear state model to the part visible in its output and generates samples.
2. [Theorems](../companions/theorems/README.md) fits a recurrence to those samples. A separate call checks the proposed law against the matrix, output and initial state.
3. [Accumulation](../companions/accumulation/README.md) records laws accepted by the application's verifier. The application chooses where to persist the bytes and checks the entries again on load. A reused filter suggests another law that needs verification against the new model.

### Who owns state and verification

The application owns the source models and chooses where to persist a snapshot. A law consists of integer coefficients in ascending shift order. The library stores that vector and a caller-chosen identifier. At load time, the application resolves each identifier to a trusted model and decides which checker to invoke. The [example](MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) requires a minimal law for the supplied initial state. An application that needs a rule for every starting state can use `discovery::replay` with the transition matrix and output row.

A filter can help a search on a second problem. Its original proof still applies only to the first model. Validate the new result against the second model before recording it. [Numerical bounds](NUMERICS.md#integer-recurrences) · [Verification scope](LIMITATIONS.md#recurrence-proofs-and-memory)

<a id="native-recurrence-search-in-alpha4"></a>

<a id="native-recurrence-search-in-alpha9"></a>

### Native recurrence search in alpha.10

The [theorem library](../companions/theorems/README.md) consumes borrowed coefficient slices, including those from `Memory::iter`. It checks every window and the leading block rank, then continues with the existing Hankel solver on a miss. The recurrence libraries keep their existing dependency boundaries. The application still owns model verification and admission. The [arbitrary-precision profile](../profiles/arbitrary-precision/README.md) handles changing ratios separately, charging the supplied arithmetic meter.

### Source checkout recurrence search

The [MCP planner](../companions/mcp/PLANNER.md) reserves the affordable direct search before attempting a transferred factor or pattern of powers. The caller can request a direct control with equal limits. On a native arithmetic limit a bounded rational fit can recover an integral law, subject to the same target and degree checks. This is the route used in the [current handoff](AGENT_EXAMPLES.md#continue-a-research-campaign).

The [screened worker](RESEARCH_METHODS.md#screened-recurrence-search) uses a separate research implementation. Python reads a frozen snapshot and sends candidate searches to a Rust process. The Rust `accumulation` crate above exposes storage and transfer operations. Installing it alone supplies neither the worker nor the snapshot.

| Stage | What happens when the check fails |
| --- | --- |
| [Screen stored whole laws](../research/accumulation/screened.py) against all 32 terms and test the leading Hankel determinant | Skip incompatible or nonminimal matches. If none qualify, try bounded native search with the learned programs. |
| [Try ordinary shifts and transferred patterns](../research/accumulation/engine/src/main.rs) | On an eligible miss, try a full Hankel solve without memory. A resource error stops the search. |
| [Check the result against the model](../research/accumulation/verify.py) | A failed check yields no certificate. A sample-only request always returns an unverified proposal. |

The [sequence experiment](../research/recurrence-benchmarks/poly/README.md) asks a different question. It explicitly requests the worker’s `seq` mode and checks polynomial ratios against a supplied generating rule. A ratio answer falls outside the screened worker’s fixed-coefficient objective. Consult the [solver guide](RECURRENCE_SOLVERS.md) before choosing a route.

## Portable proof replay

1. **Choose the target.** Keep the expected statement separate from the proposed proof. For Rust replay, select the policy's allowed rules and resource limits independently as well.
2. **Construct a candidate.** The [Node.js 22+ planner](../companions/proof-runtime/README.md) can build a `riemann-encabulator/proof-v1` document from an exact problem. A bounded search can end without a certificate. A supplied proof can go directly to replay.
3. **Check the goal.** Use [Node admission](../companions/proof-runtime/ADMISSION.md) with the canonical proof and goal, or pass those bytes and a policy to Rust `verify` natively or through WASI. Rust `inspect` checks the structure and declared target while leaving witnesses unevaluated. Only replay checks their mathematics.
4. **Read the receipt.** Closed replay returns `established` on an exact match. For [conditional spectral replay](../companions/proof-verifier/CONDITIONAL.md), supply the sequent and authorize the hypotheses explicitly. The receipt lists the hypotheses used. Its status is `conditional` when that list is nonempty and `established` when it is empty.

### Research proof formats

[Filter search](RESEARCH_METHODS.md#how-the-parts-fit) first produces strategy evidence. The checker can export the accepted claim as proof-v1 bytes. Choose the **optimum** or **bounds** policy explicitly and retain the independent goal, including the permitted signs and original matrix. The 29 default rules in this checkout exclude both filter conclusions. For bounds, unequal endpoints delimit an interval. Equal endpoints establish the exact value.

[Ordered operator sums](RESEARCH_METHODS.md#use-correlated-or-dense-weights) use strategy evidence. Independent slot weights, finite-state transitions and a dense stream have different replay requirements. For the stream, retain the original weight file alongside the goal and proof. Its digest binds the contents, and replay reads every entry.

### Which checks are independent?

| Route | What it checks |
| --- | --- |
| [Python 3.10+ SDK](../companions/python-sdk/README.md) | Invokes a caller-supplied native Rust verifier for closed or conditional replay. This checks integration with the executable. |
| [WASI](../companions/proof-verifier/README.md#replay-through-webassembly) | Runs the same Rust verifier under WebAssembly. Compare the receipt bytes with the native result for identical inputs. |
| [Standalone Python checker](../verification/check_proof_v1.py) | Recomputes closed proofs in a separate implementation. Running with `-O` tests the same checker with Python assertions disabled. |

Keep the original goal fixed when comparing implementations. Then change just the goal and require each checker to reject the same certificate. The [Zeta-23 case study](ZETA23_CASE_STUDY.md) shows this test on a batch of linear programs. A rejected proof or exhausted budget leaves the requested proposition open.

## Discovery and analytical evidence

These checkout tools use their own formats. Pair the saved evidence with the original input, even when the evidence includes a target digest. Discovery and strategy examples require Python 3.11 or later. The analytical tools require Python 3.12 or later.

| Input | Construct | Replay |
| --- | --- | --- |
| [Observations and operator words](../companions/discovery/README.md) | `discover.py` proposes a quotient, value or obstruction. The optional [native solver](../companions/discovery/native/Cargo.toml) can help with coefficient systems. | Use `verify.py` for the evidence written by `--write-evidence` or `replay.py` for a full report. Both use the original problem. |
| [Structured systems and polynomial maps](../companions/discovery/strategy/GUIDE.md) | `strategy_cli.py` searches bounded routes and saves accepted evidence with `--write-evidence`. | `strategy_check.py` rechecks the evidence against the caller's problem, including the original equations. |
| [Analytical goals](../companions/discovery/analysis/README.md) | `analysis_cli.py prove` writes `encabulator/analysis/1` evidence to a fresh path. | `analysis_cli.py verify` derives the result for each requested goal. Keep any assumptions attached to conditional claims. |
| [Composed analytical claims](../companions/discovery/analysis/GRAPH.md) | `proof_graph.py prove` builds evidence for a caller-supplied graph. | `proof_graph.py verify` checks the leaves and their composition. `scope` also replays the graph and reports each node's dependencies and unresolved premises. |

An adapter can export a specific claim to proof-v1. For example, the [Weil graph](../companions/discovery/analysis/GRAPH.md#reproduce-the-full-canonical-matrix-check) can export positive definiteness of a rational shifted matrix. The source enclosures and the upper spectral witness still require graph replay. The bracket applies to the specified finite matrix.

### Reading a native result

For the [hidden-rank sample](../qa/analysis/samples/29-hidden-rank.goal.json), `analytic-core hidden-rank 4 1 3 12 84` returns `3`. With the last argument changed to `83`, it returns `-1` for infeasible budgets. To see the attaining blocks and the exclusion of ranks through two for the first case, replay the saved Python evidence from the checkout root.

```sh
python3 -B companions/discovery/analysis/analysis_cli.py verify \
  qa/analysis/samples/29-hidden-rank.goal.json qa/analysis/samples/29-hidden-rank.proof.json
```

Read a zero result according to the command. For `signed-comb`, `0` rules out the requested gap in the supported finite profile. For `psd-budget`, `0` leaves positivity open. Both `psd-budget` and `trace-rank` depend on matrix premises supplied by the caller. An arithmetic or input error gives no mathematical decision. [Input domains and limits](../companions/analytic-core/README.md) · [Integrated checks](../INTEGRATED-BUILD.md)

## Host-only tooling

The current production proposal combines the imported 1.x registries with selected additive contract fragments. It records source references, exact cases, controls, recipes and the implementation each contract covers. The qualification tools build and replay packages, exercise independent oracles and reconcile the Linux and Windows archives. [Production selection](../verification/epochs/production-selection.json) · [Qualification procedure](../verification/epochs/README.md)

To inspect contract-to-Lean mappings in a Git checkout with Python 3.11 or later, run the following from the repository root. The first command checks the registry and prints its coverage summary. The second writes the detailed records.

```sh
python3 -B verification/lean_registry.py
python3 -B verification/lean_registry.py --output target/lean-registry.json
```

A source anchor identifies a mathematical declaration. Its checked premises, connection to the Rust operation and replay evidence determine what it supports. The portable Lean workflow separately checks concrete proof instances and soundness theorems. [Lean evidence registry](LEAN_CHECKS.md)

REKG-Lite is the structural graph for the inherited 1.x epoch. That revision's build plan, graph commands and evidence belong to its own checkout. [Historical architecture](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/ARCHITECTURE.md)

## Distribution boundary

The [core Cargo archive](../Cargo.toml) includes its source, tests, examples, selected consumer guides and attribution files. The Python SDK has a separate wheel. Use the full checkout for the Node planner, Python discovery and its private Rust helper, Python analysis, qualification scripts and Lean evidence.

The [alpha.14 manifest](../verification/release-packages-alpha14.json) lists the twelve Rust packages, including `analytic-core`, `discovery`, `theorems` and `accumulation`. The [manual publisher](../.github/workflows/publish-crates.yml) targets all twelve. It checks the protected `main` revision against the [Linux and Windows archive reconciliation](../.github/workflows/profile-packages.yml), [production qualification](../.github/workflows/production-qualification.yml) and [full integration replay](../.github/workflows/research-integration.yml) for the candidate. A successful PR run does not trigger publication. [Package preparation](RUST_CRATE_PREPARATION.md) · [Release status](RELEASE_STATUS.md)
