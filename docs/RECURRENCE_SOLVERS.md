# Which recurrence solver should I use?

[Alpha.9 results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) · [Reproduce the current and original studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#which-version-ran)

For a clean sequence with a constant-coefficient recurrence, start with **Hankel or Berlekamp–Massey (BM)**. The Encabulator includes both. Use the other methods below when you have additional structure or need a stronger conclusion.

| What you have | Where to start | What you can check |
|---|---|---|
| Exact terms from a sequence known to obey a constant-coefficient law of bounded order | [Direct Hankel or rational BM](#clean-sequences) | Minimum constant-coefficient law under that bound |
| A ratio that varies with the index, such as a factorial | [Sequence search or direct rational interpolation](#when-the-ratio-changes) | A first-order polynomial relation, with an identity check against a supplied generating rule |
| A transition matrix and output row, with the same law required for every starting state | [Direct discovery and replay](#every-starting-state) | Minimum law for the output across all initial states |
| Few terms, plausible nonzero coefficient positions and a model | [Refit those positions](#seven-numbers-two-next-values), then check the candidate | Minimum law for the supplied starting state |
| A saved method and a new integer orbit | [Compare transfer with direct fitting](#does-a-saved-law-help) | Whether transfer helps under the chosen limits and whether the result is minimal on this orbit |
| A proposed sparse law or possible data error | [Structural checks](#other-objectives-and-limits) | Whether a specific claim holds for the supplied model |

**Which benchmark applies?** The [Rust measurements](PERFORMANCE.md#rust-benchmarks) time the native routes. The [research comparisons](PERFORMANCE.md#research-benchmarks) include other implementations and, in some cases, communication with a worker. For a complete application, [save and recheck a law](MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application).

**Using a crate?** The Rust [theorem](../companions/theorems/README.md), [discovery](../companions/discovery/rust/README.md) and [accumulation](../companions/accumulation/README.md) companions expose separate operations. The alpha.9 [native APIs](API.md#native-research-apis-in-alpha8) include `screened_conjecture` and `ratio::discover_ratio`. The [screened worker](RESEARCH_METHODS.md#screened-recurrence-search) and comparison scripts run separately in the checkout. The current MCP companion also offers a planner that tries a supplied method with a direct fallback.

[Measured results and timings](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) · [Reproduce the experiments](../research/recurrence-benchmarks/README.md)

## Current results on known models

The [latest controlled comparison](../research/recurrence-benchmarks/FRESH_ROUTES.md) used 1,000 archived models and two new 200-model panels. Screening alone verified 1,171 of 1,400. Exact fallback recovered all 229 misses. Full Hankel and rational BM each verified all 1,400 and took less time than screening with fallback on each panel. Use a direct method first when the model and observations permit it.

For [20 problems per scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#workflow-comparisons), automatic selection reduced median batch time from 301.72 to 77.22 ms for one initial state and from 358.00 to 138.97 ms for every initial state. Integer elimination reduced the sample-fit batch from 170.57 to 51.46 ms. A sample fit needs a separate model argument before reuse as a law. The linked table includes the second run.

## Clean sequences

Suppose an exact rational sequence satisfies a homogeneous constant-coefficient law of order at most $d$ from the start. The first $2d$ terms suffice to identify the minimum law under that assumption. [Algorithm 7.14 in Stein](https://wstein.org/books/modform/stein-modform.pdf#page=130) gives the order condition. A good fit alone cannot tell you whether the assumption holds.

In the Rust theorem companion, `conjecture` searches for a monic integer law within the supplied bound and arithmetic limits. A vector $[p_0,\ldots,p_r]$ means $\sum_{j=0}^r p_j y_{k+j}=0$. For output $y_k=cA^k x$, call `verify_minimal` with the original matrix $A$, output row $c$ and initial state $x$ to check both validity and minimum degree. An overflow or a search limit leaves that question unresolved.

**Why did memory miss the dense laws?** In a [200-case experiment](../research/recurrence-benchmarks/dense/README.md), 120 laws had every coefficient nonzero. The learned methods supplied none of those 120. Direct bounded search found all 60 of degrees 9–12 and stopped at 12. All 60 laws of degrees 13–16 were irreducible over the rationals. None matched any of the 113 stored sets of positions or 128 filters. Trying more entries from that snapshot would still leave those 60 cases open.

The full native Hankel pass recovered every miss. In the original 200-case experiment, direct Hankel was **2.23× as fast** as screening, bounded search and fallback, including the same proof checks. On the [27 December rerun](../verification/measurements/2026-12-27/research/README.md), the corresponding median batch times were 1.42 s and 3.63 s. Both routes verified all 200 models. When enough clean terms are already in hand, try the direct solver first.

## When the ratio changes

Consider $0!,1!,2!,\ldots$ starting with $1,1,2,6,24,120,720$. The next term obeys $a_{n+1}=(n+1)a_n$. A fixed-coefficient fit to the first 32 factorials got every visible term right. Its first prediction fell short of $32!$ by exactly $(16!)^2$.

**Why more data cannot fix this model.** Assume a constant law $\sum_{j=0}^r c_j(n+j)!=0$ with $c_r\ne0$ holds for all sufficiently large $n$. Divide by $n!$. Each quotient is a polynomial in $n$ of degree $j$ with leading coefficient one. Only the last term contributes to degree $r$. Its nonzero coefficient rules out the identity.

**For a Rust application**, use the [arbitrary-precision profile](../profiles/arbitrary-precision/README.md#find-a-changing-ratio-in-alpha8) to fit `Q(n) a[n+1] = P(n) a[n]` directly. It accepts arbitrary-length integer observations under bit and work budgets. It matched [all 107 archived cases](PERFORMANCE.md#native-ratio-replay) in finite forecast checks. When exchanging results with the worker, negate the numerator to express the same relation as a zero sum.

The research worker’s [sequence search](RESEARCH_METHODS.md#try-a-factorial-prefix) tries low orders first, then tests $P(n)a_n+Q(n)a_{n+1}=0$ with both polynomial degrees at most three. On 100 shifts from four related families and seven archived cases, this route and direct rational interpolation predicted **all 48 hidden terms in every case**. Full scalar Hankel and rational BM fit every prefix but missed the next term each time. If you already expect a low-degree rational ratio, direct interpolation was the fastest fit in this test.

Forecasts provide finite evidence. For an all-index check, the verifier also receives a generating rule $q(n)a_{n+1}=p(n)a_n$. It checks the coefficient identity $Pq+Qp=0$ and the denominator conditions. The [experiment and proof](../research/recurrence-benchmarks/poly/README.md) cover these families. General higher-order polynomial recurrences remain outside this search.

## Every starting state

For $y_k=cA^k x$, a law for one $x$ can miss behavior visible from another. Consider eight positions numbered 0 through 7. Observe position zero while the contents rotate. Machine A rotates positions 0 and 1 together and the other six separately. Machine B rotates all eight together.

| Initial ones | Machine A, first 10 observations | Machine B, first 10 observations |
|---|---|---|
| All even positions | `1 0 1 0 1 0 1 0 1 0` | `1 0 1 0 1 0 1 0 1 0` |
| Position zero only | `1 0 1 0 1 0 1 0 1 0` | `1 0 0 0 0 0 0 0 1 0` |

The first pair of traces agree forever. Their shortest laws valid for every start have degrees **2 and 8**. In each machine, the rows $c,cA,cA^2,\ldots$ are distinct coordinate rows up to the first repeat, hence linearly independent until then. No shorter relation works for every $x$.

Use `discover(A, c)` and `replay(A, c, taps)` in the [Rust discovery companion](../companions/discovery/rust/src/lib.rs). Discovery finds the first row dependence. Replay checks the identity and independence of the preceding rows.

On [100 pairs of systems](../research/recurrence-benchmarks/universal/README.md), scalar Hankel found the correct minimum law for all 200 observed runs. Only 100 of those laws passed the stronger all-state check. Given the same matrix and output row, direct discovery and a Hankel solver that generated a revealing trace both verified **200/200**. The original two runs gave a ratio of about **2.2×** in favor of direct discovery by aggregate time. In the December rerun direct discovery again had the lower median time on every model in both passes. The test deliberately chose systems where one revealing starting state sufficed.

## Seven numbers, two next values

What follows $2,6,19,45,110,282,730$? Both of these minimum order-four integer laws reproduce all seven terms for their respective continuations.

| Coefficients in ascending shift order | Next value |
|---|---:|
| `[-4, -2, 0, -2, 1]` | 1,860 |
| `[35, -3, 27, -15, 1]` | 2,091 |

These seven terms give three equations for four unknown coefficients in a monic order-four law. A related source model suggests that only powers 0, 1, 3 and 4 can occur. That leaves three unknowns and selects **1,860**. The target graph model independently verifies this answer.

Call `conjecture_on_support` with the observed prefix and those powers, then `verify_minimal` on the target model. If the check fails, generate additional observations from the model when possible. Without a trusted model or a justified restriction, preserve the ambiguity.

Each of the [250 compatible examples](../research/recurrence-benchmarks/short/README.md) had two distinct continuations. A conventional three-equation solver given the same positions matched the Encabulator’s 250 verified answers. On the full 500-case set, transferred positions alone solved only half. Extending the trace from the model on a miss recovered the rest.

## Does a saved law help?

In the [three-term example](../companions/mcp/PLANNER.md), subtract twice the preceding term from each of $5,13$ in the prefix $2,5,13$. The residuals $1,3$ suggest tripling. Combining the two factors gives taps `[6,-5,1]`. Only checking the supplied model establishes validity and minimality for this starting state. Direct fitting under the same prefix rules stays open.

Use `native_plan_recurrence` with `compare=true` to run the direct control on a separate equal budget. Inspect `comparison` and `work`. In the [50-model comparison](../companions/mcp/PLANNER.md#paired-check-on-archived-targets) both routes solved every case. Only two used the transferred support successfully, and source checks cost extra. The [handoff demonstration](END_TO_END.md#move-and-replay-a-recurrence-case) shows how the planner handles a valid law that ceases to be minimal.

For several targets sharing a source, [batch the planner](../companions/mcp/PLANNER.md). On the 50-model panel, source admission fell from 50 checks to one and all 50 final target checks remained. Including independent replay, transfer-first time fell from 2.998 to 2.650 s. Direct fitting took 2.634 s.

## Other objectives and limits

- **Fewest nonzero coefficients.** For $1,-1,0$ repeating, the shortest law has taps `[1, 1, 1]`. The longer law `[-1, 0, 0, 1]` has only two terms. Given powers 0 and 3, the support fitter finds it. Both pass `verify`. Only the shorter one passes `verify_minimal`. For a bounded search by term count, use [`law_min_support`](../companions/discovery/LAWS-AND-OBSERVATIONS.md).
- **Corrupted observations.** Change the first of 32 ones to a two. An exact law still fits. The original model rejects it and a different model accepts it. The [two controls](../research/recurrence-benchmarks/controls/README.md) demonstrate validation against given data and models. They provide no automatic error location or repair.
- **Multiple indices or noisy signals.** The [multivariate profile](../profiles/multivariate/README.md) performs polynomial operations. General multivariate recurrence discovery is outside this comparison. Specialized [multi-Hankel algorithms](https://arxiv.org/abs/2107.02582) and [structured recovery for noisy or corrupted spectrally sparse data](https://arxiv.org/abs/1304.8126) have different assumptions. Neither was benchmarked here.
