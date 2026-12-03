# P16b.2 arithmetic contract proposal

This proposal prepares the E0 specification and E1 mathematical review for bounded exact arithmetic, denominator-aware accumulation and the scaled shifted-factor check. D1 supplies the evidence for the native i128 profile described below. General rank, determinant and solve are separate P20 work. The original `Rational` and rational certificate specifications are recorded at the imported 1.x baseline. [D1 workload proposal](exact-arithmetic-backend.md) · [Historical rational certificate contracts](../../verification/soundness/rational_certificates.md)

## Exact source and finite specialization

The original extraction pin `d649f57310bb05a306d3d488ba019e4ab45b0b20` and research archive pin `24895bed922d8a24ed8937c1cac56547260d4ddf` both resolve `Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean` to Git blob `85ff4116044517fa16079b2eb07c25f130f3fbc5`. The source text was retrieved from both pins and the raw archive text reproduced the blob hash. The root toolchain and dependency manifests also agree. `lean-toolchain` at blob `c084c7fbe586b0276863b66f16d2955a43bc3fc6` pins Lean `v4.33.0-rc2`. `lake-manifest.json` at blob `af9ef405e4e292f2e0176b12b6cb66f547575314` pins mathlib `51e6992efd06126df61a496bebf8f49482a4e129`. [Extraction theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean#L106) · [Archive theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean#L106) · [Toolchain](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/lean-toolchain) · [Dependency lock](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/lake-manifest.json)

`Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness.posDef_of_shifted_factor` has the following source-level binders and type, with the definitions from its namespace. Here `ℝ` denotes the real numbers and `Rᵀ` the matrix transpose.

```lean
variable {n m : Type*} [Fintype n] [Fintype m]

-- posDef_of_shifted_factor
[DecidableEq n] (A : Matrix n n ℝ) (R : Matrix n m ℝ)
{τ : ℝ} (hτ : 0 < τ)
(hfro : froSq (A - τ • (1 : Matrix n n ℝ) - R * Rᵀ) < τ ^ 2)
{x : n → ℝ} (hx : x ≠ 0) : 0 < quad A x
```

`quad A x` sums $x_i A_{ij}x_j$ over both indices and `froSq E` sums $E_{ij}^2$. The proof expands $A=E+\tau I+RR^{\mathsf T}$ with $E=A-\tau I-RR^{\mathsf T}$, applies Cauchy–Schwarz to $x^{\mathsf T}Ex$ and uses the nonnegative Gram contribution. It assumes finite index types, decidable equality on the row index, positive shift and the strict squared residual inequality. The same source gives a counterexample without the positive shift premise at `Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness.shifted_factor_requires_positive_shift`. [Definitions and proof](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean#L38) · [Shift counterexample](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean#L153)

For the finite rational specialization use `Fin n` and `Fin r`, take $n>0$, require exact symmetry of the represented $A$, and embed every rational entry and $\tau$ into $\mathbb R$. Rational embedding preserves each finite sum, product and strict order comparison. The conclusion covers **every nonzero real vector**. The kernel can accept $r=0$ and rank-deficient $R$ since the source only uses $x^{\mathsf T}RR^{\mathsf T}x\ge0$. This specialization supports a DIRECT correspondence for the sufficient positivity criterion. The scaling identity below is a local derivation. Limb arithmetic, rational operations and the accumulator use classical integer identities with local correctness arguments. The source's conclusion concerns the supplied finite matrix.

The file imports `Mathlib.Data.Matrix.Mul`, `Mathlib.Data.Real.Basic`, `Mathlib.Algebra.Order.Chebyshev`, `Mathlib.Tactic.Positivity`, `Mathlib.Tactic.Linarith`, `Mathlib.Tactic.NormNum` and `Mathlib.Tactic.Abel`. Lean v4.33.0-rc2 compiled the original source with the pinned mathlib cache. Compiler output for both declarations reports `propext`, `Classical.choice` and `Quot.sound` as their full axiom sets. A `--trust=0` replay produced identical output and pinned the 2,723-module source import closure. The upstream license is Apache-2.0 and upstream NOTICE records attribution. E1 also reviews correspondence and attribution. [Pinned compiler replay](../../verification/source_audits/p16b2/README.md) [Imports](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean#L1) · [License](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/LICENSE) · [Notice](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/NOTICE)

## Integer and rational correctness

A magnitude has normalized little-endian limbs in radix $B=2^w$. With active length $k$, its value is $\sum_{i=0}^{k-1} u_iB^i$. Zero has active length zero and the canonical nonnegative sign. Nonzero values use a separate sign and a nonzero highest limb. Compare magnitudes by active length and then from the most significant active limb down. Signed conversions extract unsigned magnitude first, including signed MIN. Checked conversion back to a signed target allows the minimum value and checks positive and negative limits independently.

- **Add and subtract.** After processing $i$ positions in addition, the emitted low limbs encode the sum modulo $B^i$. The outgoing carry is the remaining single bit from those positions. For subtraction of a smaller magnitude from a larger one, the corresponding state is a single borrow from the higher positions. The final borrow is zero. Equal signs use addition, and opposite signs subtract the smaller magnitude from the larger. Equal magnitudes of opposite sign yield canonical zero.
- **Multiply.** A row of schoolbook multiplication adds $u_i v B^i$ to the sum of the preceding rows. Each inner update adds one product, one destination limb and one carry. The largest update is $(B-1)^2+2(B-1)=B^2-1$. The low limb is the residue modulo $B$ and the high limb is the next carry. Induction over the row and then over the rows establishes the full product with a scratch extent of at most the sum of input lengths for this layout. A signed result uses the parity of the input signs, with zero canonicalized.
- **Divide and reduce.** Unsigned binary long division maintains $P=qv+r$ with $0\le r<v$ after every prefix $P$ of the dividend bits for divisor $v>0$. The next bit produces $2r+b<2v$, so one comparison and at most one subtraction suffice. The remainder update may need a temporary bit beyond the stored divisor width. A bounded implementation must reserve that bit or prove a different update scheme. Exact signed division requires a nonzero divisor and remainder zero, then applies the quotient sign. Euclidean GCD preserves the divisor set under $(a,b)\mapsto(b,a\bmod b)$ and terminates as the second magnitude decreases. Any alternative GCD or division kernel needs its own resource and progress argument.

A canonical rational $a/b$ satisfies $b>0$ and $\gcd(|a|,b)=1$. Zero is $0/1$. A constructor receiving a positive denominator first reduces by the magnitude GCD, then checks the output extents. A rational division with a nonzero negative divisor moves the resulting denominator sign to the numerator before returning a canonical result. Division by zero and a stored zero denominator are invalid.

For addition or subtraction of canonical $a/b$ and $c/d$, let $g=\gcd(b,d)$, $b'=b/g$, $d'=d/g$ and $t=ad'\pm cb'$. The unreduced denominator is $gb'd'$. Each prime dividing $b'$ is coprime to $a$ and $d'$ and hence to $t$. Likewise each prime dividing $d'$ is coprime to $c$ and $b'$ and hence to $t$. The only remaining common factor between $t$ and its denominator can be in $g$. Divide both by $h=\gcd(|t|,g)$ to obtain the reduced denominator $b'd'(g/h)$. Handle a zero numerator directly. This still requires separately checked widths for both products and the signed update.

For multiplication, cancel $\gcd(|a|,d)$ and $\gcd(|c|,b)$ across the fractions before forming numerator and denominator products. The resulting numerator factors each have GCD one with both denominator factors. For division, exchange divisor numerator and denominator after checking it is nonzero, separate its sign, and apply the same cross-cancellation. Either path returns canonical zero when the value is zero. For comparison of nonnegative fractions, compare Euclidean quotients first. With equal quotients, compare remainders against zero, or invert the positive fractional tails and reverse the ordering. The divisors strictly decrease on successive quotient/remainder steps. Compare signs first for signed inputs and reverse the magnitude order when both are negative. A comparison implementation can also use independently bounded exact cross products.

An accumulator represents $N/D$ with $D>0$, initially $0/1$. On adding $a/b$, choose $L=D(b/\gcd(D,b))$. The common-denominator update $N'=N(L/D)+a(L/b)$ and $D'=L$ preserve the invariant. An implementation may retain the shared denominator across a batch or reduce the pair, with the chosen rule documented because it changes intermediate widths. Use a fresh checked accumulator value before replacing live state or explicitly invalidate the mutable scratch result on failure. Final reduction is exact and returns $0/1$ for zero.

## Shifted-factor contract

Take a nonempty square symmetric rational $A$, a rational $R$ with the same row count, a positive rational shift $\tau$, and a positive integer scale $d$. For an integer path require exact integrality of $A'=d^2A$, $R'=dR$ and $\tau'=d^2\tau$. Validate dimensions and the domain before issuing a verdict. The empty factor uses an exact zero Gram term. With $E=A-\tau I-RR^{\mathsf T}$, substitution gives

$$
 E'=A'-\tau'I-R'R'^{\mathsf T}=d^2 E,
 \qquad \|E'\|_F^2=d^4\|E\|_F^2,
 \qquad (\tau')^2=d^4\tau^2.
$$

As $d^4>0$, strict comparison in the integer representation is equivalent to strict comparison in the supplied rational coordinates. The successful result is `Certified` when the exact strict inequality holds and `Inconclusive` otherwise, including equality. There is no refutation outcome for this sufficient criterion. All values in this proof exist abstractly. Computing with finite extents can return an arithmetic or workspace failure before either verdict.

The initial evaluator sums every residual square. If a separate symmetry-based optimization is selected, the domain validation and equality $E_{ij}=E_{ji}$ justify counting off-diagonal squares twice. A trace-based variant, a residual-only denominator transformation and earlier termination have separate review obligations because their intermediate sizes and failure behavior can differ. The exact strict comparison above is the acceptance criterion.

## Independent reference and controls

An independent host oracle should evaluate the arithmetic by unbounded Python integers and `Fraction`. For the certificate it should form the entire Gram matrix and sum every residual entry square in the original coordinates. It should separately form the cleared integer matrices and check each entry of $E'=d^2E$, both scale identities and the verdict. The existing deterministic H13 reference additionally rederives each residual square sum from Hilbert anti-diagonals and its trace. Carry, width and scratch-shortage controls also need actual Rust executions. [Historical rational certificate reference](../../verification/certificate_reference.py) · [H13 reference](../../verification/d1_preview.py)

| Candidate control | Exact expectation |
| --- | --- |
| Normalize signed MIN | Widen signed `i64::MIN` to $-2^{63}$, negate to $2^{63}$, then fail narrowing the positive value to `i64`. Narrowing $-2^{63}$ succeeds. |
| Zero normalization | $0/(2^{64}-1)=0/1$. A zero denominator is invalid. |
| Carry and borrow | $(B^2-1)+1=B^2$, $B^2-1$ recovered by subtracting one from $B^2$. Exercise insufficient destination and carry/borrow across all active limbs. |
| Full limb product | $(B^2-1)^2=B^4-2B^2+1$. Exercise both exact and one-limb-short scratch. |
| Division | $0/7=0$ exactly, $6/7$ has quotient zero and remainder six, $(-21)/7=-3$ exactly, and exact $22/7$ fails because the remainder is one. A zero divisor is invalid. |
| GCD-aware addition | For $b=2^{64}-1$, $(b-1)/b+1/b=1$. The naïve intermediate denominator is $b^2$. |
| Cross-cancellation | For $b=2^{64}-1$, $(b/(b-1))((b-1)/b)=1$. Test division $(-3/5)/(-9/10)=2/3$ and a zero rational divisor. |
| Exact comparison | $34/55>55/89$ since the cross products differ by one. Reverse with both inputs negative and test equal fractions and zero tails. |
| Independent intermediate extent | With a positive cap of $2^{63}-1$, $(2^{63}-1)+1$ exceeds the cap even though subtracting one would bring the final mathematical result back in range. |
| LCM and cancellation | $1/6-1/10+1/15=2/15$. The common denominator is 30 and numerator is four before reduction. A smaller LCM budget fails without corrupting the last valid accumulator. |
| Strict certificate | Scalar $A=5$, $R=2$, $\tau=1$ has $E=0$. At $d=2$, $(A',R',\tau')=(20,4,4)$ has $E'=0$. Uniform doubling instead gives $(10,4,2)$ with $E'=-8$. |
| Factor scaling false acceptance | Scalar $A=5/2$, $R=1$, $\tau=1/2$ has $E=1$. At $d=2$, the correct $E'$ is four and the scaled shift is two. Uniform doubling gives residual zero and spuriously passes. |
| Fractional factor | Scalar $A=13/9$, $R=2/3$, $\tau=1$, $d=3$ clears to $(13,2,9)$ and residual zero. $d=2$ fails the integrality premise. |
| Equality and input domain | Scalar $A=2$, $\tau=1$, empty factor gives $\|E\|_F^2=\tau^2$ and `Inconclusive`. Scalar $A=-1$, $\tau=-1$, empty factor, and any nonpositive scale are invalid. Test nonsymmetry, wrong shape and empty $A$ separately. |
| Hilbert H13 | Empty factor at shifts $1$, $1/2$ and $1/13$ produces three exact `Inconclusive` results. Require independent capacity failures when configured stages cannot hold this workload. |

Also exercise deterministic seeded signed fractions with full output comparison, zero and negative remainders at the integer API boundary according to its chosen convention, exact capacity $N-1$, $N$ and $N+1$, spare-limb normalization, 32-bit dimension conversion, guard bytes or sentinels in caller buffers, and a distinct certificate verifier capacity failure. The eventual reviewed fixture inventory binds inputs, reference version, outputs and owning tests. Replay its oracle in normal and optimized Python.

## Resource and result obligations for review

- Specify logical magnitude widths and physical bytes for inputs, live persistent values, accumulation, arithmetic temporaries and outputs separately. Obtain exact checked workspace formulas from the selected D1 layout. Product and add/update budgets account for up to $k+l$ limbs and $1+\max(k,l)$ limbs respectively for lengths $k$ and $l$, with quotient/remainder and GCD buffers separately budgeted. State actual stack bounds and how scratch values coexist. Matrix work for the direct certificate is $O(n^2(r+1))$ checked rational or integer operations, including symmetry validation and the $n^2$ residual squares. Scalar cost depends on the selected limb algorithms and widths.
- Validate shape, count-to-byte arithmetic, conversions, typed buffer sizes, permitted aliasing and any scratch lifetime constraints before exposing a result. Distinguish invalid mathematical domain, invalid shape, unrepresentable arithmetic intermediates or outputs, and insufficient caller workspace. Nonexact primitive division is a failed prerequisite. Define failure mutation for each operation. A rejected preflight can leave output untouched. Later failure requires an invalidated result or a documented staging guarantee. A multi-limb operation is allowed to fail even when the final reduced value would fit its output extent.
- Keep the bounded production path accessible through the allocator-free default core. Review fixed stack frames and check the actual `no_std` build and applicable link evidence at the pinned MSRV and supported profiles. Measure the selected resource envelopes on actual Rust. The host oracle and D1 prototype are maintainer evidence.
- Complete independent E0/E1 disposition of domain, mathematical conclusions, source and local proof, then bind the selected capacity, stable contract identities and exact candidate evidence. The proposal is an authored proof and fixture plan. Independent verification and technical integration use the successor qualification process. [Successor execution plan](../NEXT_EXTRACTION_PLAN.md) · [Qualification epoch guide](../../verification/epochs/README.md)

## Native i128 profile

The `wide::Rational128` API uses a signed i128 numerator and a positive i128
denominator. Inputs and outputs are canonical. The private scalar kernel also
powers the D1 scalar replay and its independent 671-case primitive replay.
Arithmetic methods report `WideError::Overflow` if a checked intermediate
exceeds its bound, even if a later reduction would fit. Comparison always
returns an exact ordering. `From<Rational>` widens exactly, and
`try_into_rational` checks both reduced components before narrowing. The
borrowed `wide::Rational128Matrix` checks the entry count, supports logical
transposition, and reads row-major entries from the caller's slice.

`accumulate::Rational128Accumulator` stores an unreduced numerator and
positive denominator. The adaptive mode takes the LCM with each new term.
The fixed mode accepts terms whose denominator divides the supplied positive
denominator. In either mode the checked update commits only on success.
`finish` reduces the exact sum. Subtraction checks the signed difference
without negating the incoming numerator.

`scaled_certificate::verify_wide_positive_factor` evaluates all entries
row by row. It subtracts the diagonal shift first and then each factor
product in ascending column order. It sums the squares and checks the
strict comparison after the complete traversal. The scaled entry point
additionally validates the integer claims for the shift, every matrix entry
and every factor entry before evaluating the original residual. It checks
`d²v` as two successive checked scalar multiplications by `d`. The scaling
identity above transports the exact original-coordinate verdict to the
cleared coordinates. The native implementation needs no representation
of `d⁴` or of the scaled squared norm.

The native scalar, accumulator and certificate routines use constant
auxiliary storage, with no allocator or caller workspace. Certificate work
is $O(n^2(r+1))$ checked rational operations for an $n$-by-$r$ factor. The
checked native path accommodates the measured H13 residuals. Capacity for
other workloads follows from the actual checked intermediates. Replay and
candidate execution provide maintainer evidence for successor qualification.
[Primitive replay](../../verification/p16b2/README.md) · [Public API controls](../../tests/wide_arithmetic.rs)

## Wide matrix views and quadratic order

The constructor checks the product of the row and column extents and
requires the exact row-major slice length. Logical transpose swaps the
extents and translates each requested index pair back to its original
coordinates. After validating both logical indices, the linear index is
within the checked shape. If either extent is zero, every cell lookup
returns absence. Symmetry requires a square logical shape and equality
of each corresponding pair.

The quadratic requires a square logical matrix and matching vector.
For each logical row it first computes the exact row dot product with
the vector in ascending column order, then multiplies by the row's
vector coefficient and adds to the total. Distributing this outer sum
gives the complete quadratic. The empty quadratic is zero. Products
and sums use checked wide scalar operations with constant auxiliary
space and no materialized transpose.
