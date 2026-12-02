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
    visit_pairs(left, right, |index, product| {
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
    visit_pairs(left, right, |index, product| {
        total = total.checked_add(product.checked_mul(weights[index])?)?;
        Ok(())
    })?;
    Ok(total)
}

fn visit_pairs(
    left: &[Rational128],
    right: &[Rational128],
    mut add: impl FnMut(usize, Rational128) -> Result<(), WideError>,
) -> Result<(), WideError> {
    for (i, &f) in left.iter().enumerate() {
        let a = i + 1;
        // The quotient bounds b so a*b fits and indexes the supplied support.
        for (j, &g) in right[..left.len() / a].iter().enumerate() {
            let b = j + 1;
            add(a * b - 1, f.checked_mul(g)?)?;
        }
    }
    Ok(())
}
