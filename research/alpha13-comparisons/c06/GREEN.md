# Finite Green quotient, order one

This implementation bounds the long-divisor quotient on one entire horizon. It uses no short-divisor asymptotic formula. The restrictions are integer levels 5 through 28 and a positive rational upper bound at most one for the full energy on the parent interval. Optimality and uniform bounds in the level remain outside this experiment.

## The exact problem

Set $Y=r^2$, $X=r^3$, $A=X/(\log X)^2$, $M=\lfloor A^{3/4}\rfloor$ and $t=\log x$. For $A\le x\le X$ the local field is

$$
L(t)=\sum_{A<n\le x}\frac{\Lambda(n)}{\sqrt n} G_1(t-\log n),
\qquad G_1(s)=\mathbf1_{s\ge0}(e^{s/2}-e^{-s/2}).
$$

Each term is $\Lambda(n)(x/n-1)/\sqrt x$ on its support, with value zero at entry. Replace $\Lambda(n)$ by $\sum_{mk=n,\ m\le M}\mu(m)\log k$ to obtain the short field $S$. The long field $T$ uses $m>M$. At every event $L=S+T$. The reviewer factors each $n$ and verifies this coefficient identity separately for each formal $\log p$, including $n=X$. At $n=1$ all terms are zero.

The quantity to bound is $\inf_B\int_{\log A}^{\log X}|T(t)-B(t)|\,dt$ over backgrounds $B(t)=e^{t/2}P(t)+e^{-t/2}Q(t)$ with each degree at most two. We construct a single global candidate $B_L-B_S$. No interval-dependent refitting is allowed.

## Full energy and the missing lower interval

Write $H_z(x)=\sum_{n\le z}\Lambda(n)(x/n-1)$. Choose the admissible background
$B_L(t)=[x(t-1-\gamma)-H_A(x)]/\sqrt x$. Then
$L(t)-B_L(t)=[H_x(x)+x(1+\gamma-t)]/\sqrt x$.
Since $dt=dx/x$, its squared norm on $[\log Y,\log X]$ is precisely
$E=\int_Y^X(H_x(x)/x+1+\gamma-\log x)^2\,dx$. The signed ramp is squared in full.

Every tested level has $A<Y$. The parent energy alone misses a positive-length interval. We integrate the same square on $[A,Y]$ for the additional cost $D$. The reviewer also recomputes the integral on $[Y,X]$ to validate the supplied full upper. It uses that supplied upper in the final bound.

## A direct alternative for the short branch

The producer uses a forward Möbius sieve and builds the Gram matrix of the six permitted basis functions over the entire horizon. It integrates their products against the piecewise short field, solves a 6-by-6 linear system, then rounds the coefficients to rational multiples of $10^{-12}$. It evaluates the residual cost $R=\|S-B_S\|_2^2$ **after** rounding. This projection proposes a good background. Its optimality is irrelevant for validity.

The integrals are finite sums over the integer breakpoints and the actual real lower endpoint. For each cell the residual has the form $e^{t/2}p(t)+e^{-t/2}q(t)$. The producer uses recurrences for exponential moments. The reviewer reconstructs the fields using square-free divisors and prime valuations, squares their polynomials and evaluates primitives in Arb at higher precision. For $s=\pm1$ it integrates $e^{st}F(t)$ as $e^{st}U(t)$ where $U=s\sum_{k=0}^{\deg F}(-s)^k F^{(k)}$. Direct differentiation gives $U'+sU=F$. The mixed term $2pq$ has an ordinary polynomial primitive.

Triangle inequality and Cauchy–Schwarz now give the bound

$$
\inf_B\|T-B\|_1
\le \sqrt{\log(X/A)(E+D)} + \sqrt{\log(X/A)R} \le q.
$$

All costs and the final bound are rounded upward on a rational grid. A valid but loose $q$ can fail a requested comparison. That leaves the actual size of the infimum unresolved.

## What was implemented

SymPy supplies factorization and Möbius values. FLINT/Arb supplies real-ball operations, linear algebra and polynomial primitives. The split, support conventions, propagation of the parent energy, admissible background, integration recurrences, cost accounting and reviewer are custom code. The reviewer does not run the producer or fit the background. They share FLINT, SymPy, scale checks, source tags and the final bound formula. The inequalities above are mathematical arguments in prose. The evidence is computational.

Run `python -m c06.green_tests` from the directory containing `c06`. The tests cover levels 5 through 10, false input energy even when used to regenerate the certificate, underpaid costs, altered signs, a changed source, invalid scope and a valid loose bound. Changing the endpoint label is a convention check. At these levels $A$ is nonintegral and a ramp is zero at its entry, so the endpoint label alone need not change the integral. The test on the changed floor actually changes which event enters first.

For a real energy swap, run `GREEN_STRESS=1 python -m c06.green_tests`. At level 28 the full upper $4381728564/10^{12}$ gives $q=271897180877/10^{12}$. Supplying the positive-part upper $4381525359/10^{12}$ to both producer and reviewer, even with freshly regenerated evidence, is rejected by the independent integral check. Level 28 has $D\le 0.010989153208$ and $R\le 0.000007461040$. The supplemental cost $D$ is larger than the parent energy.
