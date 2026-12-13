# Independent mathematical review of rules 12 and 14

## Verdict

The component, mixed-update and common finite-range claims in [the scale study](scale/README.md) hold under its stated conventions. The strongest conclusion here needs only rule 14 on one density sector. The argument below also covers continuous observables with no fixed finite window.

This was a second AI analysis after the pair was selected and the conjectures were visible. It uses prior work on rule 14. It is outside the discovery score. The proofs on this page are mathematical arguments. The Lean file in the scale study checks a smaller set of local and conservation statements. No claim of historical priority follows from this review.

## Rule 14 on a single sector determines all additive invariants

Let $x$ be a binary word of length $n\ge1$, understood periodically with labeled sites. Let $S(x)$ count its cyclic occurrences of $10$. Set

$$
(Bx)_i=(1-x_{i-1})(x_i\lor x_{i+1}).
$$

For any real continuous function $f$ on the two-sided binary full shift with its product topology, write $H(x)$ for the sum of $f$ over all $n$ translates of the periodic extension of $x$, counting multiplicity. For instance, if $f$ uses the next $r$ symbols then $H$ is its usual cyclic window sum, including when $r>n$. Define three averages

$$
a=H(0),\qquad b=H(01)/2,\qquad c=H(0011)/4.
$$

**Claim.** Assume only $H(Bx)=H(x)$ on all words with $4S(x)=n$. Then for every length and every word,

$$
H(x)=an+2(b-a)S(x).
$$

Conversely these sums are conserved on all sectors, even with arbitrary spatial and temporal mixtures of rules 12 and 14. This determines the sums. Different local functions can have the same sums, for example after adding a telescoping difference.

### 1. Reduction to traffic

Write $W(u,v)=u(1-v)$. If the central input is 1, the current output equals the complement of the left input and the next output is zero. If the central input is 0 and produces 1, the next input is 1 and also produces 1. These facts hold independently at each site for either rule 14 or rule 12, the latter given by $(1-x_{i-1})x_i$. Consequently for any mixed output $y$,

$$
W(y_i,y_{i+1})=(1-x_{i-1})x_i.
$$

This proves conservation since a cyclic word has as many rises as falls. It also implies there is no output triple $111$. Indeed consecutive ones in the output require central inputs $0,1$, which force the following output to be zero.

Let $D_i(x)=[x_{i-1}=x_i]$ and let $T$ denote elementary rule 184, with local function $T(l,u,v)=l(1-u)+uv$. For four consecutive input bits $p,q,s,t$ at sites $i-2$ through $i+1$,

$$
D_i(Bx)-(T(Dx))_i=qs(p-t).
$$

One direct check uses $q,s$ in order $00,01,10,11$. The first expression before subtraction has values $1-t,1-p,p,p$ and the second has values $1-t,1-p,p,t$. This is the local relation from Fukś and Haroutunian [2]. It fails on $0111$ and $1110$. Both are excluded after one application of $B$. Hence $D(Bx)=T(Dx)$ from that point on. Since $D(x)$ has $n-2S(x)$ ones, the critical condition $4S(x)=n$ gives half filling.

### 2. Explicit convergence bound

Rule 184 moves each 1 one site to the right exactly when that site was vacant. On a ring with $q$ particles and $q$ zeros, label the particles in cyclic order. Let $g_i$ count the zeros from particle $i$ to its successor. Order is preserved and the gaps evolve by

$$
g_i'=g_i-[g_i>0]+[g_{i+1}>0],\qquad
g_i'-1=(g_i-1)_+-[g_{i+1}=0].
$$

The positive units in $g_i-1$ stay at index $i$. Each negative unit moves one index backward and cancels one positive unit if present. There are equally many of both since the gaps sum to $q$. Any negative unit surviving $q-1$ moves would have visited every index, including its starting index. A surviving positive unit would have occupied the same index throughout. The two could not both survive. Thus after at most $q-1$ steps every gap is one, giving an alternating word.

Apply this to $D(Bx)$ with $q=n/2$. An alternating equality sequence means $x_{i+2}=1-x_i$ for the word being decoded. Its four possibilities are the rotations of repeated $0011$. The critical word therefore reaches this family in at most $n/2$ steps of $B$, including the initial step. Rotation invariance and the hypothesis imply $H(x)=nc$ throughout that sector.

### 3. Padding and the boundary error

Fix any $x$, let $k=S(x)$ and rotate $x$ to begin with zero if possible. For each positive even integer $m$, form the word

$$
Y_m=x^m\,0^{4mk}\,(01)^{mn/2}.
$$

Its length is $m(2n+4k)$. The count is $mk+mn/2$, exactly one quarter of its length. Indeed when $x$ contains a zero all nonempty blocks start with zero, so joining them preserves the individual closing-edge contributions. If $x$ consists entirely of ones, the middle block is empty and the join from ones into the alternating block replaces the one lost fall at the other join. The initial rotation matters. For $x=10$ and $m=2$ without rotation, the padded length is 16 and the count is 3 instead of 4.

For a width-$r$ function, replacing the three pieces by their own periodic extensions affects at most $3(r-1)$ window starts. The comparison counts each piece once with its proper multiplicity, so

$$
\left|H(Y_m)-m\{H(x)+4ka+nb\}\right|
\le 6(r-1)\lVert f\rVert_\infty .
$$

The same estimate holds for any interval of $r$ coordinates after translating the function, since a cyclic sum is unchanged by this translation. For continuous $f$, fix $\delta>0$ and choose a window function $h$ with $\lVert f-h\rVert_\infty\le\delta$. Such approximations follow from uniform continuity on the compact shift space. Apply the comparison above to $h$ only. Replacing $h$ by $f$ on both sides costs at most $2m(2n+4k)\delta$. Divide by $m$, send $m$ to infinity, then let $\delta$ decrease to zero. This needs no invariance of the approximants.

Since $Y_m$ is critical, the resulting equality is

$$
(2n+4k)c=H(x)+4ka+nb.
$$

Taking $x=0$ gives $2c=a+b$. Substitution proves the claim, including short and saturated rings. No connectivity hypothesis for the pair is required.

## Checks on the graph statements

- **Mixed maximality.** On a five-site ring altering a single output bit changes its two incident contributions to $S$ by zero exactly when its two output neighbors differ. Under rule 12 those neighbors are $(1-p)l$ and $(1-u)v$ for input context $p,l,u,v,t$. The two neighbors differ for both choices of $p$ if and only if $(l,u,v)=(0,0,1)$. This gives precisely the two admissible elementary rules if rule 12 is mandatory. The condition concerns arbitrary synchronous choices of rules. Updating one cell while leaving the others unchanged is a different operation.
- **Uniform currents alone are insufficient.** Rule 15 outputs $1-l$. Under uniform use it satisfies the very same two-edge identity as 12 and 14. Substituting it at just one site on $00000$ creates one fall. This counterexample distinguishes the mixed theorem from an inference based solely on matching currents.
- **Weak and directed connectivity.** Rule 12 sends every word to its set of run starts. For $k>0$ label these starts cyclically and subtract two from each successive distance. A left move consumes one available unit of slack and passes it to the next gap. Units can be routed forward to any specified gap. With positive total slack, one circuit also translates the entire set one step, settling the phase of the labeled ring. For one start this is just translation on a ring of length at least three. At zero slack the two alternating words are separately fixed. At $k=0$ both constants lead to zero.
- **Realizing the moves.** For global rules the preimage in the scale proof supplies an undirected path. For spatial choices one rule 14 site immediately left of the movable start, followed by global rule 12, supplies a directed path. Every target avoiding cyclic $111$ can be reconstructed from its isolated run ends by extending double runs to the left. This proves the closed communicating classes in the graph of all masks. It gives no guarantee of recurrence along an arbitrary fixed schedule. Global switching preserves three-periodicity, so $100100$ cannot reach $101000$ in that model despite equal run counts and no $111$.
- **Index convention.** A shifted version of the update preserves the local exclusions and cyclic sums, but swaps the alternating words. The graph theorem uses the centered convention. Treating the Lean indexing shift as immaterial to the labeled graph would be an error.

## Reproducible attempts to falsify the proof

Run `python -IB rule14.py` here. It generates Wolfram truth tables directly and imports no code from the scale study. The run checked all 16 four-bit contexts and 32 five-bit contexts. Half-filled rule 184 reached alternation in at most $q-1$ steps on all 66,196 words with one to nine particles. For rule 14 the critical first-hitting times were as follows.

| Length | Critical inputs | Maximum steps | Inputs attaining maximum |
|---:|---:|---:|---:|
| 4 | 12 | 2 | 4 |
| 8 | 140 | 4 | 40 |
| 12 | 1,848 | 6 | 504 |
| 16 | 25,740 | 8 | 6,864 |

The script also checked 510 padded relaxations for all input lengths through eight. For the same words, three multiplicities and widths one through nine gave 13,770 comparisons of full window histograms. Their absolute differences summed to at most $6(r-1)$, which tests the interface bound for every local function of sup norm at most one. The two longest multiplicities gave identical signed boundary errors. Exhaustion supports these intermediate lemmas only at the reported sizes.

## Relation to earlier work

1. H. Fukś, [Second order additive invariants in elementary cellular automata](https://arxiv.org/abs/nlin/0502037), table 1 and sections 4–5. The density and common uniform current of rules 12 and 14 were already tabulated, as was the same pair for rule 15. The current sign depends on subtraction convention.
2. H. Fukś and J. Haroutunian, [Catalan numbers and power laws in cellular automaton rule 14](https://arxiv.org/abs/0711.1338), theorem 3.1, lemma 3.2 and its proof. These give the excluded output block and the local comparison to rule 184. The extension to all inputs after one step follows directly from the displayed difference in their proof.
3. S. Takesue, [Characteristic Dynamics of Elementary Cellular Automata with a Single Conserved Quantity](https://www.oldcitypublishing.com/journals/jca-home/jca-issue-contents/jca-volume-3-number-2-2008/jca-3-2-p-123-144/), Journal of Cellular Automata 3 (2008), 123–144. The publisher abstract discusses uniqueness and density classification. I could not inspect the full article. The later [chapter on nonequilibrium phase transitions](https://pdfs.semanticscholar.org/b20d/0120b05823a5bda725af94321ba1b7c24cd0.pdf), section 2 and table 1, lists rule 14 as having one conserved quantity while referring to calculations at ranges six and nine. Its density of unequal edges sums to $2S$.
4. L. Baird and B. Fagin, [Conservation Functions for 1-D Automata](https://www.oldcitypublishing.com/journals/jca-home/jca-issue-contents/jca-volume-3-number-4-2008/jca-3-4-p-271-288/), Journal of Cellular Automata 3 (2008), 271–288. Their classification extends through order 16. The [author manuscript](https://www.researchgate.net/publication/220440960_Conservation_Functions_for_1-D_Automata_Efficient_Algorithms_New_Results_and_a_Partial_Taxonomy) gives the separate rule 12 and 14 entries in tables 1–3.

A bounded search does not resolve priority for the single-sector theorem, the continuous extension or the mixed graph classification. The finite-order search and individual rule invariant are established prior art.
