# Checked performance follow-up

[Verification index](README.md) · [Measurements and reproduction](measurements/2026-12-27-followup/README.md) · [Prior baseline](measurements/2026-12-27/README.md)

The starting point is [PR 58](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/58), commit `244dd76`. This is unreleased source work. The original measurements, blind predictions and release records remain available. The acceptance criterion for a faster route is the same independently checked claim on the same input. A counterexample or a justified refusal can be the correct outcome.

## Implementation plan and acceptance results

| Step | Change | Acceptance check and outcome |
| --- | --- | --- |
| 1. Select the least expensive suitable search | Reserve the full exact recurrence fit when affordable. Offer an extra quotient probe on dense, low-rank words. Use the support of polynomial blocks to choose refinement. | Compare all scopes with fresh replay. Recover every eligible miss on 1,400 models. Retain every previous success on the discovery panel, including cancellation controls. All passed. |
| 2. Share setup within a request | Add typed exact, LP and recurrence batches. Build schemas only for advertised tools. Try a small rational simplex before importing the numerical proposer. | Verify each target, bound encoded sizes, reject changed evidence and exercise a timeout. The 50-target planner admitted its source once. Both worker policies returned every checked target. |
| 3. Complete supported proof paths | Handle negative Gram diagonals, small LP budgets, strict positive-real intervals and higher-degree invariants. Test finite sequence templates separately. | Check correct goals, corrupted packets and refusal controls. The 96 duplicate-column LPs all verified at two solve slots. The 23 filter intervals and the opaque sequences have the limits described below. |
| 4. Remove repeated work | Reuse exact sparsity in reduction and affine replay, simplify dyadic rounding, compare a bounded D1 dispatch and time isolated Rust APIs. | Recheck every original solution and rejection. Compare alternating pairs and keep first-pivot behavior. Require no speed threshold in automated tests. |
| 5. Exercise the delivery paths | Rebuild native, WASI, Node and Python consumers. Update the verifier registry and filter pins together. Add automatic receipt checks and new-family tests. | The four local integration shards passed 41 groups. The installed MCP server passed all 154 examples. The [comparison tests](test_checked_performance.py) recompute totals and medians. Hosted release qualification remains separate. |

## Routes to use

- **Known linear dynamics.** Use the [automatic selector](../companions/discovery/LAWS-AND-OBSERVATIONS.md) with sufficient prefix and fit budget. It reserves direct work when a large hint bank would be more expensive. For integer samples, eliminate with integer arithmetic and finish with rational back substitution. The paired runs produced the same sample reports as the original rational solver. A given-state recurrence, an all-state law and a finite fit have distinct claims. On the [fresh panels](../research/recurrence-benchmarks/FRESH_ROUTES.md), direct methods were faster than screening plus fallback.
- **Several targets with one source.** Use [the batch planner](../companions/mcp/PLANNER.md). Its `auto` route can skip a transfer. The single-target default still tries transfer first. A same-goal retry may raise the sample and work limits. A wider degree changes the question and needs explicit selection. Of 240 restricted tests, 75 verified immediately and 78 more verified under same-degree retry. The other 87 needed wider-degree retries.
- **Low discovery budget.** Select [`quotient-span`](../companions/discovery/strategy/GUIDE.md#try-a-quotient-at-the-word-length-boundary) for coverage. On the held-out split at 600 search units, verified goals rose from 1,554 to 1,770 of 3,456. Aggregate work rose from 3,827,439 to 4,129,221 including admission. The default stays `qualified`. With 100,000 units both quotient policies verified all 4,608 development and held-out goals. The 497 cancellation controls lost no successes.
- **Late polynomial couplings.** Choose [`adaptive` or `refine`](../companions/discovery/strategy/PRODUCT.md). On the three targeted late couplings adaptive reached the refined result within one attempt and 2,200 work units. Other scheduling policies remain controls.
- **Repeated arithmetic or LP requests.** Use the [batch interfaces](../companions/mcp/README.md#batch-independent-requests). For the Node LP planner, keep [column reduction](../companions/proof-runtime/domains/linear-program.md) enabled. A signed identity check preserves a cheap phase-I answer when a coordinate dual is too wide.
- **Sparse replay.** Unit directions in a reduction certificate can be checked directly. The affine checker can expand a minor by unit singleton cofactors. It still checks the kernel and falls back on a general rank check for other matrices. The D1 dispatch is an opt-in measurement on six full-rank fixtures. The public pivot rule and core arithmetic are unchanged.

## What the proof checks establish

The [Gram comparison](PROOF_CONSTRUCTION_COMPARISON.md) now establishes the collinear example through all four routes. A coordinate vector gives energy −9. The original determinant rule continues to require strict positivity. The [Lean lemma](lean/refinement/GramCoordinate.lean) proves the rational quadratic identity and its non-PSD consequence. The Rust decision leaf for the determinant rule has a separate implementation proof. The new lemma assumes the matrix and a negative entry. It does not certify parsing, indexing or the full implementation.

The default closed policy has 29 rules, compared with 28 in alpha.8. The two filter policies and the additional complement rule remain opt-in. Consumers should rebuild the verifier and review the [new pins](../qa/integration/filter/receipts.json). The nine original goals, proof bytes and work counts are unchanged. Existing explicit allowlists can reject the coordinate rule.

The [filter refinement](../companions/discovery/strategy/RESEARCH-METHODS.md#tighten-a-strict-filter-interval) kept all 39 optimum packets and one equal-endpoint packet unchanged. All 23 remaining lower bounds rose and all upper bounds fell. The maximum relative gap fell from about $9.97\\times 10^{-8}$ to $1.09\\times 10^{-15}$. Total verifier work rose from 2,333,581 to 2,364,067 units. A separate exact audit brackets each optimum between adjacent fractions whose denominators sum to at least $10^{256}$. Any rational optimum needs at least 257 denominator digits. The current portable format cannot express such equality. The audit establishes neither the exact values nor irrationality.

## Theorem follow-up

The [versioned ODE tool](../research/theorems/lie_v2.py) handles public integer polynomial fields of degree at most three in up to four variables. It searches for separating first integrals through degree five and checks supported impossibility arguments. Replay binds the original goal, verifies the sparse derivative and recomputes the identity by symbolic differentiation. Run it with SymPy 1.14.0. Use `--goal` for one public goal and add `--packet` to recheck a saved packet against it.

| Previously open hybrid ODE | Checked result |
| --- | --- |
| Duffing oscillator | $x^4+x^2+y^2$ has zero Lie derivative and values 0 and 24. |
| Even-power resonance | $x^4 y$ has zero Lie derivative and values 0 and −162. |
| Rational obstruction and attractor | Diagonal weights have one strict sign. Every nonconstant monomial has nonzero weight, excluding a separating polynomial first integral at any degree. |
| Centre | A skew linear field and a symmetric quadratic form give zero trace in the Lyapunov equation. The required right-hand side has negative trace. |
| Repelling direction | On a nondecaying eigenaxis a positive definite quadratic cannot have the required strictly negative derivative. |

The [sequence study](research/SEQUENCES.md) fixed predictions from 32 training terms. Of 46 tasks, 39 matched every one of the next 48 terms, six failed at a delayed counterexample and one noise case received no prediction. All seven newly matched opaque templates remain finite observations. No post-reveal result changes the historical hybrid score of 51 proofs in 71 tasks.

## End-to-end verification

The following checks ran locally on Linux x86-64. The timings are observations on a shared host. Correctness checks use proof, scope, result and work comparisons.

| Boundary | Result |
| --- | --- |
| Rust release tests | 496 normal tests across the root, arbitrary precision, verifier and native MCP crates. Both opt-in linear tests also passed. The 2,000 × 2,000 sparse matrix had certified rank 1,998 in 5.47 s including verification. |
| Node and Python | 300 Node tests passed. The installed MCP suite passed 389 tests in its ordinary run. The separate extended test ran all 40 study suites in isolated workers. Both protocol transports and all 154 full-profile examples passed. |
| Research integration | 11 quick, 24 finite, one spectral and five delivery groups passed. The [expanded panel](measurements/2026-12-27-followup/filter-consumers.json) used the same native and WASI binaries as delivery, checked by digest. All 63 panel records agreed across consumers. |
| Finite zeta-23 problems | [Replay](replay_zeta23.py) preserved all 88 goal and proof records. Node, Python, optimized Python and Rust each accepted 88 and rejected the same 88 changed goals. These checks cover finite linear programs. |
| Documentation | All 13 runtime domain guides ran from the checkout and from the installed package. The package documentation and Markdown navigation checks passed. |

To repeat the local checks, use the [integration instructions](README.md), the [MCP development setup](../companions/mcp/README.md) and the [benchmark commands](measurements/2026-12-27-followup/README.md). Run the slow Rust controls with `cargo test --release --locked --manifest-path profiles/arbitrary-precision/Cargo.toml --test linear -- --ignored --test-threads=1`. Set `ENCABULATOR_STUDIES_ALL=1` for the extended MCP suite.
