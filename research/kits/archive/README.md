# Recheck five earlier experiments and classify all possible next terms

The original short-prefix study stored two different continuations for each of 250 prefixes. We can now describe **every possible next value** under an explicit recurrence assumption. In 168 cases any integer is possible. The other 82 admit an entire arithmetic progression. Neither a small sample error nor a high training score identifies which continuation generated the data.

Run this kit from the repository root with Python 3.12. It uses only the standard library and leaves the original studies unchanged.

~~~sh
python3 -IB research/kits/archive/replay.py
~~~

[Replay](replay.py) checks the SHA-256 manifest of [16 original inputs](inputs.json) from [61e94ff](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/61e94ffd0626c1974032a2c32d9204a851f1d602) after normalizing CRLF. It then recomputes the judgments described below. An error exits nonzero. The manifest detects drift against the trusted checkout. It cannot authenticate itself. The new continuation calculation uses the disclosed data and adds no points to previous experiments.

## Next-value theorem

Fix $d\ge1$ and $0\le k<d$. We know $d+k$ integer observations $a_0,\ldots,a_{d+k-1}$. A continuation must obey an integer monic recurrence of order $d$ from time zero,

$$
a_{i+d}=\sum_{j=0}^{d-1}c_j a_{i+j},
$$

and admit **no** lower-order rational recurrence from time zero. We allow a zero constant coefficient and count the identically zero sequence as order zero. Assume one such continuation exists, and denote its next value by $y_0$. No restrictions on coefficient positions, magnitudes or signs are imposed.

Write $r_i=(a_i,\ldots,a_{i+d-1})$. Let $H_s$ have rows $r_0,\ldots,r_{s-1}$. Let $D_s$ be the positive gcd of its $s$-by-$s$ minors and put $D_0=1$.

**Claim.** All possible next integers form

$$
y_0 + \frac{D_{k+1}}{D_k}\mathbb Z
$$

with at most one value removed. When $k=d-1$ there is no removal. Otherwise remove a value $y$ in this progression exactly if appending the new row $(a_{k+1},\ldots,a_{k+d-1},y)$ to $H_{k+1}$ causes row dependence.

### Proof

1. **Minimality.** The leading $d$-by-$d$ Hankel matrix of a continuation is nonsingular exactly when the recurrence is minimal. A shorter recurrence makes its columns dependent. Conversely, a column dependence makes a weighted sum of shifts of the sequence vanish at its first $d$ indices. That sum obeys the same order-$d$ recurrence, so it vanishes everywhere. Its highest nonzero coefficient gives a shorter law. The assumed witness thus makes every initial row set through $H_{k+1}$ independent.

2. **Lattice spacing.** Put $L_s=H_s\mathbb Z^d$. Its index in $\mathbb Z^s$ is $D_s$ by Smith normal form. Indeed, unimodular operations preserve both the index and the gcd of maximal minors, which coincide on a rectangular diagonal matrix. Forgetting the last coordinate maps $L_{k+1}$ onto $L_k$. The vertical subgroup consists of multiples of one positive step $g$. Counting cosets first by projected coordinates and then along the last axis gives $D_{k+1}=D_k g$. Fixing the first $k$ right sides to $a_d,\ldots,a_{d+k-1}$ therefore leaves exactly $y_0+g\mathbb Z$ as next values before the minimality test.

3. **At most one forbidden value.** Suppose $k+1<d$. Let $W$ be the span of the current rows and let $T$ drop the first coordinate and append zero. The prospective new row is $Tr_k+y e_d$, with $e_d$ the last unit vector. If two distinct values failed, then $W$ would contain both $e_d$ and $Tr_k$. It would also contain $Tr_i=r_{i+1}-a_{i+d}e_d$ for all earlier rows. Hence $W$ would be stable under $T$. Since the iterates of $e_d$ span the entire space, this contradicts $\dim W<d$.

4. **Existence after each allowed choice.** A progression point guarantees an integer coefficient vector fitting every observation including that point. If the rows remain independent, apply steps 2 and 3 again with one more observation. Every new progression is infinite and can avoid one forbidden value. This process reaches $d$ independent rows. The last fitting coefficient vector then gives a minimal integer recurrence by step 1. If the new row is dependent, no additional observation can repair that dependency in the leading square matrix. When $k=d-1$, all $d$ independent rows are already fixed before choosing the next term.

### Examples and checks

The [archived group 1 changed-weight example](../../recurrence-benchmarks/short/ambiguous.json) begins $2,6,19,45,110,282,730$. Both 1,860 and 2,091 were demonstrated for $d=4$. The full answer is $1860+231\mathbb Z$. The given graph itself fixes one particular value. The ambiguity concerns models consistent with the prefix alone.

The exception is necessary. For $d=3$ and prefix $1,0,1,0$, the first coefficient constraint is $c_0+c_2=0$ and the next value is $c_1$. The leading Hankel determinant is $y-1$. Every integer except 1 occurs at minimum order three. The value 1 forces a period-two continuation.

[Classification and construction](prefixes.py) use distinct integer calculations. The classifier enumerates maximal minors by fraction-free elimination and checks common roots of linear determinants. The constructor performs Euclidean column operations to solve the coefficient equations at each step. It picks a legal future observation, shifting by one lattice step if a row would become dependent. Both algorithms are intended for small dimensions.

| Check on the original 250 prefixes | Result |
| --- | ---: |
| Original pairs rechecked for minimum degree and different next terms | 250 |
| Step one / step greater than one | 168 / 82 |
| Rational row collision / collision on the integer progression | 60 / 0 |
| Original pair separated by exactly one step | 38 |
| Constructed neighboring continuations with verified minimality | 500 |
| Off-progression trial values rejected by integer solving | 82 |

To inspect a particular example from the repository root, use the helpers on these small integer inputs. Taps list the monic polynomial in ascending powers, so the recurrence coefficients above are the negatives of all but the last tap.

~~~python
from research.kits.archive.prefixes import classify, complete, inspect

prefix = [2, 6, 19, 45, 110, 282, 730]
print(classify(prefix, [-4, -2, 0, -2, 1]))  # (1860, 231, None)
print(complete(prefix, 4, 1861))             # None
law = complete(prefix, 4, 1629)
print(inspect(prefix, law))                  # 1629
~~~

The classification uses classical Hankel rank, [Smith normal form](https://wstein.org/books/ant/ant/Ch2.html) and integer elimination. The contribution proposed for review is the progression formula with an exact one-point exclusion and its application to this bank. Historical novelty has not been established.

## Earlier studies and evidence boundaries

### Structure and operator order

[Original study](../../autonomous/README.md) · [Order correction](../../autonomous/ORDER.md) · [Cases](../../autonomous/cases.csv) · [Outputs under both orders](../../autonomous/order-results.json)

The replay joins 144 bank and task keys, compares the recorded outputs under both orders and recomputes strict reduction counts from the published rank and raw-answer flags. The original 72 tasks had 61 opportunities for reduction and 46 strict successes. Seventeen original controls differed under the two conventions. The amended controls and reordered science cases together give 61 of 61. The reordered science models repeat earlier inputs. This quick audit does not recompute the 144 ranks. To rerun the source study, use the [alpha.2 extraction procedure](../../README.md#replay-the-original-structure-study) and its pinned native manifest.

### Generated laws and differential equations

[Original study](../../theorems/README.md) · [Public tasks](../../theorems/data/public.json) · [Disclosed models](../../theorems/data/private.json) · [Registry](../../theorems/data/registry.json) · [Original checker](../../theorems/verify.py)

Across repeated methods on 71 tasks, replay checks 384 recorded judgments. The 270 proofs comprise 138 matrix recurrences, 35 polynomial-ratio identities, 75 first integrals and 22 Lyapunov witnesses. There are also 39 falsifications, six sample-only matches and 69 abstentions. The recursive native arm alone proves 50 of 71, including two repetitions of supplied claims. These counts do not represent distinct discoveries.

The checker generates matrix orbits and verifies enough zero residuals for Cayley–Hamilton. Ratio identities use polynomial multiplication and a positive denominator for nonnegative indices. Polynomial differential equations use sparse integer differentiation. Separation requires distinct endpoint numerators and zero derivative. Decay requires an equilibrium at the origin, a positive definite quadratic form by leading Hessian minors, and derivative equal to minus the squared norm after normalization. A one-unit change to each proof record must fail. The replay checks candidates against models, without rerunning the candidate generators or Lean. Use the [original replay](../../theorems/replay.py) for the frozen pipeline.

### Learning and transfer

[Original study](../../accumulation/README.md) · [Decisions](../../accumulation/analysis/decisions.csv) · [Growth](../../accumulation/analysis/growth.csv) · [Controls](../../accumulation/analysis/controls.csv) · [Transfers](../../accumulation/analysis/transfers.csv)

The replay reaggregates 44 snapshots and 20 controls on the same 50 final cases. G10 verified 29 static, 27 knowledge, 34 method and 47 conventional results. Full Hankel and rational Berlekamp–Massey each reached 50. Excluding the five late-feedback controls leaves static and method tied at 29 of 45. The script checks the G7 miss and G8 support route for target 4439d495135cd7110e23d0fb. Rebuilding the intervention histories requires the [original reproduction](../../accumulation/reproduce.py). No historical training files are rewritten.

### Recurrence controls

[Short-prefix conditions](../../recurrence-benchmarks/short/README.md) · [Degree and support](../../recurrence-benchmarks/controls/sparse.json) · [Corruption](../../recurrence-benchmarks/controls/corruption.json) · [Native replay](../../recurrence-benchmarks/controls/README.md)

The sequence repeating $1,-1,0$ admits a degree-two law with three terms and a degree-three law with two terms. Three consecutive shifts suffice to check both. The first two Hankel rows have nonzero two-by-two determinant. For the 12 method and corruption combinations the script recomputes sample-window agreement and compares the law and observations against the known constant or transient model. The same changed first term admits a different source. For all six native benchmark comparisons follow the [benchmark driver](../../recurrence-benchmarks/README.md), keeping the original measured revision separate.

### Positive-real filters

[Positive](../../../qa/integration/filter/positive.json) · [Negative](../../../qa/integration/filter/negative.json) · [Tie](../../../qa/integration/filter/tie.json) · [Delivery receipt](../../../qa/integration/filter/receipts.json) · [Research commands](../../../docs/RESEARCH_METHODS.md)

For two coefficients normalized to $(1,x)$ the feasible set is $-1\le x\le1$. For each sign the hinge objective is piecewise linear, so checking the endpoints and row zeroes gives the exact minima. In negative, positive sign order the three pairs are $(7,3)$, $(4,9)$ and $(1,1)$. The replay also cross-checks receipt counts for nine larger problems on three backends. Regenerating the arithmetic matrices and executing those backends requires the separate delivery study.
