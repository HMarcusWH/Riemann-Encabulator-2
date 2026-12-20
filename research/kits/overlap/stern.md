# From common sites to moments of Stern’s triangle

Fix $k\ge1$. For each $d\ge0$, take ordered $k$-tuples of times from $0,\ldots,2^d-1$, allowing repeats. Discard tuples without a common site. If a surviving tuple has $2^j$ common sites, give it weight $z^j$. Let $B_d(z)$ be the sum of these weights, using $0^0=1$, and $F_z(t)=\sum_{d\ge0}B_d(z)t^d$.

At $z=1$ this counts compatible tuples. At $z=2$ it counts tuples with a distinguished common site. The following identity recovers the full intersection-size distribution from the second specialization.

$$
\boxed{F_z(t)=\frac{2F_2(t)}{z-(z-2)(1-t)F_2(t)}} .
$$

## Why Stern’s triangle appears

Count the rows containing a fixed site $x$. A time below $2^d$ picks any subset of the first $d$ powers of two. Each power is absent or used with either sign, and signs for a fixed time give distinct sites. Translating by $2^d-1$, the number of such rows is therefore the corresponding integer coefficient of

$$
\prod_{i=0}^{d-1}\left(1+X^{2^i}+X^{2^{i+1}}\right).
$$

These coefficients give Stanley’s one-seed version of Stern’s triangle. Summing their $k$th powers counts all ordered tuples with a marked common site. Thus $B_d(2)$ is exactly the classical moment sum. See [Stanley](https://arxiv.org/abs/1901.04647) and the [bijective proof for cubes](https://sites.math.rutgers.edu/~zeilberg/mamarim/mamarimPDF/bijstern.pdf).

## Transfer proof

Read the times one column at a time from the least significant bits. If the preceding column has $i$ ones, the $k-i$ rows with a zero must agree on their next digit by the [row theorem](README.md#signed-digits-become-subcubes). The other $i$ choices are unrestricted. Thus the transition to a column with $j$ ones has weight

$$
M_z(i,j)=\left[\binom ij+\mathbf1_{i<k}\binom i{j-k+i}\right] z^{\mathbf1_{j=k}} .
$$

Use zero for binomials outside their range. The fictitious previous column is all zeros, enforcing initial parity. Ending with zeros is always allowed. Therefore $B_d(z)=e_0^T M_z^d\mathbf1$. With $R_z=(I-tM_z)^{-1}$, every row of $M_z$ has last entry $z$ and its first row is $e_0^T+ze_k^T$. Consequently

$$
M_z-M_2=(z-2)\mathbf1 e_k^T,\quad
2t e_k^T R_2\mathbf1=(1-t)F_2-1 .
$$

Use $R_z=R_2+tR_z(M_z-M_2)R_2$. Multiplying on the left by $e_0^T$ and on the right by $\mathbf1$ gives

$$
F_z=F_2+t(z-2)F_z e_k^T R_2\mathbf1
   =F_2+\frac{z-2}{2}F_z\big((1-t)F_2-1\big).
$$

Solving for $F_z$ gives the boxed formula. Its denominator has constant term 2 and the derivation never divides by $z$, so it also covers $z=0$.

For instance, at $k=3$ the known cubic moment is $3\cdot7^{d-1}$ for $d\ge1$. Substitution gives $B_0(z)=1$, $B_1(z)=1+z$ and

$$
B_d(z)=(5+z)B_{d-1}(z)+(2z-4)B_{d-2}(z),\qquad d\ge2.
$$

At $z=1$ the first terms are $1,2,10,56,316$. At $z=2$ the classical moment formula returns.

## Hankel determinant corollary

Write $\Delta_n(F)=\det(f_{i+j})_{0\le i,j<n}$ for $F=\sum f_jt^j$. For $n\ge1$,

$$
\Delta_n(F_z)=(z/2)^{n-1}\Delta_n(F_2).
$$

Indeed $1/F_z=(z/2)/F_2+(1-z/2)(1-t)$. For any series $F$ with constant term 1, multiply its Hankel matrix on the left by the lower unitriangular Toeplitz matrix of $1/F$ and on the right by its transpose. In bivariate series this turns $(xF(x)-yF(y))/(x-y)$ into $(x/F(y)-y/F(x))/(x-y)$. The upper left entry is 1, all other entries in its row and column vanish, and the remaining block has entries $-[t^{i+j+2}]\,(1/F)$ starting at $i=j=0$. Every leading determinant is preserved by these triangular operations. The two remaining blocks differ by the scalar $z/2$, proving the formula. For nonzero $z$ the full Hankel rank, hence the minimum recurrence order from index zero, is unchanged. For $z=0$ the sum is constantly 1.

The calculation uses standard resolvent and reciprocal-series identities. Related background includes [Layman on Hankel transforms](https://cs.uwaterloo.ca/journals/JIS/VOL4/LAYMAN/hankel.html). Priority of this weighted specialization is open. The [replay](replay.py) exercises positive-weight quotients, direct small tuple counts, independent Stern rows, series identities at seven weights and the first eight determinants for $1\le k\le12$.
