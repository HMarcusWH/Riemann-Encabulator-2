//! Degree conventions for a finite based complex. Basis indices retain their
//! order, including when degrees coincide. No ordering of the basis is assumed.

use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Direction of the differential in the input coordinates.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Grading {
    /// The differential increases degree by one.
    Cochain,
    /// The differential lowers degree by one.
    Chain,
}

/// Convert to cohomological indexing and then apply a shift.
/// A chain basis element of degree i has cohomological degree -i.
pub fn degree(value: i32, convention: Grading, shift: i32) -> Result<i32, WideError> {
    match convention {
        Grading::Cochain => value.checked_add(shift),
        // Form the final degree directly. -i32::MIN alone would overflow.
        Grading::Chain => shift.checked_sub(value),
    }
    .ok_or(WideError::Overflow)
}

/// Number of basis elements of a tensor product and index of a given pair.
/// The right index varies fastest. Empty factors have no valid index.
pub fn tensor_index(
    shape: (usize, usize),
    pair: (usize, usize),
) -> Result<(usize, usize), WideError> {
    let total = shape.0.checked_mul(shape.1).ok_or(WideError::Overflow)?;
    if pair.0 >= shape.0 || pair.1 >= shape.1 {
        return Err(WideError::DimensionMismatch);
    }
    Ok((total, pair.0 * shape.1 + pair.1))
}

/// Check that each nonzero coefficient maps degree i to degree i + shift.
/// Rows are target basis elements and columns are source basis elements.
pub fn homogeneous(
    source: &[i32],
    target: &[i32],
    map: Rational128Matrix<'_>,
    shift: i32,
) -> Result<bool, WideError> {
    if map.rows() != target.len() || map.cols() != source.len() {
        return Err(WideError::DimensionMismatch);
    }
    for (i, &to) in target.iter().enumerate() {
        for (j, &from) in source.iter().enumerate() {
            if i64::from(to) - i64::from(from) != i64::from(shift)
                && map.get(i, j) != Some(Rational128::ZERO)
            {
                return Ok(false);
            }
        }
    }
    Ok(true)
}
