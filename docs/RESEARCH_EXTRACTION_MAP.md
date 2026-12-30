# Research extraction map

[Alpha 13](ALPHA13.md) connects [16 finite calculus families](SOLVER_CALCULUS.md) to [18 new compositions](SOLVER_COMPOSITION.md#calculus-compositions). Three examples trace the change from an external calculation to a supported result.

| Question | Mathematical input | Implemented check and remaining boundary |
| --- | --- | --- |
| B07 parameter energy | A condition on a family and a bound on its energy | [Compose both claims](../companions/solver/examples/composition/parameter_energy.json) on the same parameter domain. Keep the assumptions of the input condition. |
| B11 lag tail | The filtered inverse and a finite prefix of coefficient bounds | [Bound the remainder](../verification/measurements/alpha13/RESULTS.md#b11-and-the-uniform-tail) on both sides. A Lean child supplies the inverse. The quantitative parent uses rational replay. |
| C06 common window | Full and positive-part energies, the same cutoff and a projected residual | [Compare 24 levels](../verification/measurements/alpha13/RESULTS.md#c06-and-the-green-horizon). The separate [canonical action](../verification/measurements/alpha13/RESULTS.md#canonical-level-307) still needs a positivity certificate on both complete slices. |

[Alpha.12](ALPHA12.md) connects finite shtuka calculations to condition discovery, Boardman checks and Schur compression. Alpha.11 connected [the integral source](ALPHA11.md) to a typed convergence request. The [joint-lift implementation](../companions/solver/src/lifts/mod.rs) uses one signed vector for every panel. In [the installed J05 example](../companions/solver/tests/alpha11/test_installed.py), a common coefficient feeds a finite split comparison. Quotient comparison, overlap and global vanishing remain open. J06 carries both source and residual to one target, and J07 links signed LP feasibility to normalized support. [Implementation and replay scope](ALPHA11-IMPLEMENTATION.md).

The [finite solver](SOLVER.md) turns three research streams into checked goals. Follow [signed frames and terminal flags](SOLVER_ELLIPTIC.md) from their source functions, [common witnesses and finite energy](SOLVER_ZETA.md) from the pinned Zeta snapshots, and [based complexes and filtered products](SOLVER_HOMOLOGICAL.md) from the parity and exactness examples. Each guide separates the executable claim from its remaining comparison or uniformity obligations.

The [Zeta-23 source inventory](ZETA23-TRANSFER.md) checks 18 candidate files and records the quotient layers, filtered integral example and obstruction transport adapted to the local Lean foundation. [Integral compression](INTEGRAL-COMPRESSION.md) uses the quotient-image and truncation arguments on the original and reduced cochains. Its worked example retains a parity obstruction after cancelling a unit. The [Lean guide](LEAN_CHECKS.md#filtered-complexes-and-convergence) separates this preservation result from a convergence proof.

The [next integral programme](INTEGRAL-COMPRESSION-PLAN.md) uses exact lifting modulo relations for maps between presented groups and computes stable images on periodic cyclic towers. [Causal compression](CAUSAL-COMPRESSION.md) allows interactions between periods. The [paired controls](SOLVER_COMPOSITION.md#compare-three-integral-questions) demonstrate why the coefficient group, the objective and the support convention matter.

The [composition planner](SOLVER_COMPOSITION.md) reuses the shared-coefficient test, the two checks of the whole-plane obstruction and [five finite or model-specific inferences](COMPOSITION-PILOTS.md). The [filtered source proof](COMPOSITION-LEAN.md) binds the four indexed summands, filtration, degree shifts and colimit to one explicit rational family. A checked precedent can supply the next search order. Every application checks the new witnesses.

The [alpha.9 transfer study](tensor-transfer.md) traces the sixth Zeta-23 proof route, the latest Beilinson–Soulé reductions and a recurrence found in RE2's own solver. It lists the new case adapters, Lean theorems, Rust primitive and paired measurements.

For machine access use the [MCP research case workflow](../companions/discovery/CASES.md#replay-through-mcp). Its adapter catalogue separates generation from replay. The [linear bridge](../companions/mcp/LINEAR.md) also handles exactness, affine search continuations and the sparse proof policy.

The [signed reconstruction](RESEARCH_METHODS.md#does-the-evidence-answer-the-question) is a worked example of extracting a relationship between two calculations. The `signed_lift` rule converts the specified projected solution to the full chain and checks its equations. A reviewer can require precisely that relationship. Replaying two valid endpoints on their own would leave the inference open.

Use this map to follow a mathematical claim from its source to an executable operation and replay. The original catalogue covers the alpha.2 extraction. Alpha.8 and alpha.9 retain the same 202 core contract bindings. The current checkout adds [four bounded contracts](adr/solver-bounded-core.md) for graded coordinates, signed actions, chain maps and filtrations. The Zeta-23/RHRC research programme supplies constructive spectral arguments, exact reductions and analytical bounds that the engine specializes into finite contracts. This correspondence is a central part of the engine's mathematical foundation. Each extracted operation has its own hypotheses and proof obligations, recorded below.

Start with the [spectral lineage case study](SPECTRAL_LINEAGE_CASE_STUDY.md) for a complete source-to-certificate example. [Research contributions and novelty](../NOVELTY.md) explains what is inherited and what is added. [Capabilities](../CAPABILITIES.md) identifies current executable coverage, [Architecture](ARCHITECTURE.md) connects the research and reuse cycles, and [Theorems](../THEOREMS.md) records statements and proof status. The [worked examples](MATHEMATICAL_FOUNDATIONS.md#worked-examples) explain further operations. The [historical archive](#dated-manuscript-archive) preserves the initial P16a.1 inventory.

<a id="research-methods-in-alpha4"></a>

## Research methods in alpha.8

The [four Rust APIs](API.md#native-research-apis-in-alpha8) run directly in applications. The [41 research groups](../qa/integration/README.md) exercise a larger set of repository workflows. The source experiments, portable rules and mathematical theorems each have their own scope.

| Mathematical idea | Where to try it | What to verify |
|---|---|---|
| Signed Möbius sums and positive-real filters | [Filter construction](RESEARCH_METHODS.md#first-result-in-three-commands) | Check the problem, both orientations and the dual witness. Distinguish an exact optimum from a strict interval. |
| Arithmetic correlations, rounding and covariance | [Finite arithmetic](RESEARCH_ARITHMETIC.md) | Check the signed sum, the supplied family and the finite error bounds. Account for external tail assumptions. |
| Ordered operator products | [Million-word replay](RESEARCH_METHODS.md#replay-a-million-ordered-words) | Preserve the order, labels and weight model. Supply the original table for dense replay. |
| Scalar recurrence, rational ratio or observable law | [Solver guide](RECURRENCE_SOLVERS.md) | State the data available to the solver and whether the conclusion covers one orbit or every starting state. |
| Failed constructions | [Research inventory](../qa/integration/README.md) | Reproduce an adverse case before generalizing the proposed method. |

## Post-alpha.8 transfers

The [three-case replay](RESEARCH_METHODS.md#check-a-transfer-in-the-current-checkout) separates the following questions. Each row has its own goal and checker. Passing one supplies no premise to another.

| Source question | Local input and conclusion | What to vary when testing a transfer |
| --- | --- | --- |
| [Sixth Zeta-23 route](sixth-route-investigation.md#trace-the-comparison) · Do the two bounds meet? | [Polynomial gain](../companions/discovery/examples/gain-exclusion.json) verifies a margin on every sufficiently large odd scale. The [Lean comparison](../companions/discovery/gain-lean/README.md) explains how a cap for the same witnesses excludes excess. | Try disjoint sets of scales or change the price. Each estimate may survive separately while the comparison fails. |
| [Choice of lifts](sixth-route-investigation.md#try-the-two-transfer-cases) · Can one selection meet every demand? | [Finite scores](../companions/discovery/examples/simultaneous-lifts.json) or [step functions](../companions/discovery/examples/interval-lifts.json) define the allowed choices. The checker verifies a single assignment or exhaustive rejection. | Allow different choices at each demand and compare with the [joint test](RESEARCH_ARITHMETIC.md#one-choice-for-every-scenario). |
| [Beilinson–Soulé](beilinson-soule-investigation.md) · Can the same combination meet both ranks of equations? | The [two-column dictionary](../qa/integration/beilinson-soule/flag-descent/joint.goal.json) admits a filling under the supplied geometric identifications. | Remove one column and [replay the separator](../qa/integration/beilinson-soule/flag-descent/obstructed.evidence.json). It rules out a filling in the restricted dictionary only. |

## Finite relation and descent checks

The [solver catalogue](../companions/solver/data/catalogue.json) groups 70 methods by goal and replay scope. [Certified calculus](SOLVER_CALCULUS.md) adds continuous windows, finite spectral operators, transforms, arithmetic transfers and checked tails. Use [composition](SOLVER_COMPOSITION.md#calculus-compositions) to fix the inputs shared between them. Use the [elliptic and symbol equations](SOLVER_ELLIPTIC.md) for a shared coefficient vector or a separator, the [homological examples](SOLVER_HOMOLOGICAL.md) for based complexes and filtered targets, the [Zeta workflow](SOLVER_ZETA.md) for common witnesses, arithmetic ancestry and finite energy checks, and [Boardman](BOARDMAN.md) for exact couples, limit obstructions and recurrence transfer.

[Issue 52](ISSUE-52.md) maps each research operation to its finite input, checker, adverse control, resource limits and outstanding mathematical premises. Start with the two-row obstruction and its enlargement. For the [affine controls](../companions/mcp/LINEAR.md#charged-affine-support), preserve the charged set. For the [sparse wire pilot](../companions/proof-verifier/SPARSE.md), keep the goal and policy independent.

## From source to replay

For the bounded core, find the contract ID in [module contracts](../verification/module_contracts.json), then read its `relation`, `anchors` and `bridge_obligations` in the [theorem map](../verification/theorem_map.json). Match each anchor to its source ID, repository, commit, file, blob and locator. The [selected fragments](../verification/epochs/production-selection.json) identify each proposed addition. The current 206 bindings comprise 23 direct specializations, 109 adaptations and 74 support operations. The [1.x index](MATHEMATICAL_FOUNDATIONS.md#operation-by-operation-index) retains the original 63 within that total.

| Source correspondence | Core bindings | Meaning of the count |
| --- | ---: | --- |
| `DIRECT` | 23 | A direct mathematical specialization, with its finite correspondence recorded. |
| `ADAPTED` | 109 | A mathematical adaptation with explicit bridge obligations. |
| `SUPPORT` | 74 | A supporting operation, whose contract and authority remain explicit. |
| **Total** | **206** | Contract bindings, including the inherited 63. |

The 132 direct and adapted bindings identify substantial mathematical extraction work. They do not measure a percentage of the code, establish historical priority, or show that every related Rust implementation follows automatically from its Lean source. Mathematical authority, the finite bridge, implementation correctness and independent qualification are separate evidence layers.

The Python discovery and analytical companions use their own inputs and proof formats. For the Rust recurrence libraries, see [reuse a recurrence](#reuse-a-recurrence-in-rust). The [analytical dispatcher](../companions/discovery/analysis/analysis_cli.py) lists the supported leaf requests. The [graph rules](../companions/discovery/analysis/GRAPH.md#other-compositions) specify what can follow from them. Keep those claims separate from the core contract count and the [portable proof rules](../companions/proof-verifier/RULES.md).

### Read a featured method in six steps

The [contribution catalogue](../NOVELTY.md) applies these questions to the principal methods. The tables that follow provide the detailed source, implementation and evidence links.

| Question | What to locate |
| --- | --- |
| Where did it originate? | Pinned mathematical source, declaration or paper argument, with attribution. |
| What was already known? | Established theorem, identity, algorithm or representation used by the method. |
| What is the precise addition? | The specialization, extension, composition or experimental result being claimed. |
| What is executable? | Input domain, implementation and output, including any unresolved assumptions. |
| Why does it matter computationally? | The computation avoided or work changed, compared with a method receiving equivalent information. |
| What verifies it? | Written proof, formal declaration, certificate checker and finite evidence, with their respective scopes. |

### Core and portable proofs

| Source or argument | Finite implementation | Evidence to inspect |
| --- | --- | --- |
| [Pair-block orthogonal witness](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/ExceptionalZero/ProbeGramNegativity.lean) | [P17A](adr/p17-x01-production-contracts.md) specializes the transverse direction to exact rational coordinates. X01 checks the margin and background separately. | [Reference cases](../tests/p17a_production_reference.rs), [background checks](../tests/x01.rs) and [signed Gram proof instance](../verification/lean_instance_reports/signed-gram-receipt.txt) |
| [Stopping algebra](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/StoppingAlgebra.lean) | [P23A](adr/p23a-tree-witnesses.md) translates the tree recurrence into a flat topology with a delay and a threshold. A complete cover and a strict high path certify opposite outcomes. | [Witness tests](../tests/p23a_tree_witnesses.rs) and [Lean instances](adr/proof-v1-lean-stopping-tree.md) |
| [Weighted Laplace diagonal norm](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICA/WeightedLaplace.lean) and Paper XVII | [X09](adr/s03-x09-x20-contracts.md) specializes the Laplace Gram entries to positive real nodes. The local argument justifies the cross terms and determinant. | [Core tests](../tests/x09.rs) and [rational cell guide](guide/14-piecewise-energy-and-laplace.md) |
| Exact change of LP variables and polynomial identities | [Proportional columns](../companions/proof-runtime/domains/linear-program.md) require lifting to the original LP. [Rational squares](../companions/proof-runtime/domains/square-proposal.md) require a coefficient identity. | [Ray tests](../companions/proof-runtime/domains/linear-program-rays.test.mjs) and [square tests](../companions/proof-runtime/test/square-proposal.test.mjs). Proposal failure leaves the question open. |

### Discovery and strategy

| Source or argument | Finite implementation | Evidence to inspect |
| --- | --- | --- |
| [CLUE and invariant row spaces](../companions/discovery/LITERATURE.md) | [Common quotient](../companions/discovery/METHOD.md) closes output rows under every rational operator. Row origins and independence prove minimality in the linear class. | [Four-dimensional example](../companions/discovery/examples/common-quotient.json), [verifier](../companions/discovery/verify.py) and [mathematical proofs](../companions/discovery/formal/README.md) |
| [Li–Rabitz and CLUE](../companions/discovery/strategy/RESEARCH.md) | Check constancy on fibres through polynomial derivatives in characteristic zero. A tangent word uses the specified anchors and a separate affine observation system. | [Composition example](../companions/discovery/strategy/GUIDE.md) and [formal statements](../companions/discovery/strategy/formal/README.md) |
| Metric-orthogonal projectors and commuting coefficient maps | [Product search](../companions/discovery/strategy/PRODUCT.md) can select a few coefficients to propose a split. The verifier checks the entire polynomial field for cross terms. | [Late coupling](../companions/discovery/strategy/examples/late-coupling.json), [scored refinement tests](../companions/discovery/strategy/test_scored_refinement.py) and [full-field checker](../companions/discovery/strategy/product_verify.py) |
| [Displacement and reciprocal rank](../companions/discovery/strategy/DISPLACEMENT.md) | A Cauchy representation needs distinct axes, separation and nonzero weights. Check the original system after solving in the new coordinates. | [Displacement tests](../companions/discovery/strategy/test_displacement.py). Failed recognition says nothing about solvability by another method. |

### Relation reduction and obstructions

These operations come from the [Beilinson–Soulé research repository](https://github.com/HMarcusWH/beilinson-soule-encabulator) and [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52). Each certificate proves a statement about the matrices it names. A separate case check binds those matrices to the field, rows, columns and window of the research question.

| Source or argument | Finite implementation | Evidence to inspect |
| --- | --- | --- |
| [Split-window reach](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/e639d12716cb8626b615a9c94b430b1246593dbd/roadmap/w3torus.py) and the joint rank of [S T] | [Batch reduction (R1)](../companions/mcp/LINEAR.md#batch-reductions) over Q. Inputs are sparse rational S and T with the same ordered rows. The certificate gives g = rank [S T] − rank S with coefficients, coordinates and dual rows; the replay needs no rank computation. Limits: 40,000 entries per MCP matrix, 30·10⁹ native work units, the CLI budget 2⁴⁴. A whole-kernel claim uses a checked kernel basis as T. | [Fixtures and manifest](../qa/integration/beilinson-soule/reduction/manifest.json), [independent replay tests](../verification/test_check_linear_reduce.py) and [reconstruction in original symbols](../qa/integration/beilinson-soule/reduction/replay.py). Adverse controls: the cropped split window and an exterior row. Open upstream: the research-side `reduce_targets` adapter and exporter. |
| [Fixed-sum wedges of SUMS.md](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/SUMS.md) and the odd nine-sum gap (B0) | [Odd-sums fixtures](../qa/integration/beilinson-soule/odd-sums/README.md) rebuild J and S from declared labels over Q, for integer or cyclic groups and the full or odd sector. The odd sector needs points and sums closed under inversion and is refused for cyclic groups. | [Independent tests](../verification/test_bs9.py) reproduce all seven rows of SUMS section 4, both slot minima, all nine deletions and 96 windows under `-O` as well. Fixed upstream in [BS PR 10](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/10): the `assert run(...)` call in the research generator; the regression stays on the older pin. The gap is modulo the supplied moves only; [BS PR 11](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/11) fills the corrected cycle with a larger dictionary. |
| Slot minima of the odd nine-sum class modulo fixed-sum moves (B1) | [Block quotients](../companions/mcp/LINEAR.md#block-quotients-and-minimum-slot-supports) over Q: `linear_block_quotient` and `encabulator-linear block-quotient`. Inputs are J, S and a weighted block partition of the columns of J, with an optional representative and AF1 charge list. A failed structural condition gives `not_applicable`, never a minimum. | [Stored certificates](../qa/integration/beilinson-soule/odd-sums/README.md#block-quotients-b1) replayed by [test_bs9.py](../verification/test_bs9.py): gap 1, minimum 35 of 144 slots (full) and 20 of 87 (odd), for the Laurent class and every nonzero class. Scope: original slots modulo the supplied moves. |
| [Degree-three pencil fillings of PENCILS.md](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/14e8edefacce635bdb15bb309a4efbd45f609fba/roadmap/PENCILS.md) for the corrected nine-sum cycle (B6–B8) | [`pencil_search.py`](../companions/discovery/pencil_search.py) proposes. It gives the 38 pencils at radius 4 in `cubic_pencils_221_v1` order, each five-chain L(X, Y, w), its four-times block totals, the fixed-sum lift with a cone at 0, and the 625-assignment mark scan. `export` publishes a checked bundle. | [`check_pencils.py`](../verification/check_pencils.py) is independent and shares no code with the proposer. It rebuilds the 324-term target, the face table and every system. It replays the archived 557-term chain and the 398-term chains, finds that none of the 8,436 projected triples reaches the target, and replays all 625 scan records ([fixtures](../verification/fixtures/bs10_11/README.md), [tests](../verification/test_bs10_11_pencils.py)). Scope: explicit identities in the formal model. General cross-pencil cancellation stays open. |
| Portable research cases and upgrade comparison (U7) | [`research_case.py`](../companions/discovery/research_case.py) packs content-addressed cases. Fixed adapters cover the Weil graph, LPs, linear certificates and B6–B11. `case_summary` gives an MCP inventory. `install.py doctor --diff` compares installations. | [Tests](../verification/test_research_case.py) cover both bridges, every comparison variant, integrity mutations, a work budget and the cache. The [install manifest tests](../companions/mcp/tests/test_install_manifest.py) cover source, bundle and wheel layouts. See [CASES.md](../companions/discovery/CASES.md). |
| Descent witnesses (B10) | [`check_descent.py`](../verification/check_descent.py) replays the DESCENT §1–2 rules with the DEFECT §1 line calculus. [`descent.py`](../companions/discovery/descent.py) proposes over enumerated choices. U7 adapter `descent_witness`. | [Tests](../verification/test_descent.py) cover the double zero, ramified fibres, the fixed-pencil residual and the refusals. See the [fixture README](../qa/integration/beilinson-soule/descent/README.md). |
| Graph periods (B4) | [`check_graph_periods.py`](../verification/check_graph_periods.py) checks walks, cycle bases, signed actions, character projectors, equivariant periods, kernel coverage and AF5 descent. [`graph_periods.py`](../companions/discovery/graph_periods.py) builds the controls. U7 adapter `graph_periods`. | [Tests](../verification/test_graph_periods.py) cover the PARITY §7 labels, the six-component controls and the AF5 small control. See the [fixture README](../qa/integration/beilinson-soule/graph-periods/README.md). |
| Integer-window gaps (B5) | [`check_integer_window.py`](../verification/check_integer_window.py) evaluates the gap formula in constant time, gates completeness and falls back to an exact matrix. U7 adapter `integer_sum_window`. | [Tests](../verification/test_integer_window.py) cover 22,927 formula pairs, 96 matrices and the acceptance values. See the [fixture README](../qa/integration/beilinson-soule/integer-window/README.md). |
| Signed cubical traces (B3) | [`cubical.py`](../companions/discovery/cubical.py) reduces defect-two four-cycles through root pairs, orbit blocks and the lower chain, and thins flat witnesses; [`check_cubical.py`](../verification/check_cubical.py) replays them. U7 adapter `signed_cubical_trace`. | [Tests](../verification/test_cubical.py) cover the pilot fillings, the B0 residual, synthetic linear controls, the eight-sum guard, PAIRS reversals and the adverse controls. See the [fixture README](../qa/integration/beilinson-soule/cubical/README.md). |
| Sparse Laurent certificates (B2) | [`laurent.py`](../companions/discovery/laurent.py) expands, divides and builds the PR 9 goals; [`check_laurent.py`](../verification/check_laurent.py) multiplies back with `check_polynomial.Ring`. U7 adapter `laurent_product`. | [Tests](../verification/test_laurent.py) cover the 1,680-term identity, the symmetries, the block re-expansion against B0 and B1, and ten adverse controls. See the [fixture README](../qa/integration/beilinson-soule/laurent/README.md). |
| Fewest-term laws (U6a) | [`law_support.py`](../companions/discovery/law_support.py) proposes; [`check_law_support.py`](../verification/check_law_support.py) replays. MCP `law_min_support`. | [Tests](../verification/test_law_support.py) cover the specification table, the Q/Z split, work limits, eight rejections and a cross-replay through `check_linear.py`. [Fixtures](../qa/integration/research-capabilities/laws/manifest.json). See [LAWS-AND-OBSERVATIONS.md](../companions/discovery/LAWS-AND-OBSERVATIONS.md). |
| Next observation (U6b) | [`distinguish_models.py`](../companions/discovery/distinguish_models.py) proposes and records new observations; [`check_distinguish_models.py`](../verification/check_distinguish_models.py) replays. MCP `distinguish_models`. | [Tests](../verification/test_distinguish_models.py) cover the pilot, the seven-term pair, minimax, recheck after observation, limits and eight rejections. [Fixtures](../qa/integration/research-capabilities/observations/manifest.json). |
| Linear conflicts and repairs (U9a) | [`linear_conflict.py`](../companions/discovery/linear_conflict.py) proposes; [`check_linear_conflict.py`](../verification/check_linear_conflict.py) replays. MCP `linear_conflict`. Exact equations only. | [Tests](../verification/test_linear_conflict.py) cover the pilot, protection, a second conflict, the recurrence repair, interruption and mutations. [Fixtures](../qa/integration/research-capabilities/conflicts/manifest.json). See [CONFLICTS.md](../companions/discovery/CONFLICTS.md). |
| Affine matrix family bounds (U9b) | [`affine_family.py`](../companions/discovery/analysis/affine_family.py) proposes; [`check_affine_matrix_bound.py`](../verification/check_affine_matrix_bound.py) replays. MCP `affine_matrix_bound`. | [Tests](../verification/test_affine_matrix_bound.py) cover the 17/576 and −1/6 controls, the box hull, sign corners, source enclosures and mutations. [Fixtures](../qa/integration/research-capabilities/affine/manifest.json). See [AFFINE.md](../companions/discovery/analysis/AFFINE.md). |
| Relative image coverage of complete windows (B9) | [`relative_image.py`](../companions/discovery/relative_image.py) builds W, A and A_out for `all_sums_interval_v1` and certifies their ranks natively in a checked bundle. | [`check_relative_image.py`](../verification/check_relative_image.py) requires E A = 0, recomputes every rank exactly and replays the native rank certificates. n = 5, 6, 7 and 8 give missing 0, matching issue 52 ([fixtures](../verification/fixtures/bs10_11/README.md#coverage-of-complete-windows-b9)). Scope: those four finite windows. |
| Joint cancellation across pencils and formal traces (B10) | `joint_cancellation(H, G, x, D)` and the trace checks in [`check_relative_image.py`](../verification/check_relative_image.py). | [Tests](../verification/test_bs10_11_descent.py): the H = I₂, G = [1, 1] example with its mutations, and random cross-checks against stacked solves. triangle_projection and singleton_common_mark are checked on free labels. The DESCENT and SINGLETON premises stay open obligations. |
| Conditional disjoint-translate rank pilot (B11) | [`translate_rank.py`](../companions/discovery/translate_rank.py) proposes rank_only cases with factorization witnesses. | [`check_translate_rank.py`](../verification/check_translate_rank.py) gives exact r_n, upper bounds and dependences. A conclusion about classes is conditional on BS CLOSURE §3–4. Chain pilots are refused, because no audited encoder exists. |
| Transactional certificate export (B12) | `encabulator-linear --out` stages, syncs, reads back and renames. [`linear_export`](../companions/mcp/src/encabulator_mcp/linear_export.py) publishes fresh bundles with read-back, replay, a manifest written last and a no-replace rename. | [`test_linear_export.py`](../companions/mcp/tests/test_linear_export.py) covers the race, read-back mutations, faults and the native overwrite, in every Python optimization mode. |

### Analytical decisions and bounds

| Source or argument | Finite implementation | Evidence to inspect |
| --- | --- | --- |
| Anthropic [Lemma 3.2](https://assets.claude.com/95c246936988e43127bc6b2ceb7077c1dad2d68e.pdf) and [RankTrace.lean][rank-trace] | The source already allows a common scale. [Trace rank](../companions/discovery/analysis/RANKBOUND.md) varies the relative weight and optionally checks a factor span. [Hidden rank](../companions/discovery/analysis/OPTIMALITY.md) checks attainment and exclusion from one-sided bounds. | [Factor tests](../companions/discovery/analysis/test_rankbound.py), [multiplicity tests](../companions/discovery/analysis/test_rank_extensions.py) and [scalar Lean proofs](../companions/discovery/analysis/optimality-lean/README.md). The Hermitian reduction remains a written argument. |
| [Finite Fourier support and root count](../companions/discovery/analysis/COMB.md) | For spacing inverse $m\in\{4,8\}$, period $N=m^2$ and $m\le g\le N/2$, the supported mixed-sign eigenvector exists exactly for $g\le N/4$. The checker expands coefficients or verifies the degree obstruction. | [All 30 decisions](../companions/discovery/analysis/test_comb_gap.py). At $m=8,g=17$ a nonzero polynomial of degree at most 30 would need 33 distinct roots. A positive witness has a separate conditional lift. |
| Real-root isolation, inertia and [kernel-safe Schur arguments](../companions/discovery/analysis/SPECTRAL.md) | Classify a symmetric polynomial matrix at endpoints, exceptional points and intervening cells. [Modular proposals](../companions/discovery/analysis/MODULAR-PENCIL.md) still require exact characteristic coefficients. Treat singular point values separately from local series. | [Interval restrictions](../companions/discovery/analysis/test_spectral_restriction.py), [same-target routing](../companions/discovery/analysis/test_routing.py) and [case 04](../qa/analysis/samples/04-spectral-schur-germ.goal.json) |
| Hilbert-space projection and contraction estimates | [Delayed jets](../companions/discovery/analysis/LAPLACE.md) use a confluent Gram system. For uncertain data a checked support penalty gives a lower bound and a feasible offset gives an upper bound. | [Case 08](../qa/analysis/samples/08-delayed-jets.result.json) attains squared energy $5/4$. [Tests](../companions/discovery/analysis/test_laplace.py) include nonzero gaps. [Formal results](../companions/discovery/analysis/formal/README.md) identify the analytical premises. |
| [Literal prime deficit][literal] and [positive energy windows](../companions/discovery/analysis/RAMP.md) | Regenerate prime powers and integrate positive-part moments on complete cells through endpoint 125. The [moment graph](../companions/discovery/analysis/examples/graph-moment.goal.json) joins adjacent energies and applies Cauchy–Schwarz. | [Power-window audit](../companions/discovery/analysis/POWER-WINDOWS.md) covers $[4,8]$ and $[16,64]$. It leaves $[8,16]$ uncovered and the uniform tail open. |
| [Canonical source channels][channels] and [normalization][normalization] | [Source reconstruction](../companions/discovery/analysis/WEIL-SOURCE.md) encloses all 81 entries at aperture $49/4$ using 19 channels and the full pole contribution. [Graph replay](../companions/discovery/analysis/GRAPH.md#tight-bounds-for-the-same-source) verifies the spectral bracket. | [Source tests](../companions/discovery/analysis/test_weil_source.py) and [interval tests](../companions/discovery/analysis/test_box_transport.py). The [Lean transfer](../companions/discovery/analysis/composition-lean/source-transfer/README.md) assumes entry enclosures and proves the row-sum bound. The Python evaluator and sharper transports require separate review. |
| [PermanssonLean pipeline soundness][pipeline] | [Analytical graphs](../companions/discovery/analysis/proof_graph.py) verify ordered inputs and retain unresolved premises. Reuse requires replay for the current goal. | [Scope tests](../companions/discovery/analysis/test_scope.py) and [composition theorem](../companions/discovery/analysis/composition-lean/README.md). This theorem assumes sound local rules and valid implications along edges. |

### Reproduce a quotient, two rank decisions and a graph

Use Python 3.12 or later and a POSIX shell from the repository root. Construction writes to fresh paths. Keep each original goal as a separate input to verification.

```sh
set -eu
work=$(mktemp -d)
d=companions/discovery
a="$d/analysis"
goal="$d/examples/common-quotient.json"
python3 -B "$d/discover.py" "$goal" --write-evidence "$work/quotient.json"
python3 -B "$d/verify.py" "$goal" "$work/quotient.json"
for case in 29 30
do
  base="qa/analysis/samples/$case-hidden-rank"
  python3 -B "$a/analysis_cli.py" verify "$base.goal.json" "$base.proof.json"
done
plan="$a/examples/graph-moment.goal.json"
python3 -B "$a/proof_graph.py" prove "$plan" "$work/moment.json"
python3 -B "$a/proof_graph.py" scope "$plan" "$work/moment.json"
```

The quotient verifier accepts two independent rows. Case 29 has minimum rank three and strict energy gap $3/2$. Case 30 establishes infeasibility with gap one. Both reports have status `established`. Inspect `results[0].feasible` to distinguish them. The graph derives a strict first-moment upper bound of $1/25$ on $[50,125]$. Its `result.unresolved` list is empty. Compare [case 21](../qa/analysis/samples/21-weil-direction.result.json), which depends on supplied source enclosures.

For the two finite decisions and two scalar inequality checks see [analytic-core](../companions/analytic-core/README.md). For method comparisons see the [campaign](../companions/discovery/CAMPAIGN.md) and [ablation](../companions/discovery/ABLATION.md). Timings and completion rates describe their recorded input families. The [integrated build](../INTEGRATED-BUILD.md) identifies research influences on search and evaluation separately from the mathematical arguments above.

### Reuse a recurrence in Rust

The [worked example](MATHEMATICAL_COMPANIONS.md) combines three bounded operations. Run `python3 -B verification/replay_mathematical_companions.py` from the repository root to exercise the [consumer](../verification/mathematical_consumer.rs).

| Research source | Candidate library | What to check |
| --- | --- | --- |
| [Observable reductions](../research/autonomous/README.md) | [Discovery](../companions/discovery/rust/README.md) | Replay the reduction with the original integer matrix and output row. It preserves that output for every initial state. |
| [Conjecture and replay](../research/theorems/README.md) | [Theorems](../companions/theorems/README.md) | Fit a monic integer recurrence to a sample, then verify it for the supplied matrix, output and initial state. |
| [Ten generations of reuse](../research/accumulation/README.md) | [Accumulation](../companions/accumulation/README.md) | Check saved laws on admission and reload. Apply a filter to a second sequence and reuse its new law’s nonzero powers on a third. Check each resulting law against its model. |

The libraries use checked `i128` arithmetic. The experiments ran separate research implementations. Their benchmark scores, Lean results and intervention histories apply to the programs and statements documented in each study.

## Research revisions

| Role | Commit | Git tree |
| --- | --- | --- |
| Original 1.x source authority | [`d649f57310bb05a306d3d488ba019e4ab45b0b20`][legacy] | `898318555883631fc1b8ffa0f2480e3360b2df9d` |
| v1.8 manuscript and Lean inspection pin | [`24895bed922d8a24ed8937c1cac56547260d4ddf`][archive] | `8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2` |
| Upstream `main` observed on 2 December 2026 | [`a8f2c5930e79a26657fffeabb6833f68ba0d917b`][observed] | `9d20fb60fd48d0645dce3ba6ea985081c782ae8e` |
| Discovery research branch recorded in [sources.json](../companions/discovery/sources.json) | [`c5d71d97c666d04e58a57371be2f29f633045434`][discovery] | `5a6f966e2bf5f18d61e330e1deafddd55a9b5f92` |
| Analytical source references for rank, ramp and canonical channels | [`f6471f0e2027e2aaaca1315e0768826ee01e5840`][analysis] | `89aef9e06243f00bd8c904f26c28a6906a3539d9` |

The 2 December observation followed [PR #332][round-7], whose merge commit has the v1.8 archive pin as its first parent. The entire `Zeta23/` subtree (`3a28d4c013264397f3859e76f2176beb6b79f86f`), `lean-toolchain`, `lakefile.toml`, `lake-manifest.json` and the three dated paper subtrees have identical Git identities at those two revisions. The paper index changed, and the merge added Round 7 verification material. Later companion references have their own pins. For each core binding use the commit recorded in the theorem map.

## Dated manuscript archive

| Archive date | Current PDFs | Historical manuscripts | Manifest and Git blob |
| --- | ---: | --- | --- |
| 21 November 2026 | 43 | — | [`papers/MANIFEST_2026-11-21.json`][nov21] · `e9852a30387ed0c98418659261ec8e49772510df` |
| 26 November 2026 | 3 | XXX–XXXII v0.2 PDFs and XXXIII v0.1 Markdown | [`papers/2026-11-26/MANIFEST.json`][nov26] · `a819b90a425305cc4688cafcb16a6e4301a4c078` |
| 29 November 2026 | 6 | — | [`papers/2026-11-29/MANIFEST.json`][nov29] · `c8199d6331af00eb9018da9b43928362c2bfefbb` |

All 56 manuscript paths and blob IDs in v1.8 §§3.2–3.3 match the pinned Git tree. All byte counts listed in the specification also match GitHub's metadata. The archive comprises 52 current PDFs, three superseded PDFs, and one Markdown predecessor. This was an inventory check. Manuscript rendering, proof review, and independent remote byte authentication remain separate evidence requirements where applicable. [Archive reading guide][reading-guide]

The v1.8 screening ledger provisionally identifies M53 as the separately stored `RH_Full_Master_v0_9_4.pdf` dated 30 November 2026. The specification records a provider-reported size of 2,850,245 bytes. Corpus inclusion and an authenticated raw-file hash remain open. Preserve the inherited arithmetic attribution to Levent Alpöge with Claude in any extraction that uses that material. [Generalized proof map][generalizations]

## Source review for each new contract

Record the correspondence (`DIRECT`, `ADAPTED`, or `SUPPORT`) separately from the mathematical authority. Use the pinned [reuse catalogue][reuse] and [results and formalization map][results] to locate a source, then record the evidence for the selected authority.

| Authority | Evidence to record |
| --- | --- |
| `FORMAL_SOURCE` | Exact Git commit, path and blob, fully qualified Lean declaration and type, reviewed body, dependency and axiom closure, and the justification for the finite specialization. |
| `PAPER_DERIVATION` | Current pinned manuscript and blob, printed page and numbered result, proof and assumptions, and the finite derivation. |
| `CLASSICAL_INHERITED` | Standalone proposition, supporting proof and attribution to the classical or inherited source. |
| `LOCAL_PROOF` | Explicit local proposition and independently reviewed proof, with related research links recorded as context when appropriate. |

E0 reviews the exact specification, including domain, shape, degenerate cases and mathematical outcomes. E1 reviews source correspondence, the finite specialization, attribution, and proofs of the algorithm and any certificate checker. Review implementation evidence separately under E2–E6. A Lean declaration supplies mathematical authority for its stated conclusion. The Rust algorithm, resource envelope and independently checked outputs require their own evidence.

## Historical proposal and current scope

The initial P16a.1 proposal identified the real, rational and integer operations in G01–G21 and S01–S09. The v1.8 specification gives the contracts in §§13.5–13.6 and prerequisites in §14.7. G22 profiles, S10–S13, complex S07/S08 variants, allocation and accelerators had separate approval and qualification decisions. Use the [implementation status](EXPANSION_BUILD_STATUS.md), [optional packages](OPTIONAL_PROFILE_PACKAGES.md) and [qualification epochs](../verification/epochs/README.md) to check present scope and outstanding review.

[discovery]: https://github.com/HMarcusWH/zeta-23-lean/tree/c5d71d97c666d04e58a57371be2f29f633045434
[analysis]: https://github.com/HMarcusWH/zeta-23-lean/tree/f6471f0e2027e2aaaca1315e0768826ee01e5840
[rank-trace]: https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean
[literal]: https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICARound6/PrimeDeficit/Source.lean
[channels]: https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/CanonicalSourceChannels.lean
[normalization]: https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/SourceWeilMatrixReconciliation.lean
[pipeline]: https://github.com/HMarcusWH/PermanssonLean/blob/5d15113348be61000e2bf764a3eaf1fd88c10099/PermanssonResearch/Composition/PipelineSoundness.lean

[legacy]: https://github.com/HMarcusWH/zeta-23-lean/tree/d649f57310bb05a306d3d488ba019e4ab45b0b20
[archive]: https://github.com/HMarcusWH/zeta-23-lean/tree/24895bed922d8a24ed8937c1cac56547260d4ddf
[observed]: https://github.com/HMarcusWH/zeta-23-lean/commit/a8f2c5930e79a26657fffeabb6833f68ba0d917b
[round-7]: https://github.com/HMarcusWH/zeta-23-lean/pull/332
[nov21]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/MANIFEST_2026-11-21.json
[nov26]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/MANIFEST.json
[nov29]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-29/MANIFEST.json
[reading-guide]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/README.md
[reuse]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/docs/REUSABLE_COMPONENTS.md
[results]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/docs/RESULTS_AND_FORMALIZATION.md
[generalizations]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/docs/master-paper-generalizations.md
