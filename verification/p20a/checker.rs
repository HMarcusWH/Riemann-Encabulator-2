//! Rank checker in the original coordinates, independent of fraction-free elimination.

use crate::bareiss::Rational;
use crate::fraction;
use crate::matrix::{Failure, Matrix};

#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct Certificate {
    pub rows: Vec<usize>,
    pub columns: Vec<usize>,
    /// Row-major rank-by-free-column matrix. Free columns are in input order.
    pub coefficients: Vec<Rational>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Rejection {
    Rank,
    Indices,
    CoefficientShape,
    NoncanonicalCoefficient(usize),
    SingularMinor,
    ColumnSpan { row: usize, column: usize },
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Verdict {
    Verified,
    Rejected(Rejection),
}

fn valid_indices(indices: &[usize], bound: usize) -> bool {
    indices
        .iter()
        .enumerate()
        .all(|(index, &value)| value < bound && !indices[..index].contains(&value))
}

fn invertible_minor(minor: &mut [Rational], rank: usize) -> Result<bool, Failure> {
    for column in 0..rank {
        let Some(pivot) =
            (column..rank).find(|&row| !minor[row * rank + column].numerator.is_zero())
        else {
            return Ok(false);
        };
        for entry in column..rank {
            minor.swap(pivot * rank + entry, column * rank + entry);
        }
        for row in column + 1..rank {
            let left = row * rank + column;
            if minor[left].numerator.is_zero() {
                continue;
            }
            let multiplier = fraction::div(&minor[left], &minor[column * rank + column])?;
            for entry in column + 1..rank {
                let product = fraction::mul(&multiplier, &minor[column * rank + entry])?;
                let position = row * rank + entry;
                minor[position] = fraction::sub(&minor[position], &product)?;
            }
            minor[left] = fraction::zero();
        }
    }
    Ok(true)
}

/// Verify separately the lower-rank minor proof and upper-rank column-span proof.
/// A shape-valid rank `r` needs `r*r` caller-owned rational scratch entries.
pub fn check_rank_certificate(
    matrix: Matrix<'_>,
    certificate: &Certificate,
    scratch: &mut [Rational],
) -> Result<Verdict, Failure> {
    let rank = certificate.rows.len();
    if rank != certificate.columns.len() || rank > matrix.rows().min(matrix.columns()) {
        return Ok(Verdict::Rejected(Rejection::Rank));
    }
    if !valid_indices(&certificate.rows, matrix.rows())
        || !valid_indices(&certificate.columns, matrix.columns())
    {
        return Ok(Verdict::Rejected(Rejection::Indices));
    }
    let free = matrix.columns() - rank;
    if certificate.coefficients.len() != rank.checked_mul(free).ok_or(Failure::SizeOverflow)? {
        return Ok(Verdict::Rejected(Rejection::CoefficientShape));
    }
    for (index, coefficient) in certificate.coefficients.iter().enumerate() {
        if !fraction::is_canonical(coefficient)? {
            return Ok(Verdict::Rejected(Rejection::NoncanonicalCoefficient(index)));
        }
    }
    if rank == 0 {
        return Ok(
            match matrix
                .entries()
                .iter()
                .position(|value| !value.numerator.is_zero())
            {
                Some(index) => Verdict::Rejected(Rejection::ColumnSpan {
                    row: index / matrix.columns(),
                    column: index % matrix.columns(),
                }),
                None => Verdict::Verified,
            },
        );
    }
    let required = rank.checked_mul(rank).ok_or(Failure::SizeOverflow)?;
    let available = scratch.len();
    let minor = scratch
        .get_mut(..required)
        .ok_or(Failure::VerificationScratch {
            required,
            available,
        })?;
    for (i, &row) in certificate.rows.iter().enumerate() {
        for (j, &column) in certificate.columns.iter().enumerate() {
            minor[i * rank + j] = matrix.entry(row, column).clone();
        }
    }
    if !invertible_minor(minor, rank)? {
        return Ok(Verdict::Rejected(Rejection::SingularMinor));
    }
    if free == 0 {
        return Ok(Verdict::Verified);
    }

    for row in 0..matrix.rows() {
        let columns = (0..matrix.columns()).filter(|column| !certificate.columns.contains(column));
        for (j, column) in columns.enumerate() {
            let mut sum = fraction::zero();
            for (i, &selected) in certificate.columns.iter().enumerate() {
                let coefficient = &certificate.coefficients[i * free + j];
                let product = fraction::mul(matrix.entry(row, selected), coefficient)?;
                sum = fraction::add(&sum, &product)?;
            }
            if &sum != matrix.entry(row, column) {
                return Ok(Verdict::Rejected(Rejection::ColumnSpan { row, column }));
            }
        }
    }
    Ok(Verdict::Verified)
}
