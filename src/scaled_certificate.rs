//! Exact shifted-factor checks for supplied wide rational matrices.

use crate::{
    certificate::Verdict,
    wide::{Rational128, Rational128Matrix, WideError},
};

/// Check `||A - tau I - R R^T||_F^2 < tau^2` in the original coordinates.
///
/// `A` must be nonempty and symmetric, `tau` must be positive, and `R` must
/// have the same row count as `A`. A zero-column factor is permitted.
/// The strict inequality gives [`Verdict::Certified`]. Equality and greater
/// residuals give [`Verdict::Inconclusive`]. An arithmetic failure gives an
/// error. Every residual entry is evaluated in row-major order with factor
/// columns in ascending order. Work is O(n² (m + 1)) checked operations and
/// auxiliary storage is constant for an n-by-m factor.
pub fn verify_wide_positive_factor(
    a: Rational128Matrix<'_>,
    r: Rational128Matrix<'_>,
    tau: Rational128,
) -> Result<Verdict, WideError> {
    validate(a, r, tau)?;
    evaluate(a, r, tau)
}

/// Verify integer-cleared data for a shifted-factor certificate.
///
/// Each supplied entry must satisfy `A' = d² A`, `R' = d R`, and
/// `tau' = d² tau` for the supplied positive integer `scale` (`d`). The
/// matrices `scaled_a` and `scaled_r` use wide views whose entries must be
/// integers. The check verifies every scaling relation, then evaluates the
/// original residual as in [`verify_wide_positive_factor`]. The two squared
/// sides scale by the same positive factor `d⁴`. No scaled squared norm is
/// materialized. The scale relation itself uses successive multiplications
/// by `d`, so a large or irrelevant `d²` need not fit a standalone scalar.
pub fn verify_scaled_wide_positive_factor(
    a: Rational128Matrix<'_>,
    r: Rational128Matrix<'_>,
    tau: Rational128,
    scale: i128,
    scaled_a: Rational128Matrix<'_>,
    scaled_r: Rational128Matrix<'_>,
    scaled_tau: i128,
) -> Result<Verdict, WideError> {
    validate(a, r, tau)?;
    if scale <= 0 || scaled_tau <= 0 {
        return Err(WideError::InvalidDomain);
    }
    if (scaled_a.rows(), scaled_a.cols()) != (a.rows(), a.cols())
        || (scaled_r.rows(), scaled_r.cols()) != (r.rows(), r.cols())
    {
        return Err(WideError::DimensionMismatch);
    }
    let scale = Rational128::from_i128(scale);
    check_scale(tau, Rational128::from_i128(scaled_tau), scale, true)?;
    for i in 0..a.rows() {
        for j in 0..a.cols() {
            check_scale(entry(a, i, j)?, entry(scaled_a, i, j)?, scale, true)?;
        }
        for k in 0..r.cols() {
            check_scale(entry(r, i, k)?, entry(scaled_r, i, k)?, scale, false)?;
        }
    }
    evaluate(a, r, tau)
}

fn entry(a: Rational128Matrix<'_>, i: usize, j: usize) -> Result<Rational128, WideError> {
    a.get(i, j).ok_or(WideError::DimensionMismatch)
}

fn validate(
    a: Rational128Matrix<'_>,
    r: Rational128Matrix<'_>,
    tau: Rational128,
) -> Result<(), WideError> {
    if a.rows() != a.cols() || a.rows() != r.rows() {
        return Err(WideError::DimensionMismatch);
    }
    if a.rows() == 0 || tau <= Rational128::ZERO || !a.is_symmetric() {
        return Err(WideError::InvalidDomain);
    }
    Ok(())
}

fn check_scale(
    original: Rational128,
    claimed: Rational128,
    scale: Rational128,
    twice: bool,
) -> Result<(), WideError> {
    if claimed.denominator() != 1 {
        return Err(WideError::InvalidScaling);
    }
    let expected = original.checked_mul(scale)?;
    let expected = if twice {
        expected.checked_mul(scale)?
    } else {
        expected
    };
    if expected != claimed {
        return Err(WideError::InvalidScaling);
    }
    Ok(())
}

fn evaluate(
    a: Rational128Matrix<'_>,
    r: Rational128Matrix<'_>,
    tau: Rational128,
) -> Result<Verdict, WideError> {
    let mut norm_squared = Rational128::ZERO;
    for i in 0..a.rows() {
        for j in 0..a.cols() {
            let mut residual = entry(a, i, j)?;
            if i == j {
                residual = residual.checked_sub(tau)?;
            }
            for k in 0..r.cols() {
                let product = entry(r, i, k)?.checked_mul(entry(r, j, k)?)?;
                residual = residual.checked_sub(product)?;
            }
            norm_squared = norm_squared.checked_add(residual.checked_mul(residual)?)?;
        }
    }
    let threshold = tau.checked_mul(tau)?;
    Ok(if norm_squared < threshold {
        Verdict::Certified
    } else {
        Verdict::Inconclusive
    })
}
