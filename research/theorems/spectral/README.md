# A weighted difference Gram formula for Zeta-23

**The cofinal upper is open.** The result below gives a positive diagonal approximation with a *relative* error uniform over the whole integer quadrant at each fixed exterior rank. It handles collisions of leading magnitudes without a choice of phase or a shift off a transition slope. It also gives an asymptotic identification result from real coefficients. The proof is on paper. Two local polynomial identities have a standalone Lean check. Neither the Lean file nor the finite experiment establishes the analytic theorem.

The research question came from Zeta-23 [PR 340](https://github.com/HMarcusWH/zeta-23-lean/pull/340), inspected at `22f55b2e145b5b2c665d023a842163ef700ed67e` before constructing the experiment. The linked files below use this pin. This is an unscored, AI-assisted design using the supplied filter, prior arguments and a choice of kernel made during analysis. The blinded solver did not originate the analytic proof. The numerical implementation here is Python. Any native check of its local identity in the parent study has that narrower scope.

## 1. Question and exact inputs

The [index](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/README.md) explicitly leaves the independent spectral upper open. The older [Leakage §7](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/transfer/Leakage.md) asks for nonnegative sign of a normalized rank-one determinant at arbitrarily large indices. In the newest formulation in [Filter §§1–2](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/descent/filter/Filter.md), put

$$
h_n=[z^n](\xi'/\xi)(3/2+2z/(1-z)),\quad S h_n=h_{n+1},\quad Q(X)=(1-X)(1+iX)/4,
\quad D(n,m)=Q(S)^m h_n.
$$

The missing implication requires an **independent** proof that for every integer $M$ there exists $m\ge\max(1,M)$ such that
$|D((m+1)^2,m+1)|^2\le |D(m^2,m)|^2$.
An upper on a single finite cone in $n/m$ misses this quantifier. [Slopes](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/descent/filter/Slopes.md) resolves ties for each fixed slope by shifting the sample. Here the observable changes. No transition slope is supplied.

For $n\ge1$ and $m\ge0$ use the absolutely convergent input

$$
D(n,m)=\sum_p a_p\lambda_p^n Q(\lambda_p)^m,\qquad
p=\rho-1/2,\quad \lambda_p=(p+1)/(p-1),\quad
a_p=b_p\frac{2}{1-p^2},
$$

where $\rho$ runs over **distinct** nontrivial zeros and $b_p$ is the finite multiplicity. This is Filter (3), with $m=0$ included. Indeed the log derivative of the centered Hadamard product has a constant regularizer for each simple logarithmic pole. The positive-order coefficients of $((1+z)/(1-z)-p)^{-1}$ have first coefficient $-2/(1-p)^2$ and ratio $\lambda_p$. These give the formula after multiplying by $b_p$. Standard local normal convergence of the regularized log derivative permits extraction near zero. The zero count $O(T\log T)$ and $|1-p^2|\ge |\Im p|^2$ give $\sum |a_p|<\infty$ by dyadic summation, including multiplicities. These inputs require no finite zero computation. The numerical constants in §5 use additional inputs.

Write $r_p=|\lambda_p|$, $q_p=|Q(\lambda_p)|$, $u_p=1-\lambda_p$ and $G_p=1+|u_p|^2$. The distinct nonreal sites are bounded, $r_p\to1$, $q_p\to0$, $G_p\to1$ at high ordinates. All $G_p>1$. The zeros have $|\Im p|>4$ by Filter §2, so $\Re\lambda_p>0$ and $q_p>0$. The open right half of the centered strip corresponds to $r_p>1$. Conjugation pairs equal radii. Reflection $p\mapsto-\bar p$ takes $\lambda$ to $1/\bar\lambda$. Infinitely many distinct zeros, finite multiplicities, reflection symmetry and finiteness on compact sets provide arbitrarily many distinct sites with $r_p\ge1$.

## 2. Uniform diagonalization at any fixed rank

Fix any integer $k\ge1$. For integer $n\ge1,m\ge0,L\ge k-1$ set $\Delta=1-S$ and define

$$
Y_{ij}=\binom{L}{i}^{1/2}\Delta^i D(n+j,m),
\qquad 0\le i\le L,\quad 0\le j<k,\qquad T_{L,k}(n,m)=\det(Y^*Y).
$$

Forming the Gram cancels the square roots entirely. For $A$ a set of $k$ sites put $V_A=\prod_{p<s\in A}(\lambda_s-\lambda_p)$ with any consistent site ordering. Define
$$
P_p=r_p^n q_p^m G_p^{L/2},\qquad
Z_{L,k}(n,m)=\sum_{|A|=k}|V_A|^2\prod_{p\in A}|a_p|^2P_p^2.
$$

**Theorem.** For each fixed $k$ there exist constants $C_k<\infty$ and $0<\eta_k<1$ depending on the actual divisor, independent of all three indices, such that
$$
|T_{L,k}(n,m)-Z_{L,k}(n,m)|\le C_k\eta_k^L Z_{L,k}(n,m).
$$
In particular $T$ is positive for every $n,m$ once $L$ is sufficiently large. No effective divisor-independent onset is asserted.

**Proof.** Define $v_p(i)=\binom Li^{1/2}u_p^i/G_p^{L/2}$. The binomial theorem makes these unit vectors, and
$$
\langle v_p,v_s\rangle =
\left(\frac{1+\bar u_p u_s}{\sqrt{G_pG_s}}\right)^L,
\qquad
G_pG_s-|1+\bar u_p u_s|^2=|u_p-u_s|^2.
$$
The last identity is `overlap_gap` in [Gap.lean](Gap.lean). Expanding the exterior product of the $k$ columns of $Y$ yields
$$
\bigwedge_{j=0}^{k-1}Y_{\cdot j}
=\sum_{|A|=k} d_A\bigwedge_{p\in A}v_p,
\qquad
d_A=V_A\prod_{p\in A}a_p\lambda_p^nQ(\lambda_p)^m G_p^{L/2}.
$$
For each fixed $n,m,L$ absolute convergence follows from bounded site coordinates and summable amplitudes. Take finite truncations and pass to the limit. Squaring the norm gives $T$. The desired diagonal sum is $\sum_A|d_A|^2$.

Here is the uniform step. Choose $k$ distinct anchors as specified below with $r\ge1$ and a finite set $F$ containing them. Enlarge $F$ so each site outside it has $r$ at most the smallest anchor radius, $q$ at most the smallest anchor $q$, and $G$ at most $\theta^2$ times the smallest anchor $G$, for one $0<\theta<1$. For the radius condition, if infinitely many $r>1$ exist choose every anchor there. Otherwise include every $r>1$ in $F$ and use anchors of radius at least one. This also handles the case of infinitely many unit sites.

Set $M=\max_{A\subset F, |A|=k}\prod_{p\in A}P_p$. Any $A$ meeting the tail can replace its outside members by unused, distinct anchors. Thus its product is at most $\theta^L M$. Since $|V_A|$ is bounded for fixed $k$ and $\sum_A\prod_{p\in A}|a_p|\le (\sum |a_p|)^k/k!$, the sum of the absolute coefficients is $O(M)$, its tail $O(\theta^L M)$. The lower bound $Z\ge c M^2$ follows by taking the minimum of $|V_A|^2\prod|a_p|^2$ over the finitely many $k$-sets inside $F$. It is positive by distinctness. Wedges of unit vectors have norm at most one, so all terms in the squared norm involving the tail cost $O(\theta^L M^2)$, and the omitted diagonal fits this allowance.

For $p\ne s$ in $F$ the kernel identity gives $|\langle v_p,v_s\rangle|\le\sigma^L$ for a common $\sigma<1$ (choose a positive upper bound). Inner products of two ordered wedges are determinants of mixed Gram matrices. For the same set only the identity permutation lacks an off-diagonal factor. For different sets every permutation has one. Thus their difference from the Kronecker delta is at most $k!\sigma^L$. Summing and dividing by the lower bound proves the assertion with $\eta_k=\max(\theta,\sigma)$. This argument never takes a positive minimum separation over the infinite set.

## 3. One-sided signs and the remaining direction

Write $R_k$ for the product of the largest $k$ radii at distinct sites. For large $L$, uniformly in $n,m$,
$$
1-O(\eta^L)\le T_{L,k}(n+1,m)/T_{L,k}(n,m)
\le R_k^2+O(\eta^L),
$$
where constants and $\eta<1$ may change. Indeed the quotient of diagonal sums is a positive weighted mean of $\prod_{p\in A} r_p^2$. For the lower bound discard outside sets using the tail estimate. A finite-set term with radius product below one contains a left site whose right reflection is missing. Replace it by that reflection. Both $r$ and $G$ strictly increase and $q$ increases since $|Q(1/\bar\lambda)|=|Q(\lambda)|/|\lambda|^2$. Thus the original term costs an exponentially small fraction of the replacement, uniformly in $n,m$. Fixed nonzero amplitude and Vandermonde quotients are harmless across finitely many replacements. The replacement need not lie in $F$ since the full positive sum is available. This proves the lower bound.

In addition, Cauchy–Schwarz applied to $Z$ proves $Z(n+1)^2\le Z(n)Z(n+2)$ for every $n$. The two-summand identity is `two_site` in Lean. The theorem transfers this inequality to $T$ with relative slack $1+O(\eta^L)$, uniformly. This approximate log-convexity does not provide an independent upper of one on the ratio. In fact it is compatible with persistent growth.

## 4. Identification using only real coefficients

Take $m=0$ and any integer width $L=L(n)\to\infty$ with $L=o(n)$. Order sites by decreasing $r$ and then decreasing $G$. At fixed $r$, $G=2+r^2-2\Re\lambda$ determines the conjugate pair. Count each of its two sites once. Use this ordering only at finite ranks. If infinitely many right sites exist, every finite rank belongs to that side. Otherwise the ranking continues along the unit circle. It does not index every left site.

For the first $k$ sites $A_k$ put $J_k=\prod_{p\in A_k}G_p$ and
$C'_k=(1+\mathbf1_{k\text{ odd}})|V_{A_k}|^2\prod_{p\in A_k}|a_p|^2$.
Then, for a fixed $c_k>0$ along this sequence,
$$
T_{L,k}(n,0)=C'_k R_k^{2n}J_k^L(1+O(e^{-c_k L})).
$$

Indeed include these sites and both conjugate alternatives in the finite set in §2. Among finite sets the largest product of radii requires the $k$ largest individual radii, up to exchanges at the cutoff. A strict loss in that product costs $e^{-c n+O(L)}$ for some $c>0$, hence is exponentially small in $L$. Among radius maximizers a strict loss in $J$ costs a fixed ratio raised to $L$. The only remaining sets are the full prefix for even $k$, or the two conjugate choices of its last member for odd $k$. They have equal absolute coefficients by conjugation, proving the factor in $C'_k$. The maximum $M$ in §2 is consequently $R_k^nJ_k^{L/2}$ eventually, and the same tail argument finishes the proof.

Two ratios therefore suffice for asymptotic identification,
$$
\frac{T_{L,k}(n+1,0)}{T_{L,k}(n,0)}\to R_k^2,\qquad
\frac{T_{L+1,k}(n,0)}{T_{L,k}(n,0)}\to J_k.
$$
Use the same $L$ for both terms of the first quotient. Indeed $L(n)/(n+1)\to0$, so the same leading factors $C'_k$ and $J_k^L$ cancel when stepping from $n$ to $n+1$, including when $L(n+1)$ differs from $L(n)$. Stepping from $L$ to $L+1$ at fixed $n$ instead cancels $R_k^{2n}$. Adjacent ranks, with rank-zero products one, recover $r^2$ and $G$ of the next site. The real part is $(2+r^2-G)/2$, fixing the imaginary magnitude. The two signs give the pair. Inverting the Cayley map recovers $p$. With these exact limiting sites in hand the leading constants give $|a_p|$ by division and a square root, and $b_p=|a_p||1-p^2|/2$. These are statements of identifiability by limits. Estimating the powers of an imprecise leading radius can amplify error exponentially.

For $k=1$ the following *equivalent* missing comparison uses $L+2$ consecutive real inputs $h_n,\ldots,h_{n+L+1}$,
$$
\boxed{\qquad L T_{L,1}(n+1,0)\le (L+1)T_{L,1}(n,0)
\quad\text{for arbitrarily large }n.\qquad}
$$
Under RH every $r=1$ and the exponential error is eventually smaller than $1/L$. Under failure $R_1>1$ by reflection, so the comparison eventually fails. This proof permits arbitrarily slowly diverging sublinear widths. It does not supply the indicated cofinal comparisons. A positive decomposition of $Z$ leaves precisely the radius factors to control. A large starting index is still expensive when the coefficient oracle must build a long prefix.

## 5. A finite bridge, added after the exploratory run

This additional estimate is **post hoc**. It uses the finite input of [Platt and Trudgian, Theorem 1](https://arxiv.org/abs/2004.09765) and the low-site and mass bounds in Filter §§2–4. Set $H=3\cdot10^{12}$. For $L\ge20000$ and $1\le n\le H^2 L/125$, set $B=|a_1|G_1^{L/2}$ for the first positive site at $14<\gamma_1<14.2$. The first conjugate pair gives total squared norm $2B^2(1+\epsilon)$ with $|\epsilon|\le0.97^L$ by the overlap identity, since $|\lambda_1-\bar\lambda_1|/G_1=4\gamma_1/(5+\gamma_1^2)$. The first pair is simple and $|a_1|>0.0098$. All remaining verified sites have $|\gamma|>18$ and combined absolute weight below $0.093$. All high sites together have weight below $0.22$. Their combined contribution together with the remaining verified sites has norm at most $BE$ with
$$
E=10(0.997)^L+23(0.999)^L.
$$
Indeed $G=1+4/(1+\gamma^2)$ on the line. Above $H$ use $G\le1+4/H^2$ and $r^n\le e^{L/125}$, with $e^{2/125}\le125/123$. Explicitly $G_1>1+4/(1+14.2^2)=g$. Then $(1+4/325)/g<0.997^2$ and $(125/123)(1+4/H^2)/g<0.999^2$. These rational margins are in [calibration.py](calibration.py). By the triangle inequality the error in $T/(2B^2)$ is at most $0.97^L+2E+E^2/2<100(0.999)^L<1/(16L)$. The final estimate holds at 20000 by exact integer arithmetic and thereafter by monotonicity of $L(0.999)^L$.

Thus the boxed test passes whenever both indices are in that band, since $(1+1/(16L))/(1-1/(16L))<1+1/L$. In particular $L=\lfloor\sqrt n\rfloor$ works throughout
$$
400000000\le n\le (H^2/125-2)^2-1.
$$
Here $n+1\le(L+1)^2\le L(L+3)$ and $L\le H^2/125-3$. This is a finite consequence at a different index from the filter in PR 340. There is no claim in the untested gap following $n=240$, no enumeration of the band, and no new verified height.

## 6. Falsification and costs

A bound uniform over **spectra** cannot follow under only the abstract separation-free assumptions. For two unit sites $e^{\pm i\epsilon}$ with weights one, fixed $n=1,m=0,k=1$, let $\epsilon$ tend to zero at any fixed $L$. The relative ratio $T/Z$ tends to two by continuity. Consequently a universal decaying relative error is impossible on this class. Fixed width also allows exact cancellation. With $\lambda=\pm2i$, equal weights and $L=m=0$, every odd initial sample vanishes. These are models of the expansion. They have no asserted zeta interpretation.

The frozen [protocol](PROTOCOL.md) covers five finite rational Gaussian models including exact ties, a split tie and an unresolved cluster. Two fresh Python processes reproduced 672 exact determinant comparisons and 240 actual interval decisions, with the identical deterministic certificate (SHA-256 `73cf5cb928bc6388040f7f7a8d57623a6c5fc67dfb1c2630554d888d78c3306c`). All direct finite determinants agreed with the separate site formula. In 520 cases $T<Z$, in 152 cases $T>Z$, and there was no equality. At $L=64,n=1,m=0,k=1$ the cluster has $T/Z>2.9998$. The diagonal replacement is unsafe as an exact finite identity. The unfiltered real intervals with $L=\lfloor\sqrt n\rfloor$ give 164 passes, 76 strict failures, zero undecided. The first failure is $n=31$ and the last is $n=240$. The universal all-index strengthening is false. Six deterministic mutations of the archived evidence were rejected.

On the two runs the unpaired per-row medians were 372 and 373 microseconds for differences, 233 and 236 microseconds for the site formula. Peak process RSS was 13,312 KiB each. These single measurements per fixture include Python allocation and variable integer sizes. The site formula receives exact extra information, so this is a correctness comparison only. For $m=0$ the forward triangle costs $O((L+k)^2)$ additions, the Gram $O(L k^2)$ arithmetic operations, and a general determinant $O(k^3)$ field operations by elimination. The tiny benchmark uses cofactor and permutation expansions for $k\le3$. Storage can be $O(L+k^2)$ scalar entries. For $B$-bit common-denominator numerators the differences add at most $L$ bits, Gram entries have $O(B+L+\log(k+1))$ bits and a determinant has $O(k(B+L+\log(k+1)))$ bits by Hadamard. This excludes sourcing the coefficients. At positive $m$ the $2m$ additional source positions can be filtered by $m$ three-term passes. For the rational site controls with denominator $d$ and bounded numerators the scaling exponent grows with $n$ even when $L$ grows slowly.

### Finite accuracy against known-order Prony

A [separate post hoc diagnostic](FOLLOWUP.md) supplies both methods with the same scaled real samples from five finite models, and discloses their exact finite order. At $n=16,64,256,1024,4096$ and $L=\max(8,\lfloor\sqrt n\rfloor)$, both rank-one ratios estimated the squared radius and $G$ to absolute error at most $10^{-3}$ in only **10 of 25** trials. The cluster passed at the first three locations and then failed at the last two. More data need not give monotone improvement. The classical Prony system recovered the exact monic annihilator in **25 of 25**. The first $2s$ samples suffice for $s$ distinct sites since the Hankel matrix factors through a square Vandermonde, nonzero shifted amplitudes and the transpose Vandermonde. The measured medians were 94 microseconds for the two ratios and 97 for the polynomial, excluding common sample generation, scoring and any root extraction. These are distinct outputs. In this finite exact setting the conventional method already gives the entire polynomial. The infinite divisor has no corresponding known finite recurrence.

[accuracy.csv](diagnostic/accuracy.csv) stores absolute errors rounded down after scaling by $10^9$. The pass test uses exact fractions before truncation. The hash binds the two ratios as four signed lowercase hexadecimal integers (numerator then denominator of each, separated by commas). A second fresh process reproduced the table.

## 7. Reproduction and scope

From this directory run the following with Python 3.11 or newer. The Lean check used Lean 4.35.0 and Std only. It imports no Zeta-23 target.

```sh
sha256sum -c PROTOCOL.sha256
python3 -IB run.py
python3 -IB run.py fresh
cmp fresh/cert.json evidence/cert.json
python3 -IB calibration.py
sha256sum -c FOLLOWUP.sha256
python3 -IB ratio.py
lean -j1 Gap.lean
```

The replay path reconstructs finite determinants from a site-pair kernel and the Leibniz formula, independent of the forward-difference triangle and cofactor expansion. It reconstructs real intervals by direct Pascal weights. Both paths share the data and simple integer-pair operations. There is no claim of organizational independence. [bounds.json](bounds.json) is PR 22's exact extract of the first 256 real intervals from [fixed.json](https://github.com/HMarcusWH/zeta-23-lean/blob/22f55b2e145b5b2c665d023a842163ef700ed67e/research/step4-local-20261212/descent/xi/fixed.json) at denominator $10^{90}$, trusted as enclosures. Endpoint propagation uses integer interval differences with signed endpoints. Each interval square is exact for its argument. Dependency can widen the sum. See [the archived protocol and inputs](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/6ca1fc1829399e78932846017ec897bc1cf16772/research/autonomous/spectral).

In [cert.json](evidence/cert.json), each finite row stores the five coordinates of [timing.csv](evidence/timing.csv), SHA-256 of the lowercase hex pair `T,Z` with no prefixes, T bit length, discrepancy sign and floor of $10^9(T/Z-1)$. Integer scaling multiplies both by $d^{2k(n+L+k-1)}(4d^2)^{2km}$ for the common site denominator $d$. Real rows contain $n,L$, decision, lower and upper bounds for $(L+1)T(n)-LT(n+1)$ in units of $10^{-180}$. The second process kept its timings and RSS. Its duplicate certificate was compared byte for byte. [lean.txt](lean.txt) records the two declarations and their standard axioms. An additional validation process was killed by the host, followed by a successful single-worker retry on unchanged source ([log](retry.txt)).

## 8. Prior art and status

- [Gutknecht and Parlett, §4](https://www.sam.math.ethz.ch/~mhg/pub/GutPar-IMA.pdf) and [Allouche and Cuyt, 2010](https://cemath.org/files/publications/Al_Cu_rel_10.pdf) treat the older Hadamard and quotient-difference approaches to pole recovery, including equimodular poles. A recovery limit alone is insufficient evidence of originality.
- [Hua and Sarkar, 1990](https://doi.org/10.1109/29.56027) and [Mourrain](https://arxiv.org/abs/1609.05720) give matrix-pencil and moment-decomposition alternatives. The finite exponential-sum decomposition and Vandermonde algebra are classical.
- [Calixto, Guerrero and Sánchez-Monreal, §3](https://www.math.ucdavis.edu/~strohmer/courses/21C/samplingsphere-jfaa2.pdf) exhibit the binomial coherent-state kernel on the Riemann sphere. The kernel and its overlap factor are established mathematics.
- [Suzuki, 2023](https://doi.org/10.1112/jlms.12785) studies other zeta-related positive kernels and moment conditions. PR 340 itself supplies the Cayley divisor and a single-site separation argument.

The precise candidate for comparison with prior work is the relative estimate uniform in **both** $n,m$ at every fixed exterior rank for this countable spectrum, with the real-coefficient two-ratio consequence. The targeted literature search did not establish priority. The local algebra and finite examples are replayable, while the infinite steps require independent mathematical review. The present study makes no claim of a result new to mathematics, an unrestricted sign proof, a resolution of C1 or Step 4, or a proof of RH.

[claims.json](claims.json) records the topologically ordered local proof graph, with rows giving identifier, status, statement and supporting identifiers. The open comparison has no established incoming proof.
