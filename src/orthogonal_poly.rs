//! Monic Laguerre polynomials and the exact factorial moment functional.

use crate::wide::{Rational128, WideError};

type Q = Rational128;

/// Compute the factorial moment of the degree-`order` monomial.
pub fn factorial_moment(order: usize) -> Result<Rational128, WideError> {
    (2..=order).try_fold(Q::ONE, |product, k| {
        product.checked_mul(Q::from_i128(k as i128))
    })
}

/// Write the monic Laguerre polynomial of degree `out.len() - 1` in
/// ascending coefficient order. Both buffers require at least one entry
/// and scratch must be at least as long as out. No entries are written on
/// shape failure. Discard both work areas after a late arithmetic failure.
pub fn monic_laguerre_into(
    out: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<(), WideError> {
    let count = out.len();
    if count == 0 || scratch.len() < count {
        return Err(WideError::DimensionMismatch);
    }
    let previous = &mut scratch[..count];
    previous.fill(Q::ZERO);
    out.fill(Q::ZERO);
    out[0] = Q::ONE;
    for degree in 1..count {
        let n = Q::from_i128((degree - 1) as i128);
        let diagonal = n.checked_add(n)?.checked_add(Q::ONE)?;
        let off_diagonal = n.checked_mul(n)?;
        for k in (0..=degree).rev() {
            let from_shift = if k == 0 { Q::ZERO } else { out[k - 1] };
            let old = out[k];
            out[k] = from_shift
                .checked_sub(diagonal.checked_mul(old)?)?
                .checked_sub(off_diagonal.checked_mul(previous[k])?)?;
            previous[k] = old;
        }
    }
    Ok(())
}

/// Verify monicity and all coefficients with the separate exact descending
/// coefficient relation from the finite binomial formula.
pub fn check_monic_laguerre(coefficients: &[Rational128]) -> Result<bool, WideError> {
    let Some((&leading, lower)) = coefficients.split_last() else {
        return Err(WideError::DimensionMismatch);
    };
    if leading != Q::ONE {
        return Ok(false);
    }
    let order = lower.len();
    let mut above = leading;
    for (offset, &coefficient) in lower.iter().rev().enumerate() {
        let k = Q::from_i128((order - offset) as i128);
        let denominator = Q::from_i128((offset + 1) as i128);
        let expected = above
            .checked_div(denominator)?
            .checked_mul(k)?
            .checked_mul(k)?
            .checked_neg()?;
        if expected != coefficient {
            return Ok(false);
        }
        above = coefficient;
    }
    Ok(true)
}

/// Evaluate the factorial moment functional on the product of two supplied
/// ascending polynomials. Empty input and trailing zeros are valid.
pub fn factorial_inner_product(
    left: &[Rational128],
    right: &[Rational128],
) -> Result<Rational128, WideError> {
    let Some(right_degree) = right.iter().rposition(|&b| b != Q::ZERO) else {
        return Ok(Q::ZERO);
    };
    let mut sum = Q::ZERO;
    for (i, &a) in left.iter().enumerate() {
        if a == Q::ZERO {
            continue;
        }
        let mut moment = factorial_moment(i)?;
        for (j, &b) in right[..=right_degree].iter().enumerate() {
            if b != Q::ZERO {
                sum = sum.checked_add(a.checked_mul(b)?.checked_mul(moment)?)?;
            }
            if j < right_degree {
                let degree = i
                    .checked_add(j)
                    .and_then(|n| n.checked_add(1))
                    .ok_or(WideError::Overflow)?;
                moment = moment.checked_mul(Q::from_i128(degree as i128))?;
            }
        }
    }
    Ok(sum)
}

/// Evaluate `(n!)² / (2 delta)^(2n+1)` for the shifted monic convention.
/// The recurrence scales every factorial factor before the final square.
/// Any exponential prefactor must be supplied independently.
pub fn scaled_monic_norm_squared(
    order: usize,
    delta: Rational128,
) -> Result<Rational128, WideError> {
    if delta <= Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    let scale = delta.checked_add(delta)?;
    let norm = (1..=order).try_fold(Q::ONE, |value, k| {
        value.checked_mul(Q::from_i128(k as i128).checked_div(scale)?)
    })?;
    norm.checked_div(scale)?.checked_mul(norm)
}
