# From a run law to a finite test operator

This is a separate mathematical chain outside the blinded generations. The PR 23 engine selected elementary rule 14 and its shared run law. AI-assisted reasoning developed the proof in [THEOREMS.md](THEOREMS.md). Python and NumPy implement the exact finite tests, SciPy suggests LP witnesses, and a separately written frozen verifier checks them using integers and rational arithmetic. The source study is pinned at [3c53aa8](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/3c53aa8b00fedb181f2c28019dc539657cef31a7/research/theorems/stability/THEOREM.md). This note describes contributions in this folder. The parent study records separate native integrations. There is no claim that a computer formulated the general proof unaided.

## Results

- The prior PR 23 argument survives a separate reading and a fresh derivation. For width r≥2 the new comparison of two critical words yields anchored upper 58r with test length at most 14r−4. An alternative upper 100r uses length at most 8r−4. Both improve 1950r through length 36r. The lower example for best affine error now gives floor((r−1)/2)/2 for r≥3. These are general paper bounds.
- The improved relaxation argument only needs a common terminal observable value at each relevant length, critical-sector preservation and a linear relaxation-time bound. Its application to the reflection of rule 14 follows by reversibility of the spatial relabeling. The finite results for rule 43 do not assume that relaxation law.
- A new candidate theorem for arbitrary cyclic binary observables of width R≥2 gives a sharp single-period criterion. Constancy on all critical N-words forces global affine dependence on run density precisely when N≥2R, for N divisible by four. This covers all real window functions, regardless of dynamics. Apply it to the one-step change for any radius d binary cellular automaton with R=r+2d. Conservation on the chosen sector at a single such length suffices for exact conservation at all lengths. This conclusion is broader than the quantitative stability theorem in its class of maps, and narrower in asking only for exact conservation.
- 768 rule-width tests were replayed by independent rank computations. The strongest finite claim in the LP chain consists of 14 exact sharp constants including both versions of the norm. An independent integer dynamic program and 635 exact dual decompositions certify them. There were 42 deliberate certificate corruptions and six invalid invocation probes. All were rejected. Two verifier passes and a full rebuild agreed.

### Exact constants with the original defect through 36r

| Rule | Width | Anchored | Best affine |
|---|---:|---:|---:|
| 14 | 2 | 2 | 1 |
| 14 | 3 | 3 | 7/4 |
| 14 | 4 | 8 | 4 |
| 84 | 2 | 2 | 1 |
| 84 | 3 | 3 | 7/4 |
| 43 | 2 | 72/35 | 36/35 |
| 43 | 3 | 5/2 | 256/153 |

Rule 84 is rule 14 reflected. Rule 43 lies outside that reflection pair. These constants depend on the *specified* finite denominator. Knowing the minimum sufficient test length for zero defect does not give the sharp stability constant for a longer test. A concrete failure of that shortcut occurs at rule 14 width four. With constraints only through length 12, the best-affine upper proposal was 13/3. The proposed maximizer had actual defect 263/144 under the full cap. Three separation steps produced the exact value 4. The anchored initial bound of 8 happened to be right but its first maximizer had defect 53/36. See timings.json for every rejected maximizing proposal's objective, separating word and exact violating value.

### Minimum sufficient critical cutoff for each elementary map

For one map, include every critical word through the specified cutoff. A cutoff of zero means that every cyclic sum in the class is preserved on all words. The table counts rules.

| Width | 0 | 4 | 8 | 12 |
|---|---:|---:|---:|---:|
| 2 | 3 | 177 | 76 | 0 |
| 3 | 3 | 0 | 253 | 0 |
| 4 | 3 | 0 | 245 | 8 |

For rule 14 the minima are 4, 8, 8. At width four the eight cases requiring 12 are rules 54, 76, 105, 108, 147, 150, 201 and 205. For rule 54 the density −2x₀ + x₀x₁ + x₀x₃ passes through 8 but the critical word 000000010101 evolves to 100000111111 and changes the sum by two. These are exact, map-specific cutoffs. They need not attain the universal single-period threshold. The eight cases meet the general radius-one guarantee at width four.

## Replay and interface

From this folder, on Linux with Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0 for the search, use

```sh
python3 -IB replay.py --check
python3 -IB replay.py
python3 -IB verify.py query 14 4
```

The first command verifies the frozen source hashes, all LP certificates, the whole classification, new theorem stress tests and query checks without rerunning SciPy. The second also constructs all search artifacts in a fresh temporary directory and compares the exact records. SciPy solver version or ordering differences can produce equivalent alternative dual witnesses. The archived proofs use no floats. The CLI recomputes and checks the requested entry before returning it. Supported queries are elementary rule integers 0..255 and integer widths 2..4. Output for rule 14 at width four is

```json
{"rule":14,"r":4,"run":true,"full":7,"ranks":[2,7,7],"cutoff":8}
```

run indicates global preservation of the count of 10. full is the unrestricted change rank. ranks gives the cumulative critical change ranks at 4, 8, 12. An unsupported width raises an error. See extra.py for the negative rule 54 witness and for exercised queries with rules 14, 43, 54, 204. The parent architecture can use this as a planner primitive to choose test length before fitting a local law. The table never supplies coefficients of that law.

## Certificate derivation

**Coordinates.** A binary r-window function has a unique multilinear expansion. Sum over all cyclic translations and shift each nonempty monomial to have minimum index zero. This leaves the constant and 2^(r−1) masks m=1,3,…,2^r−1. Bit j selects the site j positions before the current site. On any cycle of length greater than 2(r−1) distinct masks have disjoint translation orbits. To see this, mark a site that is moved to the anchor. Two distinct anchors would each need to lie within r−1 sites in opposite cyclic directions. Their distances would sum to the cycle length, which is impossible. The monomials on that Boolean cube are independent. Thus the cyclic dimension is exactly 1+2^(r−1). On a fixed transition sector there is a nontrivial relation since S is the sum of mask 1 minus mask 3. This bounds the rank on the sector by 2^(r−1).

**Exact classification.** For a rule F take all vectors of changes in those sums on a given family of words. Their kernel consists of the coefficient vectors giving conservation on that family. Each test row belongs to the unrestricted span, so equal ranks prove equality of kernels. Smaller rank certifies a missing equation. The change has width r+2. The search uses the 2,048 words of length 11, which exceeds 2(r+1) for r≤4, as its unrestricted test. The verifier instead evaluates the change on each local input, takes the Boolean Möbius transform, groups translates and performs integer elimination. Critical words of lengths 4,8,12 reduce by rotation to 3,19,156 necklaces respectively. The full-rank comparison uses the already proved dimension argument. The separate R-window sampling theorem supplies a new uniform proof for the longer test lengths.

**Global objective.** For a run-preserving rule, constants and S/n change neither the denominator nor the two errors. Remove the constant and mask 3, retaining d=2^(r−1)−1 coordinates for coefficients v. Write p(x) for their vector of cyclic means and s(x)=S(x)/n. The de Bruijn graph has all (r−1)-bit strings as vertices and one directed edge per r-bit window, prefix to suffix. Each periodic word is a closed walk. Removing simple cycles decomposes its means (s,p) as a convex combination of means of simple cycles. Conversely each simple cycle is itself a word. Thus the worst absolute error for any specified affine fit occurs among the simple cycles. This controls all ring lengths.

For anchored error at cycle i one tests the row
`p_i − (1−2s_i)p(0) − 2s_i p(01)`.
For best error, uniform linear approximation duality gives the maximum of Σ u_i p_i·v under Σ u_i=Σ s_i u_i=0 and Σ |u_i|≤1. This follows by LP duality from the two signed error inequalities at each cycle. Splitting u into positive and negative parts gives at most three nonzero parts at a nonzero basic optimum. Two at equal s give the half-difference of their rows. Three at distinct s give weights proportional to (s_j−s_k,s_k−s_i,s_i−s_j), normalized to unit absolute sum. Repeated s reduce to the two-point case. Both signs are equivalent because the admissible v set is symmetric. discover.py enumerates simple cycles by a vertex traversal. verify.py enumerates words up to the vertex count, keeping nonrepeated vertices, and recomputes the rows independently.

**Upper certificate.** Every eligible test word gives the defect row D_x=p(Fx)−p(x). Normalize by |D_x·v|≤1. In certificates.json each objective row u is a key in upper. Its value is a list of critical words and signed rational multipliers q_x. Exact replay requires

    u = Σ q_x D_x,            Σ |q_x| ≤ C.

The triangle inequality proves the upper bound for every v. Completeness of the list of objective directions is checked, even if a row seems redundant.

**Lower certificate.** Each witness is a rational vector v with a specified tight row u satisfying u·v=C. To verify all normalization inequalities without enumerating 2^144 words, use the graph on (r+1)-bit vertices. Each r+2-bit edge produces a weight from the difference between the output r-block and its input center. A closed walk of length n and exactly n/4 input 10 edges corresponds to a critical cyclic word, and conversely. Keep the maximum integer weight at each endpoint for every start, length and count so far. Repeat with the opposite sign. Only volumes divisible by four are inspected. All closed totals must be ≤n times the common denominator. The search counts 01 and stores predecessor choices for a violating word. The replay counts 10 and uses a separately written recurrence, checked scaling and an integer sentinel separated from any valid path score. This proves feasibility and sharpness. Dual weights are checked by Python fractions. SciPy is used only to propose coefficients.

## Complexity and evidence

With V=2^(r+1) defect-graph vertices and cap L, the independent dynamic program uses O(V² L²) exact integer updates and O(V² L) storage. The search also stores traceback steps. Arithmetic is bounded by testing L times the witness 1-norm plus its denominator below 2^57 before signed int64 updates. This protects the finite search and does not remove the exponential dependence on r. Global direction enumeration can dominate at larger widths, with up to cubic many rows in the number of simple cycles. For r=4, 17 anchored and 561 best-affine directions remain after deduplication and sign normalization. No large-width tractability claim follows. The universal proof in THEOREMS.md has no finite arithmetic cap.

The initial unrestricted classification took about 3.49 s. Fourteen solves used 647 floating LP proposals plus exact validation, about 2.55 s summed in-process with peak process RSS 69,608 KiB. The independent verifier's two runs took respectively 1.28/1.19 s for the classification, 0.61/0.56 s for sharp certificates including rejected changes, and 0.36/0.42 s for padding. Peak verifier RSS was 27,976/27,980 KiB. Raw data and software versions are specific to this host. No measured solver timeouts or integer overflows occurred. Failed candidate inequalities are retained in timings.json. Observable width, resolution of rational coefficients and matrix size grow differently. No runtime comparison against other research arms is attributed to this track.

## Prior art and attribution

[Hattori and Takesue](https://doi.org/10.1016/0167-2789(91)90150-8) and [Pivato](https://arxiv.org/abs/math/0111014) develop local characterizations and tests for conservation. [Baird and Fagin](https://leemon.com/papers/2007bf.pdf) classify cellular automaton conservation functions at high orders. [Fukś and Haroutunian](https://arxiv.org/abs/0711.1338) discuss rule 14 and traffic coding. The [Takesue abstract](https://www.oldcitypublishing.com/journals/jca-home/jca-issue-contents/jca-volume-3-number-2-2008/jca-3-2-p-123-144/) cautions against novelty for exact single-invariant classification. [Bochi and Zhang](https://arxiv.org/abs/1501.00961) use de Bruijn graph circulation geometry in ergodic optimization. LP duality, max-plus path computation, Boolean polynomial elimination and cycle splitting are established methods. Restricted periodic-orbit testing is also related to [abelian Livšic theorems](https://arxiv.org/abs/2410.17104), with different spaces and hypotheses.

A focused search on fixed-density periodic tests, elementary cellular conservation, finite critical rings, restricted-period cohomology and local observables did not establish priority for the sharp balanced-period threshold, the exact finite-defect LP constants or the improvement to the PR 23 estimates. The older uniqueness literature has not been exhaustively checked. The strongest candidate to submit for independent scrutiny is the explicit threshold N≥2R for a single balanced orbit length and arbitrary binary window densities. The corollary for arbitrary finite-radius maps is a direct application. All paper claims remain provisional for historical novelty. Prior-art checks and replication by a second implementation do not constitute independent external peer review.
