# Critical rings as tests of local laws

This is paper mathematics. Finite identities and certificates have separate executable verifiers. No general statement in this note is claimed to have a Lean proof unless separately audited. These arguments are AI-assisted follow-ups to the PR 23 rule selection. Priority is unconfirmed.

## Setup and independent check of the starting proof

On a nonempty cyclic binary word x of length n, write S for the number of 10 edges. Exactly 2S edges change value. A ring is critical when 4S=n. A real window function f of width r has cyclic sum H(x) and mean h(x)=H(x)/n. All starts count even if n<r. Write a=h(0), b=h(01), c=h(0011) and
`G(x)=H(x)−na−2S(x)(b−a)`.
For a map B acting on each length set
`δ(L)=max |h(Bx)−h(x)|` over critical x with n≤L.
The two distances are the largest absolute value of G/n (anchored) and the distance in the supremum norm to the best affine function of S/n (best). The former bounds the latter. PR 23 uses L=36r.

For rule 14 the output y satisfies y_i=(1−x_{i−1}) max(x_i,x_{i+1}). The adjacent output 10 indicator equals the input 01 indicator at i−1,i, so S is preserved. Three output ones in a row would force the first gate's two right arguments to be zero. Thus the first iterate contains no 111. If D_i is the equality bit for the input pair i−1,i, a truth-table check on abcd gives
`D(Bx)−T(Dx)=bc(a−d)`
at the middle edge. Here T(l,m,r)=l(1−m)+mr is parallel right-moving traffic. The difference vanishes after the first step. This established coding is due to work on rule 14 and rule 184.

At critical length N exactly q=N/2 traffic bits are one. In cyclic particle order the empty gaps g_i have sum q. Each update satisfies
`g_i'−1=max(g_i−1,0)−1[g_{i+1}=0]`.
A zero gap that survives q−1 updates visits every index tracing backward. The zero total deviation at the final time would require some positive surplus, and that surplus could only persist at a fixed index from time zero. This is impossible. Alternating traffic bits lift only to rotations of repeated 0011. Hence relaxation takes ≤N/2 updates from any critical input, counting the initial clearing step. Each intermediate word remains critical. It follows that
`|H(x)−Nc|≤N² δ(L)/2`
for critical lengths N≤L.

In the original PR 23 proof, the words consisting of m copies of x, m(n+4S) zeros and mn pairs 01 have critical length 4m(n+S) when x starts with zero, with cancelling boundary corrections also for all ones. Subtraction at m=1 and 2 removes the same boundary errors because each block covers r. The resulting constants 90, 40, 150 and the cut factor 13 reproduce 1950. In particular the zero-word specialization must use N=4n and the all-ones exception must be handled. The lower example's three orbit averages are consistent with its claimed midpoint obstruction. I found no logical error in that proof. The following arguments replace two of its constructions.

## C1. A shorter bound from a uniform relaxation law

Suppose a family of discrete maps sends every critical N-ring into the same critical set. Suppose further that all critical states at each relevant N reach a set on which H is constant in at most τN steps. That terminal value may depend on N. No locality of the maps is required. For every r≥2,

    sup_x |G(x)|/n ≤ 116 τ r δ(14r−4)
    sup_x |G(x)|/n ≤ 200 τ r δ(8r−4).

For rule 14 take τ=1/2, giving 58r and 100r. The same estimates hold for its spatial reflection. The shorter cutoff has the weaker coefficient. Both improve the earlier bound for the original defect.

**Proof.** Let p=r−1. For a string z of length ℓ≥p, put y=z0^p and k=S(y). Choose integers

    t=max(ceil(p/2),ceil((ℓ+2p−4k)/2)),   q=2t+4k−ℓ−p.
    W=z 0^p (01)^t 0^q,                V=(01)^(t+k) 0^(2(t+k)).

Here q≥p, both lengths are N=4(t+k), and both run counts equal t+k. The cyclic contribution of z with its surrounding zeros is unchanged on inserting the remote alternating block. No window can contain a symbol of z and one of that block, since every intervening zero buffer has at least r−1 symbols. The boundary terms of the alternating block agree in W and V. To see this directly, start with all zeros and insert the two separated blocks. Inserting z changes the sum by H(y)−|y|a. Inserting (01)^s changes it by 2s(b−a) plus a boundary constant independent of s once 2s≥r−1. This follows by splitting windows wholly within the block from the r−1 starts at each end whose windows cross its boundary. Thus H(W)−H(V)=G(y), with no rotation assumption. This identity includes alternating runs of length exactly r−1. Since k≤ceil(ℓ/2), N≤2(ℓ+2p+1). Relaxation gives |G(y)|≤2τN²δ(L) when N≤L.

Let U(ℓ) sum G on length-ℓ substrings of the periodic x followed by p zeros, over all n starting positions. The density representing G vanishes on zeros. Interior starts contribute (ℓ−r+1)G(x). The multisets of left and right boundary windows are each independent of ℓ because the endpoints range over all cyclic positions. This works even for ℓ=p and n<r. Consequently U(p+D)−U(p)=D G(x). Choosing D=4r gives N≤6r−4 and 14r−4, respectively, so the coefficient is at most 2τ(36+196)r/4. Taking D=r gives 2τ(36+64)r. This proves both estimates. More generally replace 2τN² in the bound by twice N times any known relaxation time at the corresponding length. ∎

**Lower bound.** For r≥3 put t=floor((r−1)/2). Average the central bit at times 1,…,t under rule 14. The required width 2t+1 fits. The mean has defect at most 1/(4t) because on critical words every positive-time mass density lies in [1/4,1/2]. Indeed S=N/4 is preserved and every run of ones has length one or two. The time average telescopes between times 1 and t+1. On 0, 01 and 0011 the means are 0, 1/2, 1/2 at run densities 0, 1/2, 1/4. The midpoint discrepancy gives an error ≥1/8 for every affine choice and ≥1/4 for the anchored choice. Therefore the sharp constants are at least t/2 (best) and t (anchored). For ODE-like or nonbinary dynamics the mass bounds are not automatic. This is a rule-specific lower example.

## C2. Sharp finite single-period sampling of arbitrary local observables

**Theorem.** Fix R≥2 and a real function on binary R-blocks, with cyclic sum A and average h. Fix even T with R≤T≤N−R. If h is constant on *all* N-words with exactly T changed edges, then h on all nonempty cycles is affine in S/n. Conversely every such affine mean is constant on that sector. In the balanced case T=N/2, 4 divides N, this implication for **every** R-window function holds exactly when N≥2R.

**Step 1. Localizing a preserving flip.** Put p=R−1. A central bit flip with opposite immediate neighbors preserves S. Its change in the sum is a function D of the 2p+1 sites centered at zero. This is the sum of changes of the p+1 windows meeting zero. The two edges touching zero contribute exactly one transition regardless of the flip. Fix the triple at the center. Represent the remaining sites by the 2p−2 outer edge bits indicating change, read outwards from the triple. These bits are free, uniquely determining the surrounding block. If their weight is s the block has 1+s internal transitions.

To complete the block to a cyclic N-word with T transitions one needs T−1−s changes in a path of N−2p edges between its endpoints. The parity matches because T is even. Any integer from zero to the path length of that parity is achievable by specifying which edges change. In particular the inequalities T≥p+1 and N−T≥p+1 permit all s between p−2 and p, intersected with the actual range. The two completed words have equal h before and after the flip. Hence D=0 on these layers.

**Step 2. Interpolating the missing layers.** Suppose s≤p−3. There are at least p+1 zero outer bits. Select the leftmost and rightmost such edges in spatial order. They are on opposite sides. Toggling one edge complements the tail of sites outward from it. No window of length p+1 can meet both affected tails since the span of the selected edges contains at least p+1 edges. Every summand of D depends on at most one of the two toggles. The mixed difference is zero,

    D(x)=D(toggle-left x)+D(toggle-right x)−D(toggle-both x).

The new weights are s+1,s+1,s+2. Descending induction gives zero. For s≥p+1 use the two extreme one bits and ascend inductively from the middle. Both arguments also cover empty ranges. This proves the local identity for every context.

**Step 3. From a flip to an affine mean.** On rings of length at least 2p+1 the local identity guarantees equality under every preserving flip. At a fixed positive run count k, a word is described up to rotation by 2k alternating positive run lengths. Flipping a boundary bit slides one surplus unit between neighboring runs. All compositions communicate because one can collect all surplus in one run and redistribute it, without ever reducing a run below one. The alternating case has no surplus and is a single rotation class. Thus the sum agrees on each positive sector.

For any x with S(x)=k>0, compare x^m at large m with (01)^(mk) followed by m(n−2k) zeros. The sums are equal. The two boundaries in the comparison word affect at most 2p starts, yielding

    H(x)=(n−2k)h(0)+2k h(01)

after division by m and passage to the limit (here H denotes A). This includes the saturated sector by rotation. The rings 1^m 0 have exactly one run. Taking their averages as m→∞ shows h(1)=h(0), so the formula includes all remaining words. This step never requires applying a single flip to a short ring with repeated copies of a site in one window.

**Step 4. Sharpness for one balanced period.** For N<2p the indicator of an all-ones R-window vanishes on every test word since only N/2<p edges agree and a full turn contains a transition. It distinguishes the two constants at S=0. At N=2p put d_j=1[x_j≠x_{j+1}] and take the sum

    Σ_i x_i (p−Σ_{j=−p}^{p−1} d_{i+j}).

Each product x_i d_{i+j} is supported in an interval of at most p+1 sites and can be translated individually within the cyclic sum to give an R-window density. The inner sum is p at every site of the specified test sector. The all-zero and all-one means are 0 and p. This proves necessity. Sharpness concerns a **single** period and arbitrary local functions. Several shorter lengths together, or a restricted space of defects, may require fewer tests. ∎

**Corollary C3.** Let F be any translation-commuting binary update of finite radius d, applied periodically, and let f have width r≥2. The mean one-step defect is represented by a density of width R=r+2d. The single test at any multiple of four N≥2R, using only words satisfying 4S=N, certifies exact conservation on every length. By C2 the defect is affine in S/n. On the two constant words the scalar defect is the common intercept. The update on constant words has at least one periodic orbit, around which the changes telescope, so that intercept vanishes. The zero defect on the tested sector forces slope zero. Equally, any tested even transition count in the stated range works. For elementary maps d=1 this gives a guaranteed single cutoff 4 ceil((r+2)/2). A local rank computation can still cost exponentially less than enumerating the resulting sector.

## Limits and check material

The main independent verifier covers the two padding constructions for 807 vector examples at widths 2–8, and checks critical mass for four iterates on necklaces up to length 12. The separate one-period audit computes 28 critical rank comparisons and all 21,844 centered opposite-neighbor contexts at those widths. A second follow-up checks 49 admissible sectors with T even, R≤6 and N≤12. Integer row reduction modulo the prime 65521 gives lower bounds on real rank. The independent constant-plus-monomial dimension count gives the matching upper bound 2^(R−1) on the tested sector. The finite examples are stress tests, separate from the universal proof. No historical novelty or external peer review is claimed.
