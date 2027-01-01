# Encabulator expansion build

The bounded Rust core supplies exact arithmetic and mathematical
primitives. The optional profiles and proof tools use explicit resource limits
for their own inputs, arithmetic and aggregate work. Start with the
[bounded-core selection](../verification/epochs/production-selection.json) for the
released core package and the [release status](RELEASE_STATUS.md) for
verification results. The [end-to-end guide](END_TO_END.md) includes the build, replay and
packaging commands for consumers and the handoff to independent reviewers.

## Current release boundary

The [Alpha 15 candidate](ALPHA15.md) retains these limits and includes [post-release corrections](ALPHA15.md#post-release-corrections). The [Alpha 14 build](ALPHA14.md) retains twelve Rust packages and the [Alpha 13 calculus and composition tools](ALPHA13.md). It adds projective filling certificates and raises the limits on filtered lifts and integral compression. Start with [research methods](RESEARCH_METHODS.md) for filter policies and ordered products. The [solver guide](RECURRENCE_SOLVERS.md) distinguishes the Rust recurrence libraries from the research worker. The cards below record earlier checks.

For current source, [review a case](RESEARCH_METHODS.md#does-the-evidence-answer-the-question), [transfer a law](../companions/mcp/PLANNER.md), or [recover interrupted work](../companions/discovery/CASES.md#recover-incomplete-work). The [audit](../verification/end-to-end-audit.md) tests these workflows across the source tree and installed tools. The [release record](RELEASE_STATUS.md) identifies which code users receive through Cargo.

## Release and proof composition

| Build card | Implemented scope and replay route |
| --- | --- |
| R20 / P24 | The production scope workflow reconstructs the committed selection. The [P24 rehearsal](../.github/workflows/production-rehearsal.yml) exercises the proposed package on Linux, Windows and macOS and compares their archives. Independent reviewers use the [production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1) for the exact approved candidate. |
| PC01 | Proof-v1 carries canonical exact rationals, explicitly shaped objects, typed propositions and a closed DAG. Admission requires separately supplied canonical goal bytes and a resource policy. The [conditional spectral envelope](../companions/proof-verifier/CONDITIONAL.md) also supports explicitly authorized typed hypotheses, exact bound addition, weakening and strict positivity. Its receipt identifies the hypotheses used by the conclusion. |
| PC02–04 | The [portable rule contracts](../companions/proof-verifier/RULES.md) cover affine quadratic minima, signed Gram energy, LDL and shifted factor, whole-complement spectral shift, LP optimum and obstructions, original-coordinate inconsistency, univariate SOS, singular Schur and finite stopping trees. Native and WASI use the same Rust rules. The independent Python Fraction verifier replays all 11 conclusion rules, including the three LP branches. |
| PC05 | The [Lean evidence registry](LEAN_CHECKS.md) records pinned declarations, source audit receipts, 13 portable instance replays and [general typed checker soundness theorems](../verification/formal/README.md). The [kernel replay workflow](../.github/workflows/lean-kernel.yml) checks the exact instances, the generic proofs and a separate [source-bound proof for the native signed Gram decision](adr/native-signed-gram-refinement.md). |
| PC06 | The deterministic [planner](../companions/proof-runtime/planner.mjs) constructs exact witnesses. The [comparison protocol](../verification/PROOF_CONSTRUCTION_COMPARISON.md) exercises direct checks, manual proofs, planning and pinned provider reuse on the same six cases. It includes a true target outside the selected construction rule. External OPICA-guided search remains a possible separate proof producer. |

## Mathematical profiles

| Build card | Supported operations and contract boundaries |
| --- | --- |
| MD01 | Checked bounded arithmetic and opt-in metered arbitrary-precision integers and rationals. The optional backend has caller-owned operation and bit budgets and exact integer/Fraction fixtures. Gaussian rational, validated interval and residue arithmetic have independent profile limits. |
| MD02–03 | Univariate real-root isolation, exact root signs and comparisons, and selected real algebraic arithmetic using quotient-algebra resultants with certified root selection. Small [symmetric rational spectra](../companions/proof-runtime/domains/eigenvalues.md) include all real eigenvalues and multiplicities. [Rational expression DAGs](../companions/proof-runtime/domains/expressions.md) preserve domain exclusions through symbolic simplification. Bounded rational factorization and triangular-system solving use their declared polynomial domains. |
| MD04–05 | Bounded [Buchberger construction and Gröbner-basis replay](../companions/proof-runtime/domains/buchberger.md) check both ideal inclusions and every critical pair. Sparse operators compare complete exact representations and provide adjoints with bounded work. |
| MD06–07 | Standard-form LP optimum, infeasibility and unboundedness certificates and bounded LP construction. [Bounded active-set QP search](../companions/proof-runtime/domains/QUADRATIC_PROGRAM.md) returns rechecked convex KKT witnesses. The sparse [semialgebraic checker](../companions/proof-runtime/domains/semialgebraic.md) accepts exact multivariate lower and upper bounds from sums of squares and signed equality multiples. |
| MD08 | Rational interval enclosures for elementary functions, finite integration, polynomial maps and the principal complex square root on branch-safe rectangles. The [native source adapters](../profiles/validated-real/README.md) check the literal ramp and Euler–Maclaurin sum against an independent [Arb comparison](../verification/native_analytic_reference/README.md). The [Node source checkers](../companions/proof-runtime/domains/source-analytic.md) cover polynomial cells, grouped higher poles and shifted Laguerre tails. The [Python SDK](../companions/python-sdk/README.md#pinned-finite-polynomial-sources) checks finite integrals of pinned polynomial sources. |
| MD09–11 | Construct and verify [flow/cut, bipartite matching and connectivity certificates](../companions/proof-runtime/domains/graph-construction.md), [shortest walks and minimum spanning forests](../companions/proof-runtime/domains/weighted-graphs.md). [Tensors](../companions/proof-runtime/domains/tensors.md) include mode transforms, permutations, decomposition checks and rank bounds. [Planar geometry](../companions/proof-runtime/domains/planar-geometry.md) constructs complete segment intersections and convex hulls with independent checks and exact circle predicates. |
| MD12–13 | [Rational cycle representatives and simplicial boundaries](../companions/proof-runtime/domains/homology.md), integral homology with supplied Smith witnesses, [finite moments, conditioning, exact absorption probabilities and mean hitting times](../companions/proof-runtime/domains/finite-probability.md), stationarity, uniqueness and finite-chain convergence conditions. |
| MD14 | Exact affine trajectories, [discrete metric contraction and continuous Lyapunov certificates](../companions/proof-runtime/domains/lyapunov.md), and validated polynomial box invariance and contraction. |

The [optional package replay](OPTIONAL_PROFILE_PACKAGES.md) exercises the six
opt-in Rust profiles as an external Cargo consumer on all three supported hosts.
Their source is in [profiles](../profiles). Domain interfaces
and their bounds are documented alongside the [Node proof runtime](../companions/proof-runtime).

## Analytical and discovery tools

| Task | Entry point | What the check establishes |
| --- | --- | --- |
| Discover, verify and reuse a recurrence in Rust | [Mathematical companions](MATHEMATICAL_COMPANIONS.md) and [external example](../verification/mathematical_consumer.rs) | Check the model, output and initial state for each law. A finite sample fit alone supports a conjecture. |
| Find a quotient or reduce a structured problem | [Discovery](../companions/discovery/README.md) and [strategy](../companions/discovery/strategy/GUIDE.md) | The submitted witness meets the exact input equations and the specified target. An unsuccessful search leaves the target open. |
| Check a scalar decision in Rust | [Analytical core](../companions/analytic-core/README.md) | The result for a supported Fourier gap or aggregate rank problem, or an inequality under its stated premises. The caller supplies the scalar data. |
| Verify analytical evidence | [19 supported request types](../companions/discovery/analysis/README.md#supported-requests) | The profile checker replays the submitted evidence against its input. See the [finite Fourier example](END_TO_END.md#check-an-analytical-result) for an established impossibility. |
| Inspect a composition | [Analytical graph](../companions/discovery/analysis/GRAPH.md#inspect-a-checked-claim) | The scope report identifies the claim at each node, its dependencies and any remaining assumptions. |

The [integrated build](../INTEGRATED-BUILD.md) exercises the Python companion, the Rust analytical checker and the three mathematical libraries. These four Rust crates expanded the eight alpha.1 packages to the twelve published at alpha.2. The [alpha.14 manifest](../verification/release-packages-alpha14.json) retains that inventory. Python orchestration, Lean developments and research data remain separate repository components. See the [runtime architecture](ARCHITECTURE.md) for the supported evidence formats.

## Consumer routes

| Build card | Entry point |
| --- | --- |
| UI01–02 | The [Rust library and offline command](../companions/proof-verifier) inspect a proof DAG or verify its mathematics against a separately supplied goal and policy. The hosted runs archive the exact replayed executables and their independently computed digests. |
| UI03 | The [Python SDK](../companions/python-sdk) preserves exact fractions and canonical bytes. The [wheel replay](../verification/replay_python_wheel.py) installs the built wheel in a fresh environment and checks the extracted native verifier through that installation. The hosted jobs test Python 3.12 on all three platforms and Python 3.10 on Linux. |
| UI04 | The [WASI launcher](../companions/proof-verifier/README.md#replay-through-webassembly) replays the same portable corpus with a 64 MiB Wasm memory ceiling and the verifier's work policy. |
| UI05 | The [typed CLI and NDJSON interface](../companions/proof-runtime/MACHINE.md) builds caller-owned [exact expressions and targets](../companions/proof-runtime/domains/typed-target.md), displays their mathematical formulas, and reports proof results and open obligations. Admission checks a separately supplied canonical target. |

The [Lean evidence registry](LEAN_CHECKS.md), package tests, and hosted exact
replay logs are the evidence sources for a specific revision. Independent
verification in a separate repository can start from the exact selected tree,
source and package identities, portable proof and goal bytes, and replay tools.
