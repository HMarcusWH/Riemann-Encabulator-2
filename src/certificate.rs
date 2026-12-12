//! Exact-data verification for strict positive definiteness of nonempty,
//! symmetric integer or rational matrices. No factorization or witness search.

use crate::{
    matrix::{Matrix, RationalMatrix},
    numeric,
    rational::Rational,
    Error,
};

/// The conclusion of a completed check. Inconclusive is not a refutation.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Verdict {
    Certified,
    Refuted,
    Inconclusive,
}

fn validate(a: Matrix<'_>) -> Result<(), Error> {
    if a.rows() != a.cols() {
        return Err(Error::DimensionMismatch);
    }
    if a.rows() == 0 || !a.is_symmetric() {
        return Err(Error::InvalidDomain);
    }
    Ok(())
}

/// Verify a supplied factor and positive integer shift:
/// ||A - tau I - R R^T||_F^2 < tau^2.
/// A passing check proves strict positivity of the exact input matrix.
/// A failed inequality is inconclusive; invalid data and overflow are errors.
/// The factor may have zero columns, representing the zero Gram matrix.
pub fn verify_positive_factor(a: Matrix<'_>, r: Matrix<'_>, tau: i64) -> Result<Verdict, Error> {
    validate(a)?;
    if a.rows() != r.rows() {
        return Err(Error::DimensionMismatch);
    }
    if tau <= 0 {
        return Err(Error::InvalidDomain);
    }
    let mut residual_sq = 0;
    for i in 0..a.rows() {
        let ri = r.row(i).ok_or(Error::DimensionMismatch)?;
        for j in i..a.cols() {
            let rj = r.row(j).ok_or(Error::DimensionMismatch)?;
            let aij = i128::from(a.get(i, j).ok_or(Error::DimensionMismatch)?);
            let shift = if i == j { i128::from(tau) } else { 0 };
            let residual = numeric::sub(numeric::sub(aij, shift)?, numeric::dot(ri, rj)?)?;
            let squared = numeric::square(residual)?;
            residual_sq = numeric::add(residual_sq, squared)?;
            if i != j {
                residual_sq = numeric::add(residual_sq, squared)?;
            }
        }
    }
    Ok(if residual_sq < numeric::square(i128::from(tau))? {
        Verdict::Certified
    } else {
        Verdict::Inconclusive
    })
}

/// Refute strict positive definiteness with a supplied nonzero vector x
/// satisfying x^T A x <= 0. A positive value is inconclusive.
pub fn verify_nonpositive_witness(a: Matrix<'_>, x: &[i64]) -> Result<Verdict, Error> {
    validate(a)?;
    if x.len() != a.cols() {
        return Err(Error::DimensionMismatch);
    }
    if x.iter().all(|&xi| xi == 0) {
        return Err(Error::InvalidDomain);
    }
    Ok(if a.quadratic(x)? <= 0 {
        Verdict::Refuted
    } else {
        Verdict::Inconclusive
    })
}

fn validate_rational(a: RationalMatrix<'_>) -> Result<(), Error> {
    if a.rows() != a.cols() {
        return Err(Error::DimensionMismatch);
    }
    if a.rows() == 0 || !a.is_symmetric() {
        return Err(Error::InvalidDomain);
    }
    Ok(())
}

/// Verify strict positive definiteness of a nonempty exact symmetric rational
/// matrix with a supplied rational factor and strictly positive shift.
///
/// The acceptance condition is `||A - tau I - R R^T||_F^2 < tau^2`.
/// A failed strict inequality is inconclusive. Invalid inputs and any
/// unrepresentable intermediate return an error, never a verdict. The factor
/// may have zero columns. Both matrices may be logical transposed views.
/// No factorization, allocation, or interval enclosure is performed.
///
/// Work is O(n^2 (m+1)) checked rational operations and O(1) auxiliary storage
/// for an n-by-n matrix and n-by-m factor.
pub fn verify_rational_positive_factor(
    a: RationalMatrix<'_>,
    r: RationalMatrix<'_>,
    tau: Rational,
) -> Result<Verdict, Error> {
    validate_rational(a)?;
    if a.rows() != r.rows() {
        return Err(Error::DimensionMismatch);
    }
    if tau <= Rational::ZERO {
        return Err(Error::InvalidDomain);
    }
    let mut residual_sq = Rational::ZERO;
    for i in 0..a.rows() {
        for j in 0..a.cols() {
            let mut gram = Rational::ZERO;
            for k in 0..r.cols() {
                let rik = r.get(i, k).ok_or(Error::DimensionMismatch)?;
                let rjk = r.get(j, k).ok_or(Error::DimensionMismatch)?;
                gram = gram.checked_add(rik.checked_mul(rjk)?)?;
            }
            let aij = a.get(i, j).ok_or(Error::DimensionMismatch)?;
            let shift = if i == j { tau } else { Rational::ZERO };
            let residual = aij.checked_sub(shift)?.checked_sub(gram)?;
            residual_sq = residual_sq.checked_add(residual.checked_mul(residual)?)?;
        }
    }
    Ok(if residual_sq < tau.checked_mul(tau)? {
        Verdict::Certified
    } else {
        Verdict::Inconclusive
    })
}

/// Refute strict positive definiteness of a nonempty exact symmetric rational
/// matrix using a supplied nonzero rational vector with `x^T A x <= 0`.
/// Zero energy at a nonzero vector does not refute positive semidefiniteness.
/// A positive quadratic value is inconclusive; invalid data and overflow are
/// errors. No search or allocation is performed.
/// Work is O(n^2) checked rational operations and O(1) auxiliary storage.
pub fn verify_rational_nonpositive_witness(
    a: RationalMatrix<'_>,
    x: &[Rational],
) -> Result<Verdict, Error> {
    validate_rational(a)?;
    if x.len() != a.cols() {
        return Err(Error::DimensionMismatch);
    }
    if x.iter().all(|&xi| xi == Rational::ZERO) {
        return Err(Error::InvalidDomain);
    }
    Ok(if a.quadratic(x)? <= Rational::ZERO {
        Verdict::Refuted
    } else {
        Verdict::Inconclusive
    })
}
