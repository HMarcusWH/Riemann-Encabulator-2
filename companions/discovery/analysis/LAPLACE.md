# EA03 and EA07 • Exact delayed observations and causal error

The optional analysis companion implements three bounded families under Python's exact rational arithmetic. From this directory run the following.

~~~sh
python -B -m unittest -v test_laplace
python -B -c "import laplace as l; g=l.samples()[2]; print(l.verify(g,l.propose(g)))"
~~~

Each call takes the caller's goal independently of the proposed evidence. Replay verifies the goal fingerprint, fields, dimensions, domains and claims against that goal. A change to the caller's goal requires separate review. JSON numbers for rational quantities are canonical strings such as "0", "-3" and "2/5". Complex values are two-element arrays of real and imaginary parts. Use samples() for complete JSON examples.

## Common mathematics

Delay $T\ge 0$ and grouped nodes $z_j$ with positive real part are mandatory. Each group of multiplicity $m_j$ supplies all orders $0\le p<m_j$. For a residual supported on $[T,\infty)$ put $u(s)=r(T+s)$. Define scaled raw data and their recentered observations by

$$
g_{jp}=\int_0^\infty (T+s)^p e^{-z_js}u(s)\,ds,\qquad
h_{jp}=\sum_{k=0}^p {p\choose k}(-T)^{p-k}g_{jk}.
$$

Thus $g_{jp}$ is the ordinary unnormalized Laplace moment multiplied by $e^{z_jT}$. This convention avoids an irrational scaling in the wire data. Recursion requires the lower orders even when the final requested derivative is higher. The profile uses scaled data throughout.

Write the inner product conjugate-linear in the first argument. The witnesses $\phi_{jp}(s)=s^p e^{-\bar z_js}$ satisfy $h_{jp}=\langle\phi_{jp},u\rangle$. Integrating on the half-line gives

$$
G_{ip,jq}=\frac{(p+q)!}{(z_i+\bar z_j)^{p+q+1}}.
$$

Distinct grouped nodes give independence. Indeed, a zero linear combination has zero Laplace transform on the positive half-plane. Its transform is a rational sum of $p!/(w+\bar z_j)^{p+1}$, so uniqueness of principal parts makes each coefficient zero. For the proposal use the factorial formula and dense Gaussian elimination. Replay derives each entry by integration by parts, multiplying by $z_i+\bar z_j$ and summing the lower-order entries with weights $p,q$, with boundary term one at $p=q=0$. It checks the witness equation $Gc=h$ directly. The squared norm $c^*h$ is the smallest possible energy compatible with those observations. Indeed, $u-\sum c_{jp}\phi_{jp}$ is orthogonal to the span, and equality is attained by the span element itself.

## Supported claims

**delayed-jets** declares a finite source $u(s)=\sum d_k s^{n_k} e^{-\mu_k s}$ with $\Re\mu_k>0$. The code constructs the scaled moments, and replay translates them back and verifies each integral directly against the source. The returned lower_sq is optimal for the observations alone. The separately integrated exact_target_sq uses all source information. The difference is unexplained_sq. The first included goal attains $5/4$ exactly.

**causal-neumann** fixes $Kx(t)=a\int_0^t e^{-b(t-v)}x(v)\,dv$ and solves $(I-K)x=f$, where $f$ vanishes before $T$ and equals $d e^{-bs}$ afterwards. Here $a$ is gain, $b>0$ decay and $d$ amplitude. Young's inequality gives $\|K\|_{2\to2}\le |a|/b\le q<1$, checked by squaring. After translation, the order-$n$ trial solution equals $d e^{-bs}\sum_{k=0}^n (as)^k/k!$. The exact solution $d e^{-(b-a)s}$ follows by direct substitution including $a=0$. All three functions, solution, trial and error, vanish before $T$ by causality and the convergent Neumann series.

The proposer observes the explicit solution error. Replay applies $K$ to each trial mode by integrating its polynomial part, checks cancellation of all residual coefficients through order $n$, and computes the raw residual $r=f-(I-K)x_n$. With $E,R$ the translated Laplace transforms of error and residual it derives the error jets from $(z+b-a)E=(z+b)R$ using $(-d/dz)^p$. The profile checks the following four squared quantities with exact rational arithmetic.

$$
c^*h\le\|x-x_n\|_2^2\le\frac{\|r\|_2^2}{(1-q)^2}
\le\frac{q^{2n+2}\|f\|_2^2}{(1-q)^2}.
$$

After translating by $T$, extend error $e=x-x_n$ and residual $r$ by zero to the real line. The error equation is then $e-k*e=r$, where $k(s)=a e^{-bs}\mathbf{1}_{s\ge0}$ belongs to $L^1(\mathbb{R})$. Strict contraction implies $c=b-\Re(a)>0$, so $e,r\in L^2(\mathbb{R})$. With Fourier convention $e^{-i\xi s}$, the convolution theorem gives $\widehat e(\xi)=(b+i\xi)\widehat r(\xi)/(b-a+i\xi)$. By Plancherel, $\|e\|_2^2\le h\|r\|_2^2$ whenever the following quadratic is nonnegative for every real frequency.

$$
h\bigl(c^2+(\xi-\Im(a))^2\bigr)-(b^2+\xi^2)\ge 0.
$$

For $h=1$ the linear term must vanish and $c\ge b$. For $h>1$ the discriminant condition is $(h-1)(h c^2-b^2)\ge h\Im(a)^2$. This gives a rational check at every frequency. For real gain, the optimal multiplier is $\max(1,(b/c)^2)$. Sharpness for general causal $L^2$ residuals follows by taking normalized inputs $L^{-1/2}e^{i\xi_0s}\mathbf{1}_{[0,L]}(s)$ and letting $L\to\infty$. Their Fourier energy concentrates at $\xi_0$, so their amplification approaches the squared transfer magnitude at that frequency. For complex gain the proposer bisects between $1$ and the admissible contraction multiplier $(1-q)^{-2}$. Replay verifies the proposed rational multiplier by the discriminant and checks the exact source energy against it. [Boyd and Barratt, *Linear Controller Design*, §5.2.6](https://web.stanford.edu/~boyd/lcdbook/lcdbook.pdf#page=108)

Evidence can include `resolvent_norm_sq` for a multiplier $h$ strictly smaller than $(1-q)^{-2}$. In that case the report returns this multiplier and `resolvent_upper_sq` for $h\|r\|_2^2$. The existing `upper_sq` field still reports the contraction bound. Receipts without the optional field replay with their original report. With $b=1$, $a=-49/50$ and $q=49/50$ the squared residual multiplier improves from $2500$ to $1$.

**uncertain-jets** states a universal inequality for every delayed residual whose scaled raw moments belong to the supplied complex ellipsoid. Its scaled_center and scaled_columns are recentered by the same triangular transform, giving $h=h_0+Lv$ with $\|v\|_2\le\rho$ where radius is $\rho$. Membership of any external measurements requires separate evidence. For any vector $c$, expansion of the nonnegative squared norm of the witness error and Cauchy–Schwarz give

$$
\|u\|_2^2\ge\max(0,2\Re(c^*h_0)-2P-c^*Gc),\qquad
P\ge 0,\quad P^2\ge\rho^2\|L^*c\|^2.
$$

The proposer checks the nominal ray, coordinate directions, and exact nullspace and shifted-system candidates. Its search is bounded. The outward rounded support-function penalty and Gram energy give lower evidence. When the receipt includes a feasible ellipsoid offset and matching representer coefficients, replay checks their ellipsoid membership, Gram equation and energy to obtain an upper bound. Old lower-only receipts replay with their original conclusions. A zero gap proves an exact optimum. The previously missed two-node example closes at $4/9$. Nonzero gaps give verified brackets.

## Optional dyadic search for uncertain jets

A caller can trade bracket width for a fixed number of projected steps. This
option belongs to the Python proposer. The goal, receipt schema, verifier and
default search remain unchanged. From this directory run

~~~python
import laplace

goal = dict(laplace.samples()[3], scaled_center=[["1", "1"]], radius="1/2")
for policy in ("exact", "dyadic"):
    proof = laplace.propose(goal, robust_search=policy)
    result = laplace.verify(goal, proof)
    print(policy, result["lower_sq"], result["upper_sq"], result["optimality_gap_sq"])
~~~

For $A=L^*G^{-1}L$ and $b=L^*G^{-1}h_0$, the primal energy is
$h_0^*G^{-1}h_0+2\Re(v^*b)+v^*Av$. Starting at zero, the dyadic path takes
at most 24 steps towards the minimum. The unrounded update is

$$
 v' = \operatorname{proj}_{\|v\|\le\rho}
 \left(v-\frac{Av+b}{\operatorname{tr} A}\right).
$$

The trace bounds the largest eigenvalue of the positive semidefinite
matrix $A$. For trace zero, zero offset suffices. The proposer rounds the
normalized coefficients once to a grid of spacing $2^{-96}$ and performs
the affine updates in integer units. Projection divides by an upper bound
on the trial norm when necessary and truncates each component toward zero.
It checks the resulting offset against the exact ball and reconstructs the
primal coefficients $G^{-1}(h_0+Lv)$ exactly. A worse primal energy falls
back to the zero offset.

The proposed dual direction is a separate rounding of those coefficients
to the same grid. The support penalty is rounded **up** to the next multiple
of $2^{-64}$ when necessary. Replay recomputes the quadratic form, checks
the squared support inequality and checks the primal Gram equation. A dual
candidate must improve the best nominal or coordinate bound to replace it.
These fallback directions can have general rational coordinates. The existing
output size limit still applies. A valid lower bound may stand alone if the
primal data exceed that limit.

The following examples count calls to the dense elimination routine, including
multi-column solves. Gaps are displayed approximately. The second fixture
is in [the nearly dependent column test](test_laplace.py).

| Input | Default solves | Dyadic solves | Default squared-energy gap | Dyadic squared-energy gap |
|---|---:|---:|---:|---:|
| Scalar example above | 24 | 2 | $1.25\times 10^{-33}$ | $2.11\times 10^{-20}$ |
| Two nearly dependent complex columns | 23 | 2 | $4.69\times 10^{-32}$ | $7.26\times 10^{-20}$ |

An elimination count omits the projected iterations and the size of the
rational operands. The default shifted-system search can deliver a tighter
bracket. The dyadic search gives no convergence or runtime guarantee.

## Limits and provenance

The profile allows eight jets total, multiplicity up to six, up to eight modes of degree at most eight, up to eight uncertainty columns, and Neumann orders 0 through 12. Goal rational components are bounded to ten decimal digits per numerator and denominator. Serialized output scalars are capped at 10,000 bits and evidence input at 3072 decimal digits per component. Python intermediate arithmetic remains arbitrary precision. Apply caller-side time and memory budgets to hostile inputs. The profile raises ValueError on malformed input, domain violation, invalid evidence or output capacity overflow. An exception leaves the mathematical goal open.

This is an executable adaptation of the Zeta23 complex jet/projection and delayed-causal arguments, plus a classical Volterra test problem and a robust quadratic witness. The original X09 implementation covers real positive rational nodes. The Python profile has exact finite replay and the mathematical derivations above. The proof obligations for a Lean checker and executable refinement remain open. General causal kernels, fitted filter inversion, authentication of externally measured data and arbitrary interval-valued complex nodes lie outside this profile.

[Zeta23 dual certificates](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICARound2/DualCertificates.lean) · [Truncation controls](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICARound2/TruncationControls.lean) · [Original X09](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/488b503371d1d573824d6c4b9493afd468dec7fa/src/laplace_gram.rs) · [Half-plane reproducing kernels](https://www.cambridge.org/core/journals/canadian-mathematical-bulletin/article/on-hardy-kernels-as-reproducing-kernels/2B6DEA7B6CF29A5F222D66D7F16A8F17)
