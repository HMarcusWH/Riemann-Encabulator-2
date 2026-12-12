# Mathematical Strategy Discovery Architecture

This continuation runs as an opt-in companion inside Riemann Encabulator 2.0. In the source archive, start from companions/discovery. The Rust kernel, portable checker and its proof policies retain their existing contract types.

## From raw goal to independent admission

| Stage | Concrete interface | Responsibility |
|---|---|---|
| Problem | strategy_cli.py consumes bounded JSON | Parse an exact original goal with domain, dimension, data, and an evaluation or output objective. |
| Candidate generation | strategy/engine.py and catalog.py | Select applicable typed actions, generate problem-dependent representations, price competing actions and record unresolved obligations. |
| Execution | exact.py, poly.py, tangent.py, blocks.py, product.py, displacement.py | Construct a representation, solve a derived problem or produce a witness. |
| Proof construction | proof envelope and typed nested child records | Bind every certificate to the full original or independently reconstructed derived subgoal. |
| Mathematical admission | strategy_check.py and strategy/check.py plus independent leaf checkers | Replay exact identities, validate the entire original goal and reject mismatched or unsupported evidence. |
| Explicit retention | --write-knowledge followed by --knowledge | Store caller-selected verified evidence and re-establish its prerequisites in a later problem. |

The archive includes [contract metadata](contract-registry.json) for the new routes and the 202 inherited records. The engine consults the executable subset in catalog.py for valid source goal types. Search scores are generated from the current problem size and route. Metadata cannot register a new theorem or expand the checker. The unmodified portable native verifier still evaluates its own wire dialect. The new strategy proof format independently checks claims outside that dialect.

## State, search and stopping

For each visited goal the engine records a typed subject and canonical hash, pending obligations by route, original data or a derived chart, attempts, phases, normalized arithmetic counters, elapsed time, rejected prerequisites and verified results. This is a finite directed search implemented by a per-goal priority queue and recursively reconstructed child goals. A repeated verified subject under the same mode reuses its evidence. A recursion guard rejects repeated active states. Decomposition subgoals strictly reduce dimension. A fixed depth, route count, arithmetic width, exact-work budget and wire size bound stop the search. No action may mint a fact admission has not checked.

Primary choices are:

- **Polynomial quotient.** Grow the row span under Jacobian coefficients, either by materializing the matrix pencil or by streaming gradients of projected field components. When a row is accepted, record its parent and coefficient label. Derive a right inverse and reduced field in a discovered basis. Replay checks preservation and minimum dimension.
- **Polynomial product.** Use exact coefficient maps to find common reducing sectors. The relatively cheap commutant search can run on a subset. That subset is only a proposal when a split is found. Independent full-field certificates for every sector and reconstruction discharge the product obligation. A proved obstruction on a subset suffices for no split of the full family.
- **Linear system.** Explore conventional elimination, shifted recurrences, reciprocal-rank geometry, exact permutation charts and independent sectors. A sector route generates genuine smaller linear goals, searches each in that coordinate system and proves the original lift. Local acceptance in only some sectors cannot establish the original system.
- **Ordered tangent observation.** Choose direct derivatives, cache full Jacobians at accessed anchors, construct a polynomial quotient before differentiating or try reviewed reuse. In the quotient route the terminal checker evaluates the shorter word in reduced coordinates and lifts its row exactly. The final feasibility, ambiguity or contradiction witness binds the result to the original observations.
- **Common blocks and prior exact goals.** Coordinate support gives a fast candidate. The metric commutant can expose dense hidden sectors or prove a scoped obstruction. Existing observable and invariant-word problems have a compatibility route that reuses the previous exact checker.

Phase counters distinguish *strategy choice*, representation construction, route execution and independent replay as implemented. For the polynomial constructor, creating the basis and building its reduced field share a discovery stage. Search wall time covers those phases and code overhead. The engine reports a first constructed representation before independent acceptance and a first verified terminal result after acceptance. The lab records an additional cold verifier process and its separate clock. Work counters are algorithm-specific and report which operations were metered. The standalone inherited checker retains its published caps. The strategy adapter also charges its rational operations to the admission meter. Verification work includes logical debits on cached nested replays. The physical counter deducts those debits, and the final root is always replayed from the original with a fresh cache that only reuses identical subtrees within that admission.

A search report separates the following charges.

| Metric | What it covers |
|---|---|
| `work` or `search_work` | Construction, including shape validation, scheduling and failed search stages |
| `verified_work` | Historical cumulative checking cost, including child attempts and the terminal body, with root shape validation already allocated to search |
| `fresh_admission_work` | The final public admission, including root shape and all descendants under a fresh replay cache |
| `auxiliary_work` | Separate independent checks of proposed or cached observable quotients |
| `evidence_bytes` | Compact primary envelope bytes, excluding the optional quotient |

The fresh value overlaps the historical aggregate. Adding those two values would count most of the same proof twice. For an accepted answer the fresh value is the exact public replay cap. Open results may include partial charges. Each `stages` entry supplies a meter, work delta in `operations`, elapsed wall and process CPU time, and running normalized numerator and denominator peaks for the local arithmetic. External leaf verifiers additionally supply an aggregate width. A primary stage also gives its contribution to the historical aggregate in `admission_work`. Search stages alone sum to the construction charge. The campaign runner samples process memory separately from these arithmetic counters.

Acceptance is exact. Search priorities remain heuristic, and the engine stops at the first independently admitted terminal route. It does not claim optimality. Speculative routes share a ceiling that reserves work for conventional solving where a direct route exists. Reservations bound speculative work, but do not guarantee that the fallback fits. A test found the issue that motivated this change. With the earlier scheduler a dense commutant attempt consumed a 100,000-work budget even though direct solving completed. The current scheduler preserves enough work for direct solving on that same diagnostic.

The automatic linear scheduler screens for at most one nonzero in each row and column before trying expensive sector proofs. Every inspected entry consumes a unit. On such a matrix it compares estimated construction, replay and serialized scalar counts for elimination, fraction-free and sector routes. The score is a heuristic. The measured replay and byte costs are reported separately. A failed screen retains the general routes. Direct and compose modes allow forced comparisons. Tangent proposals grow cached coordinate powers only when a surviving differentiated term needs them.

The separately qualified cheap-first policy keeps the scheduled coordinate search but defers dense commutant work until after displacement when auxiliary maps are present. Without auxiliary maps an explicit compose request can still select the dense route. The default policy `qualified` also screens shifts before speculative work at tight caps. The previous ordering is available as `comparison`. The guards document which candidates were limited by the search reserve.

## Relations and provenance

| Relation | Accepted evidence |
|---|---|
| Invertible similarity | Two-sided inverse, operator reconstruction and same transformed right-hand side. With metric orthogonality also check the congruence and positive-definite metric. |
| Output-preserving quotient | Original-output decoder, checked right inverse, reduced vector-field identity. Minimality additionally needs generation of each basis row from the requested outputs and coefficient actions. |
| Tangent lift | A separately verified quotient of the identical field, a decoder for the actual target and a recomputed reduced word at projected anchors. This supports products of derivatives at declared points. |
| Scoped impossibility | Target-changing null direction or left witness, or an exact obstruction to a rational metric-orthogonal split under the declared hypotheses. Width/time refusal proves none of these. |
| Necessary condition or speculative proposal | May schedule another action, never closes an obligation. Selected Jacobian maps or low reciprocal rank without distinct axes are examples. |
| One-way spectral positivity | The earlier P22c portable rule remains independently checked. This continuation does not replace it with an unreviewed general block-to-spectral implication. |

The envelope comprises a version, a subject with original-goal SHA-256 and a rule-specific certificate. For child solves the checker builds the shifted or sliced matrix and right-hand side from the checked parent evidence. For tangent reuse it checks the exact original vector-field record and directly verifies that the new output lies in the previously verified span. No right-hand-side values or discovered answers are cached across different original goals. Retention does not grant authority to hints or heuristic failure traces.

The branch/product verifiers support scoped mathematical obstructions only. In particular a field obstruction to a rational metric-orthogonal projector does not imply real irreducibility. Local roots, sampled parameter values and selected Jacobian maps are not substitutes for full polynomial identities. Traces are inspectable process records, not evidentiary claims.

## Extending the registered repertoire

Add a typed original goal, a proof rule, an independent reader and its original-target check. A proposer may then link the new rule to established output types. Record proof obligations and counterexamples in the registry and test a mutated premise and mutated terminal target. Use conventional controls that can discover the same structure from the same raw inputs. For research examples, hold actual generation seeds and answer indexes outside solver storage.

General equality saturation, algebraic branch coverage, search over arbitrary mathematical propositions, proof DAG optimization and a released theorem marketplace are not implemented. Linnea supplies a precedent for best-first mathematical program construction. Colored e-graphs motivate keeping guarded equalities in distinct contexts. Built-in Lean grind is a maintained baseline for future proof-producing equality rules. These architectures do not make a quotient, sufficient inequality or projection equivalent to its source. [Linnea](https://arxiv.org/abs/1912.12924) · [Colored E-Graphs](https://arxiv.org/abs/2305.19203) · [Lean reference](https://lean-lang.org/doc/reference/latest/The--grind--tactic/)
