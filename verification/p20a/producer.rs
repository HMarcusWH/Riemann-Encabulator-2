//! Build an exact rank skeleton from the D1 fraction-free transformed matrix.

use crate::bareiss::{self, Cells, Metrics, PivotStep, Rational};
use crate::checker::{check_rank_certificate, Certificate, Verdict};
use crate::determinant as folded;
use crate::fraction;
use crate::integer::Int;
use crate::matrix::{Failure, Matrix};
use crate::storage::Fixed;

fn clear_rows(matrix: Matrix<'_>) -> Result<(Vec<Vec<Int>>, Vec<Int>), Failure> {
    let mut cleared = Vec::with_capacity(matrix.rows());
    let mut scales = Vec::with_capacity(matrix.rows());
    for row in 0..matrix.rows() {
        let entries = matrix.row(row);
        let mut scale = Int::one();
        for value in entries {
            let gcd = scale.gcd(&value.denominator)?;
            scale = scale.div_exact(&gcd)?.mul(&value.denominator)?;
        }
        let values = entries
            .iter()
            .map(|value| value.numerator.mul(&scale.div_exact(&value.denominator)?))
            .collect::<Result<Vec<_>, _>>()?;
        cleared.push(values);
        scales.push(scale);
    }
    Ok((cleared, scales))
}

pub fn determinant(matrix: Matrix<'_>) -> Result<Rational, Failure> {
    if matrix.rows() != matrix.columns() {
        return Err(Failure::NotSquare);
    }
    let (cleared, scales) = clear_rows(matrix)?;
    let mut temp = vec![Int::zero(); matrix.entries().len()];
    let mut cells = Fixed::new(matrix.columns(), &mut temp);
    let result = bareiss::run_with(&cleared, &[], &mut Metrics::default(), &mut cells)
        .map_err(Failure::Elimination)?;
    let integer = result.determinant.ok_or(Failure::Invariant)?;
    Ok(folded::recover(&integer, &scales)?.0)
}

fn dependencies(
    cells: &impl Cells,
    columns: &[usize],
    width: usize,
) -> Result<Vec<Rational>, Failure> {
    let rank = columns.len();
    let free = width - rank;
    if rank == 0 || free == 0 {
        return Ok(Vec::new());
    }
    let count = rank.checked_mul(free).ok_or(Failure::SizeOverflow)?;
    let mut coefficients = vec![fraction::zero(); count];
    let pivot = cells.get(rank - 1, columns[rank - 1]);
    let common = if pivot.is_negative() {
        pivot.neg()
    } else {
        pivot
    };
    let mut scaled = vec![Int::zero(); rank];
    // The last pivot is the determinant of the selected ordered block after
    // clearing its rows. Cramer's rule makes each determinant-scaled result
    // integral. Back substitution uses the actual transformed pivot rows.
    let free_columns = (0..width).filter(|column| !columns.contains(column));
    for (index, free_column) in free_columns.enumerate() {
        for row in (0..rank).rev() {
            let mut numerator = common.mul(&cells.get(row, free_column))?;
            for (column, value) in columns.iter().zip(&scaled).skip(row + 1) {
                let term = cells.get(row, *column).mul(value)?;
                numerator = numerator.sub(&term)?;
            }
            scaled[row] = numerator.div_exact(&cells.get(row, columns[row]))?;
        }
        for (row, numerator) in scaled.iter().enumerate() {
            coefficients[row * free + index] = fraction::normalize(numerator.clone(), &common)?;
        }
    }
    Ok(coefficients)
}

fn construct(matrix: Matrix<'_>) -> Result<Certificate, Failure> {
    if matrix.rows() == 0 || matrix.columns() == 0 {
        return Ok(Certificate::default());
    }
    let (cleared, _) = clear_rows(matrix)?;
    let mut temp = vec![Int::zero(); matrix.entries().len()];
    let mut cells = Fixed::new(matrix.columns(), &mut temp);
    let mut rows: Vec<_> = (0..matrix.rows()).collect();
    let mut columns = Vec::with_capacity(matrix.rows().min(matrix.columns()));
    let mut observer = |step: PivotStep| {
        rows.swap(step.position, step.active_row);
        columns.push(step.column);
    };
    let rank = bareiss::rank_with(&cleared, &mut Metrics::default(), &mut cells, &mut observer)
        .map_err(Failure::Elimination)?;
    if rank != columns.len() {
        return Err(Failure::Invariant);
    }
    rows.truncate(rank);
    Ok(Certificate {
        rows,
        coefficients: dependencies(&cells, &columns, matrix.columns())?,
        columns,
    })
}

pub fn rank_with_certificate(matrix: Matrix<'_>) -> Result<Certificate, Failure> {
    let certificate = construct(matrix)?;
    let rank = certificate.rows.len();
    let required = rank.checked_mul(rank).ok_or(Failure::SizeOverflow)?;
    let mut scratch = vec![fraction::zero(); required];
    if check_rank_certificate(matrix, &certificate, &mut scratch)? != Verdict::Verified {
        return Err(Failure::Invariant);
    }
    Ok(certificate)
}
