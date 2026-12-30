# Research contributions and novelty

[Reproducing three Alpha 13 workflows with external libraries](research/alpha13-comparisons/README.md) separates earlier mathematics, custom implementation and independent replay. The evidence supports a comparison of integrations. It makes no claim of worldwide exclusivity. The [paired measurements](verification/measurements/alpha13/RESULTS.md#external-software) show exactly where the specialized implementation is faster. Its finite-prefix treatment of B11 motivated a narrower bound in RE2. Its projected-cell calculation for C06 gives a second, independently testable route through the Green estimate.

The Encabulator turns mathematics developed, adapted and assembled during the Zeta-23/RHRC research programme into executable reasoning machinery. Its contributions include finite specializations, exact decision procedures, proof-producing reductions and mechanisms for retaining useful laws and methods. Assessing those contributions requires tracing the mathematics into the implementation and then checking what the resulting system enables. The [research extraction map](docs/RESEARCH_EXTRACTION_MAP.md) supplies that trace; [provenance](docs/PROVENANCE.md) records attribution and source revisions.

This catalogue separates five kinds of contribution. They can coexist in one method, but require different evidence.

| Contribution type | What is being contributed? | Appropriate evidence |
| --- | --- | --- |
| Mathematical extraction | A research construction becomes a bounded operation with explicit inputs, outputs and assumptions. | Source correspondence, finite derivation, implementation contract and replay. |
| Algorithmic | A representation, reduction or search strategy changes the work needed for a specified problem. | Correctness argument, resource model and a comparison using equivalent inputs and outputs. |
| Architectural | Construction, verification, composition and reuse fit together with explicit mathematical obligations. | Interface contracts, rejecting controls and examples that exercise the complete path. |
| Experimental | A method succeeds, fails or transfers on a recorded problem family. | Protocol, individual outcomes, controls, baselines and reproducible analysis. |
| Candidate mathematical addition | A precise statement or refinement merits comparison with the mathematical literature. | Full hypotheses and proof, followed by specialist priority review. A passing program or Lean check does not establish historical novelty. |

The current core has **206 mathematical contract bindings**. They comprise 23 direct specializations, 109 adaptations and 74 support operations, including 63 inherited contracts. The latest four adaptations cover [finite graded coordinates, signed actions, chain maps and filtrations](docs/adr/solver-bounded-core.md). These categories describe how the source mathematics maps to the implementation. Discovery and analytical companions have separate inventories. See the [theorem map](verification/theorem_map.json) for each binding and its bridge obligations.

For current executable coverage, use [Capabilities](CAPABILITIES.md). For exact statements and proof records, use [Theorems](THEOREMS.md). For the relationship between research and reusable machinery, use [Architecture](docs/ARCHITECTURE.md).

## Research kits

The [follow-up studies](research/kits/README.md) pose specific questions suggested by earlier experiments. Their [claims and bounds](THEOREMS.md#research-kits) are proposals for mathematical review. No historical priority has been established.

| Established starting point | What to assess here |
| --- | --- |
| Integer elimination and Hankel rank | [Which next integers survive the minimum-order condition?](research/kits/archive/README.md) Check the exceptional point as well as the progression. |
| Rule 90 signed sums and [Stern moments](https://arxiv.org/abs/1901.04647) | Check the [common-site encoding and multiplier spectrum](research/kits/overlap/README.md) and the [weighted specialization](research/kits/overlap/stern.md). The marked-site moment itself is classical. |
| Transfer matrices and independence polynomials | Assess the [sharp cutoffs and minimal obstructions](research/kits/graphs/README.md) for variable seams and fixed circumference. |
| Majorization and convex spectral objectives | Assess the [tail constraint and exact rank threshold](research/kits/spectral/README.md) with simultaneous disturbances. |
| Finite ring stability certificates | Distinguish the [search correction](research/kits/finite/README.md) from the [density bounds, cutoff formula and all-length optima](research/kits/stability/README.md). |

The engine checked supplied models and helped construct certificates. Moving from these cases to general results required separate proofs. A successful replay cannot settle provenance, establish completeness outside the stated domain or convert an observed pattern into a theorem.

## 1. Hidden rank from partial information

**Types: extraction, algorithmic, candidate mathematical addition.**

The problem asks for the least possible rank of a positive semidefinite component $A$, given only bounds on its trace, the trace and squared Frobenius norm of $A+B$, and the number of positive eigenvalues of the Hermitian component $B$. It does not supply the entries of either matrix.

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | The starting point is the rank–trace inequality in the [Anthropic paper, Lemma 3.2](https://assets.claude.com/95c246936988e43127bc6b2ceb7077c1dad2d68e.pdf), recorded with attribution in [Zeta23 `RankTrace.lean`](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean). |
| What mathematics was already known? | Spectral decomposition, Cauchy–Schwarz and the source rank–trace inequality. The source already permits optimization of a common scale. |
| What is the precise addition here? | [Trace rank](companions/discovery/analysis/RANKBOUND.md) also optimizes the **relative weight**. [Hidden rank](companions/discovery/analysis/OPTIMALITY.md) solves the stated aggregate uncertainty problem exactly, with an attaining diagonal pair and a separating inequality excluding smaller ranks. Priority for these formulations is unassessed. |
| What is executable? | Python constructs and checks certificates; [analytic-core](companions/analytic-core/README.md) implements the base scalar rank decision in checked Rust arithmetic. The Rust CLI returns a decision, not the Python JSON certificate. Optional positive-multiplicity constraints are a separately documented Python extension. |
| Why does it matter computationally? | The base algorithm works on scalar constraints, with dimension appearing as an integer. It avoids constructing the unknown matrices. A suitable baseline is another structure-aware aggregate solver; elimination on a supplied matrix answers a different question. |
| What verifies it? | The certificate checker reconstructs attainment and exclusion without searching over ranks. [Lean modules](companions/discovery/analysis/optimality-lean/README.md) check scalar minimization, gap and dual inequalities. The reduction from general Hermitian matrices to those scalar premises is a written proof. |

For $t=\max(T,0)$, the decisive quantity is

$$
E_r=\min_{0\le x\le\min(a,t)}\left(\frac{x^2}{r}+\frac{(t-x)^2}{p}\right).
$$

The least feasible rank is the first $r\in\{0,\ldots,n-p\}$ with $E_r\le F$, using the endpoint conventions in the proof. This replaces a matrix feasibility question by a one-variable energy calculation. The [complete lineage case study](docs/SPECTRAL_LINEAGE_CASE_STUDY.md) follows the source, derivation, synthetic application, Rust answer and certificate replay. A hypothetical dense representation avoided by this reduction is not data that the engine read or compressed.

## 2. A constructive negative direction

**Types: extraction, algorithmic.**

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | The pair-block witness in [Zeta23 `ProbeGramNegativity.lean`](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/ExceptionalZero/ProbeGramNegativity.lean). |
| What mathematics was already known? | Orthogonal projection, Gram determinants and the quadratic form of a difference of two rank-one operators. The identity below is elementary linear algebra. |
| What is the precise addition here? | A real rational specialization with canonical coordinates, checked degeneracies, exact margins and a separate verifier. Its value lies in extracting a constructive operation from the research argument; no originality claim is made for the identity. |
| What is executable? | [P17 and X01 contracts](docs/adr/p17-x01-production-contracts.md) construct and check the witness, its energy and the conditions for strict negativity. |
| Why does it matter computationally? | For the isolated structured form, construction and verification take linear checked arithmetic and constant additional space. A dense background or full target still requires its own quadratic checks. |
| What verifies it? | The checker re-evaluates the Gram entries, coordinates, contractions and energy. [Source audits](docs/adr/p17a-gram-contract.md), exact reference cases and [Lean instances](verification/lean_instance_reports/signed-gram-receipt.txt) cover distinct parts of the correspondence. |

For $B=c(xx^T-yy^T)$, put $a=x^Tx$, $b=y^Ty$, $g=x^Ty$, $\Delta=ab-g^2$ and $w=ay-gx$. Then

$$
x^Tw=0,\qquad y^Tw=\Delta,\qquad w^TBw=-c\Delta^2.
$$

Strict negativity follows exactly when $c>0$ and $\Delta>0$. Empty or collinear inputs retain their algebraic result without that strict conclusion. The example illustrates how a proof can specify the computation directly.

## 3. Exact Laplace Gram calculations

**Types: extraction, algorithmic.**

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | [Zeta23 `WeightedLaplace.lean`](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICA/WeightedLaplace.lean) and the pinned Paper XVII, as mapped in [X09](docs/adr/s03-x09-x20-contracts.md#x09--confluent-laplace-gram-and-target). |
| What mathematics was already known? | The classical integral of an exponential times a monomial, Cauchy determinants, confluent limits and Schur complements. |
| What is the precise addition here? | A finite real positive-node specialization, including cross terms, derivative conventions, the confluent determinant and checked target innovation. |
| What is executable? | Exact rational Gram entries and determinant checks in the core; related projection and delayed-jet bounds in the [analytical companion](companions/discovery/analysis/LAPLACE.md). |
| Why does it matter computationally? | For the stated function family, the integral $\int_0^\infty t^{k+l}e^{-(x+y)t}\,dt=(k+l)!/(x+y)^{k+l+1}$ is evaluated algebraically. Numerical quadrature is unnecessary for these inputs. |
| What verifies it? | Construction uses a moment recurrence; the checker independently evaluates factorials and powers. Exact elimination checks the entries and determinant. The [guide](docs/guide/14-piecewise-energy-and-laplace.md) separates algebraic target checks from premises about source functions. |

The contribution is the research-to-contract translation and its checked use. It does not claim invention of the integral identity or cover arbitrary integrands.

## 4. Discovering the representation a question needs

**Types: algorithmic, architectural, experimental.**

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | The observable-reduction programme documented in [PR #22's study](research/autonomous/README.md), followed by the [Rust discovery library](companions/discovery/rust/README.md). |
| What mathematics was already known? | Invariant row spaces, Krylov closure, weighted-automaton minimization and exact constrained reduction, including CLUE. The [prior-art review](research/autonomous/PRIOR-ART.md) identifies the relevant formulations. |
| What is the precise addition here? | Search and certificate paths for the supplied operator and output representations, with minimum-dimension arguments in the stated linear class and controls that expose when a reduction disappears. |
| What is executable? | The discovery companion closes observed rows under rational operators and verifies the reduction. The bounded Rust library implements the documented single-output integer-matrix case. The [switched-lift study](research/accumulation/rep/README.md) uses a separate research implementation and a supplied polynomial language. |
| Why does it matter computationally? | Future queries can use the retained state sufficient for their observable. The largest signed-cycle example has ambient dimension 268,435,456 and rank four, while one sign flip forces full rank. The dimension ratio is not a measured runtime speedup. Supplied tensor factorizations are part of the input. |
| What verifies it? | Row origins, independence and intertwining identities establish the stated minimal realization. All 72 original ranks matched; an [operator-order discrepancy](research/autonomous/ORDER.md) limited strict end-to-end reductions to 46 of 61 possible cases in that original run. |

The representation question also has two different minima: state dimension for linear updates and readout, and linear input-measurement dimension when arbitrary decoding is allowed. The [follow-up](research/accumulation/rep/README.md) distinguishes them and shows why arbitrarily small perturbations can destroy an exact reduction while fixed-horizon approximation remains good.

## 5. More completions under a fixed search allowance

**Types: algorithmic, experimental.**

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | The exact observable campaign and its [implementation register](docs/EXACT_UPGRADES.md#implementation-register), using the structural reductions above. |
| What mathematics was already known? | Exact linear elimination, quotient representations and algebraic certificates for values constant across a feasible set. |
| What is the precise addition here? | Routing and work-accounting changes that try structural reductions within a bounded construction allowance, with a separate replay of the resulting claim. |
| What is executable? | The `quotient-auto` policy in the discovery companion. `qualified` remains the default. See the [worked example and replay commands](docs/EXACT_UPGRADES.md). |
| Why does it matter computationally? | At 600 construction units, the synthetic held-out trial completed 1,554 of 3,456 ordered goals versus 1,233 for `qualified`: 321 gains and no losses. Overall verified throughput was 10.7% lower, and p95 wall time rose from 18.31 to 24.51 ms. This is a coverage–cost tradeoff. |
| What verifies it? | Archived goals, receipts, matched outcomes and [ablations](companions/discovery/ABLATION.md). Free-column checks account for 51 additional completions and quotient routing for another 270. At 100,000 units every policy completed all cases. |

These counts concern ordered goals on the documented synthetic bank, not 3,456 independent mathematical discoveries or general superiority over other systems. The [performance guide](docs/PERFORMANCE.md) keeps construction work, verification work, time and input representation separate.

## 6. Composing and reusing mathematical knowledge

**Types: architectural, experimental.**

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | The [analytical proof graph](companions/discovery/analysis/GRAPH.md), [cumulative discovery experiment](research/accumulation/README.md) and subsequent [Rust accumulation library](companions/accumulation/README.md). |
| What mathematics was already known? | Logical composition, recurrence synthesis, reusable program libraries and structure-guided search. The [priority review](research/accumulation/PRIOR-ART.md) covers DreamCoder, Berlekamp–Massey, Krylov methods and invariant subspaces. |
| What is the precise addition here? | A concrete path from checked results to reusable filters or coefficient-support patterns, while preserving the original goal, source history and proof obligations for each new target. Analytical graphs retain unresolved assumptions. |
| What is executable? | Graph construction and replay, bounded generated instructions in the research experiment, and admission/reload/transfer operations in Rust. The application supplies its model catalogue and storage. The instruction grammar and proof methods were programmed in advance. |
| Why does it matter computationally? | A generation-7 degree-12 law led to a filter, a degree-14 law and a support-pattern transfer that solved a new generation-8 task. Removing the filter or learned pattern removed that success. Sustained improvement did not follow: at generation 10 the method arm scored 34/50, versus 47/50 conventional and 50/50 for both full Hankel and rational Berlekamp–Massey. |
| What verifies it? | Each target has its own exact certificate. The [post-scoring intervention record](research/accumulation/FOLLOWUP.md) supports the specific transfer claim on one bank. [Composition formalization](companions/discovery/analysis/composition-lean/README.md) assumes sound local rules and valid implications. Rust replay checks 50 supplied laws and rejects 50 alterations; those are implementation checks, not 50 new discoveries. |

A source-history edge explains why a method was tried. It need not be a premise in the proof of the resulting theorem. The [architecture](docs/ARCHITECTURE.md) distinguishes this implemented inner cycle from the broader, human/AI-assisted cycle that develops new mathematical machinery. Sustained autonomous expansion of that machinery remains unestablished.

### What the new recurrence tests establish

The [solver comparisons](docs/RECURRENCE_SOLVERS.md) distinguish the mathematical method from the software that selects and checks it. Hankel equations, Berlekamp–Massey, interpolation and row-space reduction are established techniques. The engineering contribution is making their different proof obligations explicit and reusing a checked result where the next model permits it.

| Observation | Control that explains it |
| --- | --- |
| Both ratio methods predicted all 48 hidden terms on each of 100 shifted examples. Both fixed-coefficient methods missed the first hidden term every time. | The [ratio study](research/recurrence-benchmarks/poly/README.md) includes direct rational interpolation, which was faster than the research worker. The four families were chosen for their first-order ratios. |
| A learned pattern resolved 250 ambiguous short prefixes with the supplied models. | A [conventional solve](research/recurrence-benchmarks/short/README.md) given the same positions and models also resolved all 250. A second valid continuation demonstrates why the observations alone left the choice open. |
| Direct reduction took less time than a scalar probe followed by Hankel fitting and replay. | Both routes received the same matrix and output row. Both passed all 200 [structured cases](research/recurrence-benchmarks/universal/README.md). Their timings apply to those implementations and inputs. |
| Direct Hankel was faster on the clean constant-coefficient task. | On the [200-case panel](research/recurrence-benchmarks/dense/README.md), the screened worker needed its own full Hankel fallback for 60 dense laws. None matched its stored filters or coefficient patterns. |

These comparisons test the choice of model, the use of extra information and the cost of checking an answer. Historical priority for an algorithm requires separate evidence.

## 7. Quantitative stability and finite sampling

**Types: candidate mathematical addition, experimental.**

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | The rule search in [PR #23](research/theorems/scale/README.md), followed by AI-assisted proof development and [PR #24's extensions](research/accumulation/ca/THEOREMS.md). |
| What mathematics was already known? | Cellular-automaton conservation laws, the Rule 14 traffic/run-count relationship, local currents and de Bruijn circulation methods. [Literature notes](research/accumulation/PRIOR-ART.md) identify these precedents and the remaining comparison questions. |
| What is the precise addition here? | Quantitative Rule 14 stability estimates, a sharp single-period sampling statement for arbitrary local observables, a sufficient test for conservation by any finite-radius binary cellular automaton, and exact small-width constants under the stated defect definitions. |
| What is executable? | Exact finite searches, rank and linear-program certificates, plus Lean proofs for the named stability estimates and lower bounds. General sampling arguments C2 and C3 are written proofs. |
| Why does it matter computationally? | Finite checks can imply statements for all ring lengths under the specified hypotheses. The two-length stability coefficient is $985/17$ in place of the earlier 1,950, with a different required set of test lengths. The [registry](THEOREMS.md#rule-14-stability) gives the complete conditions. |
| What verifies it? | [Lean replay and axiom records](research/accumulation/lean/README.md), [finite certificates](research/accumulation/ca/README.md) and written proofs. The 768 minimum cutoffs and 768 conservation kernels are different inventories. Optimality of the general upper coefficient and historical priority remain open. |

The mathematical candidates here are the precise estimates, thresholds and constants. Rediscovery of a known conservation law or successful finite checking does not by itself establish those general statements or their novelty.

## 8. Uniform spectral estimates for a countable divisor

**Types: candidate mathematical addition, extraction, experimental.**

The spectral research is a substantive mathematical strand in its own right. It should be evaluated through its analytic hypotheses and proof, as well as through the finite operations already extracted from it.

| Question | Contribution and boundary |
| --- | --- |
| Where did it originate? | The Zeta-23 spectral-descent problem and the [weighted difference Gram study](research/theorems/spectral/README.md), followed by [filtered displacement estimates](research/accumulation/spectral/README.md). Each note pins its research inputs. |
| What mathematics was already known? | Binomial coherent-state kernels, Vandermonde/exterior algebra, classical pole-recovery methods and Turán power-sum estimates. The notes explicitly attribute these ingredients. |
| What is the precise addition here? | For the specified countable divisor at every fixed exterior rank, a relative Gram-diagonal error bound uniform in both integer indices, including ties in leading magnitudes. The separate filtered formulation yields two-sided displacement bounds under its finite-height and polynomial hypotheses. Priority for the exact statements is unresolved. |
| What is executable? | Finite exact determinant and interval experiments, local polynomial identity checks, and filtered finite controls. These research implementations are not a general Rust API for the countable-divisor theorem. |
| Why does it matter computationally? | The argument replaces phase-sensitive cross terms by a controlled positive diagonal approximation. It identifies which structural conditions permit a reduction and why stronger uniform claims fail. The filtered estimate also shows that the identity already minimizes its particular filter penalty. |
| What verifies it? | The analytic proofs are written. [Lean `Gap.lean`](research/theorems/spectral/Gap.lean) checks two local identities; Python replays 672 finite determinant comparisons and 240 interval decisions. Neither proves the analytic theorem. [Claim registers](research/theorems/spectral/claims.json) retain the open unbounded upper-bound obligation. |

The central estimate is

$$
\left|T_{L,k}(n,m)-Z_{L,k}(n,m)\right|
\le C_k\eta_k^L Z_{L,k}(n,m),\qquad 0<\eta_k<1,
$$

for $n\ge1$, $m\ge0$, $L\ge k-1$. The constants depend on the **actual divisor**, and no effective divisor-independent onset is asserted. The [counterexamples](research/theorems/spectral/README.md#6-falsification-and-costs) rule out the analogous universal decay over all spectra. The finite Prony comparison in the same note favours the conventional exact polynomial method on its known-order task; its output differs from the two spectral ratios. Neither result closes the independent spectral route's unbounded step.

## How to assess a new contribution

Use the six questions above before assigning a claim to the catalogue. Record the established ingredients and exact addition separately, and link a complete statement rather than relying on a suggestive example. Keep the executable domain, proof coverage and comparison task explicit. A mathematical argument can be valuable before it becomes an API; an implemented extraction can be valuable without a claim of first discovery.

The [extraction map](docs/RESEARCH_EXTRACTION_MAP.md) owns source-to-contract correspondence. [Theorems](THEOREMS.md) owns statements and proof status. [Capabilities](CAPABILITIES.md) owns current executable coverage. [Performance](docs/PERFORMANCE.md) owns measured comparisons. Together they make the research contribution reviewable without treating these different forms of evidence as interchangeable.
