# Proposed X20 and S05 finite energy contracts

The checked operations use the original supplied finite data and reduced
`Rational128` values. Required unrepresentable intermediate values return the
arithmetic error. A caller-supplied identity names the comparison context.

## Weighted moments on a common sample

Write `M_j = Σ w_i x_i^j` and `W = Σ w_i`, with nonnegative weights
and nonnegative actual or selected samples. When `W > 0`, apply convexity
of `u^j` to weights `w_i/W` and multiply by `W^j` to obtain
`M_1^j ≤ W^(j−1) M_j`. For order one this is equality. For zero `W`,
every weight is zero. Positive and negative parts select `max(x,0)` and
`max(−x,0)` before these contractions.

For positive integer orders `p < r < q`, let `t = (r−p)/(q−p)`.
The term `w_i x_i^r` equals `(w_i x_i^p)^(1−t) (w_i x_i^q)^t`.
Hölder followed by raising both nonnegative sides to `q−p` yields
`M_r^(q−p) ≤ M_p^(q−r) M_q^(r−p)`. Zero moments are allowed. The code
evaluates the cross-powered comparison and all moments using the same
weights and actual sample vector.

## Selected Young comparison

For each supplied positive rational order `a/b > 1`, verify an exact
nonnegative root `z` with `z^b` equal to the selected part. The actual
power is `z^a`. For the two reciprocal orders `b/a`, require their
sum to equal one before evaluating Young's inequality `uv ≤ u^p/p + v^q/q`.
The order cap applies before exponentiation. The calculation uses checked
integer powers and accepts zero roots for zero selected parts.

## Real disk and plane support

Verify `(x−c)^2 ≤ r²` with `r² ≥ 0` and `s x ≥ B`. For a positive
`B−s c`, subtract `s c` to obtain `0 < B−s c ≤ s(x−c)`. Squaring
then bounds `(B−s c)^2 ≤ s² r²`. For a nonpositive gap the left side
is zero. This also covers zero `s` and requires no division.

## Same-horizon scalar comparison

Require exact equality of source, horizon, index, metric and scalar rate
between the two inputs. The compared displacements and common rate must
be nonnegative. At this matched context the exact answer is the comparison
of target displacement to source displacement.

## Shared two-polarity transfer

Each admitted cell supplies a count partition, exact signed-charge
conservation `R=r+d`, nonnegative weight and height
`H ≥ max(|R|,|r|)`. The survivor deviations have difference `r` and
sum `D`. Their two opposed costs sum to `[r²−D²]_+` by the identity
`r²−D² = −4 e o` and the two oriented quadrants. Hence their joint
remainder is bounded by the single `D²`. Also
`R²−r² = d(R+r) ≤ 2H|d|`. Multiply by the cell's nonnegative weight
and sum. The exact raw energy is the sum of the two one-sided raw
energies on the same cells. The shared discrepancy and signed removal
allowances are each added once.

## Metric norm comparison and allocation

Using a prepared positive-definite metric, check actual coordinates
`F=S+B` and the bound `u² ≥ ‖S‖²` with `u ≥ 0`. In both triangle
inequalities swapping `F` and `B`, substitute `u` for `‖S‖`.
For `x,u ≥ 0`, `1+(x+u)^2 ≤ (1+x²)(1+u)^2` follows by expanding
and using `1+x²−x ≥ 0`. Set `q=‖B‖²−ell`. The numbers `‖B‖²`
and `[q]_+` differ by at most `|ell|`, yielding both shifted comparisons
with factor `(1+u)^2(1+|ell|)`. The returned offset is signed.

The inequality `‖S+B‖² ≤ 2‖S‖²+2‖B‖²` bounds the actual total by
`2(‖S‖²+[q]_++|ell|)`. The sum of the first two energy terms is at most
twice their maximum. This gives the checked lower bound
`[‖F‖²−2|ell|]_+/4` for the larger allocated contribution.

## Fractional balance and additive premise

The guard compares `(2 C F)^d h^(m−p)` with `A^d` for positive integer
`p < m` and denominator `d`. With nonnegative inputs and `h > 0`,
raising the corresponding balance comparison to the `d`th power is
order preserving. If `F=0` the balance is immediate. The exact
additive check separately requires a positive rational root `z` with
`z^d=h`, computes `L=A z^p` and `U=C F z^m`, and checks both `2U≤L`
and `L≤residual+U`. Subtract to obtain `residual≥L/2`. The check uses
one supplied point in `0<h≤radius` and bounded integer exponents.

## Terminal memory and energy

With nonnegative available magnitude `v`, memory `u`, length `l` and
energy `E`, check `v ≥ [B−u]_+` and `v² ≤ l E` on the actual supplied
data. Monotonicity of squaring on nonnegative values yields
`[B−u]_+² ≤ l E`. Length zero is valid, including the vacuous case
when the memory covers the barrier. No division is required.

The [independent Fraction model](../../verification/x20_s05_reference.py)
checks the direct finite formulas, and the [Rust fixture target](../../tests/x20_s05.rs)
recomputes the actual returned values and typed errors through the public crate.
