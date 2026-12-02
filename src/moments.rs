//! Exact centered moments and the three-coordinate boundary-flat projection.

use crate::wide::{Rational128, WideError};

fn midpoint(coefficients: &[Rational128]) -> Result<usize, WideError> {
    if coefficients.len() % 2 == 0 {
        return Err(WideError::DimensionMismatch);
    }
    Ok(coefficients.len() / 2)
}

fn index(position: usize, center: usize) -> Rational128 {
    // All supported targets have pointers narrower than i128.
    Rational128::from_i128(position as i128 - center as i128)
}

/// The supplied order of a centered moment on a nonempty odd-length window.
/// The order-zero value includes the center with weight `0^0 = 1`.
pub fn centered_moment(
    coefficients: &[Rational128],
    order: usize,
) -> Result<Rational128, WideError> {
    let center = midpoint(coefficients)?;
    let mut sum = Rational128::ZERO;
    for (position, &coefficient) in coefficients.iter().enumerate() {
        if coefficient == Rational128::ZERO {
            continue;
        }
        let n = position.abs_diff(center);
        let term = match (n, order) {
            (_, 0) => coefficient,
            (0, _) => Rational128::ZERO,
            (1, _) if position < center && order % 2 == 1 => coefficient.checked_neg()?,
            (1, _) => coefficient,
            _ => (0..order).try_fold(coefficient, |value, _| {
                value.checked_mul(index(position, center))
            })?,
        };
        sum = sum.checked_add(term)?;
    }
    Ok(sum)
}

fn add_consecutive(
    mut term: Rational128,
    index: Rational128,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let Some((last, lower)) = out.split_last_mut() else {
        return Ok(());
    };
    for moment in lower {
        *moment = moment.checked_add(term)?;
        term = term.checked_mul(index)?;
    }
    *last = last.checked_add(term)?;
    Ok(())
}

/// Write consecutive moments beginning at order zero. The output length
/// determines the number of moments. An arithmetic error invalidates `out`.
pub fn moments_into(
    coefficients: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let center = midpoint(coefficients)?;
    out.fill(Rational128::ZERO);
    for (position, &coefficient) in coefficients.iter().enumerate() {
        add_consecutive(coefficient, index(position, center), out)?;
    }
    Ok(())
}

/// Test whether orders zero, one and two vanish on the supplied window.
pub fn check_boundary_flat(coefficients: &[Rational128]) -> Result<bool, WideError> {
    let mut moments = [Rational128::ZERO; 3];
    moments_into(coefficients, &mut moments)?;
    Ok(moments == [Rational128::ZERO; 3])
}

fn projection_shape(coefficients: &[Rational128], size: usize) -> Result<usize, WideError> {
    if coefficients.len() != size {
        return Err(WideError::DimensionMismatch);
    }
    let center = midpoint(coefficients)?;
    if center == 0 {
        return Err(WideError::InvalidDomain);
    }
    Ok(center)
}

/// Set the three central coordinates to the unique values whose first three
/// moments vanish. Outer coordinates are copied exactly. Requires a centered
/// window of length at least three. `out` must match the input length.
/// Any error leaves `out` untouched.
pub fn boundary_flat_project_into(
    coefficients: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let center = projection_shape(coefficients, out.len())?;
    let mut exterior = [Rational128::ZERO; 3];
    for (position, &coefficient) in coefficients.iter().enumerate() {
        if position.abs_diff(center) > 1 {
            add_consecutive(coefficient, index(position, center), &mut exterior)?;
        }
    }
    let [m0, m1, m2] = exterior;
    let two = Rational128::from_i128(2);
    let left = m1.checked_sub(m2)?.checked_div(two)?;
    let middle = m2.checked_sub(m0)?;
    let right = m1.checked_add(m2)?.checked_div(two)?.checked_neg()?;
    out.copy_from_slice(coefficients);
    out[center - 1..=center + 1].copy_from_slice(&[left, middle, right]);
    Ok(())
}

/// Check the unchanged outer coordinates and the three defining zero moments.
/// The result applies to the actual supplied input and candidate slices.
pub fn check_projection_result(
    coefficients: &[Rational128],
    projected: &[Rational128],
) -> Result<bool, WideError> {
    let center = projection_shape(coefficients, projected.len())?;
    if coefficients[..center - 1] != projected[..center - 1]
        || coefficients[center + 2..] != projected[center + 2..]
    {
        return Ok(false);
    }
    check_boundary_flat(projected)
}
