# Hidden rank with multiple disturbances and a positive spectral tail

How much can a little unmodelled positive trace change a rank inference? In the [original example](../../../companions/discovery/analysis/OPTIMALITY.md), the signal must have rank at least three. Positive trace of just $6-4\sqrt{2}$ beyond the leading disturbance eigenvalue makes rank one possible. We derive the exact threshold and extend the method to multiple disturbances.

Run from the repository root with Python 3.12 and the standard library.

~~~sh
python3 -IB research/kits/spectral/replay.py
~~~

[Eight goals and receipts](examples.json) · [Research solver and checker](spectrum.py) · [Independent comparisons](replay.py) · [Earlier hidden-rank solver](../../../companions/discovery/analysis/minrank.py)

## Measurements and examples

Write $S=A+B+\sum_i X_i$ for Hermitian matrices of size $n$. The signal $A$ is positive semidefinite with trace at most $a$. The goal is the minimum possible rank of $A$.

- **Main disturbance.** The sum of the positive eigenvalues of $B$ after the largest $p$ positive ones is at most $\rho$. Missing eigenvalues contribute zero. This includes the original positive-index bound at $\rho=0$.
- **Other disturbances.** Each $X_i$ has at most $r_i$ positive eigenvalues and $\operatorname{tr}(X_i)_+\le b_i$, where the subscript means the matrix positive part. Negative eigenvalues have no separate budget.
- **Observations.** The trace of $S$ is at least $T$ and $\sum_j |\lambda_j(S)|^q\le F$. With $q=2$ this is the squared Frobenius bound. All budgets and caps are nonnegative. Matrices need not commute.

| Goal | Inputs | Exact minimum rank |
| --- | --- | ---: |
| Original | $n=4,p=1,a=3,T=12,q=2,F=84$ | 3 |
| Allow leakage | Same, $\rho=1$ | 1 |
| Multiple | $n=7,p=1,a=6,T=14,\rho=1/2$, extra pair $(3,3)$, $q=2,F=83/2$ | 2 |
| Cubic | Same matrices, $q=3,F=147$ | 3 |
| Billion | $n=10^9,p=100,a=T=100,q=2,F=1/100$ | 999,900 |
| Billion with leakage | Same, $\rho=1$ | 980,001 |

Unspecified tail and extra budgets are zero. At the last optimum, the least spectrum has 980,101 entries equal to $99/980101$ and the remaining 999,019,899 equal to $1/999019899$. A single unit of allowed leakage reduces the forced rank by 19,899. These are aggregate inferences. A fixed measured matrix or extra symmetry may restrict the available decompositions.

## Theorem 1. Least spectrum for all convex losses

Fix a trial rank cap $r$ for $A$ and put $t=\max(T,0)$. At $t=0$ use the zero matrices. Otherwise make a list of pairs $(d_i,c_i)$ with the signal pair $(r,a)$, the other disturbance pairs and a tail pair $(n,\rho)$. Discard zero dimensions and sort the list by decreasing $c_i/d_i$. The $p$ unrestricted directions are separate.

If $p=0$ and the sum of remaining caps is below $t$, the trace is impossible. In all other cases form the least concave majorant on $[0,n]$ of the points $(0,0)$ and $(n,t)$ together with

$$
\left(k_j,\ t-\sum_{i>j}c_i\right),\qquad
k_j=p+\sum_{i=1}^{j}d_i,\qquad 0\le k_j\le n .
$$

Include the empty prefix $j=0$. Let $h$ be its slopes on the $n$ unit intervals, stored as runs of equal values. This nonnegative decreasing spectrum is attainable. Every feasible sum has singular values whose first $k$ terms sum to at least $\sum_{\ell=1}^{k}h_\ell$ for every $k$. Consequently, the same $h$ minimizes every sum of convex nondecreasing functions of the singular values with a common summand function, including all powers $q\ge1$.

The search tests $\sum h_j^q\le F$ and bisects over $0\le r\le n$. Feasibility is monotone by inclusion of the matrix classes. For $g$ pairs, one test needs $O(g\log(g+1))$ rational comparisons and arithmetic operations at fixed power. Neither the solver nor verifier creates $n$ entries. Bit costs depend on the input rationals.

### Necessity and a stability bound

Split $B$ into its largest $p$ positive directions, the positive tail, and its negative part. Take a subspace of dimension $k_j$ containing the unrestricted directions and the positive ranges of the first $j$ groups. On its orthogonal complement the trace of the sum is at most the remaining budget. Hence the trace on the subspace is at least $t-\sum_{i>j} c_i$. The sum of the largest $k_j$ eigenvalues dominates that compression trace by the spectral theorem. In fact the same argument works for every subset of groups.

The cumulative sums of the decreasing signed eigenvalues $s$ are concave and their endpoint is at least $t$. They therefore dominate the majorant. The slopes of the majorant decrease and are nonnegative since all data heights are at most the final height. Partial sums of decreasing singular values dominate those of $s$. This gives the convex-loss conclusion by weak majorization. For example, each positive-part sum $\sum_i(x_i-u)_+$ is the maximum of the prefix sums less $ku$ over $k$, including zero. Piecewise linear interpolation on the finitely many singular values represents the convex loss using these functions and a nonnegative linear coefficient.

There is also a quantitative statement. Put $\Delta_k=\sum_{i\le k}(s_i-h_i)$ and $h_{n+1}=0$. Summation by parts gives

$$
\|S\|_F^2-\sum_i h_i^2
=\sum_i(s_i-h_i)^2+2\sum_{k=1}^n(h_k-h_{k+1})\Delta_k .
$$

Both terms are nonnegative, so Frobenius slack bounds squared spectral error, even for indefinite sums. This argument uses $T>0$. At $T\le0$ the squared-error bound holds directly with $h=0$.

### Attainment and why sorted prefixes suffice

Give the free group $p$ slots with no cap and each other group $d_i$ slots of cap $c_i/d_i$. Fill every slot to the same level, clipped at its cap, choosing the level so their total is $t$. Existence follows by continuity and the trace test. Denote the decreasing slot values by $\mu$. Pad $h$ and $\mu$ with zeros to the same length.

At every strict drop in $\mu$, all slots to the right have saturated their caps. The prefix sum there equals the corresponding point height, or is bounded by $t$ beyond dimension $n$. At the end of the positive slots this includes the height $t$. Concavity between these indices implies that $h$ majorizes $\mu$. Equal cap densities can be ordered arbitrarily because no strict drop separates them. This proof applies to any nonnegative decreasing candidate of total $t$ satisfying the displayed sorted inequalities.

By the finite Schur–Horn theorem there is a positive semidefinite Gram matrix with diagonal $\mu$ and eigenvalues the padded $h$. Its rank is at most $n$. Factor it into vectors in dimension $n$. The sum of their outer products has spectrum $h$, and grouping vectors by their slots gives the required rank and trace caps. Combine the free group and the tail into $B$. Compressing onto the complement of the free group's range shows that the positive trace beyond $p$ is at most $\rho$. This constructs an admissible sum. The scalar receipt certifies existence by this theorem. It does not supply the frame coordinates.

**Why orthogonal blocks can fail.** In dimension two take three rank-one groups with trace caps 2, no unrestricted directions, $t=6$ and $F=18$ at power two. Three length-$\sqrt2$ vectors at angles $0,120,240$ degrees have outer products summing to $3I$. For simultaneous diagonal matrices all three positive traces must be 2, leaving no negative part. The best common diagonal is $(4,2)$ with energy 20. The example shows why overlapping directions matter when the sum of the rank caps exceeds dimension.

## Theorem 2. Exact leakage needed for a prescribed rank

Assume no extra disturbances, $q=2$, $r+p\le n$ and $F\ge t^2/n$. The last condition is necessary even with unlimited leakage. Put $d=n-p-r$. Then the smallest permissible tail budget is

$$
\rho_{\min}=\max\left(0,\ \max_{0\le x\le1}
\left[\frac{t(d+rx)}n-ax-
\sqrt{(F-t^2/n)\left(d+rx^2-\frac{(d+rx)^2}n\right)}\right]\right).
$$

**Proof.** Consider any real vector $y$ with sum $t$ and squared norm at most $F$. Write $M,W$ for its sums on the middle $r$ and last $d$ coordinates after the initial $p$ entries. We seek such a vector satisfying $W\le\rho$ and $M+W-a\le\rho$.

These conditions are necessary for feasibility using an attaining spectrum of Theorem 1 and its subset inequalities, for the empty subset and the signal group alone. They are sufficient too. Sorting any such vector decreases its two trailing sums. Its concave prefix polygon then dominates every required point, since a subset containing the tail group reaches or exceeds dimension $n$. The stability identity above, applied to this vector, shows the least spectrum fits the energy budget. This reasoning also covers zero ranks via the stronger of coincident cuts.

The pairs $(W,M+W-a)$ form a compact convex set. It meets the square $(-\infty,\rho]^2$ exactly when the minimum of every weighted average $W+x(M-a)$ is at most $\rho$. Otherwise a strict separating functional exists and must have nonnegative coefficients because the square extends indefinitely downwards. Normalize their sum to one. The vector domain is a ball of radius $\sqrt{F-t^2/n}$ about the uniform vector in the trace hyperplane. Projecting the coefficient vector with entries $0,x,1$ onto the zero-sum subspace gives squared norm $d+rx^2-(d+rx)^2/n$. Cauchy–Schwarz with equality gives the formula.

**Exact decision.** Subtract the candidate $\rho$ from the affine term, calling the result $L(x)$. Violation requires both $L(x)>0$ and the radicand minus $L(x)^2$ to be negative. The latter is quadratic and is nonnegative wherever $L(x)=0$. It suffices to check 0, 1 and an interior minimum of that quadratic when present. The function **permits_tail** therefore needs at most three rational evaluations and no square root.

**An interior obstruction.** For $n=4,p=r=1,a=3,t=12,F=84$, the affine term is 6 and the radicand is $48(1-x+3x^2/4)$. Each endpoint allows zero leakage. The strongest obstruction at $x=2/3$ forces $\rho\ge6-4\sqrt2$. Equality is attained with eigenvalues $3+4\sqrt2,3,3-2\sqrt2,3-2\sqrt2$. Put the second coordinate into the signal and all others into $B$. Replay checks both sides at 0.343145 and 0.343146.

## Reproduction and limits

The research API accepts the fields in [examples.json](examples.json). Use reduced rational strings for the budgets and trace, JSON integers for dimensions and powers, and a list of rank and positive-trace pairs for **other**. The code supports integer powers 1 through 16. The symbol **tail** means $\rho$, and **budget** means $F$. Use **propose(goal)** to produce a receipt, then **verify(goal, proof)** to check it. A null result denotes infeasibility.

The receipt gives the optimal spectrum at the claimed rank and a strict obstruction at its predecessor, or at $n$ for infeasibility. The checker verifies trace, order, every required prefix and equality to a supporting data point at every interior corner. Concavity between those corners forces minimality. Replay also checks the following.

- 4,403 comparisons with the original aggregate proposer and verifier, including the three shipped samples.
- 1,437 trial capacities from 256 deterministic multi-group cases, compared to a slow all-subsets construction and explicit slot majorization checks.
- 8,568 comparisons between the forward and inverse tests, including zero dimensions for individual groups.
- Eight regenerated receipts and 28 deliberate changes rejected.

The new theorem uses classical spectral variational principles, Schur–Horn and majorization. Related work includes [Massey, Ruiz and Stojanoff on optimal frame completions](https://arxiv.org/abs/1302.3859). The contribution examined here is their application to grouped upper bounds, positive tail uncertainty and the inverse rank threshold. Priority remains open. This research path extends the [aggregate argument](../../../companions/discovery/analysis/OPTIMALITY.md) without imposing its optional eigenvalue multiplicity restriction. The Python replay checks exact scalar certificates. The matrix reductions are written proofs. There is no new Lean declaration, Rust interface or claim about the unbounded spectral estimate.
