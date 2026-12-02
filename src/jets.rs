//! Formal Taylor coefficients over the checked rational profile.

use crate::wide::{Rational128, WideError};

/// Calculate ascending coefficients of `p(node + t)` through the order
/// given by `out.len()`. Trailing zero input coefficients and an empty
/// polynomial are valid. A zero-length output requests no orders. An
/// arithmetic error invalidates the output.
pub fn normalized_jets_into(
    coefficients: &[Rational128],
    node: Rational128,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    out.fill(Rational128::ZERO);
    if out.is_empty() {
        return Ok(());
    }
    let leading = coefficients
        .iter()
        .rposition(|&entry| entry != Rational128::ZERO);
    if let Some(last) = leading {
        for (degree, &coefficient) in coefficients[..=last].iter().rev().enumerate() {
            for j in (1..=degree.min(out.len() - 1)).rev() {
                out[j] = out[j].checked_mul(node)?.checked_add(out[j - 1])?;
            }
            out[0] = out[0].checked_mul(node)?.checked_add(coefficient)?;
        }
    }
    Ok(())
}

/// Multiply two formal jet polynomials through `out.len()` coefficients.
/// Missing higher coefficients of each supplied polynomial are zero.
/// An arithmetic error invalidates the output.
pub fn jet_product_into(
    left: &[Rational128],
    right: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let count = out.len();
    out.fill(Rational128::ZERO);
    for (i, &a) in left.iter().take(count).enumerate() {
        for (slot, &b) in out[i..].iter_mut().zip(right) {
            *slot = slot.checked_add(a.checked_mul(b)?)?;
        }
    }
    Ok(())
}

/// Divide an ordinary derivative value by the factorial of its order.
/// The computation divides by each factor without forming the factorial.
pub fn ordinary_derivative_to_jet(
    derivative: Rational128,
    order: usize,
) -> Result<Rational128, WideError> {
    if derivative == Rational128::ZERO {
        return Ok(Rational128::ZERO);
    }
    (2..=order).try_fold(derivative, |value, factor| {
        value.checked_div(Rational128::from_i128(factor as i128))
    })
}
