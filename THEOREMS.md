# Mathematical results and proof registry

This registry covers mathematics extracted from the research programme and results developed through subsequent discovery studies. Start with [spectral research](#spectral-research) for the analytical machinery, [Rule 14 stability](#rule-14-stability) for a quantitative theorem, or [single-period sampling](#single-period-sampling) for a finite test implying exact conservation at every ring length. The [hidden-rank lineage case study](docs/SPECTRAL_LINEAGE_CASE_STUDY.md) follows one source theorem all the way to an executable decision and a checked certificate.

| Research question | Records |
| --- | --- |
| What changed after the alpha.6 experiments? | [Research kits](#research-kits) · [Reproduce the studies](research/kits/README.md) |
| Which alpha.6 claims have a formal proof, and which are experimental? | [Filters, ordered sums and recurrence search](#filters-ordered-sums-and-recurrence-search) |
| What does the spectral research establish? | [Countable-divisor estimates and finite checks](#spectral-research) · [Research contributions](NOVELTY.md) |
| What did the rule search find? | [Cellular dynamics](#cellular-dynamics) · [Exact constants and cutoffs](#exact-constants-and-cutoffs) |
| What did the engine prove from supplied models? | [71 blinded problems](#generated-laws-and-model-proofs) · [24 generated Lean proofs](#integer-trajectories) |
| How small can a representation be? | [Observable discovery](#discovering-smaller-representations) |
| Can a proof help solve the next problem? | [Transfer and its limits](#reusing-a-learned-method) · [Rust replay](#replay-in-rust) |
| Which extracted operations can I check? | [Source-to-operation map](docs/RESEARCH_EXTRACTION_MAP.md) · [Earlier proof registries](#earlier-proof-registries) · [Current capabilities](CAPABILITIES.md) |

The [original studies](research/README.md) and their Rust replay were integrated through [PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25). The [alpha.6 API reference](docs/API.md#native-research-apis-in-alpha6) covers the four Rust libraries used for these methods. The experiments and formal proofs remain in the checkout. Follow each record for its hypotheses, provenance and replay procedure. When citing a result, keep the commit from `git rev-parse HEAD` with the evidence.

**Evidence levels.** A Lean check covers the named declaration under its explicit hypotheses. A written proof presents the argument for mathematical review. An exact computation checks its specified inputs or certificate. Experiments measure a method on a particular set of tasks. Passing any of these checks leaves historical priority and external peer review separate questions.

## Research kits

The [six follow-ups](research/kits/README.md) have written arguments, runnable examples and finite checks. The statements below refer to the definitions in each study. They extend the earlier experimental record without changing its scores.

| Statement | Evidence and scope |
| --- | --- |
| [Next integer](research/kits/archive/README.md#next-value-theorem) | Given $d+k$ observations with $0\le k<d$ and one minimum-order $d$ monic integer recurrence from time zero, possible next values form a progression with at most one point removed. The step is the ratio of successive determinantal divisors. Of 250 earlier cases, 168 allow every integer and 82 allow a proper progression. |
| [Row intersections](research/kits/overlap/README.md) | For single-seed Rule 90 on the infinite line, pairwise nonempty intersection of a finite nonempty family implies common intersection. Its size is two raised to the popcount of the bitwise AND of the times. The proof encodes rows as binary subcubes. |
| [Multiplier spectrum](research/kits/overlap/README.md#a-family-with-arbitrarily-many-missing-initial-powers) | Among odd positive multipliers, only Mersenne numbers give all-or-nothing overlap for every positive time. All others realize every sufficiently small reciprocal power of two. For $m=1+2^r+\cdots+2^{r(L-1)}$ with $r,L\ge2$, the attainable exponents are exactly zero and all integers at least $L-1$. The [general question](research/kits/overlap/README.md#an-open-question) remains open. |
| [Weighted Stern moments](research/kits/overlap/stern.md) | The series counting intersecting ordered tuples of rows by common size follows from the marked-site series by a fractional linear transform. The order-$n$ leading Hankel determinant scales by $(z/2)^{n-1}$ for $n\ge1$. |
| [Stacks of cycles](research/kits/graphs/README.md) | Over all alphabets of circulant seams the sharp layer cutoffs for signed count 1 are 2, 4 and 10 at widths 5, 7 and 11. The computer-assisted proof checks closure for every maximal valid alphabet and exhibits failures for every minimal obstruction. |
| [Rank with a positive tail](research/kits/spectral/README.md) | A least concave majorant yields the least possible convex spectral cost under the stated trace, rank and tail constraints. The four-dimensional example allows rank at most one exactly when the tail cap reaches $6-4\sqrt{2}$ or higher. |
| [Finite stability](research/kits/finite/README.md) | An independently checked certificate gives $22/3$ for Rule 35 at width four with anchored error and defect tested through length 144. The corrected search reproduces all 14 original optima. |
| [All-length stability](research/kits/stability/README.md) | A density comparison and Rule 43 have direct proofs. For critical lengths through $L\ge4$, the width-two anchored Rule 43 constant is $4j/(2j-1)$ with $j=\lfloor L/4\rfloor$. The all-length value is 2. Exact certificates and reflection establish 146 finite constants over the specified rule, width and error combinations. |

## Filters, ordered sums and recurrence search

The [candidate methods](docs/RESEARCH_METHODS.md) combine formal results about mathematical objects with executable tests on concrete inputs. A theorem about a typed checker leaves the correspondence to a wire decoder and implementation as a separate obligation.

| Claim | Evidence and scope |
| --- | --- |
| A normalized polynomial minimizes the finite hinge objective | [Flat cancellation](verification/formal/README.md#flat-filter-certificates) gives a lower bound for every normalized real coefficient vector at each allowed sign. [Contacts and Toeplitz factors](verification/formal/README.md#contact-toeplitz-and-interval-filter-certificates) handle nonflat moments for competitors whose real part is nonnegative on the circle. An optimum also requires an attaining feasible polynomial. |
| A rational interval contains the optimum | The [interval checker](verification/formal/README.md#contact-toeplitz-and-interval-filter-certificates) combines a feasible upper witness with lower bounds for every allowed sign. Of the [63 arithmetic tests](docs/RESEARCH_METHODS.md#try-both-signs), 39 had optimum proofs and one had equal endpoints. The other 23 exact values remain open. No uniform bound in the arithmetic height follows. |
| An ordered sum can be computed without commuting the operators | [Six Lean theorems](companions/discovery/strategy/slot-sum-lean/README.md) cover additive slot actions, finite-state weighting and prefix/suffix splitting for linear actions. The [million-word runs](docs/RESEARCH_METHODS.md#replay-a-million-ordered-words) exercise these identities on specified inputs. |
| The data available to a solver can limit what it infers | The [paired models](research/recurrence-benchmarks/universal/README.md) have identical scalar traces for one start but different minimum laws over all starts. The [ratio examples](research/recurrence-benchmarks/poly/README.md) rule out every fixed constant order for the listed families. Both are written arguments with separate exact tests. |

For a specific law, distinguish a [checked orbit](#replay-in-rust) from a result for [every initial state](#integer-trajectories). The [solver comparisons](docs/RECURRENCE_SOLVERS.md) measure discovery, prediction and replay separately from the original study scores.

<a id="spectral-estimates"></a>

## Spectral research

The [Zeta-23 case study](docs/ZETA23_CASE_STUDY.md) and later AI-assisted studies develop spectral tools for controlling structured operators and coefficient families. They include an analytic estimate for a countable divisor, alongside finite certificates and local formal checks. The independent spectral route still lacks an upper bound valid along an unbounded sequence; the finite certificates below do not establish that missing step.

- **Finite inequalities · [PR #20](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/20).** The maximum of 2,048 row ratios is below 22.351106. The Encabulator certified 86 blocks and two further cost estimates. Run `python3 -B verification/replay_zeta23.py` with Python 3.12 and Node.js 22 for 264 successful replays and 264 changed-goal rejections in three configurations. The [reported spectral ranges](docs/ZETA23_CASE_STUDY.md#what-the-spectral-argument-adds), including unrestricted Fourier cutoff for $0<L\le5.87$, depend on additional paper arguments.
- **Weighted difference Gram determinant · #23.** For the specified divisor at fixed rank $k$, the [written proof](research/theorems/spectral/README.md) gives $\lvert T-Z\rvert\le C_k\eta_k^L Z$ with $0<\eta_k<1$, uniformly for $n\ge1$, $m\ge0$, $L\ge k-1$. This controls the diagonal approximation even when leading magnitudes tie. The constants depend on the actual divisor, and no effective divisor-independent onset is asserted. The result is a research theorem on paper, not an integrated Rust operation. [Lean](research/theorems/spectral/Gap.lean) checks two local identities. The [claim register](research/theorems/spectral/claims.json) distinguishes the analytic arguments, conditional finite band and open upper bound. The kernel has precedents and priority for the uniform estimate remains open. Run `python3 -IB run.py` and `lean -j1 Gap.lean` in `research/theorems/spectral` with Lean 4.37.1 including Std.
- **Filtered displacement · #24.** Under the stated finite-height and polynomial hypotheses, a strided coefficient block bounds the maximum logarithmic radius from both sides. All 62 development laws passed the filter test. The identity minimizes the filter penalty in this estimate. [Arguments S0–S8](research/accumulation/spectral/README.md) and [claim dependencies](research/accumulation/spectral/claims.json) explain the inherited inputs and the open step. Run `python3 -IB check.py` in `research/accumulation/spectral` for the finite checks. The analytic result is on paper.

## Rule 14 stability

**Question.** If one update barely changes a quantity on rings at two chosen lengths, how far can that quantity be from a conservation law on an arbitrary ring?

Let $x$ be a nonempty cyclic binary word of length $n$. Count cyclic occurrences of `10` as $S(x)$. A word is **critical** when $4S(x)=n$, equivalently half its adjacent pairs differ. Let $h(x)$ be the mean of a real function over all cyclic windows of width $r\ge 2$, counting every start even for $n<r$. Rule 14 updates every site simultaneously by $(Bx)_i=(1-x_{i-1})\max(x_i,x_{i+1})$.

Set $a=h(0)$ and $b=h(01)$. Suppose the one-step change in $h$ is at most $\delta$ in absolute value on every critical word of the indicated lengths. The upper bounds below hold on **every** ring and control the error

$$
E(x)=\left|h(x)-a-2(b-a)\frac{S(x)}{n}\right|.
$$

In particular, zero defect on the test words determines the mean everywhere from just two reference values. The theorem concerns cyclic means. Different local functions can give the same mean.

| Result | Test lengths and conclusion | Proof and formal status |
| --- | --- | --- |
| Original estimate · #23 | Test through $36r$. Then $E(x)\le 1950r\delta$. | [Original argument](research/theorems/stability/THEOREM.md) · [Lean `original`](research/accumulation/lean/Improved.lean#L53) via a different proof in #24 |
| Two-length improvement · #24 | Put $p=r-1$ and $m=\lceil 17r/4\rceil$. Test just $4\lceil 3p/2\rceil$ and $4\lceil(3p+m)/2\rceil$. Then $E(x)\le (985/17)r\delta$. | [Lean `stability_opt`](research/accumulation/lean/Optimize.lean#L51) · [Cost derivation](research/accumulation/lean/README.md#how-the-proof-works). Optimality of the coefficient is open. |
| Necessary growth · #23–24 | Even the best affine approximation in $S/n$ requires a worst-case multiplier of at least $\lfloor(r+1)/2\rfloor/8$ on $\delta$. No width-independent bound works. | [Lean `width_lower`](research/accumulation/lean/Obstruction.lean#L125). [C1](research/accumulation/ca/THEOREMS.md) gives a stronger written lower bound of $\lfloor(r-1)/2\rfloor/2$ for $r\ge3$. |
| Shorter tests · #24 | The single length $8p$ gives $128p\delta$. Two-length alternatives give $100r\delta$ or $58r\delta$ with different cutoffs. | Lean [`one_length` and `stability58`](research/accumulation/lean/Variants.lean) · [`stability100`](research/accumulation/lean/Improved.lean#L43) |
| Relaxation criterion · #24 | Suppose the map preserves each critical sector and every word in it reaches a common observable value within $\tau n$ steps. Testing through $14r-4$ gives $116\tau r\delta$, or through $8r-4$ gives $200\tau r\delta$. | [Written proof C1](research/accumulation/ca/THEOREMS.md). Lean [`local_global`](research/accumulation/lean/Bounds.lean#L42) starts from two sector diameter bounds. |

**Origin and prior art.** The [PR #23 search](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/23) selected Rules 12 and 14 and recovered a known run count. AI-assisted analysis developed the stability argument. [PR #24](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/24) used separated insertions to improve it. The [literature notes](research/accumulation/PRIOR-ART.md) distinguish known conservation and traffic identities from the proposed quantitative estimates and sampling criterion. Priority for these extensions remains open.

**Replay.** From the repository root with Python 3.12 and Lean 4.37.1 on `PATH`, run the following command. The [formalization guide](research/accumulation/lean/README.md) explains the sum form over ordered rings and conversion to real means. Compare against the [recorded axiom audit](research/accumulation/lean/checked.log). Expect 11 modules and 13 audited declarations.

```sh
python3 -IB research/accumulation/lean/replay.py
```

## Single-period sampling

The [PR #24 proofs](research/accumulation/ca/THEOREMS.md) arose from asking which parts of the Rule 14 argument survive without its specific dynamics. Both are **written proofs**. The Lean result `one_length` concerns a different, quantitative Rule 14 estimate.

| Result | Statement and significance | Argument |
| --- | --- | --- |
| C2 · Sampling | Fix a real observable of width $R\ge2$ and an even transition count $R\le T\le N-R$. Its mean is constant on all length-$N$ words with exactly $T$ changed edges if and only if its mean is affine in $S/n$ on all cycles. For $T=N/2$ and $N$ divisible by four, this implication holds for **every** such observable exactly when $N\ge2R$. | [Proof and sharpness examples](research/accumulation/ca/THEOREMS.md#c2-sharp-finite-single-period-sampling-of-arbitrary-local-observables). Local flips preserve the sector. Interpolation extends their identities to arbitrary contexts. |
| C3 · Conservation | Given any translation-invariant binary cellular automaton of radius $d$ and observable of width $r\ge2$, test zero mean change on **every** critical word at one multiple of four $N\ge2(r+2d)$. That certifies exact conservation at every length. | [Corollary C3](research/accumulation/ca/THEOREMS.md). Apply C2 to the width-$(r+2d)$ defect. A periodic orbit of constant words forces the intercept to vanish. The cutoff is sufficient and can be larger than necessary for a particular rule. |

**Example.** Take width four and radius one. C3 guarantees that testing all critical words of length 12 suffices. For Rule 14 specifically, testing all critical lengths through eight already suffices. [Finite checks](research/accumulation/ca/ONE.md) exercise the sampling proof on small widths. The [priority review](research/accumulation/PRIOR-ART.md) leaves the sharp single-period statement open for specialist comparison.

## Exact constants and cutoffs

[PR #24](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/24) also used rank calculations and exact linear programming to measure what the general estimates leave undecided at small widths. The [derivation and tables](research/accumulation/ca/README.md) give the proof for each entry. These are finite certificate results. Historical priority for the constants with this defect definition is unresolved.

- [768 minimum cutoffs](research/accumulation/ca/classes.json) cover every elementary rule at widths two, three and four. A cutoff includes all critical lengths through that value.
- [14 sharp constants](research/accumulation/ca/certificates.json) cover two error definitions across seven rule and width pairs. For Rule 14 at width four, with defect tested through $36r$, the sharp multipliers are **8** for the anchored error and **4** for the best affine fit.

**Replay C2, C3 and the tables.** The first command checks the finite records, including 28 rank comparisons, 21,844 local contexts and 49 transition sectors. The second queries the width-four example. The universal arguments are in the paper.

```sh
(cd research/accumulation/ca && python3 -IB replay.py --check)
(cd research/accumulation/ca && python3 -IB verify.py query 14 4)
```

## Cellular dynamics

The [PR #23 rule search](research/theorems/scale/README.md) identified a useful pair before the general arguments were developed. These results sit outside the blinded score. The [prior-art review](research/theorems/PRIOR-ART.md) treats the run count as known and exact uniqueness as potentially known.

| Result | Statement and significance | Proof and formal status |
| --- | --- | --- |
| Finite conservation laws | For all 256 elementary rules at widths one through three, matching rank and local current witnesses determine the entire conservation space. These 768 kernels answer a different question from the minimum cutoffs above. | [Basis records](research/theorems/scale/evidence/frozen.json) · [Current certificates](research/theorems/scale/evidence/potentials.json) |
| Rules 12 and 14 | Arbitrary mixtures across sites and times preserve $S$ and eliminate cyclic `111` after one update. The two global maps connect each run-count sector in the undirected graph except for the two isolated alternating states on even rings. Every common finite-range additive law has the form $an+bS$. | [Proofs I–IV, maximality and recurrent classes](research/theorems/scale/README.md#post-selection-theorem-and-derivation). [Lean](research/theorems/scale/Ring.lean) checks local balance, exclusion of `111`, conservation and compatibility. The graph classification is on paper. |
| Continuous observables | Exact preservation by Rule 14 on all critical periods forces affine dependence of the cyclic mean on $S/n$, even for continuous observables on the two-sided full shift without a fixed window. | [Written proof](research/theorems/REFEREE.md). This extension still needs all critical periods. |
| Weighted transfer | For the specified hierarchical ensemble the limiting normalized log partition function exists. Level $m$ encloses it in an interval of width $\log(4)/2^m$. | [Transfer proof and exact computations](research/theorems/scale/README.md#hierarchical-transfer). Convergence of derivatives is a separate question. |

**Replay.** Run `python3 -IB research/theorems/scale/replay.py` with Rust 1.100.1, GNU coreutils and Lean 4.37.1 on `PATH`. Check the [Lean record](research/theorems/scale/evidence/lean.txt) if the script reports a skipped compiler.

## Generated laws and model proofs

[PR #23](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/23) gave the recursive Rust search 71 blinded problems. A separate [exact checker](research/theorems/verify.py) accepted **50** proposals against the disclosed models. The 50 comprise 31 sequence laws and 19 differential-equation results. The 24 integer proofs below belong to those 31 and include two repeated supplied claims, the Jordan chain and spin moment. Of the remaining 21 problems, six proposals failed, one matched only a finite prefix and 14 received no proposal. The [outcomes](research/theorems/data/outcomes.csv) and [proof objects](research/theorems/data/registry.json) use the same task IDs. Select the `native` arm to reproduce these counts. The [protocol](research/theorems/PROTOCOL.md) describes the local blinding procedure. The fixtures are now public.

### Integer trajectories

For each of 24 specified integer systems $x(t+1)=Ax(t)$, the generated proof establishes $\sum_{j=0}^r v_j c x(n+j)=0$ for every starting vector and every $n\ge0$. This extends the recurrence beyond the observed prefix under the stated transition equations. The [generator](research/theorems/formalize.py) rewrites each shift using the transition, then closes the integer identity. Each link in the table opens the exact hypotheses, coefficients and proof in [Orbits.lean](research/theorems/formal/Orbits.lean). Each label ends with the first four characters of its task ID. The row numbers follow the [Lean axiom log](research/theorems/formal/checked.txt).

| Log index | Statements and proofs in order |
|---|---|
| 0–3 | [Domino tilings 3765](research/theorems/formal/Orbits.lean#L5) · [Two-state transition 666d](research/theorems/formal/Orbits.lean#L27) · [Two-spin chain 4fda](research/theorems/formal/Orbits.lean#L49) · [Dominant mode bdcc](research/theorems/formal/Orbits.lean#L71) |
| 4–7 | [Quadratic units d33e](research/theorems/formal/Orbits.lean#L93) · [Misidentified spectrum aeb3](research/theorems/formal/Orbits.lean#L115) · [Hyperbolic integer map 5502](research/theorems/formal/Orbits.lean#L138) · [Chebyshev moments 27de](research/theorems/formal/Orbits.lean#L160) |
| 8–11 | [Cycle walks ef36](research/theorems/formal/Orbits.lean#L182) · [Dominant mode cac0](research/theorems/formal/Orbits.lean#L221) · [Triangle walks 3969](research/theorems/formal/Orbits.lean#L243) · [Interacting spins 2d73](research/theorems/formal/Orbits.lean#L266) |
| 12–15 | [Compact finite-rank operator e2f7](research/theorems/formal/Orbits.lean#L300) · [Path spectral moment 1409](research/theorems/formal/Orbits.lean#L329) · [Coin parity 7377](research/theorems/formal/Orbits.lean#L491) · [Dominant mode 8b34](research/theorems/formal/Orbits.lean#L513) |
| 16–19 | [Spin moment 965c](research/theorems/formal/Orbits.lean#L529) · [Two-colour monomers b3b8](research/theorems/formal/Orbits.lean#L550) · [Cubes c7e1](research/theorems/formal/Orbits.lean#L572) · [Jordan chain 0c69](research/theorems/formal/Orbits.lean#L608) |
| 20–23 | [Dense integer action f4d8](research/theorems/formal/Orbits.lean#L644) · [Evaluation on polynomials 3d71](research/theorems/formal/Orbits.lean#L672) · [Hard-core ring 969a](research/theorems/formal/Orbits.lean#L715) · [Dense integer action 905c](research/theorems/formal/Orbits.lean#L737) |

### Other exact results

- **Seven ratio laws.** Polynomial coefficient identities and denominator signs verify each recurrence for every nonnegative index in its model.
- **Nineteen polynomial ODE certificates.** Fifteen first integrals separate specified states by constancy along solutions. Four positive definite quadratic witnesses establish decay. For instance, $x'=-x,\ y'=-3x^3$ preserves $x^3-y$. These checks use exact algebra. The Lean trajectory proofs cover a separate subset of the sequence laws.
- **After disclosure.** The [derivations](research/theorems/METHODS.md) give the nine-site path's minimal recurrence of order nine, laws for staircase and dominant-mode families, and the minimum linear dimension needed to recover a given polynomial from its gradient span. These [follow-ups](research/theorems/EXTENSIONS.md) and [four transfers](research/theorems/data/transfer.json) between models constructed to share an annihilator add no points to the blind score.

**Prior art and replay.** The [review](research/theorems/PRIOR-ART.md) identifies established recurrence and invariant methods. The cases demonstrate automated proof construction within those models. From `research/theorems`, run `python3 -IB replay.py --quick` for the registry and `python3 -IB leancheck.py formal/Orbits.lean` for the 24 declarations. See the [toolchain and full replay](research/theorems/README.md).

## Discovering smaller representations

[PR #22](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/22) supplied the operators and observable while hiding the reduction. These are written arguments with exact computational checks. The [prior-art review](research/autonomous/PRIOR-ART.md) traces the methods to established linear algebra and recurrence theory. No Lean check or priority claim accompanies these entries.

| Result | What follows | Proof and evidence |
| --- | --- | --- |
| Minimum linear state | For rational actions $A_i$ and output $C$, the minimum reusable linear state dimension is the rank of the rows of $CA_w$ over all finite words $w$, including the empty word. | [Closure proof](research/autonomous/ARCHITECTURE.md) and [six polynomial systems](research/autonomous/ode/README.md). All 72 original ranks matched. A [matrix order mismatch](research/autonomous/ORDER.md) limited strict successes to 46 of 61 possible reductions in the original run. |
| Signed cycles and tensor products | One sign flip raised the largest test cycle’s rank from 4 to 268,435,456. For the supplied tensor family the rank counts distinct product eigenvalues, so equal ambient dimensions can hide very different minima. | [Cycle proof](research/autonomous/wide/README.md) and [tensor proof](research/autonomous/implicit/README.md). The tensor input already included its factorization. |
| Sharp truncation error | The normalized chain of $L$ four-cycles with common link weight $\delta\ne0$ has rank $\min(H+1,4L)$ through horizon $H$. Keeping $K$ blocks gives a sharp worst-case error equal to the omitted absolute binomial tail for inputs in $[-1,1]^{4L}$. | [Derivation and 616 checks](research/autonomous/boundary/README.md) |
| Zeta-23 coefficient recurrence | A separate symbolic search recovered a classical two-lag identity for powers of the supplied quadratic. It reproduced 14 successive comparisons from the supplied intervals. | [Differentiation proof and finite replay](research/autonomous/spectral/README.md). The unbounded descent remains open. |

**Replay.** Use the [original structure study replay](research/README.md#replay-the-original-structure-study) to extract the matching alpha.2 dependencies. The quick check skips the large signed cycles and native rebuild. Running the historical launcher directly against the changed alpha.6 dependencies fails the pinned hash check.

## Reusing a learned method

[PR #24](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/24) separates the history of a proposal from the certificate for the resulting law. Its [prior-art assessment](research/accumulation/PRIOR-ART.md) covers library learning, recurrence synthesis, invariant spaces and power sums.

| Result | What follows | Proof and evidence |
| --- | --- | --- |
| One transfer chain, experimental | A degree-12 law supplied a filter at generation 7. The search found a degree-14 law and reused its pattern of nonzero coefficients to solve a new problem at generation 8. Removing either the filter or the learned pattern in the intervention study removed that success. By generation 10 the method arm verified 34/50 against 47/50 conventional and 50/50 each for full Hankel and rational Berlekamp–Massey. | [Intervention protocol](research/accumulation/FOLLOWUP.md), [individual laws](research/accumulation/analysis/registry.json) and [transfer records](research/accumulation/analysis/transfers.csv). Each target needs its own exact proof. These are measurements on one bank. |
| Two minima and small perturbations, written proof | For a closed finite lift, word observables determine the minimum dimension for linear updates and readout. For smooth functions on real space, the gradient span instead determines the minimum linear input measurement with arbitrary decoding. In the rotation and shear example, arbitrarily small nonzero shear forces the full quadratic lift even as fixed-horizon error tends to zero. | [Composition, counterexamples and exact error checks](research/accumulation/rep/README.md) |

**Replay.** With the [study dependencies](research/accumulation/README.md), run `OPENBLAS_NUM_THREADS=1 python3 -IB research/accumulation/reproduce.py` from the repository root. Add `--quick` for the archived recurrence audit only. These entries have no Lean verification.

## Replay in Rust

[PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25) implements a subset of the research methods in three optional Rust libraries. The [worked example](docs/MATHEMATICAL_COMPANIONS.md) connects their different proof obligations.

| Library | What a successful check establishes |
| --- | --- |
| [Discovery](companions/discovery/rust/README.md) | The single-output reduction preserves observations for every initial state and has minimum dimension among linear realizations of that output. |
| [Theorems](companions/theorems/README.md) | A recurrence holds for every shift of the specified orbit. A separate minimality check excludes shorter rational recurrences for that orbit. |
| [Accumulation](companions/accumulation/README.md) | A saved law passes verification against its source on reload. Reusing the law’s filter or pattern on another model still requires a proof for that model. |

**Replay.** Run `python3 -B verification/replay_mathematical_companions.py` with Rust 1.100.1. The [probe](verification/mathematical_consumer.rs) tests the three-system transfer, checks 50 supplied laws and rejects 50 alterations. Those are implementation tests of established methods. Both research scores exclude these replays. See the [score comparison](docs/PERFORMANCE.md#discovery-versus-replay).

## Earlier proof registries

Use these detailed indexes for the mathematical work that preceded the discovery experiments. The 202 [core contract bindings](docs/RESEARCH_EXTRACTION_MAP.md#from-source-to-replay) include 63 inherited contracts. Each binding links an operation to its sources.

| Question | Statements, provenance and replay |
| --- | --- |
| Which mathematical result justifies a finite operation? | [Theorem map](verification/theorem_map.json) · [Inherited operations](docs/MATHEMATICAL_FOUNDATIONS.md#operation-by-operation-index) · [Source attribution](docs/PROVENANCE.md) |
| What did a Lean check cover? | [Lean evidence registry](docs/LEAN_CHECKS.md) · [Portable checker soundness](verification/formal/README.md). Run `python3 -B verification/lean_registry.py` to audit the recorded links. Follow the individual proof guides for fresh compilation. |
| How do I reproduce a reduction, rank decision or analytic bound? | [Worked replays](docs/RESEARCH_EXTRACTION_MAP.md#reproduce-a-quotient-two-rank-decisions-and-a-graph) · [Linear discovery](companions/discovery/formal/README.md) · [Structural reductions](companions/discovery/strategy/formal/README.md) · [Analytic lemmas](companions/discovery/analysis/formal/README.md) · [Rank optimality](companions/discovery/analysis/optimality-lean/README.md) |

Return to the [project README](README.md) or the [documentation guide](docs/README.md).
