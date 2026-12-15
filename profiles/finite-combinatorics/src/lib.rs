#![no_std]
#![forbid(unsafe_code)]

//! Checked interlacing determinants, bounded sphere enumeration and signed Möbius cells.

pub mod mobius;
pub mod sphere;

pub use riemann_encabulator::wide::{Rational128, WideError};

/// Compute the determinant of `[1_(y_j < x_i)]` for equal-length
/// nonincreasing lists. The determinant of the empty matrix is one.
///
/// Successive rows of this matrix shorten their final runs of ones. The
/// determinant can be nonzero only when those run lengths are `n, n-1, …, 1`.
/// In that case the matrix is upper triangular with unit diagonal.
pub fn threshold_determinant(x: &[Rational128], y: &[Rational128]) -> Result<u8, WideError> {
    if x.len() != y.len() {
        return Err(WideError::DimensionMismatch);
    }
    if x.windows(2).any(|p| p[0] < p[1]) || y.windows(2).any(|p| p[0] < p[1]) {
        return Err(WideError::InvalidDomain);
    }

    let strict = x.iter().zip(y).all(|(left, right)| left > right);
    let weak = y
        .iter()
        .zip(x.iter().skip(1))
        .all(|(left, right)| left >= right);
    Ok(u8::from(strict && weak))
}
