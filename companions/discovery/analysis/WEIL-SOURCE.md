# Finite canonical Weil source enclosure

The source request is {"kind":"canonical-weil-source","aperture":"49/4"}.
The output encloses the real symmetric direct equation (4.4) matrix on
the centered indices −4 through 4 with the Euclidean coefficient metric.
The complex matrix in the pinned source has real entries. Its smallest
Hermitian eigenvalue agrees with the real symmetric one.
[Canonical source decomposition](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/CanonicalSourceChannels.lean)
· [Normalization reconciliation](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/SourceWeilMatrixReconciliation.lean)
· [Component definitions](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/Components.lean)

Run the source tests from this directory with **python -B -m unittest -v test_weil_source**.
All arithmetic uses Python integers and exact fractions. The source transcript
contains 19 interval channels and an event-coverage ledger. A fresh process
recomputes them from the independently supplied aperture before deriving an
81-entry interval matrix. Within the process only the private, deterministic
source rebuild is cached. The caller supplies neither interval constants nor
an event list. The code accepts this one aperture, one order and one normalization.

In [six alpha.9 replays](../../../verification/measurements/alpha9/samples/workflow.json)
the median was 10.880 s after clearing the source cache and 11.99 ms on the
next replay in the same process. All 36 changed requests were rejected.
Separate source rebuilds against the earlier implementation gave identical
certificates and a ratio of median times of 1.17 with substantial variation.
The [original comparison](../../../verification/measurements/2026-12-27-followup/analytic_replay.json)
retains its own clocks.
A fresh CLI process still pays the rebuild cost.

The source code adapts the supplied **Encabulator Architecture Pilots** and
uses the pinned Lean declarations above for normalization and source identity.
The current runtime replay verifies exact arithmetic under the derivations
below. No kernel-level refinement of the Python evaluator is included.
The shared proofs establish finite matrix properties. Upstream cofinal and
arithmetic implications remain open.

## Prime channel and constants

The grid has spacing $2^{-180}$. Multiplication takes the minimum and maximum
of the four endpoint products and rounds outward. Positive division first
encloses the reciprocal, then multiplies. Integer square root bounds a positive
square root by consecutive grid points. Inputs that have exact grid roots use
one endpoint. These operations apply to intermediate values as well as output.

The computation uses Machin's formula with alternating arctangent remainders.
The exponential at $L/2$ uses 112 terms. For $x=L/2$ the omitted series is at
most $x^{112}/(112!\,(1-x/113))$. Squaring then proves that the floors of both
endpoints for $e^L$ agree at 208,981. The event generator lists all prime powers
in the closed integer range from 2 through 208,981. The separate least-factor
sieve strips its least prime from each integer until that factor no longer
divides the quotient. Comparing all triples $(n,p,j)$ verifies uniqueness,
weight and coverage for the 18,855 events. The ledger reports 18,716 primes.

To evaluate $\log r$ for positive rational $r$, write $r=2^s u$ with
$1\le u\le2$. The power series for $2\operatorname{atanh}((u-1)/(u+1))$
has 60 retained terms and tail bounded by
$2\cdot 3^{-121}\cdot(9/8)/121$. For a rational interval use monotonicity at
its endpoints. Thus the weight $\log p/\sqrt{p^j}$ and phase
$2\pi j\log p/L$ both have outward enclosures. Sine and cosine stay within
the Taylor domain $[0,7]$. The Taylor remainder bounds are $7^{91}/91!$
and $7^{90}/90!$, respectively. Exact angle-addition identities give the other
frequencies for indices 2 through 4. Each prime power contributes its full
diagonal correlation $2(1-\log(p^j)/L)\cos(2\pi i\log(p^j)/L)$ and the
signed sine modes from the source kernel. [Source kernel](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/Kernel.lean)

## Archimedean channel

For $x>0$, write the density as
$\rho(x)=\sum_{m\ge0}\exp(-(2m+1/2)x)$. The three integrands have numerators
$\sin(wx)$, $x\cos(wx)$ and $\cos(wx)-1$. They are integrable at zero since the
numerators vanish at least linearly and $\rho(x)=O(1/x)$ there. The integral of
each absolute summand is bounded by an integrable power of $1/(2m+1/2)$.
This justifies integration term by term.

For $w=2\pi i/L$, $t=2m+1/2$, and $v=e^{-tL}$ the sine, weighted cosine and
regularized cosine integrals for a single decay term are
$$
\frac{w(1-v)}{t^2+w^2},\qquad
\frac{(1-v)(t^2-w^2)}{(t^2+w^2)^2}-\frac{Lt v}{t^2+w^2},\qquad
-\frac{w^2(1-v)}{t(t^2+w^2)} .
$$
Each follows by integrating the exponential and using $wL=2\pi i$.
Differentiating the ordinary cosine integral with respect to the decay rate
gives the weighted cosine integral. The code evaluates the first 160 decay
terms and uses a second split at 224 to cross-check the interval sums.

For the tail let $s=2N+1/2$, with $N=160$ or $224$, and $r=9/s^2$.
The bound $|w|<3$ gives $w^2/t^2\le r<1$ throughout the tail.
Removing the factors involving $v$ gives three rational series in $w^2/t^2$.
Keep powers 0 through 11. The geometric remainder for the denominator
$(1+w^2/t^2)^{-1}$ and the bound
$$
\sum_{j\ge12}(2j+1)r^j\le \frac{25r^{12}}{(1-r)^2}
$$
for the differentiated denominator give a common error bound
$250r^{12}(s^{-2}+1/(2s))/(1-r)^2$.
Here $s^{-2}+1/(2s)$ bounds the full inverse-square series by an integral.
The omitted exponential terms contribute less than $2^{-990}$ in each
integral. Indeed $L>12$ and $t\ge256$ give $v<2^{-3072}$ at the first
omitted rate and a ratio less than $2^{-24}$ thereafter. Each exponential
coefficient is bounded by 14 and the geometric sum lies within the stated
allowance.

The inverse-power series $\sum_{j\ge0}(s+2j)^{-k}$ for $k\ge2$ uses
Euler–Maclaurin with ten Bernoulli corrections. The remainder is bounded
by the integral of the absolute twentieth derivative times
$|B_{20}|/20!$, the magnitude of the last retained correction.
The periodic Bernoulli bound follows from its absolutely convergent cosine
series. The same remainder formula, followed by the harmonic limit, bounds
Euler's constant using $H_{256}-\log(256)-1/512$ and its ten corrections.
[NIST Euler–Maclaurin formula](https://dlmf.nist.gov/2.10#i)
· [Bernoulli Fourier series](https://dlmf.nist.gov/24.8#i)

The corrected scalar uses the integral of
$(1-\exp(-x/2))\rho(x)$ once. Under $u=\exp(-x/2)$ its integral from the lower
$u$ endpoint to 1 has integrand $2/((1+u)(1+u^2))$ and primitive
$\log(1+u)-\log(1+u^2)/2+\arctan u$. The implemented diagonal correction
adds the gamma and log normalization terms specified by the source.
The printed historical correction would give different entries.

## Full matrix and directional spectra

Combine the prime and Archimedean diagonals and odd sine modes with the source
signs. Add the pole to **every** entry before subtracting those channels.
The pole coefficient $32L\sinh^2(L/4)$ equals
$8L(e^{L/2}+e^{-L/2}-2)$. The final entry array checks symmetry and simultaneous
reversal of the centered indices.

The trigonometric evaluator fuses the two rounding steps of each Horner
update. The angle square is nonnegative, so the sign of each accumulator
endpoint selects the correct product extreme. For integer $p$ and positive
integers $s,d$, $\lfloor\lfloor p/s\rfloor/d\rfloor=\lfloor p/(sd)\rfloor$.
Ceilings follow by negation. This keeps the same directed endpoints and
Taylor remainder. A regression compares both recurrences, including wide
angle intervals and endpoints of the supported domain.

As an independent regression, fraction-free elimination checks the leading
minors of the exact rational midpoint shifted by the lower enclosure endpoint
and the worst row-sum radius. This proves positive definiteness of the midpoint
child by Sylvester's criterion. Symmetry bounds the operator norm of the
source error by that row-sum radius. An externally proposed rational vector
provides the upper Rayleigh witness by direct interval evaluation. These checks
reproduce the pilot interval on the **full centered matrix**,
$$
2.77429\times10^{-27}<\lambda_{\min}<2.77430\times10^{-27}.
$$
The result is a scoped finite bound. The source profile exports an enclosure
for use by the separate proof graph. It gives no independent asymptotic or
cofinal certificate.

## Tight independent box bounds

The [sharp graph](examples/graph-weil-sharp.goal.json) uses the same source transcript as the original example. The exact rational endpoints, shown below in decimal form, enclose the smallest eigenvalue of **every** symmetric matrix allowed by the independent entry intervals.

$$
2.7742965823188060854166070061506580405850218\times10^{-27}
<\lambda_{\min}<
2.7742965823188060997886161620235913677409734\times10^{-27}.
$$

The [graph instructions](GRAPH.md#tight-bounds-for-the-same-source) reproduce both the graph and its rational child. Run `python -B -m unittest -v test_box_transport` in this directory to check the independent corners, rejection cases and endpoint sharpness.

### Weighted diagonal bound

Write $M$ and $R$ for the entrywise midpoint and radius. Let $H=M+E$ with $E=E^T$ and $|E_{ij}|\le R_{ij}$. For positive weights $d_i$ set $w_i=(Rd)_i/d_i$. Pair opposite off-diagonal entries using
$2|x_i x_j|\le (d_j/d_i)x_i^2 + (d_i/d_j)x_j^2$. Then

$$
|x^T E x|\le |x|^T R |x|\le\sum_i w_i x_i^2.
$$

A positive-definite $M-aI-\operatorname{diag}(w)$ proves the strict lower endpoint $a$. The checker scales both $M-aI$ and $R$ by twice the common denominator, then uses a congruence by $\operatorname{diag}(d)$ to eliminate all weight divisions. The largest weight in the following successful vector takes 47 bits. Append the reverse of the first four terms to obtain the nine entries.

~~~text
1385155220743    11232576284148    39694426279806
79847005216352   100000000000000
~~~

The uniform and per-row shifts are both inconclusive at this lower endpoint. Weight selection is a heuristic. Replay checks positivity directly.

### Exact lower test and independent upper bound

Let $S=\operatorname{diag}(s_i)$ with $s_i=\pm1$. For any fixed vector $x$, choosing the signs of its entries gives

$$
\min_H x^T H x=x^T M x-|x|^T R |x|=x^T(M-SRS)x.
$$

Every $M-SRS$ is itself admissible. Hence all matrices have smallest eigenvalue strictly above $a$ exactly when each $M-SRS-aI$ is positive definite. Flipping every sign has no effect, leaving 256 cases here. This is the [Hertz–Rohn extremal-eigenvalue method](https://kam.mff.cuni.cz/~hladik/doc/2011-conf-SWIM-BoundEigSymIntMat-talk.pdf). The upper endpoint uses a separate rational Rayleigh vector evaluated over the whole box. The analogous exchange of maximum and minimum is not assumed.

For sharpness on a grid of spacing $10^{-70}$ take alternating signs beginning with $+1$. A rational negative direction for $M-SRS-(a+10^{-70})I$ excludes raising the lower endpoint by one step. Positive rational pivots for $M+SRS-(b-10^{-70})I$ exclude lowering the upper endpoint $b$ by one step. These two witnesses address the independent box. The analytic source can correlate errors, so neither corner needs to occur in an actual source evaluation.

### Why the fallback matters

For three coordinates let $J$ have all entries one, $M=I+J$ and $R=(J-I)/2$. The all-equal sign case has smallest eigenvalue $3/2$. Every mixed-sign case has smallest eigenvalue $(9-\sqrt{73})/4>0.11$. In contrast, any weights satisfy
$\sum_i w_i=\tfrac12\sum_{i<j}(d_i/d_j+d_j/d_i)\ge3$.
The trace of the compression of $M-\operatorname{diag}(w)$ to the plane perpendicular to the all-ones vector is $2-(2/3)\sum_i w_i\le0$. Even strict positivity at zero is beyond the weighted test here. The regression checks all eight independent off-diagonal vertices against the four sign cases.
