# Literal prime-ramp integrals

`ramp.py` certifies finite quadratic positive-part energies for integer
endpoints $1\le a<b\le125$. Run `python -m unittest -v test_ramp` from the
analysis directory. The public input is, for example,

```json
{"kind":"literal-ramp-energy","lower":25,"upper":125}
```

Pass the independent goal to `ramp.propose(goal)` and
`ramp.verify(goal, certificate)`. The result contains rational interval
endpoints. `canonicalPowerWindow` records whether $b^2=a^3$.
The formula in scope is the literal, unweighted source in
`Zeta23.OPICARound6.PrimeDeficit.literalG` and the $p=2$ density.
The exact Zeta23 commit is `f6471f0e2027e2aaaca1315e0768826ee01e5840`.
The separate implication from the prime-deficit hypothesis remains open
in that source. The certificate addresses one finite integral.
[Literal source](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICARound6/PrimeDeficit/Source.lean) · [General density](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICATerminal/Analytic/GeneralPositiveEnergyWindow.lean)

## Complete cells

For $\Lambda(p^k)=\log p$ and $\Lambda(n)=0$ elsewhere,

$$
G(x)=\sum_{n\le x}\Lambda(n)(x/n-1)-x\log x+(1+\gamma)x,
\qquad E(a,b)=\int_a^b\frac{G(x)_+^2}{x^2}\,dx.
$$

The proposal enumerates all powers of primes through $b$, including any
that have zero weight at the final endpoint. Replay independently scans every
integer and strips multiples of its least divisor. On a successive cell
$[l,r]$, set $A=1+\gamma+\sum_{n\le l}\Lambda(n)/n$ and
$B=\sum_{n\le l}\Lambda(n)$. The new term at $r$ vanishes there. Thus
$G(x)=x(A-\log x)-B$ everywhere on the closed cell.
Since $G''(x)=-1/x<0$, positivity of both endpoint lower bounds proves
positivity throughout. An inconclusive endpoint returns an unresolved cell
error. Every event cell in $[1,125]$ passes this test.

Writing $D=A-\log x$, a primitive of $(D-B/x)^2$ is
$x(D^2+2D+2)+BD^2-B^2/x$. Its derivative is exactly the required
integrand. The verifier builds $A,B$ afresh for each complete cell, evaluates
this expression at both endpoints using outward rational bounds and sums
the resulting mass intervals. The proposal and replay share interval
primitives. The standalone test supplies a separate numerical cross-check
through a Decimal midpoint series on unit panels. It uses a tabulated Euler
constant, decimal logarithms and direct convolution of the series for
$G(x)/x$. The Taylor reference has no proof authority.

## First positive-part moment

Use the same goal fields with `"kind":"literal-ramp-moment"`. Replay certifies
$\int_a^b G(x)_+\,dx/x^2$. Once a cell is proved positive, an antiderivative
is $B/x-(A-\log x)^2/2$. Its derivative is $(A-\log x)/x-B/x^2$.
The verifier evaluates both endpoints with outward rational bounds and sums
the cell enclosures. This incorporates the first-moment calculation from the
architecture pilot into the same prime-power and cell coverage checks as the
energy profile.

On $[50,125]$, the direct enclosure has width below $10^{-28}$ and proves a
strict upper bound of $443/20000$. The Cauchy–Schwarz bound using the certified
quadratic energy on that same interval exceeds this threshold. An independent
midpoint series provides a numerical cross-check of the direct enclosure.

The [finite power-window audit](POWER-WINDOWS.md) replays both densities
together for every supported interval of the form $[2^{2j},2^{3j}]$ with
integer $j\ge 1$. It reports coverage gaps and states the separate uniform
tail required for a critical-line argument.

## Analytic constants and bounds

For each integer $n=2^jv$ with $1\le v<2$, compute
$\log n=j\log 2+\log v$. At $v\in[1,2]$ let $t=(v-1)/(v+1)$. After 40 terms
of the positive series $2\sum_{k\ge0}t^{2k+1}/(2k+1)$, the omitted tail
lies in $[0,2t^{81}/(81(1-t^2))]$.

For Euler's constant use $H_N=\psi(N)+1/N+\gamma$ at $N=64$ and the
positive-real digamma remainder. The approximation
$H_N-\log N-1/(2N)+\sum_{k=1}^8 B_{2k}/(2kN^{2k})$ is a lower bound.
The remaining error is at most $43867/(798\cdot18N^{18})$ because the
first omitted Bernoulli number is $B_{18}=43867/798$.
The implementation rounds log, Euler and cell mass intervals outward
on the grid $2^{-136}\mathbb Z$. The resulting interval arithmetic is
independent of floating-point rounding modes. [NIST DLMF section 5.11, equations 5.11.2 and error bounds](https://dlmf.nist.gov/5.11#ii)

## Reproduced examples

The displayed endpoints round the rational results further outward.

| Window | Complete cells | Prime powers through upper endpoint | Enclosed energy |
|---|---:|---:|---|
| $[4,8]$ | 3 | 6 | $[0.4182022301040721331541391343139,0.4182022301040721331541391343158]$ |
| $[9,27]$ | 8 | 15 | $[0.250639336063037706165146848934,0.250639336063037706165146848951]$ |
| $[16,64]$ | 17 | 27 | $[0.157673291989941890219299132837,0.157673291989941890219299132908]$ |
| $[25,125]$ | 28 | 42 | $[0.1079015182031133414976366098971,0.1079015182031133414976366101150]$ |

All four passed the independent series comparison. The extension includes the
endpoint $125=5^3$, whose contribution vanishes at the endpoint. Tests reject changed
prime powers, source pins, altered Euler bounds, omitted endpoint events,
malformed cells, changed masses, stale windows and additional fields.
This is a Python analytical profile using classical enclosures on the pinned
research source. General weighted transfer, large-cutoff growth rates and
formal refinement of the Python implementation remain separate obligations.
