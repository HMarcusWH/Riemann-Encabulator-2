# The least rank forced by partial information

## Problem

For $1\le n$, $0\le p\le n$ integers and real $a,F\ge0$, $T\in\mathbb R$, minimize the rank of $A$ over Hermitian matrices $A,B$ of dimension $n$ subject to

$$
 A\succeq 0,\quad \operatorname{tr}A\le a,\quad
 \operatorname{tr}(A+B)\ge T,\quad
 \|A+B\|_F^2\le F,\quad n_+(B)\le p .
$$

Here $n_+$ counts positive eigenvalues with multiplicity. The four measurements are one-sided. The trace of $A$ is an upper bound, the trace of the sum is a lower bound, and $F$ bounds the **squared** Frobenius norm. Changing one to equality or specifying the full matrix may change the answer. The input format is illustrated by [case 29](../../../qa/analysis/samples/29-hidden-rank.goal.json). Inputs use reduced rational strings for a,T,F and JSON integers for n,p. The implementation caps n at one billion, with arithmetic on scalars alone.

## Exact solution

Put $t=\max(T,0)$. At $t=0$ the zero pair suffices. For each integer $0\le r\le n-p$ put

$$
 E_r=\min_{0\le x\le\min(a,t)}
 \left(\frac{x^2}{r}+\frac{(t-x)^2}{p}\right).
$$

Use zero for $0^2/0$ and infinity for a nonzero numerator over zero. **The least feasible rank is the first $r$ with $E_r\le F$.** If none exists the measurements are incompatible. For $r,p>0$, the minimizer is $x=\min(a,tr/(r+p))$. With $r=0$ it must be zero, and with $p=0$ it must be $t$ and satisfy the trace cap. The case $r=p=0$ requires $t=0$. These conventions handle all endpoints. The search is monotone because increasing the rank capacity never increases the cost.

### Necessity

Assume $T>0$. Take an $(n-p)$-dimensional subspace $U$ where $B$ is nonpositive, available by the spectral theorem. In the orthogonal split write the diagonal compressions of $S=A+B$ as $C,D$. The number of strictly positive eigenvalues of $C$ is at most $\operatorname{rank} A$, since $C\preceq A|_U$ in the sense of compression. If $C_+$ is its positive part, then

$$
 y=\operatorname{tr}C_+\le\operatorname{tr}A\le a,\qquad
 y+\operatorname{tr}D\ge T .
$$

The first trace inequality follows by summing on the positive eigenvectors of $C$ and using positivity of $A$ on the omitted directions. Put $r=\min(\operatorname{rank}A,n-p)$. Cauchy–Schwarz on the two spectra and the nonnegative contribution of the off-diagonal blocks yield

$$
 F\ge\|S\|_F^2\ge y^2/r+(\operatorname{tr}D)^2/p .
$$

If $y\le T$, take $x=y$ and use $\operatorname{tr}D\ge T-y\ge0$. If $y>T$, take $x=T$ and discard the nonnegative second term. This proves necessity, including for original ranks above $n-p$. The same argument works with a zero-dimensional block by the stated convention.

### Sufficiency and an independently checkable separating inequality

Use disjoint diagonal supports. Put $x/r$ on $r$ entries of $A$, $(t-x)/p$ on $p$ other entries of $B$, and zero elsewhere. An empty support contributes no term. The rank of $A$ is at most $r$, and the first feasible capacity gives the minimum. This constructs a real attaining pair even for the complex problem.

For any competing capacity $r$ and slopes $0\le u\le v$, the necessary energy satisfies

$$
 F\ \ge\ 2\big(vT-(v-u)a\big)-ru^2-pv^2 .
$$

Apply the scalar inequalities $2uy-ru^2\le\|C_+\|_F^2$ and $2v\operatorname{tr}D-pv^2\le\|D\|_F^2$ to the preceding compressions. Use $y\le a$ and $y+\operatorname{tr}D\ge T$. The receipt supplies slopes for capacity $k-1$ if the minimum is $k>0$. A strict excess over $F$ excludes every smaller rank. For positive capacities, taking $u=x/r$ and $v=(T-x)/p$ attains the minimum-energy expression. At zero signal capacity choose $u=v=T/p$ if $p>0$. With only signal capacity and $a\ge T$, use $u=v=T/r$. With both capacities zero and $T>0$, sufficiently large equal slopes suffice. If $p=0$ and $a<T$ the traces alone contradict feasibility.

The checker reconstructs the cost of the supplied diagonal pair and the strict separating inequality. It never searches over $r$. For infeasibility, it checks the same separation at $r=n-p$ or the direct trace contradiction. The source proof is in [minrank.py](minrank.py). The [formal modules](optimality-lean/README.md) prove scalar minimization, its quantitative gap and the dual inequality. The proof from Hermitian matrices to the scalar premises is the mathematical argument above and awaits formalization.

### Link to the weighted trace inequality

In [trace-rank](RANKBOUND.md), write $a=\operatorname{tr}A$, $b=\operatorname{tr}B$, $T=a+b$, $F=\|S\|_F^2$ from supplied factors. Taking $v=\lambda u$, $\lambda\ge1$, and maximizing in the common scale gives, for $F>0$,

$$
 r\ge \frac{(a+\lambda b)_+^2}{F}-p\lambda^2.
$$

Indeed $2u(a+\lambda b)\le F+(r+p\lambda^2)u^2$ for all nonnegative $u$. The extremal dual slopes give precisely this family when $u>0$. A vertical slope at $u=0$ follows by a limit. For nonzero $F$ and actual factor inputs, the implementation maximizes over $\lambda$ then rounds the lower bound up to an integer, with zero as the floor. It independently solves the aggregate problem and requires agreement. At $F=0$ an actual input has $S=0$ and the aggregate minimum is zero.

For $n=4,p=1,a=3,T=12,F=84$, choose $A=\operatorname{diag}(1,1,1,0)$ and $B=\operatorname{diag}(0,0,0,9)$. Capacity two would need energy at least $85.5$ by $u=3/2,v=9$. Capacity three is attained. At $F=83$ no pair in dimension four works. At complete cancellation $T=0$ the aggregate minimum is zero even if the original $A$ has full rank.

This result is a finite-dimensional derivation for the stated uncertainty class. The starting common-scale inequality is inherited from the Anthropic paper and its Zeta23 formalization. Related stability and moment refinements exist. Historical priority for this formulation is unassessed. [Paper, Lemma 3.2](https://assets.claude.com/95c246936988e43127bc6b2ceb7077c1dad2d68e.pdf) · [RankTrace.lean](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean) · [Related stability analysis](https://github.com/learademacher/ai-refines-ai-zeta-bound/blob/main/paper/riemann.tex)
