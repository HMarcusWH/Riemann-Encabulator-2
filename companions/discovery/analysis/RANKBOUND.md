# Trace and signature bound for a hidden positive component

This profile accepts finite rational outer-product data. It certifies a lower bound on the rank of a positive component from four aggregate quantities. In an explicitly given matrix this is often weaker than Gaussian elimination. Its extra content is that the bound holds uniformly over all compatible hidden decompositions.

## Contract

Use a goal of kind **trace-rank**. The five required fields are kind, dimension, signal, plus and minus. The three arrays consist of vectors in the ambient space. An empty array contributes zero. Each scalar is a reduced signed rational string with positive denominator and integers written without a slash. For instance,

~~~json
{
  "kind": "trace-rank",
  "dimension": 4,
  "signal": [["1", "0", "0", "0"], ["0", "1", "0", "0"], ["0", "0", "1", "0"]],
  "plus": [["0", "0", "0", "3"]],
  "minus": []
}
~~~

Let $A$ be the sum of $vv^T$ over signal rows, and $B$ the sum over plus rows minus the sum over minus rows. The data give

$$a=\operatorname{tr}A,\quad b=\operatorname{tr}B,\quad F=\|A+B\|_F^2,\quad p=\min(n,\#\text{plus rows}).$$

The construction ensures $A\succeq0$ and $n_+(B)\le p$ by restricting to the orthogonal complement of the plus rows. The receipt's **rank_lower** holds for the input and for **every** equal-dimensional Hermitian pair $(A',B')$ satisfying

$$
 A'\succeq0,\qquad
 \operatorname{tr}A'\le a,\qquad
 \operatorname{tr}(A'+B')\ge a+b,\qquad
 \|A'+B'\|_F^2\le F,\qquad n_+(B')\le p.
$$

Here $n_+$ counts strictly positive eigenvalues with multiplicity. An application to a separately measured object must establish these inequalities for it. The executable authenticates the input factor representation. It makes no analytic number theory conclusion.

## Evidence and derivation

The fixed rule uses the rank–trace lemma in Anthropic's paper, Lemma 3.2. The corresponding informal note labels it Lemma 3.4. The pinned Zeta23 source attributes the formalization to Anthropic and gives both the general coefficient theorem **RHLinalg.rank_trace_ineq** and **RHLinalg.rank_trace_ineq_two**. The candidate here optimizes the relative weight as well as that existing common scale. The proof below works directly with spectral overlaps. Historical priority for this variation is unassessed. The existing Lean declarations establish the source theorem at relative weight two. The additional relative weights have a mathematical derivation and software checks here, with formal refinement still open. [Anthropic announcement, 10 August 2026](https://www.anthropic.com/research/riemann-zeta) · [Paper, pp. 5–6](https://assets.claude.com/95c246936988e43127bc6b2ceb7077c1dad2d68e.pdf) · [Informal note, p. 5](https://assets.claude.com/23455459f8832d06bb175cc0f88d019aed962ef8.pdf) · [Zeta23 RankTrace.lean at f6471f0, blob 987231791483dc7626c30f78ba83ee3244894cde](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean)

Choose $t>0$ and relative weight $\lambda\ge1$. For $x\ge0$ and real $y$,

$$
2t(x+\lambda y)-t^2(x+y)^2\ \le\ {\bf 1}_{x>0}+\lambda^2{\bf 1}_{y>0}.
$$

When $y>0$, replace $x+\lambda y$ by the upper bound $\lambda(x+y)$ and complete a square. For $y\le0$ and $x>0$, use $x+y$ instead and complete the unit square. For $y\le0$ and $x=0$, the left side is nonpositive.

Let $x_i,y_j$ be eigenvalues of $A',B'$ with corresponding orthonormal eigenbases $u_i,v_j$. Sum the scalar inequality with doubly stochastic weights $|\langle u_i,v_j\rangle|^2$. The quadratic term sums to $\|A'+B'\|_F^2$ by expanding the mixed trace. This works without simultaneous diagonalization. Since $\operatorname{tr}A'+\lambda\operatorname{tr}B'=\lambda\operatorname{tr}(A'+B')-(\lambda-1)\operatorname{tr}A'\ge a+\lambda b$, the source assumptions imply

$$
\operatorname{rank}A'\ \ge\ 2t(a+\lambda b)-t^2 F-\lambda^2p.
$$

If $F>0$, optimization over $t>0$ gives the supremum $(a+\lambda b)_+^2/F-\lambda^2p$. If the maximizing scale is zero take a limit from above. If $F=0$ return the trivial zero lower bound. In all cases round the lower bound upwards to an integer and take its maximum with zero.

For $b\le0$ the optimized expression is nonincreasing in $\lambda$ and $\lambda=1$ suffices. For $b>0$ put $D=pF-b^2$. In an eigenbasis of $B$, each positive eigenvalue $y_j$ contributes a diagonal square at least $y_j^2$ to the squared norm of $A+B$. Cauchy–Schwarz then gives $pF\ge(\sum_{y_j>0}y_j)^2\ge b^2$. Equality requires no negative eigenvalues and all diagonal entries of $A$ zero, hence $A=0$ by positivity. In this equality case the score is zero for all weights. For $D>0$ the score is the concave quadratic $(a^2+2ab\lambda-D\lambda^2)/F$. The optimum is $\max(1,ab/D)$.

The profile records the original rule at $t=1,\lambda=2$, its common-scale optimum at $\lambda=2$, and the common-scale optimum at $\lambda=1$. For the displayed example $a=3,b=9,F=84,p=1$. These controls certify 0, 2 and 1 respectively. The optimized relative weight 9 certifies 3, exactly the rank of the supplied signal. More generally take orthogonal projections $P,Q$ with $PQ=0$ and positive ranks $r,p$, and let $A=P,B=sQ$ for $s\ge1$. The optimized weight $s$ attains $r$. This proves sharpness on that family. If the negative channel cancels the positive signal completely, aggregate data can admit rank zero. A positive certificate may also weaken if the input contains redundant plus vectors.

## Replay and limits

The proposal computes the full sum entrywise. Replay independently reconstructs the squared norm from signed squared inner products of the factor rows and checks the optimal weight via the derivative at one. Both paths use the same rational parser, scalar bound and receipt serializer. The SHA-256 digest binds the canonical input encoding, including the factor order. Each path checks the original source fields. The tests independently compute the signal rank by exact elimination and check both source and receipt mutations.

Dimensions are 1–24. There are at most 64 factor rows across all three arrays. Each scalar has at most 22 characters and at most 32 bits in each of its numerator and denominator. The least common denominator fits 64 bits. These ceilings bound the integer products in the two moment algorithms. All noninteger arithmetic uses exact rational operations. Run **python -B -m unittest -v test_rankbound** in this directory. The randomized checks use a fixed seed and provide regression coverage. They are exploratory and separate from held-out data.

## Certifying a smaller cap from the positive span

Repeated or proportional positive rows can weaken the default cap even when their Gram matrix is unchanged. Add `"positive_cap":"span-v1"` to a `trace-rank` goal to request a verified factorization. Omit the field for the original row-count rule and receipt format.

~~~json
{
  "kind": "trace-rank", "dimension": 4, "positive_cap": "span-v1",
  "signal": [["1","0","0","0"], ["0","1","0","0"], ["0","0","1","0"]],
  "plus": [["0","0","0","9/5"], ["0","0","0","12/5"]],
  "minus": []
}
~~~

Here $(9/5)^2+(12/5)^2=9$. Counting rows gives $p=2$ and an aggregate minimum of zero. The span witness `{"columns":[3],"R":[["0","0","0","1"]]}` establishes $p=1$, restoring the minimum of three.

Write $V$ for the matrix of all supplied plus rows. For $k$ distinct column numbers $J$ in ascending, zero-based order, replay reads $C=V[:,J]$ from the authenticated goal. The `trace-rank-span-v1` moments receipt carries $J$ and a $k\times n$ rational matrix $R$. Replay checks $R[:,J]=I_k$ and every entry of $V=CR$ after clearing denominators. Thus $\operatorname{rank} V\le k$. The form of $B$ is nonpositive on $\ker V$, so $n_+(B)\le k$. No comparison with the proposer's elimination is required. The empty witness works exactly when every positive row is zero. An upper bound suffices even if a different basis would be smaller.

The [aggregate optimum](OPTIMALITY.md) is recalculated at this certified $p=k$. The stronger result applies to the actual factors, and to hidden objects that independently satisfy the stronger cap. Scalar measurements alone cannot justify narrowing the class. The Rust scalar checker relies on the caller for this premise.

### Limits and regression cases

The verifier requires $k\le\min(n,\#\text{plus rows})$. Each reduced entry of $R$ has at most 1,500 characters. Each numerator and the least common denominator of all entries fit 2,400 bits. To see why the proposer fits, clear a common denominator of the input. The resulting integer entries have magnitude below $2^{96}$. A nonsingular pivot minor gives one common denominator for the reduced basis by Cramer's rule. The absolute numerator and denominator bounds are at most $24!\,2^{96\cdot24}<2^{2400}$. Verification adds at most $64\cdot24^2$ integer products to the usual moment computation. The analytical envelope limits still apply to the entire batch.

The [regression tests](test_rank_extensions.py) split each $v$ into $(3/5)v$ and $(4/5)v$ in the [216 seeded fixtures](qualify.py). Among 134 nonempty splits, 84 row-count bounds weakened, including 75 that dropped to zero. The span replay recovered all 84 and preserved all 82 empty controls. Measured across all 216 variants, the median canonical envelope grew from 510 to 585 bytes and the largest from 581 to 1,960 bytes. This fixture set tests representation changes. It provides no general speed estimate.

Run `python3 -B -m unittest -v test_rank_extensions.PositiveSpan` in this directory.
