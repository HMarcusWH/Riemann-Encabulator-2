# Exact couples from indexed intervals

The [all-integer example](COMPOSITION-LEAN.md) derives two intervals and two rays from the original filtered complex. Its [composition request](../companions/solver/examples/composition/filtered_family.json) exercises the formal bridge. An indexed-only request starts at the displayed bars and carries no claim about the originating complex.

The [Rust constructor](../companions/boardman/src/couples.rs) and [independent Python interpreter](../verification/check_boardman_couples.py) accept the same finite description of an infinite exact couple. Each constructs its own certificate for **all** degrees. A probe asks for the actual maps and groups at a specified index. Omitting every probe leaves the universal conclusions unchanged.

The formulas follow [Boardman, *Conditionally Convergent Spectral Sequences*](https://www.sas.rochester.edu/mth/sites/doug-ravenel/otherpapers/boardman-SS.pdf), particularly equations (0.1), (5.1), (8.7), Lemma 8.1 and the example on pp. 26–27. The algebra below establishes the hypotheses for the supported presentations. The Rust and Python results are computational checks. They do not constitute a formalization of Boardman's general theorems.

## A whole-plane example

Pass the following object to `enc_boardman::couples::certify` or use it as the `couple` of a convergence request.

```json
{
  "grading": "cohomological",
  "bars": [
    {"module": "Z", "domain": "N", "degree": [0,1,0],
     "left": [0,-1,0], "right": [0,0,1]},
    {"module": {"prime": 5}, "domain": "one", "degree": [2,0,0],
     "left": null, "right": [4,0,0]}
  ],
  "probes": [
    {"bar": 0, "n": 4, "s": -5, "page": 21, "depth": 2},
    {"bar": 0, "n": 4, "s": 16, "page": 22, "depth": 0}
  ]
}
```

The first family has a differential from column $-n-1$ to $n^2$ on page $n^2+n+1$. The first probe sees that differential on page 21. The second sees its target as a boundary on page 22. There is no last differential. Each bidegree stabilizes, the two obstructions vanish, and the colimit has a single surviving $\mathbb F_5$ at filtration 4 in total degree 2. To exercise the limit target instead, set the last bar's left endpoint to `[5,0,0]` and right endpoint to `null`. Its lower endpoint class at column 4 has total degree 1 and maps by $k$ to the corresponding quotient in degree 2.

## Input and universal support

- `grading` is `cohomological` or `homological`. The latter negates total degrees. Supply filtration indices in the same decreasing convention in both cases. The normalized total degree is $p+q$ with $p=s$.
- There are at most 32 entries in `bars`. They are separate summands, including repeated entries. The empty list presents the zero couple. The index set within a bar is `one` for $n=0$, or `N` for $n=0,1,\ldots$.
- Each triple `[a,b,c]` denotes $a+bn+cn^2$ with integral coefficients of magnitude at most 10,000. A singleton requires constant triples. The inclusive endpoints $L,R$ are `left` and `right`. A null left endpoint means $-\infty$ and a null right endpoint means $+\infty$. The field `degree` gives the total degree $D$ of the $A$ summand before normalization.
- Rust checks $R-L\ge0$ on the whole domain via the first nonnegative forward difference of a convex quadratic, with separate tests for linear and unbounded cases. Python compares values at the integers around the real vertex. A failure at an arbitrarily distant index invalidates the presentation. Finite lists permit finite exceptions, disjoint progressions and separate formulas for residue classes by reindexing each part from zero.
- `module` is `"Z"`, `"Q"`, `{"prime": p}` with prime $2\le p\le65521$, or `{"cyclic": m}` with $2\le m\le10^6$. Finite direct sums support finitely generated abelian groups in cyclic coordinates. Optional `maps` gives three signs $i,j,k$ in that order. Each must be $1$ or $-1$. The default is three positive signs. These are units even on torsion summands. In characteristic two both represent the same map.
- Optional `probes` contains at most 96 entries. `bar` is zero-based, $0\le n\le10^6$, $|s|\le10^{17}$, $1\le\text{page}\le10^{17}$ and $0\le\text{depth}\le10^{17}$. The query limits do not truncate the family.

The alternative `boardman_fold` model below is a particular exact couple with a nonsplit pattern of adjacent transitions. Unsupported input fields, arbitrary unknown continuations, nonunit signs and client-supplied proof flags are rejected. Arbitrary morphisms, nonsplit extensions of $E$, general recurrence solvers and arbitrary external theorem imports are outside this grammar.

## Exactness and the page calculation

For an ordinary interval put its module $M$ in $A^s$ precisely when $L\le s\le R$. Work degreewise and use the direct sum over labels $(\text{bar},n)$. The arrow $i$ is the signed identity on overlapping support from $s+1$ to $s$. It is zero elsewhere. The exactness check reduces to four exhaustive local configurations.

| $A^{s+1}$ | $A^s$ | $E^s$ | Nonzero map |
|---|---|---|---|
| 0 | 0 | 0 | None |
| $M$ | $M$ | 0 | $i$ |
| 0 | $M$ | $M$ in degree $D$ | $j$ |
| $M$ | 0 | $M$ in degree $D-1$ | $k$ |

In each nonempty triangle the sole nonzero map is an isomorphism. Direct sums preserve the three image-kernel equalities. Thus $i,j$ have degree zero and $k$ raises total degree by one.

Write $\ell=R-L+1$ for a finite interval. On page $r\ge1$ the derived $D_r^s$ is the image of $A^{s+r-1}$ in $A^s$. The interval for $D_r$ ends at $R-r+1$ and has the original left endpoint. The derived $j_r$ lifts $r-1$ steps through $i$ and maps to column $s+r-1$. The derived $k_r$ restricts $k$ to cycles. At a finite endpoint these give the following subgroups of $E_1$.

| Endpoint | $Z_r$ | $B_r$ | $E_\infty$ |
|---|---|---|---|
| Lower, $s=L-1$ | $M$ for $r\le\ell$, then zero | Zero | Zero |
| Upper, $s=R$ | $M$ | Zero through $\ell$, then $M$ | Zero |
| Sole endpoint of a ray | $M$ | Zero | $M$ |

The lower condition is exactly membership of $k(x)$ in the image from $A^{s+r}$. The upper boundary condition is exactly membership of a lift in the kernel of $A^s\to A^{s-r+1}$. Thus $B_r\subseteq B_{r+1}\subseteq Z_{r+1}\subseteq Z_r$. The only nonzero differential is the unit $j i^{-(r-1)}k$ on page $r=\ell$, from lower to upper. It has bidegree $(r,1-r)$. Its square is zero and its homology removes exactly this pair. This identifies the next page with homology on every summand. Intersections of the cycles and unions of the boundaries give the infinite-stage column in the table. Each element of a direct sum has finite support, so a finite maximum of its individual boundary pages suffices for the union.

`rows` records polynomial source and destination columns, normalized degree and delay extrema. A null `uniform_stable_from` means there is no global final page. `bidegree_stable` checks whether a fixed cell can see infinitely many different incoming or outgoing pages. This fails exactly when the delay grows unboundedly at a constant degree and a fixed endpoint. `bounded` concerns global support in $s$, separately from stabilization.

In a probe, `E1` is the normalized total degree or null. `A`, `D_r`, `E_r`, `E_next`, `Z_r`, `B_r` and the infinite-stage flags indicate presence of that coordinate. `i_r` lists [index, coefficient] pairs in $D_r^s$ for index $n$ in $D_r^{s+1}$. `j_r` is the coefficient to $E_r^{s+r-1}$. `k_r` lists coordinates in $D_r^{s+1}$ from $E_r^s$ and `d_r` is the outgoing coefficient. `E_next` compares the page homology with the next cycle and boundary conditions.

## Targets, filtration and difference operators

All products and sums are interpreted degreewise. Finite-ended intervals disappear from both ordinary targets. The colimit is the sum of labels extending to the left. Its $F^s$ retains those with $R\ge s$. This filtration exhausts the sum. A whole line is invisible on every graded piece and prevents Hausdorffness. A fixed-degree family of left rays with $R\to+\infty$ has compatible finite truncations whose limit can have infinite support, so the comparison to the completion is not onto.

The inverse limit consists of labels extending to the right, with finite support among $L\le s$ for every $s$. Indeed, compatible coordinates on a label are determined by one value, with the prescribed sign transport, and each component must have finite support. For fixed degree and $L\to+\infty$ this permits the product. Otherwise the labels contribute a sum. The kernels of projection to $A^s$ retain $L>s$. These kernels give a complete Hausdorff filtration by the description of compatible families. A whole line prevents exhaustiveness. The colimit's graded pieces identify the upper survivors via $j$. The limit's identify the lower survivors via $k$, including its degree shift. `graded_iso` requires that these maps account for all surviving labels. `strong` in `filtration` checks the four properties of this explicit comparison. The theorem engine separately checks conditional convergence and the applicable obstructions.

A countable tower with a constant tail has surjective product difference. For tail sums with inclusions the obstruction is instead

$$
P(M) = \left(\prod_{n\ge0} M\right) \big/ \left(\bigoplus_{n\ge0} M\right).
$$

For the tower $U_j=\bigoplus_{n\ge j}M$ send $y=(y_j)$ to the class of $(\sum_{j=0}^n y_{j,n})_n$. Every class has a diagonal representative. The difference $y_j=x_j-x_{j+1}$ telescopes to $x_0$, which has finite support. Conversely, when these coordinate sums have finite support, the suffix sums starting at any $j$ also have finite support by subtraction of finitely many rows. They solve the difference equation. Thus the cokernel is exactly $P(M)$, and the all-ones diagonal detects a nonzero class. Removing a finite set of labels or passing to a cofinal subsequence leaves this computation unchanged. Signed identity transitions are conjugated to identities by choosing one basis sign per coordinate and level.

For any nonconstant $D$ each degree has a finite fibre. Otherwise a finite right endpoint going to $+\infty$ can yield this tail obstruction. At fixed $s$ the images from $A^{s+r}$ keep precisely the labels $L\le s$ and $R\ge s+r$. When $L\to+\infty$ only finitely many remain at each fixed $s$. With $L$ constant, tending to $-\infty$ or absent, the positive tail is a sequence of nested sums with arbitrarily late deaths. The polynomial $R$ eventually increases strictly, so these rows give $P(M)$ by the preceding calculation. The remaining cases have eventually stationary images. Right rays have surjective transitions. This determines `ML` and `derived_limit_zero` for ordinary intervals.

## Cycle obstruction, double filtration and crossing

At a fixed column and degree only a lower endpoint can leave the cycle tower. The condition $L-1=s$ selects a finite set unless $L$ is constant. Thus a nonzero $RE_\infty^s$ arises precisely from a constant lower endpoint and degree with $R\to+\infty$. The tower then has the tail obstruction $P(M)$ just computed. Infinitely many incoming differentials at one upper endpoint can prevent stabilization while leaving the cycle tower stationary.

On an active interval, `K_depth` means $s-\text{depth}<L$ and `Im_depth` means $s+\text{depth}\le R$. Taking the union of the kernels gives `K_infty` exactly when $L$ is finite. Thus the label of `T` at depth $r$ satisfies

$$
T_{s,r}=K_\infty A^s\cap\operatorname{im}(A^{s+r}\to A^s),
\qquad -\infty<L\le s,\quad s+r\le R.
$$

Horizontal arrows restrict from $r+1$ to $r$. Vertical arrows restrict $i$ from $s$ to $s-1$. They commute since both composites use the same label and sign when it survives. For each constant-degree family with finite $R\to+\infty$, the outer colimit in equation (8.7) has three cases.

| Left endpoint | Inner derived limits | Transition towards negative $s$ | $W$ |
|---|---|---|---|
| Constant $L$ | $P(M)$ for $s\ge L$ | All classes die at $L-1$ | Zero |
| $L\to-\infty$ | $P(M)$ at every $s$ | Isomorphisms after discarding finitely many labels and reindexing | $P(M)$ |
| Absent or $L\to+\infty$ | Zero | Zero | Zero |

All remaining ordinary families have stationary image tails degreewise at every fixed column. In particular use `left=[0,0,0]`, `right=[0,1,0]` and constant degree on `N` to test nonzero inner groups with zero $W$. Replacing that left endpoint by `[0,-1,0]` produces $RE_\infty=0$ and $W\ne0$.

The independent crossing check uses only the support of nonzero differentials. Lemma 8.1 asks for bounds on $u=1-L(n)$ and $v=R(n)$ in each source degree $m=D(n)-1$. If $L$ is bounded below or $R$ bounded above, choose one bound strictly above that extremum. Otherwise a nonconstant $D$ gives

$$
n\le 2+|D_0|+|D_1|+|m|
$$

by the integer polynomial root bound. Evaluate $2+|L_0|+|L_1|n+|L_2|n^2$ at that upper bound to exclude crossings. `crossing_bounds` gives the two polynomials in $|m|$ after taking coefficientwise maxima. A constant degree and simultaneous escape of the two ends gives arbitrarily large crossings and defeats this criterion. Direct computation of $W$ handles this case. Failure of a sufficient condition alone would not prove nonvanishing.

## The fold example and its completion

Supply `{"model":"boardman_fold","completion":"sum"}` or `{"model":"boardman_fold","completion":"product"}` as one entry in `bars`. This is the integral example in Boardman's section 8 after the proof of Theorem 8.3, case (i). Both models have $A^s$ in degree zero with coordinates $x_n$ for $n\ge |s|$. Use the direct sum in the first case and the full product in the second.

At $s\ge0$, the map from $A^{s+1}$ includes a tail and $j$ reads coordinate $s$. At $s=-n-1$, the map adds coordinates $n,n+1$ into $n+1$ and keeps the remaining coordinates. It is surjective and $k$ sends the generator to $x_n-x_{n+1}$. These kernels and cokernels give exact triangles. Lifting a difference through the transitions gives the sole differential on page $2n+1$ from column $-n-1$ to $n$. Thus $E_\infty=RE_\infty=0$. Each cell has finite lifetime.

The kernel to the colimit consists of finitely supported sequences of sum zero. It has the adjacent differences as a basis. For `K_depth`, `K_infty` and `T` the probe index labels such a difference. The image at depth $r$ keeps indices $n\ge\max(-s,s+r)$. The intersection is exactly the sum of the adjacent differences from that index onward. Hence every inner derived limit is $P(\mathbb Z)$ and each vertical map induces an isomorphism by changing finitely many coordinates. The outer colimit is nonzero.

Both inverse limits vanish. The ordinary tail sums have nonzero derived limit. In the product completion, solve the difference equation by summing separately at each coordinate until that coordinate disappears. The result is a valid product element even though the images never stabilize. This gives `ML=false` and `derived_limit_zero=true`. The colimit is $\mathbb Z$ for sums and the product modulo the finitely supported zero-sum subgroup for products. In either case all filtration steps equal the nonzero colimit, because a finite initial segment can always be folded into its next coordinate. This gives a non-Hausdorff filtration. The completed case converges conditionally to the colimit and fails strong convergence despite $RE_\infty=0$.

## Crossing differentials defined by recurrence

The [grid constructor](../companions/boardman/src/couples/grid.rs) accepts a summand whose two recurrences are part of the mathematical presentation. Here is a whole-plane family with a nonzero differential on page 1,000,002.

```json
{
  "grading": "cohomological",
  "bars": [
    {"model": "recurrence_grid", "prime": 5, "degree": 0,
     "u": [1], "v": [0,0], "seed": [[1,2]]}
  ],
  "probes": [
    {"bar": 0, "u": 1000000, "v": 2, "s": -1000000, "page": 1000002, "depth": 2}
  ]
}
```

The orders $d,e$ are the lengths of `u` and `v`, each between 1 and 8. The seed contains $d$ rows and $e$ columns, starting at indices $u=v=1$. The modulus is a prime at most 65,521. Coefficients and seed entries must be canonical residues from zero to $p-1$. Here `degree` is the **source** total degree $m$ with magnitude at most 10,000, negated for homological input. The differential coordinates vanish in every other source degree in this summand. Grid probes use `u` and `v` in the range 1 through 1,000,000 in place of `n`. A returned `summand` is null for a zero coordinate. Otherwise its local index is zero.

The recurrences with coefficients $a_j,b_k$ define

$$
D(u+d,v)=\sum_{j=0}^{d-1}a_jD(u+j,v),
\qquad D(u,v+e)=\sum_{k=0}^{e-1}b_kD(u,v+k).
$$

The shifts act on different tensor factors and commute. The unique solution is the seed paired with the coefficient vectors of $X^{u-1}$ and $Y^{v-1}$ reduced modulo the two monic recurrence polynomials. Rust uses these reductions. Python uses direct propagation for the certificate and companion matrix powers for distant probes. Arbitrary sampled tables without the defining recurrence receive no universal claim.

For each nonzero coordinate take a distinct interval $[1-u,v]$ in $A$ of degree $m+1$ over $\mathbb F_p$. Set $i=j=1$ and $k=D(u,v)$ on their nonzero maps. This is exact because $D(u,v)$ is a unit. The page calculation above identifies the differential from column $-u$ to column $v$ on page $u+v$ with precisely that scalar. A missing interval gives the zero coordinate. Thus the recurrence represents actual differentials for every index of this presentation. An independent problem needs its own identification with these data.

The certificate's `shifted_seed` is the rectangle $d+1\le u\le2d$, $e+1\le v\le2e$. A zero rectangle propagates to the entire quadrant by induction, first along one axis and then the other. The crossing bounds are $d+1,e+1$. Conversely, after $d$ shifts a linear endomorphism of a $d$-dimensional vector space is invertible on its stable image, since the ranks can drop at most $d$ times and equality forces stability. Over the finite field its restriction is periodic. The same applies in the second direction after $e$ shifts. Every nonzero shifted coordinate therefore recurs at arbitrarily large values in both directions. The individual shifted strips decide unbounded support on either axis by the same reasoning.

Both ordinary targets vanish because every interval has finite endpoints. For fixed $u$, infinitely many active $v$ give a nonzero cycle obstruction at $-u$ by the tail-sum calculation. Such a row exists precisely when $v$ support is unbounded, since the first $d$ rows determine every other row. In this case $RA^\infty$ is also nonzero. Its tail on positive columns is the sum over $v$ of the direct sums on active $u$ at that $v$, with successive $v$ columns removed. Without unbounded $v$ both obstructions vanish.

For $W$, a zero shifted rectangle forces every row with $u>d$ to stop by $v=e$. At $s\le-d$ the surviving intervals must have $u\ge1-s>d$, so the inner towers there are eventually zero. All earlier row classes die in the outer colimit, even if an infinite vertical strip produced nonzero inner groups. A nonzero shifted rectangle instead gives a sequence of active pairs with both indices increasing strictly to infinity. In the tower at $s=0$, take the diagonal class on those labels. Projection to these labels splits its inclusion. At any fixed lower column all but finitely many of the chosen labels survive and the finite shift of the depth index preserves the nonzero class. Thus $W$ is nonzero. This is a separate calculation from the crossing criterion.

In the example above the first two columns are populated and all later columns vanish. Swapping the two axes gives nonzero $RE_\infty$ but zero $W$. Two constant recurrences `[1]` and the seed `[[1]]` populate the entire quadrant and yield nonzero $W$.

## Quantitative test using nested crossings

Choose two cutoffs $l<h$. A chain of length $n$ consists of nonzero page differentials from columns $t_i$ to $s_i$, ordered so that

$$
t_n<\cdots<t_1\le l<h\le s_1<\cdots<s_n .
$$

This counts actual nonzero maps on their pages. A nonzero matrix entry representing a boundary would not qualify.

If $W\ne0$, the contrapositive of the crossing criterion supplies a nonzero differential beyond **any** two cutoffs. After a step $(t,s)$ use the stricter cutoffs $(t-1,s+1)$. Induction produces every finite length. Thus the function $G(n)$ which equals $n$ when a chain of length $n$ exists and zero otherwise satisfies $G(n)=n$ under nonvanishing. A uniform bound $G(n)\le B$ then contradicts $G(B+1)=B+1$. This supplies the lower-bound step in a [gain exclusion proof](BOARDMAN-LEAN.md) using a quantity defined on the couple itself.

For a recurrence grid put $l=-1$ and $h=1$. A **zero** shifted rectangle rules out every crossing with $u>d$ and $v>e$, where $d,e$ are the recurrence orders. In the Lean theorem `recurrence_nested_bound`, use $D'(i,j)=D(d+1+i,e+1+j)$ and the shifted cutoffs $-d-1,e+1$. The theorem then starts the chain at $-1,1$. Both coordinates increase strictly in a chain, so its length is at most $\max(d,e)$. The solver records this sufficient bound in `nested_crossing_cap` on the grid row. It need not be the best bound. Rust and Python recompute it from the global recurrences. It applies to that row. It cannot be reused as a bound for an unrelated summand.

In the [worked example](BOARDMAN-CERTIFICATES.md) there are differentials on arbitrarily late pages but no chain of length three. The two nonzero positions $(1,1)$ and $(2,2)$ show that the bound of two is attained. Transposition keeps the bound and changes the cycle tower. The direct computation of $W$ and the crossing test agree in each case.

This criterion does not assign an existing Zeta energy to an arbitrary spectral sequence. In general, failure to produce a cap does not imply $W\ne0$. For the grids a nonzero diagonal class, when present, is established by the separate projection argument above.

## Reproduce the checks

After staging the locked dependencies, run the [focused tests](../companions/boardman/tests/couples.rs) from the repository root.

```sh
cargo test --locked --offline --manifest-path companions/boardman/Cargo.toml --test couples
```

The tests include a differential past page $10^{12}$, an invalid interval first detected at index 100, a hidden whole line, signed maps, both fold completions, an incomplete filtration, and the outer transition that kills nonzero row obstructions.
