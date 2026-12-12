# Finite power-window audit

[The ramp verifier](RAMP.md) certifies integrals on one integer interval.
[The power-window audit](power_windows.py) selects **every** binary power window
within that verifier's endpoint limit. It replays the first and second moments
together, scales their rational enclosures, and reports which doubling intervals
they contain. The report always leaves the uniform tail open.

## Run and replay

From the repository root, use a fresh filename for the proof.

```sh
python3 -B companions/discovery/analysis/power_windows.py goal > power.goal.json
python3 -B companions/discovery/analysis/power_windows.py prove power.proof.json
python3 -B companions/discovery/analysis/power_windows.py verify power.proof.json
python3 -B companions/discovery/analysis/analysis_cli.py verify power.goal.json power.proof.json
```

The first command prints an ordinary analytical batch goal. The audit derives
that goal from the supported endpoint limit each time, independently of the
file being checked. The proof uses the existing `encabulator/analysis/1` format.
The ordinary verifier checks four finite integrals. The audit additionally
computes the coverage table and normalizations. Pass the **proof file** to
either verifier. The printed report is a summary and cannot serve as evidence.

The audit returns exit code 0 and `status: finite-only` for success. Invalid
evidence, resource limits or an existing output file produce exit code 2.
The standard 4 MiB proof limit, duplicate-key checks and source bindings apply.
Run `python3 -B -m unittest -v test_power_windows test_ramp` from this directory
for the exact controls and an independent numerical cross-check.

## What was measured

Use the unweighted literal prime ramp with the source pin and positive part
from [the integral profile](RAMP.md). For integers $j\ge 1$ set

$$
P(x)=\max\left(0,\sum_{n\le x}\Lambda(n)(x/n-1)-x\log x+(1+\gamma)x\right),
\qquad
J_r(a,b)=\int_a^b P(x)^r\,\frac{dx}{x^2},
\qquad a_j=2^{2j},\quad b_j=2^{3j}.
$$

Every such window satisfies $b_j^2=a_j^3$. Other windows with that identity,
such as $[9,27]$, lie outside this particular sequence. The two normalized
quantities for the critical-line test appear as `scaled_moment` and
`scaled_energy`. The table rounds the exact intervals further outwards.

| $j$ | Window | $2^j J_1(a_j,b_j)$ | $J_2(a_j,b_j)/j$ |
|---|---|---|---|
| 1 | $[4,8]$ | $[0.45724385,0.45724386]$ | $[0.41820223,0.41820224]$ |
| 2 | $[16,64]$ | $[0.34377477,0.34377478]$ | $[0.07883664,0.07883665]$ |

Both normalized quantities are below $1/2$ on the tested prefix. The first
unsupported window is $[64,512]$ because the endpoint limit is 125. The
`dyadic_coverage` table lists every full interval $[2^k,2^{k+1}]$ with $k\ge 2$
and $2^{k+1}\le 125$. Its `contained_in` field gives all indices $j$ containing
the entire interval. The gap $[8,16]$ has an empty list. It can be checked
separately by the existing verifier. No property of its integral follows from
the two adjoining endpoints alone.

## What a uniform proof would require

For this exact profile, **either** one of the following estimates would suffice
for the critical-line target. The same choice, a fixed $C>0$ and a fixed
starting index $j_0$ must work for every integer $j\ge j_0$.

$$
 2^j J_1(a_j,b_j)\le C
 \qquad\text{or}\qquad
 J_2(a_j,b_j)\le Cj .
$$

Here is the analytic reasoning behind that specification. It remains outside
the finite verifier. Write $X=2^k$ for $k\ge 4$.

* For the first estimate choose $j=\lfloor k/2\rfloor$. Then
  $2j\le k$, $3j\ge k+1$ and $a_j\ge X/2$. By containment and positivity,
  $J_1(X,2X)\le C\sqrt{2/X}$ for sufficiently large $k$.
* For the second estimate choose $j=\lceil(k+1)/3\rceil$. Again
  $2j\le k$ and $3j\ge k+1$. Thus $J_2(X,2X)=O(\log X)$.
  Cauchy–Schwarz with the same density gives
  $J_1(X,2X)^2\le J_2(X,2X)/(2X)$.

Either bound makes the Mellin integral of $P(x)$ against $x^{-s-1}dx$
absolutely convergent for $\Re s>1/2$. Indeed each doubling interval
contributes at most a constant times $X^{1-\Re s}J_1(X,2X)$, and the
geometric decay dominates the possible logarithmic factor.

Let $G$ be the signed ramp, so $P=G_+$ and $G=P-G_-$. For $\Re s>1$,
termwise integration yields

$$
 F(s)=\int_1^\infty G(x)x^{-s-1}\,dx
 =\frac{-\zeta'(s)/\zeta(s)}{s(s-1)}
 -\frac{1}{(s-1)^2}+\frac{1+\gamma}{s-1}.
$$

The [Laurent expansion at one](https://dlmf.nist.gov/25.2#E4) cancels both
polar terms there. On the real interval $0<s<1$, the alternating series for
$(1-2^{1-s})\zeta(s)$ is strictly positive. Consequently the transform of
$G_-$, given initially by the transform of $P$ minus $F$, continues through
the real ray $s>1/2$.

Positivity turns this continuation into convergence. If the abscissa $b$
of the nonnegative integral for $G_-$ exceeded $1/2$, analyticity near $b$
would allow a Taylor series centered at $b+\eta$ to reach $b-\eta$ for a
sufficiently small $\eta>0$. Differentiation under the integral at $b+\eta$
gives a series there with nonnegative terms after substituting the increment
$-2\eta$. Monotone convergence sums the exponential series inside the
integral, contradicting divergence at $b-\eta$.

Thus both transforms would be holomorphic on $\Re s>1/2$. A zero $\rho$
of multiplicity $m$ in that half-plane would give the displayed expression
for $F$ a pole of residue $-m/[\rho(\rho-1)]$, a contradiction.
[The functional equation](https://dlmf.nist.gov/25.4) supplies the symmetry
of the nontrivial zeros.

The report marks this analytic transfer `unchecked`. The argument depends
on a uniform premise absent from the finite data. Even an unbounded
subsequence may miss arbitrarily large intervals. For example, taking
$j=2^m$ leaves gaps between exponents $3j$ and $4j$. Extending the numerical
cutoff only enlarges the finite prefix.
