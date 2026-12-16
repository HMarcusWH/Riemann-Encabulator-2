# 6. Blocks and Schur complements

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

## Assemble and extract

Four compatible rational matrix views represent the blocks of a larger matrix:

```text
     a.cols    b.cols
    +---------+---------+
    |    A    |    B    | a.rows
    +---------+---------+
    |    C    |    D    | c.rows
    +---------+---------+
```

Match row heights across each block row and column widths across each block column. The output has (a.rows+c.rows)*(a.cols+b.cols) row-major entries. Extraction uses zero-based starting row and column and an explicit rectangle size, not an inclusive ending index.

### Assemble blocks and extract a column

The example uses four scalar blocks and then reads the second column of the result. The routines copy represented values rather than doing numerical arithmetic.

<!-- recipe: block-copy -->
```rust
use riemann_encabulator::{block, matrix::RationalMatrix as M, rational::Rational as Q, Error};

fn main() -> Result<(), Error> {
    let aa = [Q::from_integer(1)];
    let bb = [Q::from_integer(2)];
    let cc = [Q::from_integer(3)];
    let dd = [Q::from_integer(4)];
    let (a, b, c, d) = (M::new(1, 1, &aa)?, M::new(1, 1, &bb)?,
                         M::new(1, 1, &cc)?, M::new(1, 1, &dd)?);
    let mut out = [Q::ZERO; 4];
    block::assemble(a, b, c, d, &mut out)?;
    assert_eq!(out, [1, 2, 3, 4].map(Q::from_integer));
    let whole = M::new(2, 2, &out)?;
    let mut column = [Q::ZERO; 2];
    block::extract_into(whole, 0, 1, 2, 1, &mut column)?;
    assert_eq!(column, [2, 4].map(Q::from_integer));
    let saved = column;
    assert_eq!(block::extract_into(whole, 1, 1, 2, 1, &mut column), Err(Error::DimensionMismatch));
    assert_eq!(column, saved);
    block::extract_into(whole, 2, 2, 0, 0, &mut [])?;
    println!("second column: {}, {}", column[0], column[1]);
    Ok(())
}
```

Expected output:

```text
second column: 2/1, 4/1
```

All dimension, endpoint, shape and output-length checks precede copies. Empty extracts are allowed, including an empty rectangle at a matrix boundary.

## Verify supplied identities

Use `schur::check_response` to test AX=B for compatible rectangular exact rational matrices. Use `check_schur_complement` to test AX=B and S=D-BᵀX, where A, D and S are exactly symmetric square matrices. If A is n-by-n and D,S are p-by-p, B and X must both be n-by-p.

### Verify a supplied response and complement

For scalar A=2, B=4, X=2, D=9, S=1, both equalities hold. The checker verifies the given X and S; it does not find them.

<!-- recipe: schur-identities -->
```rust
use riemann_encabulator::{matrix::RationalMatrix as M, rational::Rational as Q, schur, Error};

fn main() -> Result<(), Error> {
    let a_data = [Q::from_integer(2)];
    let b_data = [Q::from_integer(4)];
    let x_data = [Q::from_integer(2)];
    let d_data = [Q::from_integer(9)];
    let s_data = [Q::ONE];
    let wrong_data = [Q::from_integer(2)];
    let a = M::new(1, 1, &a_data)?;
    let b = M::new(1, 1, &b_data)?;
    let x = M::new(1, 1, &x_data)?;
    let d = M::new(1, 1, &d_data)?;
    let s = M::new(1, 1, &s_data)?;
    assert!(schur::check_response(a, b, x)?);
    let valid = schur::check_schur_complement(a, b, d, x, s)?;
    assert!(valid);
    assert!(!schur::check_schur_complement(a, b, d, x, M::new(1, 1, &wrong_data)?)?);

    let zero = [Q::ZERO];
    let z = M::new(1, 1, &zero)?;
    let seven = [Q::from_integer(7)];
    let three = [Q::from_integer(3)];
    let x2 = M::new(1, 1, &seven)?;
    let d2 = M::new(1, 1, &three)?;
    let singular = schur::check_schur_complement(z, z, d2, x2, d2)?;
    assert!(singular);
    println!("supplied Schur identities: {valid}");
    println!("singular response accepted: {singular}");
    Ok(())
}
```

Expected output:

```text
supplied Schur identities: true
singular response accepted: true
```

The singular example has many valid responses. The check does not imply invertibility, positivity, uniqueness or selection of a canonical kernel-orthogonal response.

## Integrate a supplied response

An external solver or mathematical construction can provide a candidate X and S. Check the exact represented equations AX=B and S=D-B^T X using the supplied-data interfaces above. A false result rejects those candidates, not the existence of some other solution. An error yields no accepted equality result. If the target is strict positivity, a separate suitable mathematical argument and certificate are required; these equality checks alone do not establish that property. In particular, a singular compatible predecessor can admit several responses, as the example demonstrates. A floating-point target does not become an independently verified real model merely because its approximation is converted to rationals.

## Cost and scope

Block copying is linear in the output length. Equality checks evaluate every entry using bounded rational arithmetic, even after finding a mismatch; a later overflow is an error, not false. No inverse or materialized intermediate matrix is needed. Empty compatible shapes are supported. These APIs verify supplied finite matrix identities; they do not solve systems or implement the full source-specific Schur construction.

[Previous · Polynomials and coordinates](05-polynomials-and-basis.md) · Chapter 6 of 16 · [Next · Finite trees](07-finite-trees.md)
