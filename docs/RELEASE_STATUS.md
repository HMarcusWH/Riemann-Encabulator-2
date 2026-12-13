# Riemann Encabulator 2.0 release status

**Install `2.0.0-alpha.1` from crates.io. Build `2.0.0-alpha.2` from source.** The [published release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.1) contains the core, six mathematical profiles and the proof verifier. The [candidate manifest](../verification/release-packages-alpha2.json) updates those eight packages and adds four more. One supplies the `analytic_core` library and `analytic-core` command. The other three [discover, verify and reuse recurrences](MATHEMATICAL_COMPANIONS.md).

| Question | Evidence to inspect |
| --- | --- |
| Which code produced this result? | Record the commit and tree from the [source walkthrough](END_TO_END.md). The [integration checkpoint](#analytical-integration-checkpoint) identifies the change that introduced the candidate. |
| Which bytes did Cargo package? | Match the commit and SHA-256 of each archive in the [three-host staging report](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate). A local audit covers one host. |
| What did the production review cover? | The [bounded-core selection](../verification/epochs/production-selection.json) names the inherited scope and its extensions. Check the [independently approved scope and protected qualification](../verification/epochs/README.md#hosted-production-qualification-v1) for the exact candidate. The companion tools have separate tests. |
| Is the release on crates.io? | Check the [release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases) and compare the registry downloads with the staged checksums. The [manual publisher](../.github/workflows/publish-crates.yml) targets all twelve alpha.2 crates. A merge leaves publication pending. |

## What has been tested

The Linux x86-64 replay of [PR #20](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/20) at [`ee1450e`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ee1450ea037b81877cc7270d4801ae649e3966fa) covered 5,271 exact cases and 65 packaged recipes in each of debug and release. The [local archive audit](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) checked nine packages at tree `e6f940d6fcc29b93eaa1dc05d18d71d5308c89a9`. The package replay exercised both installed commands and an external Rust application.

The nine-package replay predates the three new libraries. Run `python3 -B verification/replay_mathematical_companions.py` for their [joint example](MATHEMATICAL_COMPANIONS.md). Release review requires a fresh staging report covering the full twelve-package manifest.

The [performance comparison](PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs) identifies the revisions timed on identical inputs. In the [Zeta-23 case study](ZETA23_CASE_STUDY.md), Node and two Python modes replayed certificates for 88 rational linear programs. All 264 comparisons with the intended goals passed and all 264 altered goals were rejected. The additional native Rust run accepted all 88 certificates and rejected all 88 changed goals. The spectral estimates depend on separate mathematical arguments.

Before any upload, review the [twelve-package publisher](../verification/publish_crates.py), stage the final protected `main` commit on three hosts, qualify its bounded core independently and obtain the owner's release decision. [Review the evidence](RUST_CRATE_PREPARATION.md#before-changing-the-registry-instructions) for that exact commit, including after documentation changes.

## Moving from alpha.1 to alpha.2

1. **Keep the old result reproducible.** Save the application's `Cargo.lock`, pinned manifest and any proof inputs. The [alpha.1 commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/488b503371d1d573824d6c4b9493afd468dec7fa) identifies the published source.
2. **Try the candidate in a separate application.** Use the [local core dependency](GETTING_STARTED.md#install-from-a-local-checkout) and any [profile dependencies](OPTIONAL_PROFILE_PACKAGES.md#use-one-profile-from-a-checkout) from the same checkout. The eight existing Rust imports are unchanged. Internally the profiles pin exact versions. Generating a lockfile from mixed sources can give you two different core types. Check with `cargo +1.85.1 tree --locked -d`.
3. **Choose the right executable.** Keep `encabulator-proof-verifier` for portable proofs. Use [`analytic-core`](../companions/analytic-core/README.md) for the four supported scalar operations. For matrix sources, analytical graphs or explicit assumptions, use the [Python analysis companion](../companions/discovery/analysis/README.md). Check the same independently supplied input when comparing releases.
4. **Recheck your integration.** Rebuild the native verifier and Python wheel together and keep their checksums. The [walkthrough](END_TO_END.md#2-construct-and-independently-replay-a-proof) checks a true goal and rejects an altered value. Select the wheel named by the delivery report. The [Python SDK](../companions/python-sdk/pyproject.toml) (`2.0.0a1`) and [private Node runtime](../companions/proof-runtime/package.json) (`0.1.0`) have independent versions.

## Rust packages

The first eight packages are available at `2.0.0-alpha.1`. All twelve use `2.0.0-alpha.2` in the candidate checkout.

| Cargo package | Purpose | Rust library |
| --- | --- | --- |
| `riemann-encabulator-2` | Finite exact arithmetic | `riemann_encabulator` |
| `riemann-encabulator-2-integer-lattice` | Integer lattice | `riemann_encabulator_integer_lattice` |
| `riemann-encabulator-2-arbitrary-precision` | Arbitrary precision | `riemann_encabulator_arbitrary_precision` |
| `riemann-encabulator-2-exact-complex` | Exact complex | `riemann_encabulator_exact_complex` |
| `riemann-encabulator-2-finite-combinatorics` | Finite combinatorics | `riemann_encabulator_finite_combinatorics` |
| `riemann-encabulator-2-multivariate` | Multivariate | `riemann_encabulator_multivariate` |
| `riemann-encabulator-2-validated-real` | Validated real | `riemann_encabulator_validated_real` |
| `riemann-encabulator-2-proof-verifier` | Offline proof replay | `encabulator_proof_verifier` |
| `riemann-encabulator-2-analytic-core` | Finite Fourier, rank and scalar checks · candidate only | `analytic_core` |
| `riemann-encabulator-2-discovery` | Observable reduction and exact samples · candidate only | `riemann_encabulator_discovery` |
| `riemann-encabulator-2-theorems` | Recurrence search and model verification · candidate only | `riemann_encabulator_theorems` |
| `riemann-encabulator-2-accumulation` | Storage and reuse of checked laws · candidate only | `riemann_encabulator_accumulation` |

The proof verifier and analytical checker also install `encabulator-proof-verifier` and `analytic-core`, respectively. The [getting-started guide](GETTING_STARTED.md) shows how to select the successor and use both generations from one program.

## Analytical integration checkpoint

On 12 December 2026, [PR #19](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/19) passed 36 jobs in ten workflows at [`a3ec329`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a3ec329a0bf5b91e9cbf9d98625a6e6f0a864262), including [analytical integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49013254306), [proof verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49013254294) and [three-host package reconciliation](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49013254332).

The [merge commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/7203ed0854b973b7bfe84da8b6a1031a8e55c7c3) and that PR head share tree `8e59b4ebfbe2f8ce512e3dfe2ee0dfb6795b8cd6`. Cargo also records the commit inside each archive. Use fresh staging for the commit being released, including after a documentation change. See [crate preparation](RUST_CRATE_PREPARATION.md).

## Historical build checkpoint

On 3 December 2026, all 28 jobs in nine push workflows passed on merged
commit [`cce95268`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/cce9526816dc9e84fabfca98d345925a9939372e),
tree `48066b67a929c4d65e5eb6e30c0682e1dd90f8a7`. The rehearsal reproduced
5,271 exact cases, 264 controls and 65 recipes per Rust build profile. Linux,
Windows and macOS produced matching core package bytes. Use each later
candidate's own commit and workflow attempt when reviewing it.
[Scope inventory](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005642) ·
[Three-host rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199)

The original selection recorded 202 contracts and 3,278 public API entries. The external Rust consumer probed 524 function and method signatures and 1,366 trait entries. Use each later candidate's own [scope report](../.github/workflows/production-scope-draft.yml) for its API inventory. Stable release also requires independent review of the evidence (E6) and the owner's decision.

The [expansion build status](EXPANSION_BUILD_STATUS.md) lists the optional
proof, mathematics and consumer packages. The [end-to-end guide](END_TO_END.md)
shows how to build, use, test and review the candidate.

## Mathematical and engineering scope

These tables map the finite scope of build specification v1.8 to its implementations
and review obligations. The [authored selection](../verification/epochs/production-selection.json)
identifies each proposed fragment. Independent admission is open for the entire selection.

| Cards | Preview implementation and remaining work |
|---|---|
| P16a.1, P16a.2 | The imported epoch preserves the original 1.x contracts, API, compiler policy, fixtures, controls and recipes. The additive verifier reconstructs the committed selection from its named fragments. External approval and reconciliation of the resulting production receipts remain open. |
| P16b.1, P16b.2 | D1 measurements and the native i128 profile support the bounded rational backend. The authored wide-arithmetic fragment covers checked rational arithmetic, fixed-width integer storage, denominator-aware sums and scaled shifted-factor checks. The independent review covers the selected domains and capacity measurements. |
| P17a, P17b | The proposed Gram and completion fragment binds constructive witnesses, independent exact cases and pinned formal and local sources. The proposed scope also covers X01 real two-translate blocks. Integrated admission is pending. |
| P18a, P18b | The proposed selector and transfer fragment binds conservation, survivor energy and calibration to independently regenerated exact cases. Source and arithmetic review and selected-range capacity evidence remain open. |
| P19a–P19c | The centered-moment, jet and grouped Hermite fragment records six contract families, 113 independently regenerated cases, eight controls, two recipes and 11 exact function signatures. Local Rust tests, both Python oracle modes and external typed probes passed. Review the selected contracts and rerun them as part of the approved integrated candidate. |
| P20a | The elimination fragment proposes five contracts for bounded determinants, square nonsingularity, independent rank certificates and the fixed-width integer representation. Both Python modes regenerated 1,979 paired cases. Pinned compiler comparison matched 116 API entries, and the standalone Rust probe checked 1,625 matrices and the full Hilbert-32 determinant in both build profiles. Review the selected contracts and measured resource envelope for integrated qualification. |
| P20b | The exact-system fragment records the original-coordinate system contract family, 432 independent cases, two controls, one recipe and seven function signatures. Local Rust tests, both Python oracle modes and external typed probes passed. Review the selected contract and rerun it in the approved integrated candidate. |
| P21a–P21c | Three proposed scope fragments bind canonical response, Schur witnesses, exact inertia and the shell ledger to typed external probes and independent exact fixtures. The finite strict-negative and zero-boundary cases have distinct coverage. Integrated admission is pending. |
| P22a–P22c | Three proposed scope fragments bind physical metrics and moment charts, verified Sylvester separation, Schur coefficient jets and whole-complement leakage to 61 exact cases. The native P22a declarations have a pinned replay. Independent specialization and resource review remain open. |
| P23a | The proposed stopping-tree fragment owns three contracts, 35 independently regenerated cases, three controls and one recipe. The formal source replay covers the stopping cover, high path and signed charge branch principles. Capacity review and integrated admission remain open. |
| P23b | The proposed signed spectral and Abel fragment adds 59 exact cases and covers poles, cancellation, strict gaps and terminal endpoints. The pinned Lean source replays under both trust settings. Integrated admission is pending. |
| P23c | The [finite-arithmetic fragment](../verification/scope_fragments/p23c-finite-arithmetic.json) identifies the contracts, sources and recipes for finite Dirichlet arithmetic, Möbius/hyperbola identities and supplied-polynomial moment compression. Independent source review includes the distinction between kernel approximation, rank-one and corner terms. |
| P24 | The bounded-core production proposal commits the exact additive selection and generated registries. The collector reports 202 authored contracts and 5,271 exact replay cases. Independent admission and the release decision follow the separately authenticated review track. |

P16v is parallel research. P20m.1 and P20m.2 are conditional acceleration
cards. Keep any selected modular method or Dixon acceleration tied to an
exact verified fallback, matched measurements and its own review. Log any
heavier arithmetic that a selected operation needs when a cheaper alternative
cannot deliver the same operation.

## Extended finite scope

| Card | Completion required |
|---|---|
| X01 | Implemented robust witnesses and real equal-diagonal blocks with independent shipped checks and an exact Lean source replay. Complete admission. |
| X02 | The proposed finite fragment covers moment filtration, centered embedding and cubic charts with 136 exact cases. The native source audit leaves normalized predecessor collapse and full native filtration correspondence open. |
| X03 | The proposed moment-jet fragment binds scaled ordinary coefficients, the finite Riesz step and seam checks to seven exact fixtures, three controls and pinned mathematical sources. Integrated admission is pending. |
| X04 | Monic Laguerre, exact factorial moments and rational shifted monic norm factors have code, exact fixtures and a recipe. Complete admission. |
| X05 | The proposed Laurent fragment owns signed-precision arithmetic, paired affine corrections, leading coefficients and conditional Cauchy budgets. It binds 230 exact fixtures, seven controls, one recipe and pinned Lean declarations with explicit analytic premises. Integrated admission is pending. |
| X06 | Implemented verified metric projection, exact least squares and complete Gram innovation. Complete admission. |
| X07 | Implemented exact primal, dual and three-channel residual certificate checks. Complete admission. |
| X08 | The proposed recovery and observability fragment binds minimum-norm recovery, observation Grams and complete blind-kernel checks to 14 exact cases. The S08 fragment owns the shared observation module path. Integrated admission is pending. |
| X09 | The proposed grouped Laplace fragment owns 50 exact Gram cases, nine bordered-innovation cases, two controls and one recipe. The Lean diagonal norm anchors the diagonal formula, with paper and local arguments for the grouped and innovation contracts. Integrated admission is pending. |
| X10 | Implemented ground, first-birth and shifted inertia brackets on the actual Schur and physical-metric primitives. Complete admission. |
| X11 | Implemented finite rank-one spectral transport, verified whole eigenspaces and tie-safe determinant identities. Complete admission. |
| X12 | The proposed fragments register exact regular shifts, characteristic and Bézout certificates, and checked sparse frequencies with 106 exact cases and six negative controls. Integrated admission is pending. |
| X13 | The proposed contact fragment registers stationary curvature, full-kernel first-jet compression and mixed polarization with 11 exact cases. Integrated admission is pending. |
| X14 | Implemented filtered exact half-aperture forms, structured signed minors and finite Poincaré checks. Complete native source and admission review. |
| X15 | The real finite Stieltjes, resolvent and signed Pick implementation checks complete sampled entries and exact signed inertia. Complete admission. |
| X16 | The bounded implementation `1bbd471c888a934ca9e8d1d82dfbe021ad24baad` supplies finite Möbius divisor defects and squarefree omission checks, with an independent fixture generator. Qualify its exact selected contract, API, cases, controls and recipe. |
| X17 | The proposed periodic fragment binds exact Abel-tail certificates, fractional parts, Bernoulli cells and scaled Fejér observables to 35 independent cases, three controls and one recipe. Its finite Lean anchors and local infinite-tail argument have distinct source roles. Integrated admission is pending. |
| X18 | The proposed product-kernel fragment binds the signed alias ledger and the complete alias polynomial certificate to 14 dense exact cases, two controls and one recipe. The finite identity and error bound have local arguments with paper context. Integrated admission is pending. |
| X19 | The proposed signed-atom fragment maps 72 exact cases to canonical Jordan tables, weighted variation and endpoint handling. Integrated admission is pending. |
| X20 | Implemented guarded exact moments, selected-part Young, disk and same-horizon comparison, and bipolar survivor budgets. The S02 operator specialization has its own composition. |

| Card | Completion required |
|---|---|
| S01 | The proposed metric residual iteration contract binds the actual adjoint, finite step and trace checks, and kernel obstruction to 72 exact adaptive cases, three controls, and one recipe. Integrated admission is pending. |
| S02 | The proposed signed-window fragment binds metric exchange, whole-operator bounds and matched windows to 33 exact cases. Seven native declarations have a pinned Lean replay. Independent specialization and admission remain open. |
| S03 | The proposed piecewise-cell fragment binds exact refined integrals, one-sided jets, sufficient Bernstein and Lipschitz bounds, and finite tent and Gram formulas. It owns 48 exact integral cases, four controls and one recipe. X17 owns the periodic operations. Integrated admission is pending. |
| S04 | Implemented finite Dirichlet inverse and symbolic prime-power weights. Source eligibility retains its conditional premise. Complete admission. |
| S05 | Implemented norm-first ratios, exact rational tradeoffs and terminal checks. Complete admission. |
| S06 | The proposed spectral source fragment adds exact cases for one-level certification, the opposite floor, centered parity transport and the sharp Gram radius. Integrated admission is pending. |
| S07 | Implemented real higher-pole coefficients and supplied rational-coordinate isolation with checked cap and margins. Complete admission. |
| S08 | The proposed Krylov fragment binds complete spans, explicit starts, Gram identities and closure checks to 288 exact cases, six controls and one recipe. Integrated admission is pending. |
| S09 | Implemented the complete supplied population, fingerprint and removal ledger with the bipolar shared budget and exact fixtures. Complete admission. |

## Optional scope

| Card | Selection and review |
|---|---|
| S10 | The validated profile implements checked range integration and factorial kernel mass, tail and finite window enclosures. The [source-specific checkers](../companions/proof-runtime/domains/source-analytic.md) bind independently pinned bytes to polynomial cells, grouped higher poles, and shifted monic Laguerre tails. The S03/S07/X04 fragments are in the proposed bounded-core selection and await independent admission. |
| S11 | The [integer-lattice companion](../profiles/integer-lattice/README.md) constructs and replays both compact elementary-operation logs and dense Smith and row Hermite transformations. It also checks integral solutions, kernels, modular lifts and obstructions. Independent profile admission is open. |
| S12 | The [multivariate companion](../profiles/multivariate/README.md) implements sparse exact polynomial arithmetic, substitution, normalized pairings and checked prime-power residue-ring operations. The proposed profile evidence supplies 24 exact substitution cases and 354 independently enumerated residue weights. Independent profile admission remains open. |
| S13 | The opt-in finite-combinatorics companion implements the interlacing determinant, checked sphere counts, independent table verification and lexicographic enumeration. The proposed profile evidence supplies 1,476 exact determinant cases and 32 complete sphere tables with exhaustive rank checks. Separate profile admission is pending. |
| G22 | The [exact-complex companion](../profiles/exact-complex/README.md) adds complex solves, Gram geometry, bilinear and Hermitian transformations, pole jets, Krylov and selected spectral certificates. The [validated-real companion](../profiles/validated-real/README.md) adds interval solves, elementary enclosures, complex rectangles, uniform positive-definiteness and native finite literal-ramp and right-continuous Euler–Maclaurin adapters. They check their source pin and domain, the complete finite arithmetic support or sum, and the specified endpoint and tail conventions. Independent profile admission is open. |
| D1-ALLOC | The [arbitrary-precision companion](../profiles/arbitrary-precision/README.md) provides allocation-backed signed integer and rational operations with a caller-selected bit budget. It is an opt-in heavy profile. |

## Portable proof runtime

The optional [Node proof runtime](../companions/proof-runtime/README.md) requires
Node.js 22 or later. Its deterministic planner constructs witnesses. The native
Rust verifier and WASI module check proof bytes against a separately supplied
goal and policy. The 11 closed conclusion rules have 13 terminal cases, including
the three linear-programming outcomes. The independent Python `Fraction` checker
replays all 13 reference instances. The conditional spectral verifier additionally
records which caller-authorized hypotheses a conclusion uses.
[Closed rules](../companions/proof-verifier/RULES.md) ·
[Conditional rules](../companions/proof-verifier/CONDITIONAL.md)

Lean checks all 13 closed reference instances, the general typed checker
theorems, the conditional calculus, and the normalized signed-Gram terminal
comparison in the shipped Rust verifier. The full wire parser and Rust verifier
still have open implementation-refinement obligations. [Lean evidence registry](LEAN_CHECKS.md)

The [finite domain modules](../companions/proof-runtime/domains/README.md)
supply exact algebraic roots, bounded polynomial factorization, triangular
rational systems, rational LP and polynomial bound witnesses, and finite
geometry, topology, probability, graph, tensor and dynamics operations.
These packages have separate hosted preview jobs. They are outside the default
Cargo archive and require their own admission if included in a release.

## Historical finite-core checkpoints

The first hosted preview used commit `4b7ee779ef69e93f182330b00c7c5839cfacf8a2`,
tree `63a250aee060c6bc02e8689c32d7e04d40292da0`. The historical 1.x baseline
and its receipts have their own [qualification epoch](../verification/epochs/README.md).

Recovery checkpoint [`a76809a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a76809a7fb892ea11ec065aaf7d66a7c2f195de8),
tree `4974fbab0d2e4630d3401bf4ad6f13231347999c`, passed all four jobs in
[preview run 46992435554](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46992435554).
The downloaded ZIP digests matched provider metadata. Linux, macOS and
Windows agreed on 4,756 exact cases, 47 recipes in each Rust profile and
staged Cargo archive SHA-256
`3137c3d01d32c2c233f8fc5c0a3274ebb1f7c051b570641036e2dc81a2bcb3f1`.
The pinned schema-42 compiler archive also replayed successfully. Those
receipts apply to this checkpoint. The [production qualification workflow](../verification/epochs/README.md#hosted-production-qualification-v1)
requires a complete proposal and an external exact-tree approval before use.

The local P19 and P20b replay of the reference preview used Linux
`x86_64-unknown-linux-gnu`, Rust `1.85.1` commit
`4eb161250e340c8f48f66e2b929ef4a5bed7c181`, Cargo package
`2.0.0-alpha.1`, and Python `3.12.16` in normal and optimized modes.
The selected P20b signatures and enum payloads also matched Rustdoc JSON
schema 42 on inspection nightly commit
`1aeb99d248e1b0069110cb03c6f1dcc7b36fd7f3`.
The [first hosted preview run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46982322285)
passed all three host jobs. The three downloaded report archives matched their
provider digests and recorded the same 894 exact case IDs, 24 recipes per
debug/release profile, and identical staged Cargo archive SHA-256
`1ef6ffee6745bfbcf609a10afb7b1b0e3e568fdf665de8df5db9f3a8962a09b9`.
These observations apply to the first preview commit above.

The [second hosted preview run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46984434798)
checked commit `b2986f1b8ef89ad9daf234851df1b8dc07487221`, tree
`f13e488dd52ad5945bcabfafd00762e1fe8b4cff`. Its three downloaded reports
matched provider digests and each recorded 1,094 exact cases and 30 recipes
per Rust profile, with identical staged package SHA-256
`a746aa469f4d6579549d449166a4adcfdfe0a9ea452b6c68f2bf87bdd007feaf`.

The [third hosted preview run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46989112556)
checked commit `d2818dac2863567d5b214a95419db682e0531aed`, tree
`ee45a3257cb174e426c070a592e7627c7da70154`. Linux, Windows and macOS all passed.
Their independently downloaded reports matched the provider ZIP digests and
recorded 2,762 exact cases, 65 inherited controls in both checkout and
external consumer, and 45 recipes in each Rust profile. The staged Cargo
archive matched across all hosts at SHA-256
`0fe400dfd5996977f1a8291af46f20f0b645ee7ee6af94f0af02c3abb214bdf6`.
Both fresh Linux installation routes, local path and exact pinned Git
dependency, produced `5/6` from the published preview commit.

The independent Linux compiler diagnostic at local commit
`fe9ddf4c391ae79bc470cdefdf5f33f3a8e191fe` used the same tree. Schema-42
Rustdoc agreed with all 3,278 observed source declarations and preserved
all 161 inherited declarations and their checked shapes. Its raw SHA-256
was `9fe4d917a89877e47c752b825b806f10ddf60ba3bc92a2e44ca737d905e2147c`.
Later snapshots have their own compiler receipt and GitHub run.

Scope admission requires
an expectation controlled by the owner or an independent reviewer and bound
to the exact candidate tree and validator. Independent review then records
the disposition of the mathematical arguments, implementation, portability,
consumer package and provenance for that same tree. E6 and the owner's release
decision are open for the preview. See the [production epoch procedure](../verification/epochs/README.md#additive-production-epochs).

## Heavy arithmetic used in the preview

The [capacity probe](adr/p24-production-capacity.md) independently verifies
the three heavier production paths on fixed workloads and records their
caller scratch. Its host timings are informational.

| Operation | Baseline and resource disposition |
|---|---|
| H32-class exact determinant | The checked native i128 result cannot contain the reduced 1,966-bit denominator. Explicit fixed 2,048-bit caller scratch covers the measured case. Native widths remain the ordinary determinant path. |
| Complete dense Sylvester separation certificate | Matrix-free application uses one output grid. The bounded proof path materializes a square operator of order `n_left*n_right` with an explicit caller cap. A separately reviewed cheaper deterministic structured certificate is still pending. |
| Exact characteristic-polynomial coefficient proof | The baseline independently evaluates enough exact determinants to bind every coefficient. Sampling uses caller-bounded degree and checked workspace. Modular or structured speedups require their own equivalence evidence. |
| Signed Cauchy–Binet expansion | Subset verification is explicitly capped. The ordinary dense Gram path provides the independent determinant. The complete submitted minor comparison visits every selected subset. |
