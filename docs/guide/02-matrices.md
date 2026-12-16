# 2. Matrices

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

A matrix view borrows a flat row-major slice. A 2-by-3 matrix stores its first row, then its second row:

```text
[ a00 a01 a02 ]     data = [a00, a01, a02, a10, a11, a12]
[ a10 a11 a12 ]     index(i,j) = i*cols + j
```

Choose `Matrix` for i64 entries, row access and checked i128 quadratic forms. Choose `RationalMatrix` for exact rational entries, logical transpose, matrix products and rational quadratic forms. Both constructors validate rows*cols and the slice length. Indexing starts at zero.

### Borrow an integer matrix and evaluate a quadratic form

This computes x-transpose A x for the supplied vector, not a solver. A need not be symmetric for quadratic evaluation.

<!-- recipe: integer-matrix -->
```rust
use riemann_encabulator::{matrix::Matrix, Error};

fn main() -> Result<(), Error> {
    let entries = [2, 1, 1, 3];
    let a = Matrix::new(2, 2, &entries)?;
    assert_eq!((a.rows(), a.cols()), (2, 2));
    assert_eq!(a.row(1), Some(&entries[2..]));
    assert_eq!(a.get(0, 1), Some(1));
    assert_eq!(a.get(2, 0), None);
    assert!(a.is_symmetric());
    let q = a.quadratic(&[1, 2])?;
    assert_eq!(q, 18);
    assert_eq!(a.quadratic(&[1]), Err(Error::DimensionMismatch));
    assert!(matches!(Matrix::new(2, 3, &entries), Err(Error::DimensionMismatch)));
    println!("quadratic form: {q}");
    Ok(())
}
```

Expected output:

```text
quadratic form: 18
```

An out-of-bounds accessor returns None. A zero-dimensional square is representable; the positivity certificate domain separately rejects an empty matrix.

## Logical transpose and products

Transposing a RationalMatrix swaps its logical row/column counts and access without allocating or copying. The output of multiplication is a new row-major caller-owned slice of exactly m*n entries, for m-by-k and k-by-n inputs.

### Multiply rational matrices

Use a separate output buffer. The views borrow their input arrays for the lifetime of the computation.

<!-- recipe: rational-matrix -->
```rust
use riemann_encabulator::{matrix::RationalMatrix, rational::Rational as Q, Error};

// Hosted application adapter: allocation failures are application errors.
fn product_owned(a: RationalMatrix<'_>, b: RationalMatrix<'_>)
    -> Result<Vec<Q>, Box<dyn std::error::Error>>
{
    if a.cols() != b.rows() {
        return Err(Error::DimensionMismatch.into());
    }
    let len = a.rows().checked_mul(b.cols()).ok_or(Error::Overflow)?;
    let mut out = Vec::new();
    out.try_reserve_exact(len)?;
    out.resize(len, Q::ZERO);
    a.mul_into(b, &mut out)?;
    Ok(out)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let a_data = [1, 2, 3, 4].map(Q::from_integer);
    let b_data = [2, 0, 1, 3].map(Q::from_integer);
    let a = RationalMatrix::new(2, 2, &a_data)?;
    let b = RationalMatrix::new(2, 2, &b_data)?;
    assert_eq!((a.rows(), a.cols()), (2, 2));
    assert!(!a.is_symmetric());
    assert_eq!(a.transpose().get(0, 1), Some(Q::from_integer(3)));
    assert_eq!(a.transpose().transpose().get(1, 0), a.get(1, 0));
    assert_eq!(a.quadratic(&[Q::ONE, Q::ONE])?, Q::from_integer(10));
    let mut out = [Q::ZERO; 4];
    a.mul_into(b, &mut out)?;
    assert_eq!(out, [4, 6, 10, 12].map(Q::from_integer));
    let mut wrong = [Q::ONE; 3];
    assert_eq!(a.mul_into(b, &mut wrong), Err(Error::DimensionMismatch));
    assert_eq!(wrong, [Q::ONE; 3]);
    let owned = product_owned(a, b)?;
    assert_eq!(owned.as_slice(), &out[..]);
    println!("[{}, {}]", out[0], out[1]);
    println!("[{}, {}]", out[2], out[3]);
    Ok(())
}
```

Expected output:

```text
[4/1, 6/1]
[10/1, 12/1]
```

The shape check leaves a wrongly sized buffer unchanged. An arithmetic error may leave a partially written product; discard the entire output. Empty outputs return immediately, and zero inner dimensions produce exact zeros.

The same recipe now demonstrates a hosted adapter using the validated views' runtime dimensions. `try_reserve_exact` reports allocation failure separately from the mathematical Error type; the local vector is not returned on a failed multiplication. For real application data, impose application-specific bounds on dimensions, output entries and operation count *before* reserving memory or evaluating the product. A successful allocation is not a sufficient resource bound. For embedded callers, use the same borrowed views with storage already provided by the caller.

## Cost and scope

Views and logical transpose need constant auxiliary storage. Matrix products perform O(m*n*(k+1)) checked operations plus caller output; quadratic forms take quadratic work for square matrices. The ordinary integer Matrix type does not expose a matrix-multiplication method. No automatic factorization, inverse, dense owning matrix, arbitrary precision or general solver is supplied.

See [block and Schur operations](06-blocks-and-schur.md) and [workspace rules](08-errors-and-resources.md).

[Previous · Arithmetic and intervals](01-arithmetic-and-intervals.md) · Chapter 2 of 16 · [Next · Gram algebra and finite energies](03-gram-and-energy.md)
