# Presented towers and module diagrams

Use [the Rust tower provider](../companions/boardman/src/towers.rs) and [independent Python replay](../verification/check_boardman_towers.py) to analyze inverse and direct systems on the natural numbers. The proof describes an infinite system by its defining rule. No input can supply a Boolean asserting eventual behavior, an external theorem name or a stabilization page.

For example, the following input to `enc_boardman::towers::certify` has inverse limit zero and **nonzero** derived limit.

```json
{
  "direction": "inverse",
  "ring": "Z",
  "family": {"kind": "periodic", "prefix": [], "cycle": [2]}
}
```

Changing the ring to `Q` makes the transition invertible. Changing it to `F:2` makes the transition zero. Both changes make the derived limit vanish. Changing the direction to `direct` over `Z` instead gives $\mathbb Z[1/2]$. Setting `family` to `{"kind":"unknown","prefix":[2,2,2]}` permits all three continuations over the integers, with a zero, unit or doubling tail.

## A cyclic tower through the composition planner

The [integral tower request](../companions/solver/examples/composition/integral_tower.json) uses the separate `integral_tower` composition format. Its period `["2","1"]` acts on $\mathbb Z/12$. At period boundaries the image divisors are $1,2,4,4,\ldots$, so the stable image has order three. The first derived inverse limit vanishes. Change the modulus to `"0"` to recover the free doubling example after passage to period boundaries.

Use the [paired checks](SOLVER_COMPOSITION.md#compare-three-integral-questions) to reproduce both results. Read `derived_zero` and `mittag_leffler` on the composition conclusion. The standalone library below uses `lim1_zero` and `ml`. Applying a tower result to a filtered complex still needs an identification of that tower with the system in the convergence criterion.

## Reading the result

An inverse result reports `limit_zero`, `lim1_zero` and `ml`. A direct result reports `colimit_zero`. A predicate is `null` when it is inapplicable or the provider cannot decide it. In particular, `false` for `lim1_zero` is a positive obstruction. The `method` and `proof` fields record the argument and its parameters. The parent certificate binds the complete input, including a discarded finite prefix.

For maps $f_n:A_{n+1}\to A_n$, the kernel and cokernel of $\Delta(x)_n=x_n-f_n(x_{n+1})$ on the product compute $\lim$ and $\lim^1$ respectively. For direct maps $f_n:A_n\to A_{n+1}$, the colimit is the sum modulo all relations $e_n(a)-e_{n+1}(f_n a)$. The universal maps follow by taking components of a compatible cone or summing a cocone on finite support. Passing to cofinal blocks preserves both presentations. In the product equation, eliminate the interior variables backwards, keeping the sum of transported right sides on each block. This sum map is onto, and every solution at the retained levels extends uniquely through the skipped indices for a fixed right side.

For a countable Mittag-Leffler system the eventual images map onto one another. On those images solve the product difference recursively by taking preimages. In the quotient, each composite into a fixed level eventually vanishes, so the sum of transported right sides is finite at that level. Lift a quotient solution and correct the discrepancy in the stable images. This proves surjectivity of the full difference operator. The negative cases below establish nonvanishing separately.

For the conditional convergence test in [Boardman, Definition 5.10](https://people.math.rochester.edu/faculty/doug/otherpapers/boardman-SS.pdf), the **colimit target** needs vanishing inverse and derived inverse limits on the opposite tail. The **limit target** needs the opposite direct limit to vanish. A free-standing tower analysis supplies no identification with a particular exact couple, cycle tower or whole-plane obstruction.

## Input rules

The only fields are `direction`, `ring` and `family`. Coefficients are `Q`, `Z`, a prime field `F:p` or a cyclic ring `Z/m` for decimal moduli 2 through 65,521. Matrix entries are integers in target rows and source columns. Array order follows the index $n$ in both directions. Scalar blocks have at most 32 entries of magnitude at most one million. The compact JSON limit is 65,536 bytes.

| Family kind | Remaining fields | Universal interpretation |
| --- | --- | --- |
| `unknown` | `prefix` | Finite observations only. Every limit predicate remains unknown. |
| `finite` | `maps` | A finite chain of rank-one objects. The last indexed object is the inverse limit or direct colimit. Back substitution proves derived vanishing. |
| `eventual_zero` | `prefix` | Rank-one objects through index `len(prefix)` followed by zero objects. |
| `periodic` | `prefix`, nonempty `cycle` | Rank-one objects. Multiply by each listed scalar, repeating the cycle forever. |
| `matrix` | `prefix`, nonempty `cycle` | Free modules of a common rank 1 through 5. At most eight matrices per block with entries bounded by 10,000 in magnitude. |
| `diagonal` | `factors` | A finite direct sum over `Z`. Each of 1 through 16 factors gives `modulus`, `prefix` and `cycle`. A zero modulus means a free summand. |
| `projection` | none | At level $n$ use $R^n$. Inverse maps drop the last coordinate. Direct maps append zero. The answers are the countable product and sum, respectively. |
| `simultaneous` | `cycle` of pairs $[A,B]$ | Inverse tower over the integers or rationals. A periodic upper bidiagonal block map drops one block at each step. |
| `affine_zero` | `slope`, `intercept` | In every integer degree $d$ take rank one up to, but excluding, $N(d)=a|d|+b$, then zero. Use identities between nonzero objects. Parameters are integers from 0 to one million. |
| `sparse_zero` | none | Rank-one objects, with zero map exactly when $n+1$ is a power of two and identity elsewhere. |
| `recurrence` | `seed`, `multiplier` | Scalar maps $f_n=a b^n$ defined by integer seed and ratio of magnitude at most one million. |
| `diagram` | `operation`, `maps` | Constant tower with identity transitions on a specified module diagram invariant. |

For the affine family a valid bound is $m(n,d)=\max(n,N(d))$. If the slope is positive, no global bound works across all degrees. For sparse zeros use the smallest power of two at least $n+1$. The delay is unbounded even within this one tower. For projections use $m(n)=n$ and a section appending zero.

## Periodic and recurrence certificates

Take the cofinal subsequence at the start of each period. For a cycle of length $l$ starting at $p$ with product $T$, compute the first stable image of $T^h$ or a sufficient stabilization bound $h$. A witness at index $n$ is the first cofinal point at or after $n$, plus $lh$. The limit or colimit identifies with that stable image whenever the restriction of $T$ to it is invertible. For inverse systems all compatible coordinates belong to this image. For direct systems every element reaches the image, and its later identifications there are invertible.

* Over a field, descending image dimensions stabilize in at most the matrix dimension. The certificate records successive ranks and a column basis at stabilization. Rust eliminates integer rows with reduction in prime characteristic. Python constructs independent columns using exact fractions or modular inverses.
* Over `Z/m` a scalar product $c$ has stable image generated by $\gcd(m,c^h)$ once the gcd stops growing. For matrices, decompose into prime powers $p^e$. The free module of rank $d$ has length $ed$, so image and kernel of the $ed$-th power give a direct sum decomposition. The stable summand over the local ring is free, with rank found by reduction modulo $p$. The certificate multiplies the resulting primary orders.
* Over `Z`, if $|c|>1$, infinite divisibility forces the inverse limit to vanish. A right side equal to one at even cofinal blocks and zero elsewhere would give $z_i-c^2 z_{i+1}=1$. Then $(c^2-1)z_i+1$ is divisible by every power of $c^2$, which is impossible for integer $z_i$. In the direct system, the union of $c^{-i}\mathbb Z$ is the localization.
* For $a b^n$ drop index zero. Every later multiplier has the same prime support as $ab$. Use the scalar stabilization delay for $ab$ starting at index one. Over the integers with $|ab|>1$, group consecutive pairs from index one to get multipliers of magnitude at least four. Put ones at odd indices and zeros elsewhere. If $P_j$ is the product of the first $j$ paired maps, $P_0=1$, the equation forces $x_1\equiv\sum_{j=0}^k P_j\bmod P_{k+1}$. These partial sums have magnitude between $2|P_k|/3$ and $4|P_k|/3$ by the geometric series. Their distance to the nearest multiple of $P_{k+1}$ tends to infinity. No fixed integer works.

### Integral matrix obstruction

Let $r$ be the stable rational rank and $L=T^h\mathbb Z^d$ at that rank. The restriction to $L$ is injective. Its index $D$ is the absolute value of the sum of the principal minors of order $r$, the corresponding characteristic coefficient up to sign. Python checks this using traces and Newton identities. If $D=1$ the tail on $L$ is invertible.

If $D>1$, choose two distinct cosets in $L/TL$. The sums of transported representatives of infinite binary strings give distinct nested systems of cosets modulo $T^j L$, as seen at the first differing digit. Only countably many have a representative in $L$. A product-difference solution with right sides in $L$ would itself take values in $L$ by expanding $h$ steps, and its first coordinate would represent those cosets. This proves nonzero derived limit. The direct answer is the ascending union of the inverse images of $L$ in its rational span.

A nonzero intersection of all $T^jL$ carries a unimodular restriction. In rank at most three this forces an eigenvalue $\pm1$ or, in rank three, a two-dimensional unit factor with complementary eigenvalue $\pm D$. Conversely a unit eigenline or the invariant plane given by that factor yields a nonzero compatible family. In higher rank the provider leaves the kernel predicate unknown unless a unit eigenline is detected. This does not weaken the separate derived obstruction.

## Simultaneous lifts and two-step compression

For `simultaneous`, let $R$ be $\mathbb Z$ or $\mathbb Q$. At level $n$ take $n+1$ blocks of dimension $d$. Use one to eight pairs of square matrices with $1\le d\le3$ and integer entries of magnitude at most 10,000. Repeat the cycle, applying the pair at position $n$ to every output block as $f_n(w)_i=Aw_i+Bw_{i+1}$. The diagonal must be invertible over the selected ring. For example, the following family works over the rationals. The first diagonal prevents this particular splitting over the integers.

```json
{"kind":"simultaneous","cycle":[[[[2]],[[3]]],[[[-1]],[[7]]]]}
```

Given a target $v$, set the final block of $w$ to zero and solve backwards by $w_i=A^{-1}(v_i-Bw_{i+1})$. Substitution makes $f_n(w)=v$ for every $n$. Rust checks both inverse identities using adjugates and Python uses rational elimination. This defines a section $S_n$ on every level. For **every** product target $y$, start with $x_0=0$ and use the single recursion $x_{n+1}=S_n(x_n-y_n)$. It gives $x_n-f_n x_{n+1}=y_n$ for every $n$, hence $\lim^1=0$. Starting instead with any nonzero initial block and $y=0$ witnesses nonzero inverse limit.

Eliminating $x_{n+1}$ yields $x_n-f_n f_{n+1}x_{n+2}=y_n+f_n y_{n+1}$. If the next pair is $[C,D]$, the three resulting bands are $AC, AD+BC, BD$. Recover $x_{n+1}=y_{n+1}+f_{n+1}x_{n+2}$. Replay verifies the original rows on a basis for the three later blocks, one current target block and two intermediate target blocks. Every row is a shift of this stencil, including across period boundaries. This proves the two-step identity for the whole family. A singular or nonunit diagonal is outside this constructor and gives no nonvanishing conclusion.

## Constant module diagrams

The [diagram checker](../companions/boardman/src/towers/diagram.rs) accepts matrices of up to three rows and three columns, each nonempty, with integer entries of magnitude at most 10,000. It computes the integral Smith factors of the input maps and the indicated operator by gcds of minors. Python independently uses integer row and column operations. The claim concerns ranks and torsion factors over the integers, dimension over the rationals, and cardinality over finite coefficient rings. The diagram itself defines the object.

| Operation | Maps in order | Object |
| --- | --- | --- |
| `kernel`, `cokernel`, `image`, `coimage` | $f$ | The corresponding module for $f$. Image and coimage agree by the first isomorphism theorem. |
| `pullback`, `intersection` | $f,g$ into a common target | Kernel of $[f,-g]$ or the intersection of the images. The first projects onto the latter with kernel $\ker f\oplus\ker g$. |
| `pushout` | $f,g$ out of a common source | Cokernel of the vertical stack of $f,-g$. |
| `homology` | $f,g$ composable in that order | Require $gf=0$, then take $\ker g/\operatorname{im}f$. Vanishing is exactness at the middle object. |
| `commuting_submodule` | $f,g,u,v$ | Kernel of $vf-gu$. Its operator vanishes precisely when the square commutes. |

The `operator_isomorphism` field concerns the displayed operator. For homology it refers to $f$. Integral homology retains the torsion of the cokernel of $f$ because the quotient by homology is the free image of $g$. For finite rings a Smith factor $s$ contributes $m/\gcd(s,m)$ to the order of the image. Over `Z/4` the intersection of the images of two doubling maps has order two, while the pullback has order eight.

## Replay

The [frozen corpus](../companions/boardman/data/towers/replay.json) contains 98 exact results and 24 invalid inputs. The [Rust tests](../companions/boardman/tests/towers.rs) also compare stable cardinalities against every element of small finite modules.

```sh
cargo test --locked --manifest-path companions/boardman/Cargo.toml --test towers
python3 -IB verification/check_boardman_towers.py
```
