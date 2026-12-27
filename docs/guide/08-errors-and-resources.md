# 8. Errors, resources and integration

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

## Read the result before using the value

The crate-root Error enum has three variants. It implements Display and core::error::Error, and is re-exported as `riemann_encabulator::Error`; the defining error module is private.

| Outcome | Meaning |
| --- | --- |
| Err(Error::DimensionMismatch) | Incompatible dimensions or exact buffer lengths |
| Err(Error::InvalidDomain) | A required mathematical premise is false |
| Err(Error::Overflow) | A required bounded arithmetic value, conversion or shape computation cannot be represented |
| None | Access outside a validated matrix, or the absence of polynomial degree for zero |
| Ok(false) | The checked supplied equality, constraint or threshold is false |
| Ok(Verdict::Inconclusive) | The supplied factor/witness did not establish the target conclusion |

A successful checked arithmetic result is exact for its represented finite input. Overflow is not a numerical result; a representable final answer can still require an unrepresentable intermediate.

### Handle invalid buffers and bounded arithmetic

This example checks two common failures without treating them as approximate answers. It also shows an intentional interval reciprocal limitation.

<!-- recipe: error-and-workspace -->
```rust
use riemann_encabulator::{interval::Interval, matrix::RationalMatrix,
    rational::Rational as Q, Error};

// This function uses only core-compatible APIs and caller-owned storage.
fn embedded_product(a: RationalMatrix<'_>, b: RationalMatrix<'_>, out: &mut [Q])
    -> Result<(), Error>
{
    a.mul_into(b, out)
}

fn main() -> Result<(), Error> {
    let a_data = [Q::ONE];
    let a = RationalMatrix::new(1, 1, &a_data)?;
    let mut wrong = [Q::ONE; 2];
    let shape_error = a.mul_into(a, &mut wrong);
    assert_eq!(shape_error, Err(Error::DimensionMismatch));
    assert_eq!(wrong, [Q::ONE; 2]);
    let mut fixed = [Q::ZERO; 1];
    embedded_product(a, a, &mut fixed)?;
    assert_eq!(fixed, [Q::ONE]);

    // Only expose a result when the complete computation succeeds.
    let a_data2 = [Q::ONE, Q::from_integer(i64::MAX)];
    let b_data2 = [Q::ONE, Q::ZERO, Q::ZERO, Q::from_integer(2)];
    let a2 = RationalMatrix::new(1, 2, &a_data2)?;
    let b2 = RationalMatrix::new(2, 2, &b_data2)?;
    let rejected = {
        let mut tentative = [Q::ZERO; 2];
        match embedded_product(a2, b2, &mut tentative) {
            Ok(()) => Ok(tentative),
            Err(error) => Err(error), // No partial result escapes.
        }
    };
    assert_eq!(rejected, Err(Error::Overflow));
    let min = Q::from_integer(i64::MIN);
    assert_eq!(min.checked_div(min)?, Q::ONE);
    let range = Interval::point(min);
    assert_eq!(range.checked_div(range), Err(Error::Overflow));
    match shape_error {
        Err(Error::DimensionMismatch) => println!("wrong output shape: {}", Error::DimensionMismatch),
        Err(error) => return Err(error),
        Ok(()) => unreachable!("wrong-length output must be rejected"),
    }
    println!("interval reciprocal: {}", Error::Overflow);
    Ok(())
}
```

Expected output:

```text
wrong output shape: dimension mismatch
interval reciprocal: arithmetic overflow
```

The scalar quotient MIN/MIN is representable. The interval algorithm first constructs a reciprocal, whose denominator 2^63 cannot be stored. Do not retry by weakening the exact representation or ignoring the error.

The second matrix multiplication reaches an unrepresentable rational product after a representable entry; the tentative buffer is deliberately not exposed after rejection. A dimension error calls for checking shape and exact buffer lengths; a domain error calls for checking the mathematical premise. Overflow calls for declining the calculation or choosing a separately validated representation/algorithm, not silently replacing it with a rounded result. An inconclusive certificate is not an error and supplies no refutation; a false equality concerns the supplied data. See [certificate semantics](04-certificates.md#result-semantics-and-resources).

## Allocate exactly what the operation needs

Let L(a) denote the effective coefficient length of polynomial a, ignoring trailing zeros. For a zero polynomial, L=0. All dimensions below describe counts of entries, not bytes.

| Operation | Exact output | Scratch or other workspace |
| --- | --- | --- |
| RationalMatrix::mul_into | m*n for m-by-k and k-by-n | None |
| polynomial::derivative_into | max(L(a)-1,0) | None |
| polynomial::add_into | max(L(a),L(b)) | None |
| polynomial::multiply_into | 0 if either L=0, otherwise L(a)+L(b)-1 | None |
| polynomial::interpolate_into | n Rational | n Rational |
| block::assemble | (a.rows+c.rows)*(a.cols+b.cols) Rational | None |
| block::extract_into | rows*cols Rational | None |
| tree::validate | n usize depths | None beyond depths |
| tree::value / can_cover / has_high_path | n Rational values | n usize depths |

For dynamic sizes, validate compatible shapes, apply application-specific caps to dimensions, total entries and computational work, then compute size arithmetic with checked addition and multiplication. If the application has a heap, it can reserve a Vec with try_reserve_exact, initialize it and pass its mutable slice; allocation failure is a host/application error, not a successful mathematical result. See the executable [dynamic matrix example](02-matrices.md#multiply-rational-matrices) and [interpolation example](05-polynomials-and-basis.md#reconstruct-a-polynomial-and-verify-its-boundary-data). Fixed arrays work on the stack when their size is appropriate. The library itself requires no heap. An entry count is not a byte count or a guarantee of available memory.

Shape and length failures leave buffers unchanged where specified. Polynomial duplicate-node validation leaves both buffers unchanged. An arithmetic failure during matrix multiplication or polynomial writing can leave partial output: discard the entire result, and interpolation scratch as well. Tree topology failure can modify depths; neither workspace is accepted on failure. Block copying has all shape and bounds checks before writes.

## no_std and portability

The library does not use std or require an allocator. Borrow existing exact data and provide your own fixed-size or application-owned storage. The printing examples use a normal std binary; println! is not a core API requirement. In an embedded no_std library, the same computation can be exposed as a function returning Result, with the caller providing storage, error reporting and any necessary platform support. The `embedded_product` helper in the recipe above is a core-compatible adapter with no allocation or printing; the surrounding hosted test demonstrates its calls. The actual firmware must supply suitable memory, execution environment and error reporting. This example does not qualify a firmware image or execution on a physical target.

The checkout pins Rust 1.100.1 for development. The production preview tests the core on Linux, Windows and macOS, runs the Linux tests with the minimum supported Rust 1.85.0 and checks the library for `thumbv7em-none-eabi`. The cross-target check does not exercise physical hardware. Consumers can use stable Rust without the nightly toolchain used for qualification inspections.

O(1) auxiliary storage does not mean O(1) total storage; caller inputs and output buffers are separate. Fixed-width rational normalization takes a magnitude-dependent number of Euclidean steps. See [numerical contracts](../NUMERICS.md), [API resources](../API.md#resource-and-error-review), and [performance](../PERFORMANCE.md).

## Security and application resource limits

The library does not promise constant-time operations, secret-key handling, or cryptographic protocol safety. Its exact results do not by themselves establish correctness or security of a real-world model. Bound untrusted workloads and memory before calling it, and treat failure as specified. See [limitations](../LIMITATIONS.md) and [numerical execution boundary](../NUMERICS.md#execution-and-secret-data-boundary).

[Previous · Finite trees](07-finite-trees.md) · Chapter 8 of 16 · [Next · Centered moments and repeated-node interpolation](09-moments-and-jets.md)
