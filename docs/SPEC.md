# Finite mathematical specification

This page specifies the inherited finite core operations in their original representations. For 2.0 operations on wide fractions, rank and linear systems, finite moment data and constructive witnesses, start with the [cookbook](COOKBOOK.md) and [full API reference](API.md). The [selected contract fragments](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/production-selection.json) identify the exact proposed scope.

The integer finite-algebra and certificate inputs are exact signed 64-bit integers, embedded into the integers and reals. Intermediate arithmetic uses checked signed 128-bit integers. Returning an overflow error is permitted even when an alternate evaluation order could represent a final result.

Matrices are rectangular, row-major, and have precisely rows * cols entries. Dimension multiplication is checked. Empty matrices are representable, but strict-positive-definiteness checks reject zero-dimensional matrices. A factor with n rows and zero columns represents the zero Gram matrix.

For matching arrays, the weighted inner product is sum_i w_i a_i b_i. The Gram matrix has entries AA, AB, BB from the corresponding weighted sums. Its determinant is AA*BB-AB^2. Signed weights are admitted; the nonnegative determinant theorem requires nonnegative weights. Empty sums are zero.

The finite positive-square sum is sum_i w_i max(x_i,0)^2. Signed weights are permitted. This is not a quadrature estimate or an integral certificate.

## Exact-data strict positivity

The accepted matrix A is nonempty, square and exactly symmetric. For R with the same row count and tau > 0, let D = A - tau I - R R^T. If the exact sum of squared entries of D is strictly less than tau^2, the Cauchy-Schwarz inequality gives |x^T D x| <= ||D||_F ||x||^2 for every real x. Hence x^T A x >= (tau-||D||_F)||x||^2 > 0 for nonzero x. This is the shifted-factor criterion in the pinned Lean reference.

A nonzero supplied vector with x^T A x <= 0 refutes strict positive definiteness. This does not necessarily refute positive semidefiniteness. A failed positive-factor inequality is inconclusive. A positive energy at one supplied vector is also inconclusive.

These two checks evaluate a caller-supplied factor or witness against the exact input matrix. A domain or arithmetic failure returns an error. For routines that construct finite witnesses, see [construct and verify exact witnesses](guide/16-construct-and-check.md).

## Bounded exact fractions

A rational value stores a signed i64 numerator and a strictly positive i64 denominator, reduced to coprime form. Zero is represented by 0/1. A public constructor rejects nonpositive denominators. Arithmetic uses i128 intermediates; a reduced result outside the i64 representation returns Overflow. Division by zero returns InvalidDomain. Ordering compares exact cross products, not numerator/denominator lexicographic order. Conversion from a signed integer is exact. There is no conversion from floating-point values.

## Closed rational intervals

An interval is the closed real interval [a,b] with reduced rational endpoints a <= b. Invalid order is rejected. Addition, subtraction, multiplication and division return an interval whose bounds are exact rational operations, or an explicit error if an intermediate is unrepresentable. The product uses the minimum and maximum of the four endpoint products. Division rejects any denominator interval containing zero, including a zero endpoint. Otherwise its reciprocal interval reverses the reciprocal endpoint order; multiplication supplies the quotient enclosure. These operations bound all values of the corresponding independent real operands in the input intervals. They make no assumption about the independence of measured quantities or exact tightness for repeated correlated operands.

These inherited interval operations implement no floating-point rounding, automatic measurement enclosure, interval matrix certificate or asymptotic theorem. The separate [validated-real profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/validated-real/README.md#uniform-interval-systems) provides its own interval matrix contracts.

## Extended exact finite algebra

Rational dot products and weighted sums use matching finite slices of canonical Rational values. A successful computation is exact; any unrepresentable intermediate returns Overflow. RationalMatrix is a borrowed row-major view with an O(1) logical transpose. A matrix product takes a caller-owned slice of exactly the checked output size, validates dimensions before writing, returns immediately for empty outputs and fills with exact zeros for zero inner dimension. Shape/size failures leave output unchanged; discard the entire output after an arithmetic failure. The quadratic form x^T A x accepts any square logical matrix with a matching vector, without a symmetry premise.

For finite arrays, the ordered pair sum of w_i*w_j*(a_i*b_j-a_j*b_i)^2 equals twice the exact weighted Gram determinant. Signed weights are allowed for the identity; the separate nonnegative determinant API validates every weight before arithmetic. The signed energy expansion E(a+c*b) = E(a)+c^2 E(b)+2c G(a,b) retains the cross term and does not materialize the shifted vector. The positive-part square sum is finite algebra, not a continuous integral estimate. See the [operation-level contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md) for exact domains, evaluation order, source specialization, resource bounds and error behavior.

The inherited certificate layer has separate integer and exact rational entry points. Complex and interval matrix operations belong to the separate [optional profiles](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/OPTIONAL_PROFILE_PACKAGES.md); no analytic theorem is implied by these finite checks.

## Exact rational certificate extension

The same shifted-factor sufficient condition applies to represented rational A, R and tau. The `verify_rational_positive_factor` validates the nonempty symmetric matrix, matching logical factor row count and strictly positive shift, then evaluates the full squared Frobenius residual without materializing either the Gram or residual matrix. It returns Certified only when the exact computed residual square is strictly less than the exact shift square, otherwise Inconclusive. A zero-column factor represents a zero Gram matrix. The `verify_rational_nonpositive_witness` function validates the same matrix domain and a matching nonzero rational vector. On success, a nonpositive quadratic value refutes strict positive definiteness; a positive value is inconclusive. Zero energy at a nonzero vector does not refute positive semidefiniteness.

All intermediate rational values must fit the bounded representation. The functions accept logical transpose views, perform no allocation or mutation, and return errors rather than verdicts on invalid data or overflow. These inherited rational certificate functions provide no interval-valued certificate or solver. The successor [linear-system guide](guide/10-linear-systems.md) and [validated-real profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/validated-real/README.md#uniform-interval-systems) describe those separate APIs. See the [operation-level proof and representation arguments](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/rational_certificates.md).

## Ordinary polynomial mathematics

Coefficients are canonical Rational values in ascending monomial degree. Empty and all-zero slices represent zero, and trailing zeros do not determine degree. The zero polynomial has no degree. Horner evaluation and formal derivatives compute exact finite expressions on success. Addition and convolution multiplication require explicit checked output lengths. Exact interpolation at n distinct rational nodes returns n ascending coefficients, including any trailing zeros, with n explicit scratch slots. For n>0 the interpolant is unique in degree less than n; empty data define zero. Repeated nodes are rejected even if their values agree. Validation errors do not write; arithmetic failure invalidates the complete caller output and, for interpolation, scratch.

Derivative-value constraints are checked on a supplied polynomial, not solved as an optimization problem. Coordinate norm evaluation uses the represented monomial coefficient space: for B with r coefficient rows and c coordinate columns, it computes ||Bz||^2 = z^T B^T B z. This is a squared norm of the coordinates only when B has independent columns, otherwise a squared seminorm. No identity metric is substituted, and no continuous function norm or source-specific theorem is inferred. See [polynomial operation contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md) for evaluation order, domains and resource bounds.

## Abstract block-matrix mathematics

The block copy operations accept compatible logical rectangular views and exact caller-buffer lengths, validating all dimensions, offsets and checked size arithmetic before writing. Empty outputs return immediately. The supplied-equation checker evaluates AX=B for compatible rectangular rational matrices, without a rank or symmetry condition. The supplied-complement checker additionally requires symmetric square A, D and S, with compatible rectangular B and X, and checks both AX=B and S=D-B^T X. Each checked evaluation is complete rather than stopping on a false equality. A false result rejects only the supplied candidate; it does not establish that no solution exists. Neither checker provides a solver, positivity verdict or canonical kernel-orthogonal response. See [block-matrix operation contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/block_schur.md).

## Finite tree mathematics

A static finite binary tree is a nonempty slice of leaf/fork nodes carrying exact Rational costs, rooted at index zero. Both children of a fork must be in range and strictly later than their parent; each nonroot has exactly one parent and all nodes are reachable. The validator writes depths into an exact-length caller array. A value evaluation additionally requires an exact-length rational workspace and visits nodes in reverse order. The remaining local delay at depth d is max(delay-d,0); leaves are eligible at every delay. An eligible fork combines the minimum of its cost and the maximum of its child values; an ineligible fork uses only the latter maximum. The root value is exact. Non-strict comparison to the threshold is equivalent to the finite complete-cover predicate, and strict comparison in the other direction to the finite high-path predicate, by the pinned source theorems. Ties are covered and not strictly high. No witness construction, runtime policy or infinite limit is implied. See [finite tree contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/tree.md).
