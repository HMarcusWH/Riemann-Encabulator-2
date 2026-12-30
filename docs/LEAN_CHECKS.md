# Lean evidence registry

The generated Lean registry connects Encabulator contracts to
pinned Lean declarations and committed source-audit receipts. The inherited theorem
map and the successor scope fragments retain contract relations, anchor roles, and
bridge obligations. The registry follows the actual source IDs across these files.

Alpha 13 records 207 bindings. Of the 108 that cite Lean declarations, 74 cite an audited declaration.
All 23 with primary Lean references have an exact source match for **every** primary reference.
The [new audit](../verification/source_audits/alpha13/README.md) compiles twelve declarations at their historical
revision. Across 18 receipts, 63 of 93 source rows have an audit, 59 at the exact pin.
The generated registry reports `primary_sources` and `primary_missing_exact` per contract. Empty lists for both
mean that the contract has no primary Lean anchor. Upstream source coverage is separate from proof of the implementation.

At commit [`cce95268`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/cce9526816dc9e84fabfca98d345925a9939372e),
108 of 202 contract bindings cited a Lean declaration, including 23 with a
primary Lean anchor. Fifty-four bindings cited an audited declaration. The
17 source-audit receipts covered 54 of 93 Lean source rows, including 47 at
the exact pin. These counts describe the source links for the core. The
portable checker theorems and concrete proof replays have their own evidence
below. [Registry workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005611) ·
[Kernel workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005468)

| What the evidence covers | How to inspect it |
| --- | --- |
| A particular portable proof and its independently supplied goal | The instance receipts below record the generated theorem, source and kernel output for the exact inputs. |
| All inputs satisfying a typed Lean checker's conditions | The [formal checker registry](../verification/formal/README.md) covers 12 terminal cases. Together with the [signed Gram predicate](adr/proof-v1-lean-signed-gram-checker.md), these cover all 13 terminal cases of the 11 portable conclusion rules. LP optimality, infeasibility and unboundedness count separately. |
| A decision in the shipped Rust verifier | The [signed Gram implementation proof](adr/native-signed-gram-refinement.md) translates the actual terminal comparison and proves its acceptance condition under the normalized rational representation. The wire parser, earlier arithmetic and compiler lie outside this theorem. |
| Conditional spectral derivations | The [conditional calculus](../verification/formal/conditional/README.md) proves that the used hypotheses are authorized and imply the specified conclusion, assuming soundness of any imported closed replay. Its separate receipt records kernel reduction of valid and invalid examples. |
| Mathematics used by the two native analytic adapters | The [source audit](../verification/source_audits/native_analytic/README.md) pins the literal-ramp and Euler–Maclaurin declarations to their upstream source and records the finite specializations. The [Arb comparison](../verification/native_analytic_reference/README.md) checks enclosure containment against an independent numerical implementation. |

An audit entry links to the Lean wrapper, its raw receipt, and the replay guide.
The raw receipt contains the elaborated types and axiom lists that were recorded.
Registry validation checks those artifact bytes against the declared hashes and
checks the declared names and axioms against the receipt. Each matching source row
records `exact-pin` or `same-file-blob`. A same-blob match uses the older receipt's
recorded compiler, dependency lock, source commit, and trust modes.

| Evidence | What it establishes |
| --- | --- |
| Declaration anchor | A contract cites a pinned Lean declaration with its stated relation and role. |
| Source audit receipt | A recorded build checked and audited specified declarations at the recorded source and toolchain pins. |
| Portable instance replay | A generated Lean proof checks the exact independent target using the submitted finite data and witnesses. Track this at the instance level. |
| Executable checker refinement | A soundness theorem relates a named decision procedure to its formal proposition under stated premises. The Lean-predicate proofs and the Rust signed-Gram terminal comparison identify their own inputs and covered code. |

The source registry indexes the first two evidence types. A source receipt can be
used for review of a contract's bridge under the existing qualification process.
Release admission requires its own records.

For a live check through the server, use the [MCP formal tools](../companions/mcp/FORMAL.md). Their eight groups include the gain and substitution results. A fresh run uses Lean 4.37.1. The archive sections below retain their original compiler versions. Checking a declaration, auditing a recorded receipt and verifying a Rust implementation answer different questions.

## Filtered complexes and convergence

The [alpha.12 proof boundary](INTEGRATED-48.md#proof-boundary) identifies which schedule statements reach Lean and what remains computational. For alpha.11, [the source walkthrough](ALPHA11.md) and [coverage table](ALPHA11-COVERAGE.md) separate a verified contraction, its transfer to the original target and the final convergence claim. [Changing-rank replay](../companions/boardman/lean/TorsionLag.lean) checks a genuine order-two quotient in every coordinate. [Independent archive replay](../verification/measurements/alpha11/README.md) rebuilds the exact submitted instance for each decisive objective. These checks are separate from the contract-source registry above.

These checks use Lean 4.37.1 and the local [Boardman sources](../companions/boardman/lean). Use the actual compiler binary for the offline commands.

| What the reviewer needs | What Lean checks | How to run it |
| --- | --- | --- |
| A convergence theorem under stated hypotheses | Theorems for unrolled exact couples, including both target directions and the whole-plane obstruction | [Boardman audit](BOARDMAN-LEAN.md#offline-check) |
| Strong convergence of the specified rational family | Four bars, graded assembly, a concrete colimit and a direct or crossing proof for Theorem 8.2 | [Source translation](COMPOSITION-LEAN.md) · [Formal replay](SOLVER_COMPOSITION.md#review-a-formal-instance) |
| Integral reduction that preserves filtration and torsion | A contraction of the supplied cochains, quotient layers, spectral pages and isomorphisms of the derived-limit and whole-plane obstruction groups | [Build and replay an instance](INTEGRAL-COMPRESSION.md#run-and-replay) · [Audit and negative controls](INTEGRAL-COMPRESSION.md#implementation-and-qualification) |
| Reduction of a causal product or prefix completion | A contraction from the chosen pivot, compatibility with all prefixes and induced transport | [Causal compression](CAUSAL-COMPRESSION.md) · [Instance translator](../verification/check_composition_causal.py) |
| Convergence of a product with one uniform delay | Given a residual $z^k M$ and a projection onto the kernel of $M$, construct the target and prove strong convergence | [Generic theorem and integer example](BOARDMAN-LEAN.md#causal-contractions-and-targets) |

The [composition checker](../verification/check_composition.py) rebuilds an instance for supported `filtered_family`, `integral_schur` and `causal_complex` inputs. Set `objective.formal=true` before solving and supply `--lean` to the offline solve and check commands. The server can plan these requests.

For `causal_complex` the instance requires `objects.subject.objective="compression"`, an explicit invertible pivot and a product or completion. In that receipt `formal=true` covers the contraction, prefix compatibility and transport. Any accompanying `conclusion.convergence` fields come from the arithmetic checker. To claim formal strong convergence, check the separate theorem and its hypotheses for the exact target. Presented maps and cyclic towers use independent arithmetic replay.

The [Zeta-23 transfer inventory](ZETA23-TRANSFER.md) identifies which upstream arguments were adapted. The [executable limits](BOARDMAN-LIMITATIONS.md) still apply. The generic theorems do not verify the JSON parser or the host programs.

## Research proofs on main

The merged research studies have a separate [mathematical results and proof registry](../THEOREMS.md). Their Lean files prove the named mathematical statements under the recorded hypotheses. They are separate from the core contract-source registry and the Rust implementation refinements above.

| Research family | Formal coverage and replay |
| --- | --- |
| Rule 14 stability | [Eleven Lean modules](../research/accumulation/lean/README.md) cover the quantitative estimates, width obstruction and stated sector-diameter reduction. The [recorded audit](../research/accumulation/lean/checked.log) lists 13 declarations. Run `python3 -IB research/accumulation/lean/replay.py` from the repository root with Lean 4.37.1. |
| Generated integer trajectories | [24 declarations in `Orbits.lean`](../research/theorems/formal/Orbits.lean) prove the generated recurrences for every integer trajectory satisfying their supplied transition equations. From `research/theorems`, run `python3 -IB leancheck.py formal/Orbits.lean` with the [recorded toolchain](../research/theorems/README.md#reproduce) and compare the [axiom log](../research/theorems/formal/checked.txt). These 24 belong to the 50 accepted model proofs. |
| Cellular dynamics and spectral identities | The [cellular-dynamics record](../THEOREMS.md#cellular-dynamics) identifies the local conservation statements checked in Lean. The [spectral record](../THEOREMS.md#spectral-estimates) distinguishes the two local Lean identities from the larger written analytic argument and its open upper bound. |

The general single-period sampling results C2 and C3 are written proofs. The Lean declaration `one_length` proves a different quantitative Rule 14 estimate. Finite exact certificates, written arguments and kernel-checked declarations retain their individual evidence levels in the theorem registry.

## Comparison and substitution from the sixth route

The [five checkout theorems](../companions/discovery/gain-lean/Targets.lean) form a separate group. `commonTail`, `eventualNoExcess` and `excludeFrequent` combine eventual bounds under shared parameters. `substitutionSolves` and `substitutionUnique` lift row identities to a triangular solve. [Five controls](../companions/discovery/gain-lean/Controls.txt) include examples with incompatible prices and disjoint sets of scales.

Run `python3 -B companions/discovery/gain-lean/replay.py audit` from the repository root to inspect the stored receipt. To compile and recheck the module, follow the [Lean 4.33.0-rc2 replay](../companions/discovery/gain-lean/README.md#reproduce-the-checks). The [upstream endpoint](sixth-route-investigation.md) and the [local case checks](RESEARCH_METHODS.md#check-a-transfer-in-the-current-checkout) supply separate evidence. Applying the comparison requires separate proofs of the upper and lower estimates.

## Maintain the registry

For a new contract, add any relevant declaration anchors through the existing
theorem map or additive scope fragment. Preserve each contract's actual source
role. For a new source replay, check in its audit wrapper, raw textual receipt,
replay guide, and a row in [the receipt manifest](../verification/lean_source_receipts.json).
The row records exact file hashes, source records, compiler and Mathlib pins, trust
modes, and the audited declaration names and axioms.

From the repository root, run these commands with Python 3.11 or later.

```sh
python3 -B verification/lean_registry.py
python3 -B verification/lean_registry.py --output target/lean-registry.json
```

The source records remain in Git. CI generates the canonical view from those inputs and publishes it as a workflow artifact. The summary
counts contracts, declaration links, and available source audit receipts. Registry
checks also run in CI with both normal and optimized Python. Use the associated
replay guides to reproduce a source audit with the pinned Lean environment.

## Check an exact proof instance

The [proof-v1 Lean adapter](adr/proof-v1-lean-adapter.md) checks each generated
consumer against an independently supplied, exact finite target.

| Reference instance | Checked conclusion | Kernel report |
| --- | --- | --- |
| Signed Gram | The exact block has a witness with strictly negative quadratic energy. | [Signed Gram replay](../verification/lean_instance_reports/signed-gram-receipt.txt) |
| Shifted factor | The exact matrix is positive definite under the verified residual bound. | [Shifted-factor replay](../verification/lean_instance_reports/shifted-factor-receipt.txt) |
| Positive LDL | The same exact matrix is positive definite by its submitted LDL factorization, strictly positive pivots and a checked inverse identity. | [LDL replay](../verification/lean_instance_reports/positive-ldl-receipt.txt) |
| Spectral core shift | The Hermitian matrix satisfies the stated lower bound using the supplied projection, leakage bound and shifted core LDL certificate. | [Spectral core replay](../verification/lean_instance_reports/spectral-core-shift-receipt.txt) |
| Linear infeasibility | The exact equality-form constraints have no solution with nonnegative variables, by the submitted Farkas multiplier. | [Farkas replay](../verification/lean_instance_reports/linear-program-infeasible-receipt.txt) |
| Singular Schur | The original matrix has the stated negative energy in the supplied direction. The consumer also checks its PSD predecessor and nonzero kernel coupling. | [Singular Schur replay](../verification/lean_instance_reports/singular-schur-receipt.txt) |
| Linear program optimum | The feasible point attains the target value and every feasible point costs at least that value. | [Optimality replay](../verification/lean_instance_reports/linear-program-optimal-receipt.txt) |
| Linear program unbounded below | For every proposed lower bound the feasible set contains a point with strictly smaller cost. | [Unboundedness replay](../verification/lean_instance_reports/linear-program-unbounded-receipt.txt) |
| Affine quadratic optimum | The exact feasible point has the stated objective value and every distinct feasible point has strictly greater value. | [Affine quadratic replay](../verification/lean_instance_reports/affine-quadratic-receipt.txt) |
| Stopping cover | A complete eligible cover exists for the exact tree, delay and threshold, and the stopping value is at most the threshold. | [Cover replay](../verification/lean_instance_reports/stopping-cover-receipt.txt) |
| Strict high path | A qualifying path exists for the exact tree, delay and threshold, and its stopping value exceeds the threshold. | [High-path replay](../verification/lean_instance_reports/strict-high-path-receipt.txt) |
| Original-coordinate linear inconsistency | No real vector solves the original linear system. The checked left multiplier annihilates its matrix and has nonzero pairing with its right-hand side. | [Linear-inconsistency replay](../verification/lean_instance_reports/linear-inconsistency-receipt.txt) |
| Polynomial SOS | The submitted rational polynomial is nonnegative at every real input by a checked polynomial identity and sum of squares. | [SOS replay](../verification/lean_instance_reports/sum-of-squares-receipt.txt) |

The [stopping-tree guide](adr/proof-v1-lean-stopping-tree.md) describes the two
witness replays and their pinned upstream equivalences.

The LDL and shifted-factor consumers use identical generated target source for
the same matrix. The LDL proof applies the existing generic
`Encabulator.AffineQuadratic.positive_of_ldl` bridge after checking the exact
factorization, the left-inverse identity for the transposed factor, every pivot
and the matrix symmetry. The upstream `quad` declaration names the target
quadratic form. Use the pinned Zeta and Mathlib environment from the
[adapter guide](adr/proof-v1-lean-adapter.md) to reproduce the
[LDL receipt](../verification/lean_positive_ldl_instance_receipt.json).

```sh
node verification/replay_lean_adapter.mjs --positive-ldl /path/to/pinned-zeta /path/to/new-output
```

For the [univariate sum-of-squares instance](../verification/lean_sum_of_squares_instance_receipt.json),
the target depends only on the supplied rational coefficients. Lean proves an
identity in a free real variable equating that polynomial to the squared norm
of the submitted factor evaluations. The zero vector contributes zero and the
upstream `normSq_pos` theorem handles every nonzero vector. Reproduce the
instance with the same pinned environment and the `--sum-of-squares` option.

The [original instance receipts](../verification/lean_instance_receipts.json),
[spectral receipt](../verification/lean_spectral_instance_receipt.json) and
[Farkas receipt](../verification/lean_lp_infeasible_instance_receipt.json) record
local `--trust=0` replays with their proof, goal, generated source and compiler
identities. CI regenerates the proof data and Lean source and checks the hashes
and axiom lists against the archived outputs. Reproduce the kernel checks with
the pinned environment in the adapter, [spectral](adr/proof-v1-lean-spectral-core.md)
and [Farkas](adr/proof-v1-lean-lp-infeasibility.md) guides.

The [singular Schur replay guide](adr/proof-v1-lean-singular-schur.md) gives the finite-coordinate identity and its independent target and witness checks.

The [linear program bounds replay guide](adr/proof-v1-lean-lp-bounds.md) describes the two remaining LP verdicts and their primal-dual and ray certificates.

The [original-coordinate inconsistency receipt](../verification/lean_linear_inconsistency_instance_receipt.json)
records a separate local replay of a left obstruction for a system with unrestricted real variables.
Its [replay guide](adr/proof-v1-lean-linear-inconsistency.md) specifies how to regenerate and check
the exact fixture, and the [kernel report](../verification/lean_instance_reports/linear-inconsistency-receipt.txt)
records the finite theorem and instance axiom dependencies.

The [wide inconsistency receipt](../verification/lean_linear_inconsistency_wide_instance_receipt.json)
records the degree-5 Beilinson–Soulé obstruction: 165 equations in 160 unknowns, admitted under
[proof policy version 2](../companions/proof-verifier/RULES.md#linear-policy-version-2). Past 24
dimensions the generated target raises Lean's recursion limit, and the consumer writes the left
multiplier as a sum of `Pi.single` terms, extracts each used row and right-hand entry by kernel
reduction and adds the literal rows. The [kernel report](../verification/lean_instance_reports/linear-inconsistency-wide-receipt.txt)
lists only the standard axioms. The kernel check takes under a minute with the pinned toolchain.
`generateLeanConsumer(proof, goal, { policy })` produces the source. At 240 KB it exceeds the MCP
`lean_export` reply budget, which keeps the version 1 route. Reproduce the receipt with

```sh
node verification/replay_lean_adapter.mjs --linear-inconsistency-wide /path/to/pinned-mathlib /path/to/new-output
```

The kernel lane stays on Lean 4.33.0-rc2 with Mathlib `51e6992`. The pinned Zeta source closure
does not build against Mathlib for Lean 4.37.1. The MCP formal tools and research replays use Lean 4.37.1.

The [affine quadratic receipt](../verification/lean_affine_quadratic_instance_receipt.json) binds the original constraints, exact optimum, finite bridge and kernel output. Its [replay guide](adr/proof-v1-lean-affine-quadratic.md) describes the checked kernel coverage and restricted LDL identities.

The [signed Gram checker receipt](../verification/lean_checker_refinement_receipt.json)
records the [generic soundness theorem](../verification/lean_instance_reports/signed-gram-checker-soundness-receipt.txt)
and the [kernel reduction and typed conclusion](../verification/lean_instance_reports/signed-gram-checker-kernel-receipt.txt)
for the signed Gram fixture. The [checker guide](adr/proof-v1-lean-signed-gram-checker.md)
describes the exact Boolean predicate, its rational input boundary and the replay command.
The [source-bound Rust comparison](adr/native-signed-gram-refinement.md)
covers the signed-Gram terminal decision under its normalized rational
representation. The rest of the Rust verifier, its parser, and the JavaScript
implementation have separate refinement obligations.

```sh
node verification/check_lean_instance_receipts.mjs
```

To export the verified records, run `node verification/check_lean_instance_receipts.mjs --bundle NEW_DIRECTORY`. The resulting `index.json` maps each reference instance to its rule, proposition, proof and goal digests, receipt and kernel report. The bundle includes the generated source and bridge for each instance and a separate entry for the signed Gram checker refinement.

The [flat-dual filter checker](../verification/formal/README.md#flat-filter-certificates) proves a general optimality implication and replays a tied-row certificate. The [slot-sum identity](../companions/discovery/strategy/slot-sum-lean/README.md) uses Lean's core library to justify ordered composition for any finite list of additive actions.

The [typed checker manifest](../verification/formal/registry.json) gives the qualified predicate and theorem names for the general proofs. The hosted Lean archive contains `generic-refinement-receipt.json`, the generated fixture bindings and kernel logs. Match the archive's commit and workflow attempt to the candidate before reusing those results. For the native signed Gram decision, use the separate `native-gram/receipt.json` in the same archive.

## Pull request coverage

The hosted workflow audits all discovery groups and checks the portable fixture inventory before selecting fresh proofs. It compares the pull request merge commit to the event base and preserves both sides of renames. Known discovery-only edits can select individual groups or finish after the audit. The composition group alone needs Lean without Mathlib. Portable inputs, unknown changes, unavailable history, main pushes, manual dispatches and scheduled runs select the full replay. Check the selection log before treating a run as evidence of a fresh kernel replay.

The production preview separately checks every exported goal byte with the Python oracle in ordinary and optimized modes. It also checks the public CLI with a matching and a mismatched goal. To repeat this step after exporting the bundle, run `python3 -B verification/replay_portable_instances.py NEW_DIRECTORY/instances`.
