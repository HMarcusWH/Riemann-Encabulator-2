# Numerical contract

Choose the arithmetic representation for the operation. `numeric` uses checked signed 128-bit scalars and accepts 64-bit entries for integer dot products. `rational::Rational` stores reduced 64-bit components. `wide::Rational128` stores reduced 128-bit components and reports its own capacity errors. Selected elimination routines also accept the fixed 2,048-bit integer workspace. None of these core paths allocates a wider representation automatically. [Wide fractions](guide/wide-factors.md) · [Elimination workspace](guide/exact-elimination.md)

The rational and interval contracts below describe the inherited 64-bit types. For a separate, allocation-backed arbitrary-precision profile or directed enclosures of elementary functions, use the relevant [optional Rust profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/OPTIONAL_PROFILE_PACKAGES.md).

The proof of the abstract shifted-factor criterion is separate from the Rust representation argument. Successful checked arithmetic evaluates exact integer expressions. Rust's checked operations detect representational overflow. Matrix shape checks guard all indexing arithmetic. Exact integer and rational inputs are the stated mathematical objects, not unverified enclosures of different real objects.

The rational and interval extension uses exact integer arithmetic only. Rational normalization computes the greatest common divisor of the unsigned numerator magnitude and positive denominator, so the most negative signed integer is supported without an overflowing absolute value. Intermediate operations use checked i128 arithmetic and the reduced result is range-checked before narrowing. Exact rational cross products fit in i128 for all stored pairs. Interval endpoint operations have no rounding error when they succeed; they may reject an unrepresentable endpoint rather than widen it. The real containment argument is recorded in SPEC. No claim extends to future floating-point modules; those require a separately reviewed rounding and containment contract. Cross-target compilation alone does not establish formal implementation correctness.

Algorithmic repeatability follows the fixed integer expressions and iteration order for supported inputs. Hosted tests and bare-metal compile checks provide separate, limited evidence. A compile check does not certify behavior on actual hardware.

## Integer recurrences

The [recurrence libraries](API.md#working-with-recurrences) operate on signed `i128` integers and allocate their own vectors. They use checked arithmetic for observation, elimination and polynomial products. A valid final coefficient can fit even when a product needed to compute it overflows. Selecting the arbitrary-precision profile elsewhere does not change this behavior.

For an order-$r$ law, `verify_minimal` first proves validity on the supplied orbit. It then tests the rank of the leading $r$ by $r$ Hankel matrix, whose entry in row $i$ and column $j$ is $y_{i+j}$, counting from zero. If exact rank computation overflows, the verifier can prove full rank by obtaining a nonzero determinant modulo $2^{31}-1$. A zero determinant modulo that prime leaves the overflow unresolved because a nonzero integer determinant could be divisible by the prime.

A zero output has the order-zero relation `[1]`. An all-zero prefix alone cannot establish that the output stays zero. [Model checks and memory](LIMITATIONS.md#recurrence-proofs-and-memory)

## Representation boundaries

The operation-level [soundness argument](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md) specifies each domain, resource bound and error behavior. In particular, the point-interval quotient `[MIN,MIN]/[MIN,MIN]` can return `Overflow` because its reciprocal has an unrepresentable positive denominator, even though scalar rational `MIN/MIN` equals one. The limitation is intentionally retained and regression-tested. The shared fixtures are exact input objects; a successful interval operation does not establish containment of a measured source.

### Practical capacity

The stored rational numerator ranges from -9,223,372,036,854,775,808 through 9,223,372,036,854,775,807; its positive reduced denominator ranges from 1 through 9,223,372,036,854,775,807. A checked integer scalar has the wider signed i128 range. These are representation boundaries, not guaranteed workload capacities. A reduced fraction 1/10,000,000,000 fits, but its exact square has denominator 100,000,000,000,000,000,000 and returns Overflow. The fractional certificate recipe demonstrates that even a zero residual may fail when the squared shift cannot be stored. Matrix sizes, interpolation degrees and input magnitudes do not separately determine whether all required intermediates fit; no universal supported dimension or degree is promised. See [the certificate example](guide/04-certificates.md#verify-a-fractional-matrix) and [the error guide](guide/08-errors-and-resources.md).

## Extended finite algebra

Compound rational operations reduce and narrow each intermediate. Consequently a mathematically representable final sum, matrix product, Gram determinant or signed expansion may still fail with Overflow. Different exact evaluation orders may have different representability. The logical matrix transpose preserves the represented values, not an unconditional overflow-equivalence property of alternate traversal orders. No float or arbitrary precision is introduced. Caller-owned matrix product output is unchanged after validation errors; any arithmetic failure invalidates the entire output. All new finite sums and matrix routines require O(1) auxiliary storage. See the [extended algebra contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md).

## Exact rational certificates

The rational factor verifier evaluates the complete logical residual and shift square with checked reduced Rational intermediates; it does not return early on a failed partial residual inequality. Even a zero residual can encounter Overflow if the exact shift square does not fit. The witness verifier uses the checked rational row/outer-sum quadratic operation. A mathematically representable final value can be rejected because an intermediate product or sum is unrepresentable. All failures are explicit errors. No extra workspace, heap allocation, tolerance, floating-point operation or interval-containment inference is introduced. See [rational certificate contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/rational_certificates.md).

## Ordinary polynomial mathematics

Polynomial operations use bounded checked Rational operations without allocation or floating-point conversion. Degree and buffer-size rules use effective coefficient lengths; derivative factors use checked conversions. The caller owns output buffers and interpolation scratch. Shape and duplicate-node validation precede writes; an arithmetic failure invalidates the result buffers even if some entries were already written. Distinct exact nodes do not guarantee representability of their differences or divided differences. The unique mathematical interpolant may exist while bounded computation returns Overflow. Exact constraints return a Boolean only on successful full evaluation, and the coordinate metric uses the actual logical coefficient matrix, including rank-deficient and empty cases. No approximation error bound, interval enclosure or analytic limit is introduced. See [polynomial contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md).

## Abstract block-matrix arithmetic

Assembly and extraction copy exact represented values after checked shape and containment validation. There are no numerical intermediates in these copy routines. The supplied-equation checks use the same bounded rational multiplication, addition and subtraction as other operations; even a final representable identity can return Overflow. They evaluate all entries despite an earlier inequality, so false does not conceal later arithmetic failure. No allocation, matrix inverse, approximate rank test, tolerance, or automatic coordinate transformation is introduced. See [block-matrix contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/block_schur.md).

## Finite tree resources

The tree implementation validates the flat topology before evaluating its finite scalar value. All lengths are checked before writes, invalid topology may modify only the depth workspace, and failed workspaces are not accepted results. Min/max operations select represented costs using exact Rational ordering, without new cost arithmetic. Validation uses n usize entries; evaluation additionally uses n Rational entries. Work is O(n), with constant auxiliary storage and stack depth; excessive delays require no delay-sized storage or iteration. The strict ordered topology is an explicit representation restriction. See [finite tree contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/tree.md).

## Resource interpretation

The [API and resource inventory](API.md) maps the exact reviewed source bytes and grouped members to the existing operation contracts, including explicit caller output and scratch obligations. Resource complexity excludes caller-owned input and output unless otherwise stated. Host examples and the [measurement harness](PERFORMANCE.md) are separate from the core; measured explicit workspace bytes are not stack high-water marks. No timing result changes an arithmetic or mathematical claim.

## Execution and secret-data boundary

Exact deterministic values do not imply constant-time execution. Rational normalization has data-dependent Euclidean iteration, and finite operations have data- and dimension-dependent work and rejection behavior. No side-channel, secret-key computation, cryptographic protocol, or worst-case real-time qualification is claimed. Use separately qualified cryptographic implementations for secret processing. A successful mathematical certificate for a represented finite model is not a security or hardware assessment of the physical or software system. Bound externally supplied workloads and allocation sizes at the application boundary; the core's constant additional storage statements do not bound total caller storage or elapsed time.
