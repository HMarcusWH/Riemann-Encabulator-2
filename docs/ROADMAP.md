# Roadmap

The [alpha.13 release](ALPHA13.md) includes all twelve Rust crates. The [research tools](RESEARCH_METHODS.md) and [integrated build](../INTEGRATED-BUILD.md) include additional experiments, checks and datasets.

## Current release work

The [Alpha 15 candidate](ALPHA15.md) carries forward the corrected arithmetic and replay checks. [Alpha 14](ALPHA14.md) extends filtered lifts and integral compression, and adds a [projective filling census](ISSUE-84.md). The bounded core retains the 207 contracts from alpha.11. The alpha.11 selection added [kernel projection](adr/kernel-projection.md). Alpha.10 added [four finite operations on graded complexes](adr/solver-bounded-core.md) to the 202 contracts in alpha.9. The [solver catalogue](../companions/solver/data/catalogue.json) lists 70 methods for 57 goal types. The six optional Rust profiles, two standalone tools and three mathematical libraries have separate package checks. A future stable release needs evidence for the exact proposed tree, independent review and a recorded owner decision. See the [alpha.14 procedure](ALPHA14_RELEASE_CHECKLIST.md), [production epochs](../verification/epochs/README.md) and [expansion status](EXPANSION_BUILD_STATUS.md).

## Available in the checkout

The [research continuity plan](research-continuity.md) has runnable acceptance checks for independent objectives, checked inferences, interruption and recovery, method transfer and reviewer handoff. The [transfer studies](tensor-transfer.md) supply three case types in the repository. Their divided-power operation shipped in the alpha.9 arbitrary-precision crate.

The [composition planner](SOLVER_COMPOSITION.md) joins compatible premises and supports [independent integral blocks](INTEGRAL-COMPRESSION.md) and [causal interactions](CAUSAL-COMPRESSION.md) with finite lag. The [integral programme](INTEGRAL-COMPRESSION-PLAN.md) also covers maps between presented abelian groups and periodic cyclic towers. The [Boardman proofs](BOARDMAN-LEAN.md) cover the stated convergence criteria. Open extensions include arbitrary nonperiodic coupling, broader residual target calculations and further translation of convergence results into per-input Lean proofs. See the [executable limits](BOARDMAN-LIMITATIONS.md).

The [alpha.9 comparison](PERFORMANCE.md#recurrence-search-and-replay) verified all 1,400 models with direct methods and with fallback. On the separate 50-target planner panel, batching cut transfer-first time including replay from 2.998 to 2.650 s. Direct fitting took 2.634 s. A new policy for choosing transfer still needs an independent mixed workload with source checks, fallback and replay included.

The [coverage-first discovery option](EXACT_UPGRADES.md#coverage-in-the-current-checkout) verified 216 additional held-out goals at 600 search units. Check its cost on new families before considering a default change. The [23 remaining filter intervals](PERFORMANCE.md#proof-construction-and-filter-bounds) exclude rational endpoints within the current denominator limit as exact answers. Resolving their optima requires a different exact representation or argument.

The [post-merge repeats](../verification/measurements/2026-12-27/README.md) confirm that the same cases can cost less to replay. To test whether experience improves the next discovery, freeze a new target set before training. Compare direct search, the saved policy and a control without history under the same budget. Count verified objectives, conditional results and open requests separately. Charge model checks and failed attempts to the route that needed them.

## Questions raised by the recurrence benchmarks

The [solver comparison](RECURRENCE_SOLVERS.md) suggests the following experiments. The alpha.9 benchmarks leave these questions open.

| Question | Evidence a future change should provide |
| --- | --- |
| When should a worker go straight to Hankel search? | Compare a proposed routing rule with direct search and the current fallback on mixed dense and sparse laws. Include the cost of deciding which route to take and check every result against its model. |
| Can the engine find the fewest nonzero coefficients? | Specify an order bound and demonstrate a lower bound on term count. A fit on supplied positions proves only that the proposed pattern works. |
| Can the engine repair a bad observation? | State the error model. Test ambiguous continuations and distinguish rejecting a fit from locating or correcting an error. |
| Can it infer recurrences with several indices? | Define the allowed shifts, boundary conditions and independent checks. Compare with established multivariate methods on the same inputs. |

## 1.x scope freeze and future research

The separate 1.x repository retains the original bounded scope and its
historical receipts. A correction to a preserved contract requires an
explicitly reviewed successor scope and fresh candidate evidence.

Any future additional operation needs a separately specified mathematical domain, error and resource contract, source correspondence or independent justification, exact references and adversarial controls. Prioritize concrete consumer needs.

The [1.x exclusion register](DEFERRED_OPERATIONS.md) records that historical package's boundary. The [2.0 limitations](LIMITATIONS.md) describe the successor core. Opt-in companions have their own manifests, resource contracts,
qualification lanes and independent admission decisions.

## Proposed next-generation directions (unverified)

A review proposed six upgrades that would turn the suite of bounded engines into
connected infrastructure. **None of this is accepted and none of it is
verified.** It is recorded here so the reasoning is not lost, and because
several items compose primitives the [B-series extraction](adr/b-binary-field-extraction-plan.md)
is already landing. Every item below needs the end-to-end check in the gate
table before any code is written.

### Check end to end before building

The proposal's value rests on claims about what the repository already
contains. A spot check of the artifacts it names found most of them accurate,
which is a reason to take it seriously and not a reason to skip the gate.

| Confirmed by spot check | Still unconfirmed |
| --- | --- |
| Every named path exists: `companions/proof-verifier/{RULES.md,src/lib.rs}`, `companions/proof-runtime/domains/{expressions,ideal}.mjs`, `companions/accumulation/README.md`, `companions/discovery/FOLLOWUP-RESEARCH.md`, `companions/{python-sdk,theorems}`, `companions/discovery/strategy/displacement_verify.py`, `companions/discovery/analysis/modular_pencil.py`, `research/theorems/METHODS.md`, `src/solve.rs`. | That `sumOfSquares` is capped at **degree 8**. `RULES.md` states no degree bound for that rule — it says only "nonnegativity on the real line from the full exact coefficient identity". The cap may exist in the implementation or only in fixtures. |
| Every named symbol resolves: `positiveByShiftedFactor`, `certify_positive_definite`, `sumOfSquares`, `PolynomialMap`, `check_polynomial_invariant`, `certify_polynomial_contraction`, `verify_minimal`, `wasm32-wasip1`, `hidden-rank`. | The dimension figures — "most engines capped at 6–128", "`src/solve.rs` practical around 24–128". Not found in `LIMITATIONS.md`; each cap needs reading off the operation that declares it. |
| `ideal.mjs` really does declare `MAX_VARIABLES = 8` and `MAX_POLYNOMIALS = 16` (also `MAX_DEGREE = 64`, `MAX_TERMS = 256`). | That the four verification formats are *incompatible* rather than merely separate, and what a unified rule set would cost in re-qualification. |
| [`FOLLOWUP-RESEARCH.md`](../companions/discovery/FOLLOWUP-RESEARCH.md) priority 2 is low-rank displacement $MA-AN=GH^\top$ with an optional modular backend, and its control already names Dixon; priority 4 is bounded proof-producing rewriting citing Colored E-Graphs. Both as described. | Whether `accumulation`'s manifest and resource contract can absorb a general lemma library without a fresh admission decision. |
| Section 9.5 of the binary-field preprint is "Solving at an odd determinant" and does use "the double-plus-one lifting method of Pauderis". | Whether Charon and Aeneas accept these crates as they stand, as opposed to in principle. |

Before any of these is built, the gate is: **restate the claim against the
current tree, name the operation that sets each cited bound, and demonstrate
the composition end to end on one small example** — not a design sketch. The
B-series has twice shown that a plausible composition fails on contact with the
actual signatures: the rank-one pinning needed five Lean premises rather than
two, and the obstruction wiring turned out not to need the splitting it was
said to require.

### The six candidates

| # | Candidate | What it would have to demonstrate |
| --- | --- | --- |
| 1 | **Float-to-exact certified SDP and multivariate SOS.** Let an untrusted float solver produce an approximate Gram factor, round to bounded rationals, and absorb the rounding residual into the shifted-factor diagonal of `positiveByShiftedFactor`, verifying the identity through `profiles/multivariate` under a new `multivariateSos` rule. | That the residual actually fits the shifted-factor inequality for a problem the exact path cannot already do, with a worked rounding bound. The appeal is that trust in the float solver stays at zero; the risk is that the rounding residual exceeds $\tau^2$ exactly when the problem is interesting. |
| 2 | **Matrix-free exact linear algebra.** A Wiedemann or Krylov solver over $\mathbb{Z}/m\mathbb{Z}$ and $\mathbb{Q}$ needing only $v \mapsto Av$, taking minimal polynomials from the existing Hankel and Berlekamp–Massey work, lifting by $p$-adic or double-plus-one reconstruction, and emitting a certificate checkable in $O(\mathrm{nnz}(A))$. | That B01 and B02 are the right modular layer for it. Note the certificate it would emit — $Ax = b$, or $y^\top A = 0$ with $y^\top b \ne 0$ — is exactly what B01 plus a stored-column scan already produces, so the *verification* side may be nearly in place while the Krylov side is not. |
| 3 | **Assumption-tracked e-graph rewriter.** Guarded equality saturation where each rewrite carries its side conditions, extraction emitting a replayable `proof-v1` or Lean witness, persisted through `accumulation`. | That guards compose soundly, and that an extracted path replays without rerunning saturation. Priority 4 of the follow-up register already states the shape of the gate: a verified equality may join an e-class, a projection or sufficient bound may only form a directed edge. |
| 4 | **Fault-tolerant and multivariate law discovery.** Berlekamp–Welch or Padé error-locating recovery to isolate corrupted observations, multi-index recurrence synthesis, and a native port of the Lie-derivative invariant synthesizer paired with `PolynomialMap`. | Items 1 and 4 here answer two questions this roadmap already asks above — repairing a bad observation and inferring recurrences with several indices — so they inherit those gates, including stating the error model and distinguishing rejection from location and correction. |
| 5 | **Unify the verification formats and expose an agent oracle.** Promote `SolutionModule`, `RankOneWitness`, `hidden-rank`, `PolynomialMap` contraction and `verify_minimal` to first-class `proof-v1` rules; add in-process Python bindings; package the WASI verifier and planners as an MCP server returning SHA-256-bound receipts. | What promoting a companion check to a core rule costs in qualification, since core contracts and companion lanes have deliberately separate admission. A receipt is only worth its weakest rule, so unification is a scope decision before it is an engineering one. |
| 6 | **Rust to Lean 4 refinement via Charon and Aeneas.** The `no_std`, `forbid(unsafe_code)`, allocation-free slice-transform style is a plausible fit, and `BinaryLog.Linear.kernel_iff` is already proven, so B01's `SolutionModule` is the natural first target. | Whether the tools accept these crates in fact. This is the only item that would close the refinement gap rather than widen the surface, and it would discharge a B01 bridge obligation instead of adding one — worth attempting on one function before believing any of it. |

### Suggested order, with one caveat

The proposal's order was: fix the stale legacy scripts and `SOURCE_PIN`; land
B01–B03 with Python bindings; then items 1 and 2; then item 5. The caveat is
the first step. [`check_graph.py`](../verification/check_graph.py) is pinned to
a single upstream repository and commit by design, and the live
`theorem_map.json` already spans several; "fixing" it means deciding whether
that validator is legacy replay or a current gate, which the
[B-series ADR](adr/b-binary-field-extraction-plan.md#the-source_pin-decision)
settled as replay-only. Reopening it is a scope decision, not a cleanup.

## History

The original milestone roadmap and all dated evidence remain available in [development history](HISTORY.md). They are not current execution receipts.
