//! Normalized finite Schur coefficients and the ordinary stationary cubic formula.
//!
//! For `H(t) = 2 + t`, `b(t) = t` and `a(t) = 0`, the normalized
//! third-order coefficient is `1/4` and its ordinary cubic expression is
//! `3/2`.
//!
//! ```
//! use riemann_encabulator::{
//!     schur_jets::{cubic_schur_response, SchurSeriesWorkspace},
//!     wide::{Rational128, Rational128Matrix},
//! };
//!
//! let constant = [Rational128::from_i128(2)];
//! let linear = [Rational128::ONE];
//! let h0 = Rational128Matrix::new(1, 1, &constant).unwrap();
//! let h1 = Rational128Matrix::new(1, 1, &linear).unwrap();
//! let mut factor = [Rational128::ZERO];
//! let mut permutation = [0];
//! let mut response = [Rational128::ZERO];
//! let cubic = cubic_schur_response(
//!     h0, h1, &[Rational128::ZERO], &[Rational128::ONE],
//!     &[Rational128::ZERO], Rational128::ZERO,
//!     SchurSeriesWorkspace {
//!         factor: &mut factor, permutation: &mut permutation, vector: &mut response,
//!     },
//! ).unwrap();
//! assert_eq!(cubic, Rational128::new(3, 2).unwrap());
//! ```

use core::fmt;

use crate::{
    solve::{factor, solve_factored},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Failure to produce or verify finite Schur data.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SchurSeriesError {
    /// A coefficient block, output, or scratch slice has the wrong shape.
    DimensionMismatch,
    /// The constant coefficient is missing.
    MissingConstant,
    /// The constant matrix is not symmetric.
    NonsymmetricConstant,
    /// A zero pivot column proves the constant matrix is singular.
    SingularConstant,
    /// The stationary cubic formula requires zero initial coupling.
    NonzeroInitialCoupling,
    /// A required checked scalar or size operation did not succeed.
    Arithmetic(WideError),
    /// A constructed response failed its separate original-equation check.
    ReconstructionMismatch,
}

impl fmt::Display for SchurSeriesError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => {
                out.write_str("Schur series dimension or workspace mismatch")
            }
            Self::MissingConstant => out.write_str("missing Schur series constant coefficient"),
            Self::NonsymmetricConstant => out.write_str("Schur constant matrix is not symmetric"),
            Self::SingularConstant => out.write_str("Schur constant matrix is singular"),
            Self::NonzeroInitialCoupling => {
                out.write_str("stationary cubic requires zero initial coupling")
            }
            Self::Arithmetic(error) => fmt::Display::fmt(error, out),
            Self::ReconstructionMismatch => out.write_str("Schur response reconstruction mismatch"),
        }
    }
}

impl core::error::Error for SchurSeriesError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Arithmetic(error) => Some(error),
            _ => None,
        }
    }
}

impl From<WideError> for SchurSeriesError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// Coefficients of `H(t)`, `b(t)` and `a(t)`, in increasing powers of `t`.
#[derive(Clone, Copy, Debug)]
pub struct SchurSeries<'a> {
    /// Nonempty sequence of equally sized square matrices. `H_0` must be symmetric and invertible.
    pub matrices: &'a [Rational128Matrix<'a>],
    /// Flat coefficient-major storage, with one full vector for each matrix.
    pub couplings: &'a [Rational128],
    /// One scalar coefficient for each matrix.
    pub scalars: &'a [Rational128],
}

/// Minimum workspace sizes for a constant matrix of the given order.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SchurSeriesWorkspaceSize {
    /// Rational entries used for the row-pivoted LU factor.
    pub factor: usize,
    /// Row-permutation indices.
    pub permutation: usize,
    /// Rational entries in a single working vector.
    pub vector: usize,
}

/// Caller-owned scratch for one factor and one working vector.
pub struct SchurSeriesWorkspace<'a> {
    /// A mutable row-major square rational buffer.
    pub factor: &'a mut [Rational128],
    /// One index for each matrix row.
    pub permutation: &'a mut [usize],
    /// One rational for each matrix row.
    pub vector: &'a mut [Rational128],
}

/// Compute checked workspace lengths from the constant matrix order.
pub fn schur_series_workspace_size(
    order: usize,
) -> Result<SchurSeriesWorkspaceSize, SchurSeriesError> {
    Ok(SchurSeriesWorkspaceSize {
        factor: order.checked_mul(order).ok_or(WideError::Overflow)?,
        permutation: order,
        vector: order,
    })
}

fn order_for(
    series: SchurSeries<'_>,
    responses: usize,
    values: usize,
) -> Result<usize, SchurSeriesError> {
    let h0 = series
        .matrices
        .first()
        .ok_or(SchurSeriesError::MissingConstant)?;
    let order = h0.rows();
    let count = series.matrices.len();
    let vector_entries = count.checked_mul(order).ok_or(WideError::Overflow)?;
    if series.couplings.len() != vector_entries
        || series.scalars.len() != count
        || responses != vector_entries
        || values != count
        || series
            .matrices
            .iter()
            .any(|h| (h.rows(), h.cols()) != (order, order))
    {
        return Err(SchurSeriesError::DimensionMismatch);
    }
    Ok(order)
}

fn prepare(
    h0: Rational128Matrix<'_>,
    lu: &mut [Q],
    permutation: &mut [usize],
) -> Result<(), SchurSeriesError> {
    if !h0.is_symmetric() {
        return Err(SchurSeriesError::NonsymmetricConstant);
    }
    let n = h0.rows();
    for (index, slot) in lu.iter_mut().enumerate() {
        *slot = h0
            .get(index / n, index % n)
            .expect("validated square matrix");
    }
    if !factor(lu, permutation)? {
        return Err(SchurSeriesError::SingularConstant);
    }
    Ok(())
}

fn block(values: &[Q], coefficient: usize, order: usize) -> &[Q] {
    &values[coefficient * order..(coefficient + 1) * order]
}

fn row_product(matrix: Rational128Matrix<'_>, row: usize, vector: &[Q]) -> Result<Q, WideError> {
    vector
        .iter()
        .enumerate()
        .try_fold(Q::ZERO, |acc, (column, &x)| {
            let entry = matrix
                .get(row, column)
                .expect("validated matrix and vector shape");
            acc.checked_add(entry.checked_mul(x)?)
        })
}

fn dot(left: &[Q], right: &[Q]) -> Result<Q, WideError> {
    left.iter()
        .zip(right)
        .try_fold(Q::ZERO, |acc, (&x, &y)| acc.checked_add(x.checked_mul(y)?))
}

fn check_coefficients(
    series: SchurSeries<'_>,
    responses: &[Q],
    values: &[Q],
    order: usize,
) -> Result<bool, SchurSeriesError> {
    for (degree, &value) in values.iter().enumerate() {
        for (row, &expected) in block(series.couplings, degree, order).iter().enumerate() {
            let mut coefficient = Q::ZERO;
            for (i, &matrix) in series.matrices[..=degree].iter().enumerate() {
                coefficient = coefficient.checked_add(row_product(
                    matrix,
                    row,
                    block(responses, degree - i, order),
                )?)?;
            }
            if coefficient != expected {
                return Ok(false);
            }
        }
        let mut coefficient = value;
        for i in 0..=degree {
            coefficient = coefficient.checked_add(dot(
                block(series.couplings, i, order),
                block(responses, degree - i, order),
            )?)?;
        }
        if coefficient != series.scalars[degree] {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Construct the normalized response and scalar Schur coefficients through the supplied order.
///
/// Reuses one factor of `H_0` for every independently reconstructed coefficient
/// equation. Both flat input couplings and output responses store one contiguous
/// vector per degree. Shape and singularity checks precede output writes. If a
/// later arithmetic or reconstruction check fails, discard both outputs.
/// Higher `H_k` have the same square shape as `H_0` and may be nonsymmetric.
/// The order-zero matrix is permitted and yields scalar coefficients `a_k`.
pub fn schur_series_into(
    series: SchurSeries<'_>,
    responses: &mut [Rational128],
    values: &mut [Rational128],
    workspace: SchurSeriesWorkspace<'_>,
) -> Result<(), SchurSeriesError> {
    let order = order_for(series, responses.len(), values.len())?;
    let size = schur_series_workspace_size(order)?;
    if workspace.factor.len() < size.factor
        || workspace.permutation.len() < size.permutation
        || workspace.vector.len() < size.vector
    {
        return Err(SchurSeriesError::DimensionMismatch);
    }
    let lu = &mut workspace.factor[..size.factor];
    let permutation = &mut workspace.permutation[..size.permutation];
    let rhs = &mut workspace.vector[..size.vector];
    prepare(series.matrices[0], lu, permutation)?;
    for (degree, output) in values.iter_mut().enumerate() {
        let (previous, remaining) = responses.split_at_mut(degree * order);
        let current = &mut remaining[..order];
        for (row, slot) in rhs.iter_mut().enumerate() {
            let mut value = block(series.couplings, degree, order)[row];
            for (i, &matrix) in series.matrices[..=degree].iter().enumerate().skip(1) {
                value = value.checked_sub(row_product(
                    matrix,
                    row,
                    block(previous, degree - i, order),
                )?)?;
            }
            *slot = value;
        }
        solve_factored(lu, permutation, |row| rhs[row], current)?;
        let mut value = series.scalars[degree];
        for i in 0..=degree {
            let response = if i == 0 {
                &*current
            } else {
                block(previous, degree - i, order)
            };
            value = value.checked_sub(dot(block(series.couplings, i, order), response)?)?;
        }
        *output = value;
    }
    if !check_coefficients(series, responses, values, order)? {
        return Err(SchurSeriesError::ReconstructionMismatch);
    }
    Ok(())
}

/// Verify supplied normalized response and scalar coefficients in original coordinates.
///
/// First proves invertibility by factoring `H_0`; then verifies the full
/// two convolution identities through the stated degree without solving
/// for the supplied responses. Returns `Ok(false)` for a wrong coefficient.
/// Uses square rational and row-permutation scratch, and leaves supplied
/// coefficients untouched.
pub fn check_schur_series(
    series: SchurSeries<'_>,
    responses: &[Rational128],
    values: &[Rational128],
    factor_scratch: &mut [Rational128],
    permutation_scratch: &mut [usize],
) -> Result<bool, SchurSeriesError> {
    let order = order_for(series, responses.len(), values.len())?;
    let size = schur_series_workspace_size(order)?;
    if factor_scratch.len() < size.factor || permutation_scratch.len() < size.permutation {
        return Err(SchurSeriesError::DimensionMismatch);
    }
    prepare(
        series.matrices[0],
        &mut factor_scratch[..size.factor],
        &mut permutation_scratch[..size.permutation],
    )?;
    check_coefficients(series, responses, values, order)
}

/// Evaluate the separate ordinary cubic expression at zero initial coupling.
///
/// With `H_0 r = b_1`, the result is `a_3 - 6 r^T b_2 + 6 r^T H_1 r`.
/// Here `b_1`, `b_2`, `H_1` and `a_3` are ordinary supplied derivatives.
/// For normalized coefficients, pass twice the second coupling coefficient and
/// six times the third scalar coefficient. This function checks `H_0 r = b_1`
/// and evaluates a finite algebraic expression without differentiability claims.
pub fn cubic_schur_response(
    h0: Rational128Matrix<'_>,
    h1: Rational128Matrix<'_>,
    b0: &[Rational128],
    b1: &[Rational128],
    b2: &[Rational128],
    a3: Rational128,
    workspace: SchurSeriesWorkspace<'_>,
) -> Result<Rational128, SchurSeriesError> {
    let order = h0.rows();
    let size = schur_series_workspace_size(order)?;
    if h0.cols() != order
        || (h1.rows(), h1.cols()) != (order, order)
        || [b0.len(), b1.len(), b2.len()] != [order; 3]
        || workspace.factor.len() < size.factor
        || workspace.permutation.len() < size.permutation
        || workspace.vector.len() < size.vector
    {
        return Err(SchurSeriesError::DimensionMismatch);
    }
    if b0.iter().any(|&value| value != Q::ZERO) {
        return Err(SchurSeriesError::NonzeroInitialCoupling);
    }
    let lu = &mut workspace.factor[..size.factor];
    let permutation = &mut workspace.permutation[..size.permutation];
    let response = &mut workspace.vector[..size.vector];
    prepare(h0, lu, permutation)?;
    solve_factored(lu, permutation, |row| b1[row], response)?;
    for (row, &expected) in b1.iter().enumerate() {
        if row_product(h0, row, response)? != expected {
            return Err(SchurSeriesError::ReconstructionMismatch);
        }
    }
    let six = Q::from_i128(6);
    let mixed = dot(response, b2)?;
    let quadratic = h1.quadratic(response)?;
    Ok(a3
        .checked_sub(six.checked_mul(mixed)?)?
        .checked_add(six.checked_mul(quadratic)?)?)
}
