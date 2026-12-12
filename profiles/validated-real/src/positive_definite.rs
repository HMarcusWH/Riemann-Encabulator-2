use crate::{Interval, Rational128, WideError};

/// Certify uniform positive definiteness of a symmetric real interval family.
///
/// `lower_triangle` stores row-major inclusive lower rows. Each off-diagonal
/// interval represents one shared symmetric entry. The supplied exact square
/// `factor` is row-major. The acceptance test bounds the squared Frobenius
/// norm of `A - (factor^T factor + shift I)` strictly by `shift^2`.
///
/// Returns `Ok(None)` when the test cannot establish positivity. On success
/// the value is the upper bound for the squared Frobenius norm. Uses cubic
/// work and constant auxiliary storage.
pub fn certify_positive_definite(
    order: usize,
    lower_triangle: &[Interval],
    factor: &[Rational128],
    shift: Rational128,
) -> Result<Option<Rational128>, WideError> {
    if shift <= Rational128::ZERO {
        return Err(WideError::InvalidDomain);
    }
    let cells = order.checked_mul(order).ok_or(WideError::Overflow)?;
    let entries = order
        .checked_mul(order.checked_add(1).ok_or(WideError::Overflow)?)
        .ok_or(WideError::Overflow)?
        / 2;
    if lower_triangle.len() != entries || factor.len() != cells {
        return Err(WideError::DimensionMismatch);
    }
    let lower_triangular = (0..order).all(|row| {
        (row + 1..order).all(|column| factor[row * order + column] == Rational128::ZERO)
    });
    let upper_triangular = !lower_triangular
        && (0..order)
            .all(|row| (0..row).all(|column| factor[row * order + column] == Rational128::ZERO));
    let limit = shift.checked_mul(shift)?;
    let mut squared = Rational128::ZERO;
    for row in 0..order {
        for column in 0..=row {
            let diagonal = row == column;
            let mut reference = if diagonal { shift } else { Rational128::ZERO };
            let start = if lower_triangular { row } else { 0 };
            let end = if upper_triangular { column + 1 } else { order };
            for index in start..end {
                let product =
                    factor[index * order + row].checked_mul(factor[index * order + column])?;
                reference = reference.checked_add(product)?;
            }
            let entry = lower_triangle[row * (row + 1) / 2 + column];
            let error = entry.checked_sub(Interval::point(reference))?.max_abs()?;
            let magnitude = error.checked_mul(error)?;
            squared = squared.checked_add(magnitude)?;
            if !diagonal {
                squared = squared.checked_add(magnitude)?;
            }
            if squared >= limit {
                return Ok(None);
            }
        }
    }
    Ok(Some(squared))
}
