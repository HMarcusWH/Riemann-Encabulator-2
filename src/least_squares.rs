//! Exact Gram optimum and whole-target innovation certificates.

use core::fmt;

use crate::{
    metric::{check_metric_vector, solve_metric_vector, MetricError, PreparedMetric},
    projection::dot,
    wide::{Rational128, WideError},
};

type Q = Rational128;

/// Failure to check the supplied Gram data or compute its finite optimum.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum GramFitError {
    /// A bounded scalar, dimension or workspace computation failed.
    Arithmetic(WideError),
    /// A solve through the verified Gram factor failed.
    Metric(MetricError),
    /// The full bordered or enlarged Gram has a negative direction.
    NotPositiveSemidefinite,
    /// The checked original Gram equations disagree with the output.
    ReconstructionMismatch,
}

impl From<WideError> for GramFitError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<MetricError> for GramFitError {
    fn from(error: MetricError) -> Self {
        Self::Metric(error)
    }
}

impl fmt::Display for GramFitError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => fmt::Display::fmt(error, out),
            Self::Metric(error) => fmt::Display::fmt(error, out),
            Self::NotPositiveSemidefinite => {
                out.write_str("full target Gram is not positive semidefinite")
            }
            Self::ReconstructionMismatch => out.write_str("original Gram solve equations disagree"),
        }
    }
}

impl core::error::Error for GramFitError {}

/// The supplied target column in the bordered Gram.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GramTarget<'a> {
    /// Cross-products against the old independent columns.
    pub pairings: &'a [Rational128],
    /// Claimed target squared norm.
    pub squared_norm: Rational128,
}

/// The supplied new column, including its pairing with the actual target.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GramColumn<'a> {
    /// Cross-products against the old independent columns.
    pub pairings: &'a [Rational128],
    /// Claimed squared norm of the new column.
    pub squared_norm: Rational128,
    /// Claimed inner product of the new column with the target.
    pub target_pairing: Rational128,
}

/// Verified scalar ledger for the entire enlarged Gram.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GramInnovation {
    /// Old optimum and determinant ratio for the old bordered target Gram.
    pub old_error: Rational128,
    /// Squared norm of the added column outside the old span.
    pub innovation_norm: Rational128,
    /// Pairing of the residual target with the residual added column.
    pub residual_pairing: Rational128,
    /// Exact improvement. A zero value is allowed even with independent columns.
    pub gain: Rational128,
    /// Squared optimum over the enlarged span.
    pub new_error: Rational128,
}

fn bordered_optimum(target: GramTarget<'_>, response: &[Q]) -> Result<Q, GramFitError> {
    let residual = target
        .squared_norm
        .checked_sub(dot(target.pairings, response)?)?;
    if residual < Q::ZERO {
        return Err(GramFitError::NotPositiveSemidefinite);
    }
    Ok(residual)
}

fn checked_response(
    gram: PreparedMetric<'_>,
    rhs: &[Q],
    response: &mut [Q],
    scratch: &mut [Q],
) -> Result<(), GramFitError> {
    if !solve_metric_vector(gram, rhs, response, scratch)? {
        return Err(GramFitError::ReconstructionMismatch);
    }
    Ok(())
}

/// Solve the verified positive-definite old Gram against the target.
///
/// Verifies `H a = b` and accepts the full bordered target Gram only when
/// `q - bᵀa >= 0`. The returned square residual is also `det(bordered)/det(H)`.
/// The order-zero Gram is valid. Provide one scratch entry per Gram row.
/// Discard the response and scratch on late failure.
pub fn gram_least_squares_into(
    gram: PreparedMetric<'_>,
    target: GramTarget<'_>,
    response: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<Rational128, GramFitError> {
    checked_response(gram, target.pairings, response, scratch)?;
    bordered_optimum(target, response)
}

/// Check a supplied response and its nonnegative squared residual.
///
/// This verifies the actual original Gram equation and the bordered PSD
/// condition directly, independently of any solve.
pub fn check_gram_least_squares(
    gram: PreparedMetric<'_>,
    target: GramTarget<'_>,
    response: &[Rational128],
    squared_error: Rational128,
) -> Result<bool, GramFitError> {
    if !check_metric_vector(gram, target.pairings, response)? {
        return Ok(false);
    }
    Ok(bordered_optimum(target, response)? == squared_error)
}

fn innovation(
    target: GramTarget<'_>,
    column: GramColumn<'_>,
    target_response: &[Q],
    column_response: &[Q],
) -> Result<GramInnovation, GramFitError> {
    let old_error = bordered_optimum(target, target_response)?;
    let innovation_norm = column
        .squared_norm
        .checked_sub(dot(column.pairings, column_response)?)?;
    let residual_pairing = column
        .target_pairing
        .checked_sub(dot(column.pairings, target_response)?)?;
    if innovation_norm < Q::ZERO || (innovation_norm == Q::ZERO && residual_pairing != Q::ZERO) {
        return Err(GramFitError::NotPositiveSemidefinite);
    }
    let gain = if residual_pairing == Q::ZERO {
        Q::ZERO
    } else {
        residual_pairing
            .checked_div(innovation_norm)?
            .checked_mul(residual_pairing)?
    };
    if gain > old_error {
        return Err(GramFitError::NotPositiveSemidefinite);
    }
    Ok(GramInnovation {
        old_error,
        innovation_norm,
        residual_pairing,
        gain,
        new_error: old_error.checked_sub(gain)?,
    })
}

/// Solve both required Gram systems and verify the whole enlarged target Gram.
///
/// Scratch has one entry per Gram row and each response has one. With
/// residual column norm `s` and pairing `r`, verifies the full Schur block
/// `[[s,r],[r,old_error]]`. A dependent added column with `s=r=0` gives zero
/// gain. A positive `s` with `r=0` also gives zero gain. Discard both responses
/// and scratch on late error.
pub fn gram_innovation_into(
    gram: PreparedMetric<'_>,
    target: GramTarget<'_>,
    column: GramColumn<'_>,
    target_response: &mut [Rational128],
    column_response: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<GramInnovation, GramFitError> {
    let n = gram.original().rows();
    if [
        target.pairings.len(),
        column.pairings.len(),
        target_response.len(),
        column_response.len(),
    ] != [n; 4]
        || scratch.len() < n
    {
        return Err(WideError::DimensionMismatch.into());
    }
    checked_response(gram, target.pairings, target_response, scratch)?;
    checked_response(gram, column.pairings, column_response, scratch)?;
    innovation(target, column, target_response, column_response)
}

/// Recompute the whole enlarged Gram test from two supplied solved responses.
/// A mismatched response or claimed scalar ledger returns `Ok(false)`. An
/// invalid whole Gram or arithmetic capacity failure returns an error.
pub fn check_gram_innovation(
    gram: PreparedMetric<'_>,
    target: GramTarget<'_>,
    column: GramColumn<'_>,
    target_response: &[Rational128],
    column_response: &[Rational128],
    claimed: GramInnovation,
) -> Result<bool, GramFitError> {
    if !check_metric_vector(gram, target.pairings, target_response)?
        || !check_metric_vector(gram, column.pairings, column_response)?
    {
        return Ok(false);
    }
    Ok(innovation(target, column, target_response, column_response)? == claimed)
}
