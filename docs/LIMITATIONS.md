# Limitations

In [Alpha 13](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/ALPHA13.md#what-level-307-establishes), the finite action at level 307 and a checked S5 upper bound leave the C1 positivity condition open. A fitted recurrence needs an independent law for extrapolation. A proof with `objective_met=false` can still carry useful bounds. Check `assessment`, the selected source, domain, assumptions and unresolved obligations before reusing one.

For alpha.12, [finite tower replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRATED-48.md#proof-boundary) can establish a page schedule while assembly convergence remains open. The [alpha.11 coverage table](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA11-COVERAGE.md) gives the supported target, assembly and evidence for each route. Automatic causal search has a width limit of seven. A supplied pivot has a separate bound of 42 and an additional work cap. Infinite-support and finite-support inputs can give opposite answers for the same coefficients. Finite-field K predictions require an external comparison. A bounded operad action alone gives no extension to arbitrary arity.

Keep the original question with the evidence. A mathematical result applies to the target, domain and assumptions the checker actually used. [Worked examples](MATHEMATICAL_FOUNDATIONS.md#worked-examples) illustrate how changing one of these changes the conclusion.

## Choosing a component

| Component | Mathematical and operational boundary |
| --- | --- |
| Bounded Rust core | Exact integer and rational operations on represented finite inputs. Each function has a shape, capacity and scratch contract. A valid mathematical result may exceed the capacity of an intermediate. The caller budgets input sizes and storage. [Numerics](NUMERICS.md) · [Errors and workspace](guide/08-errors-and-resources.md) |
| [Current solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) | A checked obstruction can answer a decision while leaving a constructive objective unmet. A missing method, unavailable backend or resource stop gives no negative certificate. Keep the original question for [independent review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#check-a-solver-connection). |
| [Composed proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/SOLVER_COMPOSITION.md) | The installed rules determine which subjects and joins are supported. Separately valid witnesses can disagree on the common variables. A search trace or a delivery summary cannot replace the proof. |
| [Independent blocks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) | `integral_schur` selects one differential in a finite free cochain complex or an indexed family of independent blocks. Isomorphic obstruction groups can both be nonzero. |
| [Causal compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CAUSAL-COMPRESSION.md) | The differential has a finite number of lags on a repeated period. An inverse on a product may fail on a direct sum. The target calculation supports a single delayed matrix. More general residuals can leave strong convergence unknown. [Convergence conditions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN-LIMITATIONS.md) |
| Optional Rust profiles | Separate crates provide metered arbitrary precision, Gaussian rational arithmetic, directed rational enclosures and other finite domains. Validated interval claims apply to the entire supplied box or cell under the operation's stated premises. [Profile guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/OPTIONAL_PROFILE_PACKAGES.md) |
| [Mathematical companions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/MATHEMATICAL_COMPANIONS.md) | A sample fit proposes a recurrence. Model verification covers the specified transition, output and initial state. Memory relies on the application to bind a source identifier to those inputs and recheck each law on loading. Reuse on another problem requires a new check. |
| Portable proof tools | A verifier replays a finite proof against a separately supplied goal and resource policy. Closed proofs and conditional spectral derivations have distinct results. A conditional result records the hypotheses the caller must establish. [Rule contracts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md) |
| Discovery and strategy | A verified quotient preserves the requested outputs in its stated class. A failed search or work limit cannot rule out every possible reduction. An accepted solution to a transformed system needs a checked link to the original target. [Quotients](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/METHOD.md) · [Strategy](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/companions/discovery/strategy/GUIDE.md) |
| Python analytical companion | Replays independent goals, checks source evidence where available and reports unresolved assumptions. Analytical goals and graphs have their own formats and limits. [Requests](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/README.md) · [Graph scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/GRAPH.md#inspect-a-checked-claim) |
| Rust `analytic-core` | Decides supported Fourier gaps and ordinary aggregate minimum rank. Evaluates the supplied trace weight and a sufficient positivity budget. Callers must justify the scalar inputs. The executable accepts no analytical proof files. [Operations and refusals](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/companions/analytic-core/README.md) |
| Formal evidence | Source links, kernel-checked instances and general typed-checker results have different scopes. The implementation proof for the native signed-Gram terminal decision assumes normalized rationals. A whole-program proof for the Rust verifier and its parser remains open. [Lean coverage](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) |

To use a conclusion about an external model, establish the correspondence, error and domain assumptions for that model. Cryptographic side-channel resistance, hardware certification and worst-case latency fall outside the qualification scope. The [release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) lists the twelve alpha.11 packages and identifies the earlier releases covered by published evidence.

## Recurrence proofs and memory

A law can be minimal for an observable yet longer than necessary for one starting state. For example, let the two coordinates double and triple independently and let the output be their sum. Both terms are needed to handle every initial state. Starting at `[1, 0]` eliminates the second term, so a first-order law suffices for that orbit.

| Result | Interpretation |
| --- | --- |
| `conjecture` returns `Ok(Some(law))` | The supplied prefix fits. Check the original model before using the law to predict future observations. |
| `verify` returns `Ok(true)` and `verify_minimal` returns `Ok(false)` | A shorter law exists for this orbit. |
| `verify_minimal` returns `Ok(true)` | The law has minimum degree on this orbit. A different initial state can require a different law. Use the discovery companion’s `replay` for the minimum law across all initial states. |
| `conjecture_on_support` returns a fit | The supplied coefficient positions admit those coefficients. Fewer nonzero entries can require a higher degree. This call leaves global sparsity undecided. |
| A check returns `Err(Overflow)` | A required calculation exceeded its representation. The error leaves the mathematical question open. |
| `Memory::from_bytes` succeeds | Every **present** entry passed the callback for its identifier. The application still needs an independent source catalog and a way to identify the intended snapshot. |

The [three-library replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/MATHEMATICAL_COMPANIONS.md#replay-the-research-result) demonstrates a specific transfer. Stored laws are data. A caller chooses what to try, checks the new result and decides whether to retain it. See [discovery versus replay](PERFORMANCE.md#discovery-versus-replay) before using the study to predict search performance.

### What samples alone leave open

- **Short prefixes.** Two different integer laws of order four can fit `2, 6, 19, 45, 110, 282, 730`. One predicts 1,860 and the other 2,091. Specifying allowed coefficient positions or an underlying model adds information.
- **Changing coefficients.** A constant-coefficient recurrence can fit 32 consecutive factorials and fail on the next one. The research worker can search a bounded first-order ratio family. It needs a supplied generating rule to certify the resulting identity beyond the tested terms.
- **Suspect terms.** A changed observation can still fit a different exact law. Comparing with a trusted source model can reject a proposed law for that model. The checker cannot generally locate or repair faulty inputs.
- **Several indices.** The multivariate profile checks finite polynomial operations. Discovering recurrences on a lattice requires additional methods.

See the [matched solver comparisons](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) for the controls and measurements. The screened worker and ratio experiments require a source checkout.

## What a successful case check means

A [case](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md) can replay successfully and still leave a mathematical question open. Read the report in this order.

1. **Replay.** Check the independently held goal and the lists of established, conditional and unresolved results. A search limit gives no counterexample. A checked exhaustive refutation can answer a negative question.
2. **Relationship.** A hint or scheduling edge supplies no mathematical implication. `own_claim_only` preserves a standalone result when the claimed inference fails.
3. **Objective.** Supply the requested scope, conclusion and premise allowance. Use `check --require-objectives` or inspect `objectives.complete`. An unspecified objective cannot pass that test. A permitted assumption can still remain in a completed conditional result.

The [three-case example](GETTING_STARTED.md#replay-a-case-from-current-source) tests these boundaries. A lift that works for all supplied scenarios gives no bound on an infinite progression. A [gain comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/sixth-route-investigation.md) requires the cap for the same model, witness and prices. A [flag filling or separator](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/beilinson-soule-investigation.md) refers to the supplied dictionary and its geometric labels. None of these checks independently verifies an external project's full theorem.

## Filter and ordered-sum evidence

A checked filter optimum concerns the specified rows, normalization and sign choices. A narrow interval with different endpoints still leaves the exact optimum unresolved. Increasing the height changes the finite problem. The [filter guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/dc1c65393cf2e6f25d27aaace2162cd1d4782001/docs/RESEARCH_METHODS.md#try-both-signs) explains how to replay both endpoints.

For ordered sums, keep the slot order and the weight representation with the evidence. A dense stream requires the entire weight file for replay. A small certificate can therefore accompany a large input. The [source examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/dc1c65393cf2e6f25d27aaace2162cd1d4782001/docs/RESEARCH_METHODS.md#use-correlated-or-dense-weights) give the input and work limits.

## Reading analytical outcomes

| Observed result | What you can conclude |
| --- | --- |
| `established` with `feasible: false` | Replay proved impossibility in the specified class. For signed combs request `feasibility/1` to allow a degree obstruction. A witness-only request can remain open on the same input. |
| `conditional` | Record the unresolved premises with the result. A graph inherits its parents' premises. A positive signed-comb result can be established while its separate continuous lift remains conditional. |
| `open` | The method left a question unresolved. Check which witness, estimate or resource was missing. |
| `rejected` | The submitted evidence failed a check. Compare the supplied goal with the claim and inspect the reason. The proposition may still be true. |
| Native integer `0` | The command matters. For `signed-comb` the gap is impossible. For `hidden-rank` rank zero is attainable and `-1` denotes infeasibility. For `trace-rank` the certified lower bound is zero. For `psd-budget` the sufficient test is inconclusive. |

The [hidden-rank optimum](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/OPTIMALITY.md) applies to all Hermitian pairs satisfying the specified one-sided bounds, including the **squared** Frobenius budget. A particular signal can have larger rank. The optional Python multiplicity condition applies to each positive eigenvalue of the signal. Divisibility of its total rank alone is insufficient.

## Spectral evidence and the Riemann hypothesis

The [canonical Weil graph](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/WEIL-SOURCE.md) covers one nine-dimensional matrix at $L=49/4$ and $K=4$. The weighted lower proof can export a shifted rational matrix. Replaying that child alone omits the source computation and upper bound. Sign enumeration has no single matrix export. The [prime-window audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/POWER-WINDOWS.md) checks two windows within the endpoint cap of 125.

The [Zeta-23 research scripts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md) use the Encabulator to check finite steps such as 88 exact linear programs. The paper arguments connect this arithmetic to ranges of support length $L$ and Fourier cutoff $K$. In particular, the range $12<L\le620$ concerns **one nine-index direction per admissible stride**. Positivity on those directions alone cannot establish positive definiteness on the whole space. The independent spectral proof still requires $H(L,\lfloor L/4\rfloor)\succ0$ for arbitrarily large $L$. Closing that unbounded estimate remains an open step in this spectral route. The separate historical Lean compositions are described in the [provenance record](PROVENANCE.md#five-earlier-proof-compositions-in-zeta-23).

## Exact rational certificate boundary

The core's rational shifted-factor checker treats a failed inequality as inconclusive. For a nonzero vector, zero energy refutes strict positive definiteness and is compatible with positive semidefiniteness. Each routine checks the particular finite matrix and supplied factor or witness. If a checked intermediate exceeds capacity, the call returns an arithmetic error. The optional validated-real profile has a separate checker for a family of symmetric interval matrices. [Core certificate example](guide/04-certificates.md) · [Uniform interval certificates](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/profiles/validated-real/README.md#uniform-interval-systems)

## Ordinary polynomial boundary

Polynomial operations take exact ascending finite coefficients. Ordinary
and repeated-node interpolation produce degree-bounded rational polynomials.
The centered moment projection acts on its supplied finite coefficient window.
The coefficient metric measures a monomial coordinate image. Physical
metrics and rational-cell integration each have their own guides and exact
premises. [Moments and jets](guide/09-moments-and-jets.md) · [Rational cells](guide/14-piecewise-energy-and-laplace.md)

## Abstract block-matrix boundary

The inherited block checks verify the specific supplied finite equality.
The successor core constructs exact rank, range and kernel witnesses
and separately verifies a canonical response for a symmetric singular matrix.
Positive definiteness, invertibility and complete eigenvalue information
require their own checks. Arithmetic and resource errors carry no mathematical
verdict. [Linear systems](guide/10-linear-systems.md) · [Canonical Schur operations](guide/11-canonical-schur.md)

## Finite tree boundary

The tree APIs accept supplied static finite binary trees with root-zero,
parent-before-child indexing. They reject shared children and disconnected
topology. Threshold predicates and constructive cover/path checks use the
same topology and delay convention. The signed integer Charges branch
returns checked finite witnesses. Adaptive observation processing and
analytic cofinal results are outside these contracts. See the [finite
tree guide](guide/07-finite-trees.md).

## Factor-free modular boundary

The integer-lattice profile can eliminate over a composite modulus, extract a
generator of the unit ideal and pin a scalar pair to rank one without computing
a normal form, factoring the modulus or testing any number for primality. Three
boundaries apply.

`check_row_soundness` reports only that a row vanishes on the stored module. It
does **not** establish that the module is the complete solution set of the rows
seen. The name records that distinction, which an earlier `check_row` obscured.

`obstruction_divisor` sharpens an obstruction rather than enabling one: the
modulus itself is always a legal divisor once the pairing is nonzero. The
divisor returned is also not the minimal one, because a minimal divisor is
always a prime power and naming one would mean naming a prime of the modulus.

The rank-one pinning check verifies five conditions on supplied arrays and then
verifies the conclusion independently. It does not prove that the conditions
imply the conclusion; that is a theorem about the conditions, anchored in the
Lean registry. Whether the arrays really are the incidence data of a circle
system is the caller's premise, the same pattern as
`check_inherited_first_jet`. Because its conditions live modulo the square of
the modulus, that path requires a modulus below 2⁶⁴, which is a limit of the
`u128` representation and not of the criterion. Elimination, extraction and the
structured lift run at the full `u128` range.

The two-sided rank floor takes **integers, never matrices**. Both statements it
ports reach their matrices only through ranks, so it takes the ranks, and it
cannot confirm that the numbers supplied are the ranks they claim to be. That is
the caller's premise. Two conditions it enforces are absent from the criterion
because matrices supply them there — a one-sided rank cannot exceed `rank(T)`,
and `rank(T)` cannot exceed the order — and without the first the certificate
could be fabricated. What it verifies is the Frobenius floor rather than the
true two-sided rank, which the supplied data does not determine; the floor never
exceeds the true rank, so establishing it establishes the criterion's conclusion
as well. Where the one-sided loss bounds come from is not checked: in the source
they come from a folded Wronskian needing a `θ` of multiplicative order at least
`12c`, and none of that is required or represented here.

The ratio search supplies the steps of that `θ` scan, not the scan. The loop
over candidates, the split tree it descends and the counting argument that some
candidate below `12c` works are **absent**, and no claim is made that `12c` is
the right bound. `check_uniform_order` tests a claimed order and never computes
one; `least_unit_exponent` computes an order modulo the modulus, which is
strictly weaker than the uniform order the scan maintains — `4` has order two
modulo `15` and order one modulo `3`. `combine_orders` assumes the orders it is
given. A `Split` verdict reports a nonzero nonunit and nothing more: it does
**not** mean the order survives at some prime divisors and not others, as
`D = 12`, `g = 7`, `e = 2` shows, where the gcd is `6` while the order is one in
both residue fields. The order is factored by trial division; the working
modulus is not factored anywhere in this group.

The digit skeleton is the shift alone. The two interpolations of section 2 that
produce the multiplicity vectors need a field and a polynomial ring and are
**absent**; the vectors are a premise, so nothing here can confirm that a
supplied multiplicity is the multiplicity of anything, and nothing here
establishes that an approximating pair exists. A caller handing it arbitrary
vectors gets `NotApproximate`, which refutes the pair rather than reporting a
failure. The exponent is never held as an integer — at the admissibility
boundary the modulus passes any machine integer within a handful of positions —
so `pack_digits` covers only the narrow shapes and the shift does not use it.
`Escaped` exists but should never be returned: it is the premise holding while a
digit leaves the window, which cannot happen unless the underlying theorem or
this transcription is wrong, and no fixture can exercise it. This is the one
B-series contract whose anchor states the whole claim, so what the reference
tests is the transcription rather than the mathematics.

The structured lift gives the factorization of `θ^(i·j)` and the exact recovery
of any entry. It does **not** give the quasi-linear multiplication that is the
reason to want a Hankel middle factor, and no claim is made about the cost of
applying the matrix; the claim is the storage. Unlike the other contracts here
it has **no Lean anchor**: no declaration in the registry states this
factorization, and the declaration the plan originally named is about a matrix
of polynomials over a field rather than this scalar factorization. What stands
in its place is that the content is a single identity between integers, which
the independent reference verifies directly over the integers rather than
assuming. The evidence record carries that absence explicitly.
[Operations and resource contracts](API.md#factor-free-modular-algebra-in-alpha8) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/integer-lattice/README.md#factor-free-modular-algebra)

## Qualification and measurement boundary

An archived test run records what its particular revision and inputs exercised. Package reconciliation checks archive identity across hosts. A benchmark on fixed examples describes those examples. Check whether each reported time includes construction, result verification or both. The [alpha.11 prerelease](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha11-release-evidence) has separate records for technical scope approval, protected-verifier qualification and publication. Independent E6 review remains pending. A stable release requires that review and the owner’s decision on the proposed tree. [Performance protocol](PERFORMANCE.md) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md#hosted-production-qualification-v1)

## Operational interpretation

Consult [numerical contracts](NUMERICS.md#execution-and-secret-data-boundary) for the execution and secret-data boundary, and [errors and resources](guide/08-errors-and-resources.md) before integrating runtime-sized inputs.
