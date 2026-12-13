# A finite critical test for approximate conservation under elementary rule 14

**Provenance.** This candidate arose after the bounded rule search, the mixed-rule proof and a separate review of the scalar rule. The AI research team chose the padding and proof. The native program identified the run count and selected the rule pair. It did not invent the stability theorem. The result below is a paper proof, with an independent second reading and finite, replayable tests. Historical priority and independent expert review are outstanding.

## Statement

Use cyclic binary words of positive length n, subscripts taken modulo n. B acts simultaneously by
`(Bx)_i = (1−x_{i−1}) max(x_i,x_{i+1})`.
Write S(x) for the number of cyclic occurrences of 10. Fix any integer r≥2. For an arbitrary real function f on r-bit blocks let H(x) be the sum of f on all n consecutive cyclic windows, counting each starting position once even for n<r. Let h(x)=H(x)/n, a=h(0), b=h(01) and c=h(0011). Define

    δ_r(f) = max |h(Bz) − h(z)| over 1 ≤ |z| ≤ 36r with 4 S(z) = |z|.

**Theorem.** Simultaneously for all cyclic words x,

    |h(x) − a − 2(b−a) S(x)/n| ≤ 1950 r δ_r(f).

Thus exact one-step preservation on only this finite critical set forces global exact conservation and determines every periodic sum. The order in r is necessary even when the affine approximation is optimized. If C_r is the least constant such that the supremum distance over all words from h to the best affine function of S/n is at most C_r δ_r(f), then

    floor((r+1)/2) / 8 ≤ C_r ≤ 1950 r.

There is no claim that the numerical constant or test length is optimal. This is a statement about cyclic sums. Local densities differing by telescoping currents can be very different pointwise. A width-one function may be padded to width two.

## Proof

**1. Critical relaxation.** Write y=Bx. For all adjacent sites, y_i(1−y_{i+1})=(1−x_{i−1})x_i. If x_i=1 this follows by direct substitution. If x_i=0 and y_i=1, then x_{i+1}=1, hence y_{i+1}=1. Summing gives S(y)=S(x) since 01 and 10 have equal cyclic counts. No output contains 111. Indeed y_i,y_{i+1},y_{i+2} all equal to one would force x_{i−1},x_i,x_{i+1} to vanish, contradicting y_i=1.

Code adjacent equality by D_i(x)=1 if x_{i−1}=x_i and zero otherwise. On a 111-free word,
D(Bx)=T(Dx), where T is parallel rightward traffic, moving each one right if the neighboring site is zero. At a window abcd compare the equality of the two gate outputs with the traffic update T(l,c,r)=l(1−c)+cr on the three equality bits. The difference is bc(a−d), zero unless the input contains 111. This is a four-bit truth-table identity. See Local.lean for the conditional equality and Fukś–Haroutunian for the established coding.

On a critical N-word, D contains q=N/2 ones and q zeros since there are 2S changes. Label the ones cyclically and let g_i count the zeros ahead of particle i before the next particle. The parallel update gives

    g_i' − 1 = max(g_i−1,0) − 1[g_{i+1}=0].

Each unit deficit moves one position backward and disappears when it hits a stationary surplus. No surplus can grow. If a deficit survives q−1 updates then at the final time a surplus must remain by zero total. That site had a surplus throughout. Tracing the surviving deficit visits all q positions, a contradiction. Thus after at most q−1 traffic updates all gaps equal one. Alternating equality bits lift only to rotations of repeated 0011. Including the initial clearing step, the time is at most N/2. Along this orbit all words remain critical. Hence for critical N≤36r,

    |H(z) − N c| ≤ (N²/2) δ_r(f).                                      (1)

**2. Cancel the interfaces.** For a word x of length r≤n≤3r put k=S(x), N=4(n+k)≤6n. Rotate x to start with zero if possible. For m=1,2 concatenate

    W_m = x^m  0^{m(n+4k)}  (01)^{mn}.

These words have length mN≤36r and S=m(n+k). When x starts with zero all three blocks start with zero so cutting their cyclic boundaries does not change their total run count. When x is all ones, one seam adds a run and another loses one. Each block has length at least r. The last r−1 windows crossing each seam introduce an error relative to separate cyclic sums determined by the same suffixes and prefixes for both m. Therefore

    H(W_m) = m [ H(x) + (n+4k)a + 2nb ] + e

with e independent of m. Subtract (1) applied at the two lengths, using the triangle inequality. For δ=δ_r(f),

    |D(x)| = |H(x)+(n+4k)a+2nb−Nc| ≤ (5/2)N² δ ≤ 90 n² δ.

For x=0^n the sharper N=4n gives |2a+2b−4c|≤40 n δ. Subtract (n+k)(2a+2b−4c) from D(x) to obtain G(x)=H(x)−na−2k(b−a). Since k≤n/2,

    |G(x)| ≤ 150 n² δ,       r ≤ n ≤ 3r.                                  (2)

**3. Remove the length restriction.** G is itself an r-window sum with density f minus a minus 2(b−a) times the indicator of 10 in the first two positions. Its density vanishes on the all-zero block. Take any periodic x of length n and sum G on the n words consisting of ℓ consecutive symbols of x from each possible start, then r zeros. Call the sum U(ℓ). For ℓ≥r, interior starts contribute (ℓ−r+1)G(x). Across all n words the left seams are identical for each ℓ and the right seams depend only on the multiset of ending suffixes. Shifting all starts by ℓ permutes that multiset. Thus U(2r)−U(r)=rG(x), including when n<r. By (2),

    r|G(x)| ≤ 150 n [(3r)²+(2r)²] δ = 1950 n r² δ.

Division proves the upper bound.

**4. Width dependence.** Let t=floor((r+1)/2). Average the central bit over times 0 through t−1 of rule 14. Its light cone has width 2t−1≤r, giving a valid density after translation. On every cyclic word the one-step difference of the resulting average telescopes to the change of the mean bit from time 0 to time t divided by t. Thus δ≤1/t. On 0, 01, 0011 the averages are 0, 1/2, 1/2. Their run densities are 0, 1/2, 1/4. An affine function at the third value equals the midpoint of the first two values, whereas the data differ from that midpoint by 1/4. Twice the maximum error must cover this difference, proving the lower bound. The upper bound also forces δ>0 for this example. ∎

## Meaning and scrutiny

The conclusion also transfers to every shift-invariant binary probability measure by averaging long periodic blocks. Each r-window term differs from its unwrapped version only at at most r−1 starts. The expected boundary contribution divided by word length vanishes because f is bounded. This gives the same bound for the expectation of f in terms of the probability of 10, without requiring dynamical stationarity.

A second AI reviewer checked the algebra and padding separately. The audit reconstructs coefficients for every basis window at once on 903 test words across seven widths. It checks 2,284 distinct critical paths counted separately by width, deliberately perturbs coefficients and includes invalid padding. It uses no estimates of historical novelty. Lean checks the traffic conversion, the integer linear bookkeeping and the three-point obstruction only. The dynamical argument, seam cancellation and general real theorem are paper steps. To replay, run `python3 -IB audit.py` and `lean -j1 Local.lean` here.

See [the independent review](../REFEREE.md) and [bibliography](../PRIOR-ART.md). The elementary conservation law, traffic coding and exact finite-range invariant computations are prior art. A finite critical test with quantitative stability and matching dependence on r is the narrower candidate for external comparison. Exhaustive implementation of the test can still cost exponential work in r. The theorem does not improve the general cost of invariant discovery.
