# Encabulator expansion build

The bounded Rust core supplies exact arithmetic and mathematical
primitives. The optional profiles and proof tools use explicit resource limits
for their own inputs, arithmetic and aggregate work. Start with the
[bounded-core selection](../verification/epochs/production-selection.json) for the
proposed production package and the [release status](RELEASE_STATUS.md) for
admission. Companion and consumer checks run in the hosted preview.

## Release and proof composition

| Build card | Implemented scope and replay route |
| --- | --- |
| R20 / P24 | The production scope workflow reconstructs the committed selection. The [P24 rehearsal](../.github/workflows/production-rehearsal.yml) exercises the proposed package on Linux, Windows and macOS and compares their archives. Independent reviewers use the [production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1) for the exact approved candidate. |
| PC01 | Proof-v1 carries canonical exact rationals, explicitly shaped objects, typed propositions and a closed DAG. Admission requires separately supplied canonical goal bytes and a resource policy. The Rust and Python interfaces check the same wire bytes. |
| PC02–04 | The [portable rule contracts](../companions/proof-verifier/RULES.md) cover affine quadratic minima, signed Gram energy, LDL and shifted factor, whole-complement spectral shift, LP optimum and obstructions, original-coordinate inconsistency, univariate SOS, singular Schur and finite stopping trees. Native and WASI use the same Rust rules. The independent Python Fraction verifier replays all 11 conclusion rules, including the three LP branches. |
| PC05 | The [Lean evidence registry](LEAN_CHECKS.md) records pinned declarations, source audit receipts, 13 portable instance replays and the signed Gram checker soundness theorem. The [kernel replay workflow](../.github/workflows/lean-kernel.yml) rebuilds the exact instances against independently supplied targets. |
| PC06 | The deterministic [planner](../companions/proof-runtime/planner.mjs) constructs exact witnesses. The [comparison protocol](../verification/PROOF_CONSTRUCTION_COMPARISON.md) exercises direct checks, manual proofs, planning and pinned provider reuse on the same six cases. It includes a true target outside the selected construction rule. |

## Mathematical profiles

| Build card | Supported operations and contract boundaries |
| --- | --- |
| MD01 | Checked bounded arithmetic and opt-in metered arbitrary-precision integers and rationals. The optional backend has caller-owned operation and bit budgets and exact integer/Fraction fixtures. Gaussian rational, validated interval and residue arithmetic have independent profile limits. |
| MD02–03 | Univariate real-root isolation, exact root signs and comparisons, and selected real algebraic arithmetic using quotient-algebra resultants with certified root selection. Small [symmetric rational spectra](../companions/proof-runtime/domains/eigenvalues.md) include all real eigenvalues and multiplicities. [Rational expression DAGs](../companions/proof-runtime/domains/expressions.md) preserve domain exclusions through symbolic simplification. Bounded rational factorization and triangular-system solving use their declared polynomial domains. |
| MD04–05 | Bounded exact sparse ideal membership and Gröbner-basis checks, including both ideal inclusions and critical pairs. Sparse operators compare complete exact representations and provide adjoints with bounded work. |
| MD06–07 | Standard-form LP optimum, infeasibility and unboundedness certificates and bounded LP construction. [Bounded active-set QP search](../companions/proof-runtime/domains/QUADRATIC_PROGRAM.md) returns rechecked convex KKT witnesses. The sparse [semialgebraic checker](../companions/proof-runtime/domains/semialgebraic.md) accepts exact multivariate lower and upper bounds from sums of squares and signed equality multiples. |
| MD08 | Rational interval enclosures for elementary functions, finite integration, polynomial maps and the principal complex square root on branch-safe rectangles. The Python SDK verifies exact source bytes against an independently supplied SHA-256 pin and checks piecewise-polynomial integration over the requested finite window. |
| MD09–11 | Construct and verify [flow/cut, bipartite matching and connectivity certificates](../companions/proof-runtime/domains/graph-construction.md), [shortest walks and minimum spanning forests](../companions/proof-runtime/domains/weighted-graphs.md). Tensor contraction covers zero extents. Geometry covers planar orientation and closed segment/polygon predicates. |
| MD12–13 | Rational homology ranks, integral homology with supplied Smith witnesses, finite expectations and exact transition matrices, stationary distribution, uniqueness and finite-chain convergence conditions. |
| MD14 | Exact affine trajectories and contraction certificates and validated polynomial box invariance, finite trajectories and strict contraction. |

The [optional package replay](OPTIONAL_PROFILE_PACKAGES.md) exercises the six
opt-in Rust profiles as an external Cargo consumer on all three supported hosts.
Their source is in [profiles](../profiles). Domain interfaces
and their bounds are documented alongside the [Node proof runtime](../companions/proof-runtime).

## Consumer routes

| Build card | Entry point |
| --- | --- |
| UI01–02 | The [Rust library and offline command](../companions/proof-verifier) inspect a proof DAG or verify its mathematics against a separately supplied goal and policy. The hosted runs archive the exact replayed executables and their independently computed digests. |
| UI03 | The [Python SDK](../companions/python-sdk) preserves exact fraction/byte representations and can invoke the offline verifier. |
| UI04 | The [WASI launcher](../companions/proof-verifier/README.md#replay-through-webassembly) replays the same portable corpus with a 64 MiB Wasm memory ceiling and the verifier's work policy. |
| UI05 | The [typed NDJSON interface](../companions/proof-runtime/MACHINE.md) admits explicit commands and independently supplied targets. It reports typed results and open obligations. |

The [Lean evidence registry](LEAN_CHECKS.md), package tests, and hosted exact
replay logs are the evidence sources for a specific revision. Independent
verification in a separate repository can start from the exact selected tree,
source and package identities, portable proof and goal bytes, and replay tools.
