//! Exact moment compression and error budgets for supplied polynomial kernels.

use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Evaluate `sum_ij weights[i]*weights[j]*p(nodes[i]*nodes[j])` by moments.
///
/// Coefficients are in ascending monomial degree. An empty or all-zero
/// coefficient list gives zero, as do empty node and weight lists. Weights
/// and coefficients can have either sign. The node and weight lengths must
/// agree, and the moment workspace must have one slot per supplied
/// coefficient. A shape error leaves it untouched. Its contents are scratch.
///
/// For degree `d` and `N` nodes this uses O((N + 1)(d + 1)) checked operations
/// plus a scan to trim trailing zero coefficients. It uses no auxiliary
/// storage beyond the supplied moment workspace and a constant number
/// of local scalars.
pub fn polynomial_kernel_energy(
    nodes: &[Rational128],
    weights: &[Rational128],
    coefficients: &[Rational128],
    moments: &mut [Rational128],
) -> Result<Rational128, WideError> {
    if nodes.len() != weights.len() || moments.len() != coefficients.len() {
        return Err(WideError::DimensionMismatch);
    }
    let coefficients = trim_zeros(coefficients);
    if coefficients.is_empty() || nodes.is_empty() {
        return Ok(Rational128::ZERO);
    }
    let moments = &mut moments[..coefficients.len()];
    moments.fill(Rational128::ZERO);
    for (&node, &weight) in nodes.iter().zip(weights) {
        let mut weighted_power = weight;
        for (k, (moment, &coefficient)) in moments.iter_mut().zip(coefficients).enumerate() {
            if coefficient != Rational128::ZERO {
                *moment = moment.checked_add(weighted_power)?;
            }
            if k + 1 < coefficients.len() {
                weighted_power = weighted_power.checked_mul(node)?;
            }
        }
    }

    let mut energy = Rational128::ZERO;
    for (&moment, &coefficient) in moments.iter().zip(coefficients) {
        let term = coefficient.checked_mul(moment)?.checked_mul(moment)?;
        energy = energy.checked_add(term)?;
    }
    Ok(energy)
}

/// Verify a pointwise finite approximation and return its energy error budget.
///
/// The matrix shape is `N` by `N`, with one weight and node per index.
/// Coefficients are in ascending monomial degree and an empty list denotes
/// zero. The radius `delta` must be nonnegative. Every successful certificate
/// checks `|kernel[i,j] - p(nodes[i]*nodes[j])| <= delta` on the supplied grid.
/// The returned `Some(delta * (sum_i |weights[i]|)^2)` bounds the difference
/// between the two weighted quadratic forms. `Ok(None)` reports a violating
/// entry. A checked arithmetic failure returns an error. Empty grid data
/// give a zero budget. A zero radius with matching entries also gives zero.
///
/// For degree `d` and `N` nodes work is O(NÂ²(d + 1) + N) operations, plus one
/// scan to trim trailing zero coefficients. Auxiliary storage is constant.
pub fn check_kernel_error(
    nodes: &[Rational128],
    weights: &[Rational128],
    coefficients: &[Rational128],
    kernel: Rational128Matrix<'_>,
    delta: Rational128,
) -> Result<Option<Rational128>, WideError> {
    let order = nodes.len();
    if weights.len() != order || (kernel.rows(), kernel.cols()) != (order, order) {
        return Err(WideError::DimensionMismatch);
    }
    if delta < Rational128::ZERO {
        return Err(WideError::InvalidDomain);
    }

    let coefficients = trim_zeros(coefficients);
    let lower = delta.checked_neg()?;
    let symmetric = kernel.is_symmetric();
    for (i, &left) in nodes.iter().enumerate() {
        let start = if symmetric { i } else { 0 };
        for (j, &right) in nodes.iter().enumerate().skip(start) {
            let exact = kernel.get(i, j).ok_or(WideError::DimensionMismatch)?;
            let approximation = polynomial_at_product(coefficients, left, right)?;
            let difference = exact.checked_sub(approximation)?;
            if difference < lower || difference > delta {
                return Ok(None);
            }
        }
    }

    if delta == Rational128::ZERO {
        return Ok(Some(Rational128::ZERO));
    }
    let mut mass = Rational128::ZERO;
    for &weight in weights {
        mass = if weight < Rational128::ZERO {
            mass.checked_sub(weight)?
        } else {
            mass.checked_add(weight)?
        };
    }
    Ok(Some(delta.checked_mul(mass)?.checked_mul(mass)?))
}

fn trim_zeros(coefficients: &[Rational128]) -> &[Rational128] {
    match coefficients.iter().rposition(|&c| c != Rational128::ZERO) {
        Some(last) => &coefficients[..=last],
        None => &[],
    }
}

fn polynomial_at_product(
    coefficients: &[Rational128],
    left: Rational128,
    right: Rational128,
) -> Result<Rational128, WideError> {
    let Some((&leading, lower)) = coefficients.split_last() else {
        return Ok(Rational128::ZERO);
    };
    if lower.is_empty() {
        return Ok(leading);
    }
    let point = left.checked_mul(right)?;
    let mut value = leading;
    for &coefficient in lower.iter().rev() {
        value = value.checked_mul(point)?.checked_add(coefficient)?;
    }
    Ok(value)
}
