//! Finite Dirichlet convolution over exact rational coefficients.

use crate::wide::{Rational128, WideError};

/// Fill `out[n - 1]` with the sum of `left[a - 1] * right[b - 1]`
/// over positive pairs satisfying `a * b = n`.
///
/// The three slices must share length `N` and represent positive indices
/// `1..=N`. The empty convolution succeeds. A length error leaves `out`
/// untouched. Discard `out` after an arithmetic error.
///
/// Work is O(N log(N + 1)) checked operations in ascending factor order,
/// with constant auxiliary storage beyond the caller's output.
pub fn convolve_into(
    left: &[Rational128],
    right: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let limit = out.len();
    if left.len() != limit || right.len() != limit {
        return Err(WideError::DimensionMismatch);
    }

    out.fill(Rational128::ZERO);
    visit_pairs(limit, |i, j, index| {
        let product = left[i].checked_mul(right[j])?;
        out[index] = out[index].checked_add(product)?;
        Ok(())
    })
}

/// Return the weighted convolution sum over positive indices `1..=N`.
///
/// All three slices have length `N` and use index `n - 1` for `n`.
/// The result is the sum of `left[a - 1] * right[b - 1] * weights[a*b - 1]`
/// over `a*b <= N`, formed in ascending factor order. Empty input returns
/// zero. Work is O(N log(N + 1)) checked operations and constant space.
pub fn weighted_convolution(
    left: &[Rational128],
    right: &[Rational128],
    weights: &[Rational128],
) -> Result<Rational128, WideError> {
    let limit = weights.len();
    if left.len() != limit || right.len() != limit {
        return Err(WideError::DimensionMismatch);
    }

    let mut total = Rational128::ZERO;
    visit_pairs(limit, |i, j, index| {
        let product = left[i].checked_mul(right[j])?;
        total = total.checked_add(product.checked_mul(weights[index])?)?;
        Ok(())
    })?;
    Ok(total)
}

/// Construct the exact finite Dirichlet inverse through the supplied horizon.
///
/// The two slices share length and use positive indexing with slot
/// `n - 1`. The first coefficient must be nonzero for nonempty input.
/// Empty arrays succeed. An invalid shape or zero first coefficient
/// leaves the output untouched. Discard the output after arithmetic error.
///
/// The output serves first as the accumulator for contributions to
/// unsolved indices and then as the inverse. Work is O(N log(N + 1))
/// checked operations with constant space beyond output.
pub fn dirichlet_inverse(
    function: &[Rational128],
    inverse: &mut [Rational128],
) -> Result<(), WideError> {
    let limit = function.len();
    if inverse.len() != limit {
        return Err(WideError::DimensionMismatch);
    }
    let Some(&unit) = function.first() else {
        return Ok(());
    };
    if unit == Rational128::ZERO {
        return Err(WideError::InvalidDomain);
    }
    inverse.fill(Rational128::ZERO);
    for k in 1..=limit {
        let delta = Rational128::from_i128(i128::from(k == 1));
        let value = delta.checked_sub(inverse[k - 1])?.checked_div(unit)?;
        inverse[k - 1] = value;
        for d in 2..=limit / k {
            let slot = &mut inverse[d * k - 1];
            *slot = slot.checked_add(function[d - 1].checked_mul(value)?)?;
        }
    }
    Ok(())
}

/// Check every coefficient of the putative inverse in original coordinates.
///
/// Both slices share a horizon. An empty pair satisfies the empty identity.
/// A nonempty function requires a nonzero first coefficient. The checker
/// enumerates each divisor pair of each index independently of the
/// constructor. The same checked sum represents both multiplication orders
/// since the field multiplication is commutative and divisors pair up.
/// Work is O(N sqrt(N)) divisibility tests and O(N log(N + 1)) checked
/// rational operations with constant extra storage.
pub fn verify_inverse(
    function: &[Rational128],
    inverse: &[Rational128],
) -> Result<bool, WideError> {
    if function.len() != inverse.len() {
        return Err(WideError::DimensionMismatch);
    }
    if function.first() == Some(&Rational128::ZERO) {
        return Err(WideError::InvalidDomain);
    }
    for n in 1..=function.len() {
        let mut sum = Rational128::ZERO;
        for d in 1..=n.isqrt() {
            if n % d != 0 {
                continue;
            }
            let other = n / d;
            sum = sum.checked_add(function[d - 1].checked_mul(inverse[other - 1])?)?;
            if other != d {
                sum = sum.checked_add(function[other - 1].checked_mul(inverse[d - 1])?)?;
            }
        }
        if sum != Rational128::from_i128(i128::from(n == 1)) {
            return Ok(false);
        }
    }
    Ok(true)
}

pub(crate) fn visit_pairs(
    limit: usize,
    mut add: impl FnMut(usize, usize, usize) -> Result<(), WideError>,
) -> Result<(), WideError> {
    for a in 1..=limit {
        // The quotient bounds b so a*b fits and indexes the supplied support.
        for b in 1..=limit / a {
            add(a - 1, b - 1, a * b - 1)?;
        }
    }
    Ok(())
}
