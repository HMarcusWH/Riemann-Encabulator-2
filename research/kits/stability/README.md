# How critical-ring tests control stability at other densities

A finite experiment can overestimate the sharp constant at **every** finite cutoff. Rule 43 gives an exact example. This kit extends the [finite study](../../accumulation/ca/README.md) to all lengths and proves how the defect changes with run density. The numerical claims are computer-assisted. The density comparison and the Rule 43 formula below have direct proofs.

## Reproduce the results

Use Linux with Python 3.12 and NumPy 2.3.5. Regeneration also uses SciPy 1.17.0. With those dependencies installed, run from the repository root.

```sh
python3 -IB research/kits/stability/replay.py
python3 -IB research/kits/stability/replay.py --direct
```

The first command checks the [original 14 finite certificates](../../accumulation/ca/certificates.json) and the [all-length proofs](proofs/). The second adds direct evolution of every labelled critical ring of length 16 for 12 width-five examples. The replay uses integer and rational arithmetic throughout the proof checks.

| Check | Expected result |
|---|---:|
| Original constants strictly reduced when lifting the cutoff | 3 of 14 |
| Elementary rules preserving the run count | 34 of 256 |
| Rules with finite constants at widths 2, 3, 4 and 5 | 31, 24, 12, 12 |
| Proofs before spatial reflection | 74 |
| Exact dual identities | 4,766 |
| Finite rule, width and error combinations after reflection | 146 |
| Altered proofs rejected | 370 of 370 |
| Small rings checked against three analytic examples | 8,154 |
| Additional length-16 checks with `--direct` | 308,880 |

To run discovery again, supply a **new** output directory. The script checks each proof before writing. Differences in solver tie-breaking can give different valid proof records.

```sh
python3 -IB research/kits/stability/search.py /tmp/encabulator-stability-proof-run
```

## Problem

A ring is a nonempty binary word read cyclically. Let $S(x)$ count occurrences of 10 across all edges including the seam, and write $s(x)=S(x)/|x|$. For a real function on $r$ bits let $h(x)$ be its mean over the $r$-bit windows of $x$, wrapping repeatedly on short rings. Let $B$ be an update that uses a fixed finite window at each site and preserves $S$ on all rings.

For rational $0<t<1/2$, the defect measures the largest possible one-step change on the entire density sector, with no length limit.

$$
D_t(h)=\sup_{s(y)=t}|h(By)-h(y)|.
$$

We compare two approximation errors across **all** rings. The first fixes the line through the constant zero and alternating rings. The second allows the best line for each $h$.

$$
E_A(h)=\sup_x |h(x)-h(0)-2s(x)(h(01)-h(0))|,
\qquad E_F(h)=\inf_{a,b}\sup_x |h(x)-a-bs(x)|.
$$

The sharp constant is the smallest $C$ such that $E(h)\le C D_t(h)$ for every score of the stated width. A critical ring has $t=1/4$. The numerical table uses this sector.

## Sharp comparison between densities

**Theorem.** For any such update, any finite window score, and rational $0<p<q<1/2$,

$$
\frac{p}{q}D_q(h)\le D_p(h)\le \frac{1-2p}{1-2q}D_q(h).
$$

Both factors are optimal for each pair $p,q$ when score width is unrestricted. In particular, conservation at one interior rational density for all lengths implies conservation on every ring.

**Proof.** Take a binary de Bruijn graph whose edges are long enough to read the old and new score at a site and a pair of adjacent input bits. The prefix and suffix of each edge are its vertices. A ring gives a normalized nonnegative circulation of edge frequencies. Run density and signed score change are linear in these frequencies.

At each interior rational density $t$, every rational circulation of that density is a limit of individual rings of exactly that density. First make a strictly positive rational reference flow. Mix the uniform edge distribution, of density $1/4$, with either a constant or alternating ring to get $t$. Mix a vanishing positive rational proportion of this reference into the desired flow. Clear denominators. The resulting integer multigraph has full support and balanced degrees, so an Euler circuit spells a single cyclic word with the prescribed frequencies. This also handles disconnected supports.

There is a density-zero flow of zero signed change. The two constant rings are mapped into themselves as a set, and averaging over any periodic orbit of this finite map telescopes. The alternating ring also has zero signed change since $B$ preserves its maximal run count and a cyclic translation does not affect a mean. Mix any density-$q$ ring with the first flow in proportions $p/q$ and $1-p/q$. Taking the limit above and the supremum gives the left inequality. Mix any density-$p$ ring with the alternating ring, giving the original ring weight $(1-2q)/(1-2p)$. This gives the right inequality. The same mixing argument transfers a nonzero change at either endpoint into any interior sector, proving the conservation statement.

**Equality on the right.** For Rule 14 take $h$ to be the fraction of ones. If the input has length $n$ and $S$ runs, the old and new numbers of ones are both in $[S,n-S]$. Give every zero-run length one and distribute $n-S$ ones among the $S$ one-runs. Rule 14 outputs one on 001, 010 and 011, hence exactly $S$ ones for this input. Thus $D_t=1-2t$.

**Equality on the left.** Rule 140 removes the final one from each one-run of length at least two on a nonconstant ring. It preserves all run starts. Choose ring lengths realizing $p$ and $q$, and a common window at least one bit longer than both rings. Score 1 when the window starts with 01 and contains 11 somewhere, and 0 otherwise. Its mean before and after the update lies in $[0,t]$. At either chosen density take one one-run of length two, all other one-runs of length one, and distribute the remaining zeros among the gaps. The score drops from $t$ to zero. This proves equality for the same finite score at both densities.

## Why Rule 43 separates every finite cutoff from the limit

Let $a_i$ and $b_i$ be the lengths of the one-runs and zero-runs of a nonconstant word. Rule 43 outputs one on 000, 001, 011 and 101. Counting these patterns gives the number of zeros minus the number of singleton one-runs plus the number of singleton zero-runs. Therefore the change in the number of ones is

$$
\sum_i (b_i-2)_+ - \sum_i(a_i-2)_+.
$$

At length $n$ with $0<2S<n$ the maximum absolute change is $n-2S-1$. There are $n-2S$ extra bits beyond one per run. A positive contribution first spends one extra bit on a run before excess can count. Putting all extras into a single run attains the bound. This gives another equality example on the right in the density comparison, since lengths can tend to infinity at fixed rational density.

At width two, modulo a constant and $s(x)$, only the one-density score remains. Its anchored error is 1 and its best affine error is $1/2$, by the two constant rings and the constant fit $1/2$. For critical lengths through $L\ge4$, write $j=\lfloor L/4\rfloor$. The maximum normalized change is $(2j-1)/(4j)$. Consequently

$$
C_A(L)=\frac{4j}{2j-1},\qquad C_F(L)=\frac{2j}{2j-1}.
$$

Every finite cutoff gives a strictly larger value than the corresponding all-length limit. On replay, exactly three archived results change. The last row uses the computer-assisted proof below.

| Rule | Width | Error | Original cutoff | Original constant | All lengths |
|---|---:|---|---:|---:|---:|
| 43 | 2 | Anchored | 72 | 72/35 | 2 |
| 43 | 2 | Best affine | 72 | 36/35 | 1 |
| 43 | 3 | Best affine | 108 | 256/153 | 5/3 |

## All-length critical constants

Each entry at widths 2–4 gives the anchored and best affine constants in that order. Width five gives only the anchored constant. Infinity means there is an extra conserved score with positive approximation error. All 34 run-preserving elementary rules appear. The other 222 fall outside the question. Neighborhood $(l,c,r)$ reads bit $4l+2c+r$ of the Wolfram rule number, starting at bit zero.

| Rules | Width 2 | Width 3 | Width 4 | Width 5 |
|---|---|---|---|---|
| 14, 84 | 2, 1 | 3, 7/4 | 8, 4 | 11 |
| 35, 49 | 2, 1 | 3, 7/4 | 22/3, 13/3 | 84/5 |
| 43, 113 | 2, 1 | 5/2, 5/3 | 6, 3 | 39/4 |
| 59, 115 | 2, 1 | 7/2, 7/4 | 26/3, 13/3 | 52/3 |
| 142, 212 | 4, 2 | 12, 6 | 14, 7 | 20 |
| 143, 213 | 2, 1 | 7/2, 7/4 | 8, 4 | 11 |
| 12, 34, 48, 68 | 2, 1 | 3, 7/4 | ∞ | ∞ |
| 140, 196, 206, 220 | 4, 2 | 6, 3 | ∞ | ∞ |
| 187, 207, 221, 243 | 2, 1 | 7/2, 7/4 | ∞ | ∞ |
| 15, 42, 51, 85, 112, 171, 241 | 2, 1 | ∞ | ∞ | ∞ |
| 170, 204, 240 | ∞ | ∞ | ∞ | ∞ |

For example, the width-five Rule 14 score assigns pattern $a$ the sum of coefficients over submasks of $a$. In mask order $1,5,7,9,11,13,15,17,19,21,23,25,27,29,31$, take

$$
c=(0,0,0,4,12,4,-20,0,-4,-20,16,-4,-12,24,0).
$$

Its defect is exactly 1 and the anchored error on 11010010 is 11. The upper proof handles all 177 directions at this width.

## Computer-assisted proof and certificate format

1. **Coordinates and rank.** Boolean inclusion-exclusion expands a local score in square-free monomials. Translation preserves the cyclic average, leaving the constant and $2^{r-1}$ odd masks below $2^r$. These coordinates are independent on all rings. On a sufficiently large ring of length greater than twice the window, different normalized supports give disjoint orbits of distinct monomials. A nonsingleton support has a unique largest exterior gap. Uniqueness of multilinear expansion proves independence. Mask 1 minus mask 3 has mean $s$. Drop the constant and mask 3, leaving $d=2^{r-1}-1$ means in $P(x)$ and score $c\cdot P(x)$ modulo the discarded terms. The [existing verifier](../../accumulation/ca/verify.py) expands the one-step change on $r+2$ input bits, groups translated monomials and determines its integer rank. A rank below $d$ gives an extra conserved mean outside the affine span. Full rank yields a norm on the quotient by the density comparison, hence finite bounds by finite dimensionality.

2. **Directions.** On the graph of $r$-bit windows, splitting a closed walk into simple cycles expresses $(s,P)$ as a convex combination of cycle means. Thus any specified affine fit has its largest absolute error on a simple cycle. For anchored error the directions are $P(x)-2s(x)P(01)$ because $P(0)=0$. Best affine error is the maximum of $\sum_i u_i c\cdot P(x_i)$ subject to $\sum_i u_i=\sum_i u_i s(x_i)=0$ and $\sum_i |u_i|\le1$, by finite linear programming duality. Splitting signs yields at most three nonzero terms at a nonzero basic optimum. Equal densities give half-differences. Three distinct densities give weights proportional to $(s_j-s_k,s_k-s_i,s_i-s_j)$ normalized to unit absolute sum. Repeated densities reduce to the two-point case. Discovery traverses vertices. Replay enumerates words directly and sorts distinct nonzero directions up to sign, normalizing the first nonzero coordinate positive.

3. **Upper bound.** For each $r+2$ bit edge $e$, let $g_e$ be the vector of monomial differences between the new and old central $r$ bits. Each entry of `columns` is a critical word or a rational flow over edge indices. Replay verifies positivity on the support, balance, total mass 1 and mass $1/4$ on edges ending in 10. The circulation argument above proves that each averaged difference $G_j$ satisfies $|c\cdot G_j|\le D_{1/4}(h)$. Each row in `upper` has the form `[denominator, column, numerator, ...]` with zero-based column indices. For each sorted direction $u$, replay checks $u=\sum_j q_j G_j$ and $\sum_j |q_j|\le C$. Apply the triangle inequality.

4. **Sharpness.** The `score` vector gives absolute error $C$ on direction `tight`, numbered from zero. For signs $a=-1,+1$, `potentials` gives vertex values $H$, multiplier $b$ and final scalar $t\le1$. On every edge replay checks

$$
a\,c\cdot g_e\le H(\mathrm{source}(e))-H(\mathrm{target}(e))
   +b\,(4\mathbf{1}_{e\text{ ends in }10}-1)+t.
$$

Summing on a critical ring cancels the potentials and multiplier, proving defect at most 1. Together with the upper certificate this proves sharpness. Reflection interchanges left and right neighbors and reverses the score window. It preserves the cyclic 10 count, both anchors and the best affine error. Each proof therefore covers the reflected rule as well.

## Evidence scope

[Discovery](search.py) uses the [original search routines](../../accumulation/ca/discover.py) for directions, initial critical words and LP proposals. It adds circulation separation with rational feasibility and objective checks. It refreshes any candidate violating an earlier cut before using it as an extremizer. [Replay](replay.py) checks the saved proof objects without SciPy and rejects five mutations per record. These checks cover an altered potential scale, a missing direction, a changed dual numerator, a different rule and an invalid density. The optional length-16 checks supplement the proof. The all-length oracle already covers that length.

The [earlier study](../../accumulation/ca/README.md#prior-art-and-attribution) discusses related conservation tests, circulation methods and priority limits. This is an exploratory extension. The exact constants and analytic refinements require independent review. There is no claim of Lean verification, best-affine constants at width five, or general feasibility at larger widths.
