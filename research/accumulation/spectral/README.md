# Can a learned recurrence safely filter the independent zeta test?

**The cofinal upper remains open.** We transferred all 62 C-arm development laws as shift operators without losing any hypothetical exponential growth. A filtered block yields a quantitative interval for the largest disk displacement with explicit constants, no site-separation parameter and arbitrary positive integer stride. The identity has at least as good a worst-case slack in this bound.

The infinite statements below are analytic deductions on paper. The program checks polynomial admissibility, conditional real intervals and finite controls. This is an AI-assisted secondary study with a supplied objective, outside training, scoring and Lean. We make no claim of priority.

## S0 · The target

On 13 December 2026 the newest PR returned for HMarcusWH/zeta-23-lean was [340](https://github.com/HMarcusWH/zeta-23-lean/pull/340), pinned at 22f55b2e145b5b2c665d023a842163ef700ed67e. [Filter §§1–2](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/descent/filter/Filter.md) leaves the independent upper unresolved. Write S for forward shift, Q(X)=(1−X)(1+iX)/4 and

    h_j = [z^j] (ξ′/ξ)(3/2 + 2z/(1−z)),   D_m = (Q(S)^m h)_{m²}.

The missing proof requires that every M admit an integer m≥max(1,M) with |D_{m+1}|²≤|D_m|². [Slopes](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/descent/filter/Slopes.md) explains the obstacle to increasing the starting index relative to the filter degree. [Leakage §7](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/transfer/Leakage.md) gives an alternative cofinal determinant sign using prefix data. The [PR 23 study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/3c53aa8b00fedb181f2c28019dc539657cef31a7/research/theorems/spectral/README.md) uses weighted differences to separate fixed leading sets. Its constants depend on the actual divisor. Here we change the measurement to filtered coefficients on an arithmetic progression. We do not assume the PR 23 Gram estimate.

Use Filter (3)–(4). For each distinct nontrivial zero ρ put p=ρ−1/2=x+iγ, b_p its multiplicity, λ=(p+1)/(p−1), w=2/(1−p²). For all j≥1,

    h_j = Σ_p b_p w_p λ_p^j,     Σ_p b_p |w_p| < 0.22,     Σ_p b_p/γ² < 0.11.
    |γ|>4,   |x|<1/2,   log |λ| ≤ 1/γ²,   |λ−1|, |1/λ−1| ≤ 2/|γ|.

These are inherited analytic inputs. Put α=max log|λ| and R=exp(α). Under RH every radius is one. Otherwise reflection gives a radius above one, and convergence to one at high ordinates gives a maximum. Thus α≥0 and α=0 is equivalent to RH. PR 340 derives its cofinal Filter criterion by selecting the largest |Q| on the outer radius, unique by strict angle ordering.

## S1 · Transfer a recurrence

Let P be a nonzero real polynomial of degree s. We assume no recurrence for h. Put P(X)=(X−1)^q U(X), μ=|U(1)|>0, and

    W = Σ_{i≥1} i |u_i| 2^{i−1},      A = Σ_i |p_i| (3/2)^i,     B=0.22 A²

where u_i and p_i are coefficients of U and P. Use the published [Platt–Trudgian theorem](https://arxiv.org/abs/2004.09765) up to H=3·10¹². Require

    q+1 + 4 W/μ ≤ H/4.                                                 (1)

For j>s set y_j=(P(S)P(1/S)h)_j. Only positive indices occur. The weights become a_p=w_p P(λ_p)P(1/λ_p) with the same multiplicities and Σ b_p |a_p| ≤ B by absolute convergence. At line sites a_p=w_p|P(λ_p)|²≥0. At any off-line site |γ|>H and

    Re a_p ≥ 2^{q−1} μ² |w_p|^{q+1} ≥ 2^{q−1} μ² (1+γ²)^{−q−1}.           (2)

**Proof.** The identity (λ−1)(1/λ−1)=2w gives a_p=2^q w^{q+1}U(λ)U(1/λ). Since Re w>0 and |Im w|/Re w ≤ 1/|γ|, the unit phase of w differs from one by at most 1/|γ|. On the segments from 1 to λ or 1/λ, the derivative of U has magnitude at most W. Hence each U factor divided by U(1) differs from one by at most 2W/(μ|γ|). The sum of errors from the q+1 phases and two U factors is at most 1/4. By expansion, the product differs from one by at most exp(1/4)−1 ≤ 1/3. The second bound uses |1−p²|≤1+|p|²≤2(1+γ²). This argument needs only |γ|>4 for the identity filter.

An ungated polynomial can erase a quartet. At p=1/4+iT the polynomial with coefficients [16T²+25,−2(16T²−15),16T²+9] vanishes at the two exterior sites. Its bilateral product kills the reciprocal partners. The checker verifies this at T=5 and T=H+5. The latter violates (1). These are synthetic sites.

## S2 · Count the relevant subsystem

For any real T≥8 the number of distinct right sites with |γ|≤T is at most

    K = min( floor(0.055 T²), ceil(2 T log₂ T) ).

The first bound follows from Σ b/γ² and reflection. For the other evaluate the centered logarithmic derivative at σ=T+1/2. Pair p with −p to cancel regularizers. The real part gives Σ b (T−x)/((T−x)²+γ²). Each term of height at most T contributes at least 1/(3T), by checking the endpoints of y/(y²+T²) on [T−1/2,T+1/2]. On the real axis

    ξ′/ξ(σ) = 1/σ+1/(σ−1)−(log π)/2 + ψ(σ/2)/2 + ζ′/ζ(σ) < (log T)/2.

Indeed ζ′/ζ<0, the first three terms have negative sum and ψ(u)<log u by Jensen's inequality for a Gamma(u,1) variable, differentiating the gamma integral. Thus even counting both sides and all multiplicities the total is below (3/2)T log T. Unspecified logarithms are natural.

## S3 · Classical cancellation control

Suppose k≤K sites z_i have |z_i|≤1 with at least one of modulus one. If their weights A_i have real parts at least c>0, then for any n≥1,

    max_{0≤j<K} | Σ_i A_i z_i^{n+j} | ≥ c / M,       M = [24(1+n/K)]^K.    (3)

Merge equal sites. This is [Turán's second main theorem, Appendix K, Theorem K.3](https://personal.science.psu.edu/rcv4/Vol3/Vol3.pdf#page=358) with start n−1 since each nonempty leading weight sum has modulus at least c and k log(24(1+n/k)) increases.

For completeness choose b on [a,1], a=(n−1)/(n−1+k), with ∏|b−|z_i|| ≥ 2((1−a)/4)^k. This follows by scaling the monic Chebyshev polynomial and comparing signs at its k+1 extrema. Since one modulus is one, b<1. When n=1 choose a positive b with half this lower bound by continuity. Then b^{1−n}≤exp(k).

Interpolate z_i^{−n} on the nonempty exterior |z_i|>b, and zero on the interior. In Newton's formula put Q_l equal to the product of (z−z_i) over the first l sites. The coefficient multiplying Q_{l−1} is −1/(2πi) times the integral of u^(−n)/Q_l(u) on |u|=b. Indeed moving the contour to infinity gives precisely the divided-difference sum over exterior sites, since the outer integral tends to zero. On the circle |Q_l(u)| is at least the product of all k radial distances because each omitted radial distance is ≤1. Thus each coefficient has magnitude at most exp(k)[4/(1−a)]^k. Since the coefficient 1-norm of Q_{l−1} is at most 2^{l−1}, the whole interpolant F has norm at most [8e(1+(n−1)/k)]^k≤M. The sum Σ A_i z_i^n F(z_i) has real part at least c, which proves (3). The projector is an existence argument. Applying the bound needs no site oracle.


Power-sum detection of zeros has substantial precedent. For example [Zaman, §§1–3](https://arxiv.org/pdf/1508.00287) uses a modified Turán inequality and explicit zero-sum estimates to quantify zero repulsion for Dedekind zeta functions. The present weighted Cayley sums and two-sided displacement estimate have different hypotheses. Prior-art review here is selective.

## S4 · Effective bound from a strided block

Fix (1), T≥8, positive integers d,n with dn>s. For j=0,…,K−1 set r_j=d(n+j) and let

    β = max( {0} ∪ {log(|y_{r_j}|/B)/r_j : y_{r_j}≠0} ),
    c = 2^{q−1} μ² / (1+T²)^{q+1}.

Then

    β ≤ α ≤ max(β, 1/T²) + log(2 B M / c)/(dn).                            (4)

**Proof.** The absolute bound |y_r|≤B exp(αr) gives the lower bound. For the upper bound assume α>1/T², since the other case is immediate (2B/c≥1 by S6 below). Retain only sites with log|λ|>1/T². This leaves at least one maximizer. By S0 and S2 these are right sites of height below T and their count is ≤K. Use (3) with z=(λ/R)^d and weight b_p a_p whose real part is ≥c by (2). Exact aliases after powering can be merged because these real parts add. Thus at some block index the retained sum normalized by R^{r_j} has magnitude ≥c/M. The omitted sum after normalization has magnitude ≤B exp(−dn(α−1/T²)). The normalized full sum has magnitude ≤B exp(−dn(α−β)). By the triangle inequality

    c/M ≤ 2B exp(−dn(α−max(β,1/T²))).

This proves (4). For rigorous interval data use lower endpoint magnitudes for a lower estimate of β and upper magnitudes for the upper estimate. For an interval straddling zero the lower magnitude is zero. Comparisons at a given radius can be made by powering rational bounds without computing logarithms. The proof gives no cheap way of generating distant h coefficients.

## S5 · A uniform cofinal test

Suppose T→∞ and K log(24(1+n/K)) = o(dn). Subject to (1) and dn>s, one may choose a different polynomial on each block, even after inspecting the data. Formula (4) still gives β→α uniformly. Indeed

    A/μ ≤ (5/2)^q (1+(5/2) W/μ) ≤ (5/2)^q (1+5H/32).

Use |u₀|≤μ+Σ_{i≥1}|u_i| and 1+(3/2)^i ≤ (5/2)i 2^{i−1} for i≥1. By (1), q≤H/4. Thus log(2B/c)=O_H(1+log T), absorbed in the stated hypothesis. In particular the existence of such blocks with β→0 is equivalent to RH. Even the stronger requirement |y_{r_j}|≤B on such blocks is equivalent, since RH gives that bound everywhere. The same filter must apply to all positions of one block.

Examples give explicit asymptotic tradeoffs. With d=1 choose T∼(n/log² n)^{1/3}. Then K is of order n^{1/3} log^{1/3} n and the error bound is O_H(n^{−2/3} log^{4/3} n). With n=1 and d→∞ choose T∼(d/log d)^{1/3} to get O_H(d^{−2/3} log^{2/3} d). These are analytic estimates. A long stride reduces the number of samples for a given starting index while raising the last index. Neither tradeoff bounds the cost of coefficient generation.

## S5b · Bridge to the original descent

Any U≥α, including the upper endpoint in (4) or U=H⁻² from a single verified height H>4, supplies two explicit tests. At a right site,

    2x ≤ (1+x²+γ²) tanh U ≤ (5/4+γ²) tanh U

by the formula for |λ|. This excludes horizontal excursions larger than half the last quantity, without proving x=0.

For PR 340's original D, one has |Q(λ)|≤(1/2)(5/2)/4=5/16 by S0. Set L=log(16/5). For every N≥1,

    |D_N| ≤ 0.22 exp(U N² − L N).

Consequently whenever M<N, either there is a descent in [M,N) or every |D_j| for M≤j<N lies strictly below this bound. Indeed failure of all those descents gives strict increase. For 0<U<L/2 choose N nearest L/(2U). If M<N, any one independently certified |D_j|≥0.22 exp(−L²/(4U)+U/4) with M≤j<N forces a descent in that finite window by completing the square. With a single fixed H, this gives a finite disjunction however large H is. It does not justify iterating past N. Our elementary 5/16 bound could be replaced by the sharper 1/4 from PR 340 Filter (4). In fact Filter (2) already proves a stronger finite result, strict fourfold contraction for every integer 1≤m<25H² at the published H. S5b supplies a link for arbitrary improved U and does not advance that finite range. In contrast, upper bounds U→0 suffice for the full descent claim even with no lower certificates. An eventually strictly increasing sequence of nonnegative values would have a positive fixed term that eventually exceeds the shrinking upper bound along those N. This is also immediate from U=0, which gives exponential decay. Finding the vanishing upper bounds remains the hard implication.

## S6 · What was gained?

In this normalization, the identity minimizes the filter-dependent part of the upper slack. Indeed μ is the magnitude of the coefficient of t^q in P(1+t), so μ≤2^q A by evaluation of the absolute expansion at t=1/2. Therefore

    B/c ≥ 0.44(1+T²) ((1+T²)/8)^q ≥ 0.44(1+T²),

the last expression being the identity value. The β term can vary. No ordering of the final upper endpoints is implied. Also |y_j|/B≤max_{|i|≤s}|h_{j+i}|/0.22 by absolute summation. A small filtered value can be an effect of normalization or cancellation. There is no evidence of a stronger independent upper from the learned laws. The transferable result is a safe test for using them and a precise obstruction to strict improvement in its worst-case penalty.

## S7 · Finite evidence and replay

From this directory run

    sha256sum -c LOCK.sha256
    python3 -IB check.py
    python3 -IB run.py /path/to/accumulate stage

The checker needs only Python 3.10+ with its standard library and the files here. Native reconstruction needs the sibling run/original/G10.json and run/original/certificates.json.gz. The frozen protocol predates measurements. The PR 23 intervals are accepted as inputs. Their construction and all infinite arguments lie outside this checker.

* The 62 C-arm development laws first admitted over ten generations numbered 6, 6, 6, 7, 7, 6, 5, 6, 7 and 6. Together with two controls they all passed (1). The maximum left side was 26,191,169. The largest q was eight. No claim that h satisfies these recurrences was used.
* The adapter formed a bilateral polynomial of width 1–33 and split coefficients by sign. Four native integer shift applications per program suffice for both endpoints. All 15,340 enclosures agreed with exact interval arithmetic. The largest normalized magnitude bound was about 0.41407 for the identity. The available h₁,…,h₂₅₅ cannot supply a block for T>H. No height of verified zeros has been extended.
* Removing all learned laws leaves the identity block theorem and both S5 conclusions intact. The control execution is the finite counterpart of this ablation. No autonomous proof discovery or gain against the control was established. The native calls reported 646,392 operations. Median compilation was 61,616 ns per program, median native round trip 3,497,791.5 ns and median reference computation 889,976 ns. Round trips include decimal serialization and communication. This comparison cannot isolate arithmetic speed. With N input coefficients and degree s, formation and application take O((s+1)²+N(s+1)) scalar operations and linear working storage in N+s excluding the transcript. For L-bit inputs and t-bit coefficients of P the accumulator needs O(L+2t+log(s+1)) bits. These are bounds on the finite transform only.
* The power-sum controls use six rational complex spectra, four starting exponents and four strides. Of 96 blocks, 90 reached the threshold at offset zero, four at one and two at three. The first sum vanished in six. This exercises destructive interference and the need for a block. The checker also exercises 64 finite positive-weight cases on (3±4i)/5 and rejects 128 edited certificates. Finite regressions cannot certify the analytic theorem.

## S8 · Remaining obligation

A proof needs an upper such as β→0 on sufficiently late blocks derived independently of zero locations, or the original PR 340 cofinal descent. Neither the Turán lower bound nor admissibility supplies it. The argument uses conventional power sums, reflection and elementary estimates. PR 340's complex one-sided Q(S)^m with a degree varying by sample is outside (1)–(4). This transfer is a parallel criterion. It does not verify that sign, establish mathematical novelty, or provide a proof assistant certificate.

