# Exact Laurent prefixes and affine corrections

X05 uses checked `Rational128` coefficients indexed by signed `i64`
exponents. It admits finite Laurent operations and coefficient arithmetic
under stated analytic premises. Source context is A21, *Corrected Native
Source Transport and Double-Exponential Localization*, §§3–5. The finite
algorithms below have local proofs. A21 describes the conditions on the
physical histories and analytic continuation separately. The manuscript's
Git blob is `3a2a1ab74a6e1bd55c6c0a048057aa748dcae3a5`.
[Pinned A21 at archive commit 24895bed][a21]

## What a prefix represents

A truncated `Laurent` contains ascending coefficients on `[l,N)`, where
`N=l+len` is exclusive. Coefficients below `l` are zero. Coefficients at
`N` and higher are unknown. An exact finite input instead has zero
coefficients everywhere outside its slice. Construction checks that even
the exclusive end fits in `i64`. A prefix of zeros reports a valuation
lower bound `AtLeast(N)`. The first stored nonzero coefficient gives
an exact valuation, and the exact all-zero polynomial gives `Zero`.

Addition and subtraction take the smaller available cutoff. A shift by
`t^k` moves the stored lower exponent and exclusive end by `k`. For
products, write the unknown parts as multiples of `t^N` and `t^M`.
If `v` and `w` are certified lower bounds on the orders of the
factors, an unknown part can enter first at `N+w` or `M+v`. The two
unknown parts together start at `N+M`, which is no earlier because
`v≤N` and `w≤M`. A finite exact factor has no unknown part of its own.
The exact zero factor makes the entire product zero. The convolution
uses the actual known coefficient pairs whose sum of exponents lies in
the requested range.

For inversion, factor `f=t^v U` with `U(0)=a₀≠0`. The inverse of
`U` has `b₀=1/a₀` and
`bₖ=−(a₁bₖ₋₁+⋯+aₖb₀)/a₀`. Each order follows from multiplying by
`U` and equating to one or zero. The inverse of `f` starts at
`−v` and, for truncated input, is known below `N−2v`.
An exact monomial has an exact monomial inverse. The inverse of a
nonmonomial is represented through the requested cutoff.

Results store only the requested prefix at and above a certified lower
bound. The caller supplies capacity for the difference between that
bound and the requested cutoff. If the result has no potentially
nonzero coefficient below the cutoff, the stored prefix can be empty.
The exact flag also requires a proof of finite support through the end.
Cancellation inside a computed prefix establishes new known zeros;
independent unknown tails still carry an unknown cutoff.

## Affine ledger and conditional Cauchy arithmetic

Each step chooses a supplied Laurent multiplier `T` and translation
`h`. It applies `Tf+h` to the raw value and `TC+h` to the
correction. Both outputs use the same generator in the same step. Their
difference is `T(f−C)`. Applying the next generator to this paired
state transports the full accumulated correction, including earlier
translations. The known output precision accounts for the translation
in both carried values.

For the supplied formal factorization `t⁻¹u(t)(tᵐv(t))ᵖU(t)` with
positive integer `m` and nonzero constants, the leading order is
`pm−1` and its coefficient is `u(0)v(0)ᵖU(0)`. Order `−1`
selects the residue. A nonnegative order selects the ordinary derivative
by multiplying the normalized coefficient by the factorial of that
order. The inputs describe exact factor data supplied by the caller.

A21 Definition 5.1 and Theorem 5.2 use functions meromorphic at a common
center and holomorphic on a neighborhood of the closed punctured disk,
with an error certified on the entire circle of positive radius `r`.
Corollary 5.3 combines three separate budgets on that circle. Under
those premises, the triangle inequality gives total error
`E=E_raw+E_correction+E_recovery`. The Cauchy coefficient integral
has magnitude at most `r·r^(−j−1)E=r^(−j)E`. That local derivation
applies to any signed integer `j`. A21 states the bound for `j≥−1`.
An independently established reference-modulus lower bound greater
than the computed upper error implies strict survival. The caller
supplies the domain and whole-circle certificates, and the arithmetic
checks the radius, nonnegativity and strict comparison.

## Resources, mutation and independent checks

All operations use the existing bounded rational representation and
caller-owned output, with constant extra algorithm storage. Input scans
are linear. Convolution considers at most the product of the input
lengths. Inversion for `k` output coefficients takes at most a triangular
number of rational multiply-adds, bounded further by the input length.
An affine step performs two clipped convolutions directly in the two
output slices. Word powers and Cauchy scaling use repeated squaring.
The optional ordinary-derivative calculation uses one checked
multiplication per factorial factor.

Precision and capacity failures precede output writes. Bounded
arithmetic can fail after progress, including when a final exact value
would fit but an intermediate does not. Discard the affected output
prefix after such a failure. The affine step validates both layouts
before modifying either slice and returns a paired state only on success.

The [independent Fraction reference](../../verification/x05_reference.py)
uses sparse polynomial dictionaries, independently varied tails and
finite geometric inversion. The [public API tests](../../tests/x05.rs)
replay its 230 cases and check negative shifts, exact and unknown zero,
valuation cancellation, signed overflow, lost corrections and strict
coefficient survival.

[a21]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Corrected_Native_Source_Transforms_Double_Exponential_Localization_Weil_OPICA_2026-10-24_v0_2_PROOFREAD.pdf
