# A nonlinear law on binary rings and its consequences

The native Rust search received a truth table and the objective of separating unreachable configurations. The operator acts by a simultaneous centered update on positive-length cyclic binary words. The program found a run count as the first shared nonlinear law under the frozen selection rule. This single integer supplies an obstruction to reachability for unbounded time. The later arguments characterize precisely when that obstruction suffices for connectivity and explain how to transfer it to a weighted statistical ensemble.

## Reproduction and scope

Run `python -IB replay.py` here on Linux with Python 3.12, GNU sha256sum and rustc 1.85.1. Provide Lean 4.35 as `lean` on PATH or via the LEAN environment variable. The script reports an explicit skip when Lean is unavailable. It checks the frozen text and acquisition hashes, verifies the current identities, independently reconstructs finite ranks, counterexamples, weighted sums and graph components, compiles Rust in a temporary directory, regenerates the stream, repeats both passes and checks the deterministic data. The script never overwrites evidence. The lighter `python -IB verify.py` checks the main local proofs and weighted totals with Python alone. The mixed checks can also be reproduced with `python -IB mixed.py` and `lean -j1 Ring.lean`. Do not disable Python assertions.

The design and search were written with prior knowledge of this subject. The grammar, pair selection, seed, lengths and comparison algorithms were frozen before the first measurements in PROTOCOL.md. The solver sees no target coefficient vector. Results for width 3 were computed without tuning. This exhaustive nonblind study sits outside the blind score. All native search and stream code here is a new, independent Rust research adapter, with no call to the release crate. Python constructs and replays certificates and performs transfer contractions. AI reasoning supplied the post-selection proof steps with additional review by other agents. The solver did not originate the structural proofs below.

## Search, lower bounds and counterexamples

For width r=1,2,3 the columns are the applicable prefix of x₀, x₀x₁, x₀x₂, x₀x₁x₂. A column denotes its sum over all cyclic translates. Every real local function is a multilinear polynomial on binary inputs by interpolation. Translating each nonempty monomial to its leftmost index gives these columns, with the constant removed. This also removes densities whose cyclic sum vanishes identically. To see independence, take a ring longer than twice the width. Distinct anchored masks give disjoint sets of translated monomials on that ring. Multilinear monomials on the Boolean cube are independent, so a nonzero vector here is a nonconstant observable.

For each truth table, rings.rs tabulates the local change for each column over the 2^(r+2) possible input blocks. A Boolean Möbius transform followed by translation of nonempty masks gives the coefficients of the total change. The constant remains a separate row. Fraction-free elimination produces a rational basis of zero changes. Vanishing grouped coefficients imply conservation for every cycle, including short cycles with identified sites, by telescoping translations. Independence on sufficiently long cycles proves necessity. The native conventional arm uses all 512 words of length nine and the same elimination. For d=2^(r−1), local work is O(2^(r+2) ((r+2)d+d²)) small integer operations and O(2^(r+2)d) words. Finite sampling at length N costs O(2^N (Nd+d²)) for this implementation. The local method is itself established mathematics. Neither cost represents a lower bound on competing software. Rust checks integer overflow at runtime except for the explicitly wrapping seed mixer.

The Python checker independently ranks periodic changes at n=9 over rational numbers. These ranks bound the possible number of independent laws from above. Each proposed vector has an integer current on (r+1)-bit words. For every (r+2)-bit word, the checker subtracts the current on its prefix from that on its suffix and requires the precise local change. Summation around a cycle cancels the current. Thus the independent laws checked by these identities give the matching lower bound, with no extrapolation from finite data. The witness for every rule is split between frozen.json and potentials.json in matching order. The public truth table is encoded by its rule number. The implementation builds a current by summing from an all-zero prefix to each vertex. The verifier only uses the edge equations.

| Maximum width | Nullity 0 | Nullity 1 | Nullity 2 | Nullity 4 | Basis currents |
|---|---:|---:|---:|---:|---:|
| 1 | 251 | 5 | 0 | 0 | 5 |
| 2 | 218 | 35 | 3 | 0 | 41 |
| 3 | 190 | 54 | 9 | 3 | 84 |

All 768 kernels agreed. A length-three sampler proposed 722 basis vectors. Of these, 611 fail on another ring, recorded with earliest counterexamples in refuted.json. A true subspace may require combinations of spurious basis vectors. These totals count vectors across nested tests. They do not count distinct theorems. All 130 altered currents and 768 added zero basis vectors were rejected.

Summed Rust kernel times were 0.896 and 0.495 ms for local expansion, 47.64 and 30.77 ms for exhaustive n=9, and 0.527 and 0.319 ms for n=3. Python current construction took 17.42 ms including output. The independent audit took 2.224 s including rank reconstruction, mutations, prefix refutation and holdout tests. These activities have different outputs. A conventional local expansion has the same advantage over finite sampling.

## Selected rule pair

Let n≥1. Indices are cyclic. Write W(a,b)=a(1−b) and S(x)=Σᵢ W(xᵢ,xᵢ₊₁). Thus S counts 10 boundaries and equals the number of 01 boundaries. A and B below denote **centered** Wolfram rules 12 and 14. At a site with input L,C,R their outputs are

- A = (1−L)C
- B = (1−L)(C or R).

These are the first eligible pair under the frozen test. Both have the same one-dimensional range-2 kernel with primitive vector (1,−1), zero range-1 kernel and no additional range-3 basis vector. On 00001, A then B produces 00011, while B then A produces 00010. All 14,336 order checks at n=10,11,12 agreed on S. One such agreement follows from the local certificates for any sequence of arbitrary finite length. The final bit pattern is generally undetermined.

Both potential tables returned the same entry J(L,C,R)=LC. This suggested checking the stronger statement below. The common value alone would not justify switching rules across neighboring sites.

## Post-selection theorem and derivation

The initial extension was fixed in EXTENSION.md and the stronger spatial extension in MIXED.md, each before its additional finite tests. These are analytical results motivated by the scan. Their novelty is unconfirmed.

**I. Any mixture.** Choose either A or B independently at each site and at each step. Every output y has no cyclic factor 111 and satisfies

> W(yᵢ,yᵢ₊₁) = (1−xᵢ₋₁)xᵢ.

If the central bit C is 1, yᵢ=1−L and yᵢ₊₁=0. If C is 0 the only way yᵢ can be 1 requires R=1, which forces yᵢ₊₁=1. This proves the identity. Two consecutive outputs equal to one require the first two central inputs to be 0,1, which forces the third output to vanish. Summing the identity proves S is preserved. On the infinite line the count across any interval of length N changes by at most one per step, since the change at i is xᵢxᵢ₊₁−xᵢ₋₁xᵢ. Thus any existing spatial density is preserved for each fixed time and uniformly for horizons o(N).

**Maximality.** Suppose an additional radius-one binary rule may replace A at any sites while preserving S on every ring. Test it at one site of a 5-cycle. Flipping its output keeps S precisely when the two neighboring outputs differ. Under A these neighbors are (1−LL)L and (1−C)R. They must differ for *both* values of LL, requiring L=0, C=0 and R=1. The only possible change is therefore 001, which turns A into B. Conversely I proves compatibility. The file mixed.json records witnesses against all 254 other rules.

**II. Common unrestricted functions.** On the n-cycle form the undirected graph of pairs x,Ax and x,Bx using the two global maps only. Its components are the level sets of S with one exception. For even n the alternating words are two isolated components at S=n/2. Therefore any function to any set invariant under both maps is exactly an arbitrary assignment to these components. The same description holds for invariance under every spatial mixture.

Proof. Every input connects by A to its set of starts of runs of ones, an independent set p of k=S(x) sites. At zero there is only the empty representative, and positive k has distances dᵢ≥2 between successive starts in cyclic order. For one start use distance n. To move one start one step left when its preceding distance is at least three, construct a preimage u having these starts. Place exactly one zero immediately before each start except two before the chosen one, filling the remaining sites with ones. Then Au=p while ABu, applying B first, has precisely the chosen start shifted. This constructs a path in the undirected graph and requires no inverse transition in the dynamics.

Write hᵢ=dᵢ−2. A legal move transfers one surplus unit from the preceding gap to the next gap. On the directed cycle these transfers realize any redistribution. Send individual excess units forward to deficit gaps through intermediate gaps, which return to their original occupation. If there is positive surplus, a full circulation moves every start left once, restoring gaps and changing global phase by one. This also works with one start. Therefore all independent sets of the given nonsaturated size connect. With zero surplus every distance is two, giving the two alternating words. They are fixed for either centered update, and no other word has this count. Part I prevents any other connection under spatial mixtures. This proves II.

**III. All finite ranges.** Let f be any fixed real function of r≥1 consecutive bits. If its cyclic sum H is invariant under both global rules on all ring lengths, then

> H(x) = (n−2k) f(0ʳ) + k [f(alt₀) + f(alt₁)],  k=S(x),

where altⱼ is the alternating word of length r starting at j. Conversely any such cyclic sum is invariant by I. Indeed repeat x exactly m times. Compare with (10)^(mk) followed by m(n−2k) zeros. Both have count mk. By II their sums agree, including the saturated case since cyclic sums are translation invariant. At most 2(r−1) length-r windows intersect the two interfaces in the second word. The resulting error from replacing these windows by pure-phase windows is bounded by 4(r−1) max |f|, independent of m. Divide by m and pass to the limit. This is a statement about cyclic sums, allowing different densities with the same sum.

**IV. Directed recurrent classes for arbitrary spatial choices.** In each nonsaturated sector the words avoiding cyclic 111 form exactly one closed communicating class. Each alternating word is its own class. No input containing cyclic 111 is recurrent.

Proof. A brings any word to an independent set. On independent sets a legal left move from II can now be realized in the forward direction. Use B just at the site immediately left of the chosen start, A elsewhere, then A everywhere. The same directed gap argument connects all independent sets within a nonsaturated sector. Conversely, take any word without cyclic 111. Its runs have length one or two. From the independent set of its run ends, extend exactly each double run to the left using B at that site. The distance from the previous end is at least three whenever this extension is needed. This reaches the word, and I rules out any other recurrent state. The all-zero case is immediate.

Without the alternating exception II fails already at n=2 on 01 and 10. Without spatial choice IV need not hold. For example 100100 cannot reach 101000 under global choices, since three-periodicity is preserved. Both lack 111 and have S=2. Moreover 000 cannot reach 111 with any schedule even though their S values coincide.

## Independent checks and formal scope

The separate bitwise union-find audit reconstructs II on all 524,286 states for n=1 through 18. It checks sector sizes 2 binom(n,2k) by choosing the 2k changes and initial bit, with the saturated split. It also tests 2,652 explicit preimage moves through n=13. The naive unsplit classification failed at all nine even sizes. The directed audit exhausts 1,398,100 state/mask pairs for n=1 through 10 and checks forward and reverse connectivity. These observations are falsification attempts. The all-n proofs are the arguments above.

Ring.lean checks the local balance, absence of 111, telescoping conservation over arbitrary finite lists of periodic masks, and the two-edge compatibility equivalence needed for maximality. It indexes updates at the left edge of each triple. This shifts the centered result by one site, immaterial to cyclic sums and the forbidden pattern. The directed graph assertions use the centered update. II–IV and the passage from single-site balance to maximality are written proofs outside Lean. The final kernel report in lean.txt lists only propext and Quot.sound for conservation and no axioms for the other printed statements. During development two Lean invocations were killed, one with status 137 under a heavier import. A first induction rewrite also failed with a type error. The final Init-only file uses checked exhaustive Boolean decisions and single-threaded compilation. Successful clean reruns retained the theorem statements. Acquisition had no reported timeout.

## Cost of evaluating the discovered law

For the explicit track the native stream processes every one of n bits in physical order. For the largest input, n=268,435,456, S=67,111,148 with 134,197,601 ones. Generation plus the general discovered pair sum took 659 and 672 ms. Counting transitions backwards took 545 and 508 ms. Explicit evolution of A then B with a rolling window took 2.87 and 2.99 s. Generation with a one-count alone took 347 and 330 ms. All scans cost Θ(n) word work and O(log n) extra bits beyond fixed word state. Child RSS reported 8,448 KiB, including inherited launch overhead. The direct scan checks only two updates. The theorem supplies every later S without any iteration. Conventional evaluation of the same identity yields the same cost.

A single nonlinear statistic is meaningful here because it excludes states, preserves a parameter of the dynamics and requires only O(log n) bits. The minimum unrestricted real-linear factorization of the **multilinear extension to all real inputs** needs rank at least n−2 for n≥3. Its Hessian is minus the cycle adjacency matrix, whose kernel satisfies vᵢ₊₂=−vᵢ. Any direction annihilated by a linear encoder must annihilate the Hessian, even with arbitrary decoding, by invariance along that line. This auxiliary argument does not assert a rank bound on isolated binary inputs.

### Hierarchical transfer

Let n=2^m. Edge i from xᵢ₋₁ to xᵢ for i=1 through n, xₙ=x₀, uses level j=ν₂(i) and weight

    M_j = [[2 + j mod 2,          1 + (2j+1) mod 4],
           [1 + (j+1) mod 4,      2 + (j+1) mod 3]].

The positive integer weight of a word is the product of its edge weights. This is a heterogeneous nearest-neighbor ensemble with an explicit repeated hierarchy. It is generally noncommuting. Multiply Mⱼ(a,b) by z^W(a,b), contract in ring order and take the trace to obtain the generating polynomial. Its value Z and first derivative U at one are the partition sum and unnormalized expected S. By I, U/Z is the exact expectation after any number of steps under any allowed schedule. The measure itself need not be stationary.

Since ν₂(2^j+i)=ν₂(i) for 0<i<2^j, the edge product Tⱼ preceding edge 2^j satisfies T₀=I and Tⱼ₊₁=Tⱼ Mⱼ Tⱼ. Close by tracing Tₘ Mₘ. Apply the product rule at every join to propagate the derivative. This uses 2m+1 dual products versus n sequentially, each with 24 integer multiplications and 16 additions in the two-by-two code. If M(b) is integer multiplication cost, hierarchy work is O(Σⱼ≤ₘ M(2^j)) bit operations and O(n) live bigint bits apart from multiplication scratch. Sequential contraction by bounded factors is O(n²) bit work. Outputs themselves have Θ(n) bits in the limit. The separate Python verifier runs a two-start dynamic program without using the recursive product, plus exhaustive sums at n=4,8,16. It rejects 30 modified totals across ten sizes. The file `evidence/weighted.json` contains exact hexadecimal triples Z,U,sum(Tₘ(1)).

| n | Reused joins | Reuse ms, both passes | Sequential ms, both passes | Z bits | U bits |
|---:|---:|---:|---:|---:|---:|
| 2,048 | 23 | 0.24 / 0.24 | 9.81 / 9.93 | 4,894 | 4,903 |
| 4,096 | 25 | 0.60 / 0.74 | 30.8 / 33.7 | 9,788 | 9,798 |
| 8,192 | 27 | 1.71 / 1.70 | 106.8 / 113.2 | 19,575 | 19,586 |
| 16,384 | 29 | 5.15 / 5.51 | 367 / 426 | 39,150 | 39,162 |
| 32,768 | 31 | 15.59 / 14.86 | 1,419 / 1,395 | 78,299 | 78,312 |

At 2^32768 formal states the density U/(nZ) is approximately 0.235785480726. Peak transfer process RSS reached 15,104 KiB across both methods. Independent replay of the largest triple alone took 1.22 s. The triple occupies 58,744 JSON bytes excluding keys and wrapper. The improvement is the standard reuse of repeated subproducts. A structure-aware baseline can perform exactly that algorithm. The physical description needs m and fixed formulas. Discovery cost for the local rule is independent of m.

An exact pressure enclosure holds for all levels. Write Rⱼ for the sum of entries of Tⱼ(1). Because 1≤Mⱼ(a,b)≤4, Rⱼ²≤Rⱼ₊₁≤4Rⱼ² and Rⱼ≤Zⱼ≤4Rⱼ. Thus log(Rⱼ)/2^j is increasing, with remaining increment at most log(4)/2^j by geometric summation. The limiting pressure lim log(Zⱼ)/2^j exists and lies between log(Rₘ)/2^m and log(4Rₘ)/2^m. This bound concerns pressure. A finite mean and a pressure enclosure alone do not prove convergence of derivatives.

## Prior art and limitations

[Hattori and Takesue (1991)](https://doi.org/10.1016/0167-2789(91)90150-8) give the local-current criterion. [Fukś (2005)](https://arxiv.org/abs/nlin/0502037) studies second-order additive laws. [Fagin and Baird](https://leemon.com/papers/2007fb.pdf) report individual-rule classifications to order 16. [Fukś and Haroutunian](https://arxiv.org/abs/0711.1338) study rule 14 and its links to traffic dynamics. [Recent nonuniform-automata work](https://doi.org/10.1140/epjs/s11734-026-02501-w) provides a wider setting. Our range-three discovery is rediscovery. Searches on paired rules, higher-order laws, conservation under nonuniform switching and communicating classes found no direct identification of the entire package I–IV in the sources examined. The elementary current, exclusion moves, transfer matrices and limiting arguments have established antecedents. Priority of any combination requires specialist review. No claim of mathematical novelty or stock-Encabulator superiority follows.
