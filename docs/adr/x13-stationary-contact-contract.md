# X13 finite stationary curvature and inherited jets

The contact API uses a fixed Euclidean physical frame and exact supplied
ordinary derivative matrices $A_1,A_2$. It verifies that the symmetric base
$A_0$ is positive semidefinite by P21b original-coordinate congruence and rank.
Exactly one zero index, a nonzero supplied mode $z$ with $A_0z=0$, and the
stationarity identity $z^TA_1z=0$ are required. The paper's finite response
and cost identities specialize to this real rational setting. [Inherited Stationarity, Theorems 5.3, 8.1 and 10.2 and Proposition 10.3](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Inherited_Stationarity_Optimized_Schur_Curvature_Weil_CCM_2026-10-10_v0_3_MERGE_VERIFIED.pdf)

Symmetry gives $\operatorname{im}A_0=(\ker A_0)^\perp$. The first-variation
identity therefore makes $-A_1z$ compatible. `stationary_curvature_into`
uses the prepared P20b solver for a particular response and removes
its orthogonal projection onto the one-dimensional kernel. The remaining
response $w$ is unique since the difference of any two valid responses
would lie in both the kernel and its perpendicular. The checker verifies
$A_0w=-A_1z$ and $z^Tw=0$ in the actual supplied coordinates.

The returned cost is $w^TA_0w\ge0$. The verified response and symmetry give

$$
\kappa=z^TA_2z+2z^TA_1w=z^TA_2z-2w^TA_0w.
$$

Both expressions are checked exactly. The API returns the numerator
$\kappa$ and the normalized value $\kappa/(z^Tz)$. The second ordinary
derivative is twice the degree-two factorial-normalized Taylor coefficient.
The normalized value is a finite supplied-jet result. The corresponding
analytic branch interpretation requires the paper's differentiability
and contact hypotheses. A zero value permits higher-order crossing.

`check_inherited_first_jet` verifies a complete P20b basis of the actual
kernel and all entries of $B^TA_1B$. A witness on a single mode cannot establish
this condition on a multidimensional kernel. The real polarization checker
independently compares the mixed pairing $u^TAv$ and the quadratic difference
$(u+v)^TA(u+v)-(u-v)^TA(u-v)=4u^TAv$.

Higher finite orders use `schur_jets::schur_series_into` in supplied fixed,
invertible complement coordinates. For supplied signed Riesz endpoint terms,
`moment_jets::check_riesz_step` verifies the adjacent-order identity and
checks that the aperture, cutoff, source coordinates, and all correction
channels agree. These two existing paths are replayed by the integration
controls. [Normalized Schur series](p22c-schur-series-contract.md) · [Moment jets and Riesz ledger](x03-moment-jets-contract.md)

The response constructor needs $3n$ rational scratch entries for the force,
obstruction and solve, plus the independent P21b rank-check area. Response
verification needs that rank-check area. Full kernel compression at nullity
$d$ needs $nd$ rational scratch entries and $d$ indices. These arrays are reused
between kernel verification and forming $A_1B$. The checker accepts an empty
kernel compression conventionally. Arithmetic and resource errors are
separate from mathematical rejection and may invalidate partially written
work and response entries.

```sh
cargo +1.85.1 test --offline --locked --test test_stationary_contact
cargo +1.85.1 test --offline --locked --release --test test_stationary_contact
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```
