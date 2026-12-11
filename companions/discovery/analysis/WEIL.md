# Power energies and canonical Weil directions

The two operations use standard Python integer and rational arithmetic. Run
`python -m unittest -v test_weil` in this directory. Import `weil`, pass a
caller-owned goal to `propose(goal)`, then replay with `verify(goal, cert)`.
`samples()` returns five runnable requests. Every rational value is a reduced
string with a positive denominator, with integers represented as decimal
strings. Missing or extra object fields, precondition failures and mismatched
receipts raise `ValueError`. A resource or domain rejection leaves the
mathematical question open.

## Power energy

For `kind = power-energy` supply `p`, `a`, `L`, `Y` and integer `bits`.
The admissible domain has $p,a>0$ and $L,Y\ge1$. The function is fixed to
$f(x)=x^{1/2+a}$. On the requested finite window its positive-part energy is

$$
\int_Y^{Y^L} \frac{f(x)_+^p}{x^{1+p/2}}\,dx
=\int_Y^{Y^L} x^{pa-1}\,dx
=\frac{Y^{pLa}-Y^{pa}}{pa}.
$$

For each reduced exponent $m/n$ the proposer computes the floor of
$2^{\mathrm{bits}}Y^{m/n}$ by integer bisection. The independent replay accepts
a floor $k$ only after checking
$(k/2^{\mathrm{bits}})^n\le Y^m<((k+1)/2^{\mathrm{bits}})^n$.
Exact equality on the left closes the power to one point. An identical
endpoint gives zero energy. The verified result carries `status = established`,
an interval, and an exactness flag. A conditional claim about an actual
weighted prime source or any asymptotic rate would require further premises.

At $Y=16$, $a=1/2$, $L=3/2$, the first two samples return $8$ and $48$.
The third, $p=3/2$, encloses $\frac43(16\sqrt2-8)$ and its tests compare
the endpoints using rational squaring. This is a bounded specialization of
`generalPositiveWindowEnergy_power_model`. [Pinned Zeta23 theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICATerminal/Analytic/GeneralPositiveEnergySharpness.lean)

## Canonical Weil direction

`kind = weil-direction` computes a **conditional interval** for the quadratic
form $u^{\mathsf T}(H-\mathrm{shift}\,I)u$ in a real centered coefficient
chart. The source convention is $H=\mathrm{pole}-\mathrm{arch}-\mathrm{prime}$.
The caller supplies the following fields.

| Field | Interpretation |
|---|---|
| `aperture`, `shift` | Positive aperture $A$, scalar shift in the physical metric |
| `parity`, `seed` | `even` or `odd` and $y_0,\ldots,y_K$ with $K=\lceil A/4\rceil$. Reconstruct negative indices by parity |
| `archDiagonal`, `primeDiagonal` | Intervals at $0,\ldots,K$ for the reduced Archimedean diagonal and the complete prime diagonal |
| `archScalar` | Enclosure for the separate common Archimedean scalar correction |
| `archModes`, `primeModes` | Intervals at $1,\ldots,K$ for the odd primitive sequences $\alpha_n$ and $s_n$. Their order-zero terms vanish |

Each interval is a pair of rational strings in ascending order. With von
Mangoldt weight $\Lambda$, the prime primitive is
$s_n=\pi^{-1}\sum_{k=2}^{\lfloor e^A\rfloor}\Lambda(k)k^{-1/2}\sin(2\pi n\log(k)/A)$.
The reduced diagonal and scalar follow the corrected equation-(4.4)
source decomposition. The caller retains the obligation of enclosing
the named true mode values, full prime sums and corrections at precisely
this aperture. The synthetic boxes in the examples are arithmetic tests.
The replay always returns `status = conditional` for this operation,
including when the returned `sign` is strict. A straddling interval gives
`sign = unresolved`. The conclusion applies only to the supplied direction.
The implementation contains no zero-side evaluation. [Channel decomposition](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/CanonicalSourceChannels.lean) · [Prime kernel](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/Kernel.lean) · [Components](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/Components.lean)

### Exact cancellation and replay

The verifier reconstructs all centered coefficients, rejects the zero
vector, and checks $\sum n^j y_n=0$ for $j=0,\ldots,7$. By parity these are
four independent requirements when the corresponding rows have full rank.
With $b=A^2/(16\pi^2)$ and $u_n=(b+n^2)y_n$, the physical metric is
$\sum_n (b+n^2)^2y_n^2$. The two pole amplitudes differ by constant factors
from $\sum y_n$ and $\sum n y_n$, since the denominator in each pole
factor is $16\pi^2(b+n^2)$. Both vanish identically. Higher seed moments
give the endpoint and slice conditions via
$M_j(u)=bM_j(y)+M_{j+2}(y)$. [Canonical Weil journal, Proposition 8.1](https://github.com/HMarcusWH/zeta-23-lean/blob/d23cd95e4f0feb8d180f1d8746d8092c5cdc9549/papers/2026-12-04/master/Canonical_Weil_Journal.pdf)

Both subtracted channels have off-diagonal entries
$(h_j-h_i)/(i-j)$ with odd $h$. For $T_{ij}=1/(i-j)$ off diagonal and
$T_{ii}=0$, the subtracted quadratic form contributes
$2\sum_i u_i(Tu)_i h_i$. Negative and positive modes pair, giving
$4u_i(Tu)_i h_i$ for each $i>0$. The proposer returns one quadratic
polynomial in $b$ per weight in ascending coefficient order. The verifier
independently expands every ordered pair on the full axis and derives
the same weight table. Only then are the mode intervals introduced.
The verifier encloses $\pi$ using the alternating Taylor bounds in
$\pi=16\arctan(1/5)-4\arctan(1/239)$ and rounds $b$ outward to 128 fractional
bits. This common analytic enclosure and the interval arithmetic are trusted
software components. Source provenance and the derivation are distinct from
an executable refinement proof.

### Measured regression

The final two samples use consecutive finite differences on the centered
grid to annihilate all required moments. A separate regression sets every
Archimedean mode interval to $[-1,1]$ and sets the remaining channels to zero.
With zero shift the grouped enclosure has radius less than $1.1\|u\|^2$
on both synthetic fixtures. Independent entrywise interval boxes have radius
greater than $5\|u\|^2$ on both. Thus shift $-2$ certifies a positive
direction with grouped replay, while entrywise interval arithmetic leaves
the sign open. This tests shared-symbol cancellation against independent
entry boxes. A conventional implementation preserving the same shared
coefficients can reproduce the improvement.

## Explicit bounds

Rational inputs have at most 48 bits per numerator and denominator and
32 characters per token. The power base numerator has at most 32 bits.
The reduced powers $pa,pLa$ require numerators at most 96 and denominators
at most 64, with dyadic precision from 8 through 192 fractional bits.
The two root-floor tokens allow up to 1024 digits each. The Weil cutoff
is at most 12, hence at most 25 centered coordinates. Empty carrier
dimensions cannot supply nonzero directions. Work for the coefficient
replay grows quadratically in the number of modes. Upstream analytical
source generation is outside these bounds.
