# X12 finite regular shifts and characteristic certificates

`ShiftedForm` fixes the original-coordinate polynomial $p(t)=\det(A-tG)$.
The identity variant uses $G=I$ and accepts any square rational matrix.
The physical variant uses the original symmetric form and positive definite
metric from a verified generalized pair. Coefficients are returned in
ascending powers of $t$. The empty determinant polynomial is one. An
all-ones defect is a different matrix operation.

## Exact selection and verification

Multilinearity gives degree at most $n$ and leading coefficient
$(-1)^n\det(G)$, which is nonzero for both variants. An order-$n$ polynomial
with that degree cannot vanish at all $n+1$ distinct rational samples.
`select_regular_shift` therefore chooses the first regular sample, using
fraction-free nonsingularity and an independent ordinary LU replay. This
route checks invertibility even when producing the reduced determinant would
exceed the selected capacity.

`characteristic_polynomial_into` uses P20a exact determinant values at the
supplied distinct samples and P19c interpolation with unit multiplicities.
The checker independently evaluates the actual shifted determinant at every
sample by pivoted rational LU, and compares each to Horner evaluation of the
supplied polynomial. It also checks the leading coefficient against the
original metric. A length-$n+1$ polynomial with the correct values is
identically equal to the determinant by the degree bound. A successful
certificate accounts for every coefficient, including repeated-root cases.

The Bézout checker accepts supplied multipliers only when the coefficientwise
identity $a(t)p(t)+b(t)q(t)=c$ holds with $c\ne0$ for two independently
verified polynomials. Any common root would violate that identity. For
verified physical pairs the result certifies spectral disjointness. A failed
submitted identity rejects the supplied evidence. The bounded dense P22b
operator remains available for independently checked separation or collision.

## Resources and controls

Regular selection needs $n^2$ rational cells, $n^2$ native integer cells, and
$n$ pivot indices. Polynomial construction needs $n+1$ output rational
coefficients, $n^2$ matrix rationals, $n^2+n$ native integer cells, $n+1$
indices, and $3(n+1)$ interpolation rationals. The independent checker uses
$n^2$ rationals and $n$ indices. These exact dense routes are heavy in
arithmetic count at larger orders. The worst-case determinant interpolation
and replay each require $O(n^4)$ bounded scalar operations. Arithmetic
exhaustion can occur before an otherwise representable coefficient or
regular shift is recovered. Workspace lengths and repeated sample points
are checked before writes.

The independent oracle expands principal minors for 128 three-by-three
matrices. Other controls cover repeated roots, nonsymmetric inputs, the
empty polynomial, stale coefficients and proof points, identity versus
all-ones shifts, physical metric scaling, and a shared irrational root.
The physical separation and collision examples are compared with the dense
Sylvester determinant and original-coordinate kernel checker.
The mathematical result applies to supplied finite rational data and exact
samples. The analytic log-cover and prime-phase source arguments have
separate hypotheses and review. [Research source map](../RESEARCH_EXTRACTION_MAP.md)

```sh
cargo +1.85.1 test --offline --locked --test test_shift_charpoly
cargo +1.85.1 test --offline --locked --release --test test_shift_charpoly
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```
