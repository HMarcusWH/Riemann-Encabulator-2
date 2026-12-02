//! Verified metric projections and exact least squares for a supplied design.

use core::fmt;

use crate::{
    elimination::{check_rank_certificate, EliminationError, RankCertificate, RankVerdict},
    metric::PreparedMetric,
    solve::{factor, solve_factored},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Failure to complete a metric projection.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ProjectionError {
    /// A bounded scalar, dimension or workspace operation failed.
    Arithmetic(WideError),
    /// The shared rank checker encountered a computation failure.
    Rank(EliminationError),
    /// The claimed complete independent column basis was rejected.
    InvalidRankCertificate,
    /// A checked reconstruction of the projected result failed.
    ReconstructionMismatch,
}

impl From<WideError> for ProjectionError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for ProjectionError {
    fn from(error: EliminationError) -> Self {
        Self::Rank(error)
    }
}

impl fmt::Display for ProjectionError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => fmt::Display::fmt(error, out),
            Self::Rank(error) => fmt::Display::fmt(error, out),
            Self::InvalidRankCertificate => {
                out.write_str("projection column basis rank certificate rejected")
            }
            Self::ReconstructionMismatch => {
                out.write_str("projection failed original-coordinate reconstruction")
            }
        }
    }
}

impl core::error::Error for ProjectionError {}

/// Caller-owned scratch lengths for one preparation and repeated applications.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ProjectionWorkspaceSize {
    /// Square Gram factor in the verified independent coordinates.
    pub gram: usize,
    /// Pivot permutation retained with that factor.
    pub permutation: usize,
    /// One physical vector for preparing the factor.
    pub prepare: usize,
    /// One physical vector and two reduced-coordinate vectors for an application.
    pub apply: usize,
}

/// A prepared projection of one actual design with one verified physical metric.
/// The application borrows the design, independent indices, metric and reusable
/// Gram factor. It borrows no preparation-only working vector.
pub struct PreparedProjection<'a> {
    design: Rational128Matrix<'a>,
    metric: PreparedMetric<'a>,
    columns: &'a [usize],
    lu: &'a [Rational128],
    row_order: &'a [usize],
}

impl PreparedProjection<'_> {
    /// Return the verified dimension of the projection's range.
    pub const fn rank(&self) -> usize {
        self.columns.len()
    }
}

/// Compute checked buffer lengths for the data row count and verified rank.
pub fn projection_workspace_size(
    rows: usize,
    rank: usize,
) -> Result<ProjectionWorkspaceSize, WideError> {
    if rank > rows {
        return Err(WideError::DimensionMismatch);
    }
    let gram = rank.checked_mul(rank).ok_or(WideError::Overflow)?;
    let apply = rank
        .checked_mul(2)
        .and_then(|length| length.checked_add(rows))
        .ok_or(WideError::Overflow)?;
    Ok(ProjectionWorkspaceSize {
        gram,
        permutation: rank,
        prepare: rows,
        apply,
    })
}

fn cell(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Q {
    matrix.get(row, col).expect("validated matrix coordinates")
}

pub(crate) fn dot(left: &[Q], right: &[Q]) -> Result<Q, WideError> {
    left.iter()
        .zip(right)
        .try_fold(Q::ZERO, |sum, (&a, &b)| sum.checked_add(a.checked_mul(b)?))
}

fn metric_apply(
    metric: Rational128Matrix<'_>,
    vector: &[Q],
    output: &mut [Q],
) -> Result<(), WideError> {
    for (row, slot) in output.iter_mut().enumerate() {
        *slot = vector
            .iter()
            .enumerate()
            .try_fold(Q::ZERO, |sum, (col, &value)| {
                sum.checked_add(cell(metric, row, col).checked_mul(value)?)
            })?;
    }
    Ok(())
}

fn column_product(
    design: Rational128Matrix<'_>,
    column: usize,
    vector: &[Q],
) -> Result<Q, WideError> {
    vector
        .iter()
        .enumerate()
        .try_fold(Q::ZERO, |sum, (row, &value)| {
            sum.checked_add(cell(design, row, column).checked_mul(value)?)
        })
}

fn check_metric_shape(
    design: Rational128Matrix<'_>,
    metric: PreparedMetric<'_>,
) -> Result<(), WideError> {
    if design.rows() != metric.original().rows() {
        return Err(WideError::DimensionMismatch);
    }
    Ok(())
}

/// Verify the rank certificate, compress to independent columns and factor `Cᵀ G C`.
/// `rank` must certify the actual complete design, including dependent columns.
/// `work` uses one entry per physical row and can be reused immediately. The
/// output only borrows data and the two retained factor areas. On error after
/// rank verification starts, discard factor and workspace contents.
pub fn prepare_projection<'a>(
    design: Rational128Matrix<'a>,
    metric: PreparedMetric<'a>,
    rank: RankCertificate<'a>,
    gram: &'a mut [Rational128],
    permutation: &'a mut [usize],
    work: &mut [Rational128],
) -> Result<PreparedProjection<'a>, ProjectionError> {
    check_metric_shape(design, metric)?;
    if rank.rank() > design.rows().min(design.cols()) {
        return Err(ProjectionError::InvalidRankCertificate);
    }
    let size = projection_workspace_size(design.rows(), rank.rank())?;
    if gram.len() < size.gram || permutation.len() < size.permutation || work.len() < size.prepare {
        return Err(WideError::DimensionMismatch.into());
    }
    let gram = &mut gram[..size.gram];
    let permutation = &mut permutation[..size.permutation];
    let work = &mut work[..size.prepare];
    if check_rank_certificate(design, rank, gram)? != RankVerdict::Verified {
        return Err(ProjectionError::InvalidRankCertificate);
    }
    let columns = rank.column_indices;
    let n = columns.len();
    let physical = metric.original();
    for (j, &right) in columns.iter().enumerate() {
        for (row, slot) in work.iter_mut().enumerate() {
            *slot = (0..physical.cols()).try_fold(Q::ZERO, |sum, col| {
                sum.checked_add(cell(physical, row, col).checked_mul(cell(design, col, right))?)
            })?;
        }
        for (i, &left) in columns[..=j].iter().enumerate() {
            let value = column_product(design, left, work)?;
            gram[i * n + j] = value;
            gram[j * n + i] = value;
        }
    }
    if !factor(gram, permutation)? {
        return Err(ProjectionError::ReconstructionMismatch);
    }
    Ok(PreparedProjection {
        design,
        metric,
        columns,
        lu: gram,
        row_order: permutation,
    })
}

fn coefficients_and_residual(
    projection: &PreparedProjection<'_>,
    target: &[Q],
    residual: &mut [Q],
    scratch: &mut [Q],
) -> Result<(), ProjectionError> {
    let rows = projection.design.rows();
    let rank = projection.rank();
    let size = projection_workspace_size(rows, rank)?;
    if target.len() != rows || residual.len() != rows || scratch.len() < size.apply {
        return Err(WideError::DimensionMismatch.into());
    }
    // The reduced solution comes first so the caller can reuse it directly.
    let (reduced, rest) = scratch[..size.apply].split_at_mut(rank);
    let (rhs, weighted) = rest.split_at_mut(rank);
    metric_apply(projection.metric.original(), target, weighted)?;
    for (entry, &column) in rhs.iter_mut().zip(projection.columns) {
        *entry = column_product(projection.design, column, weighted)?;
    }
    solve_factored(projection.lu, projection.row_order, |row| rhs[row], reduced)?;
    for (row, (slot, &value)) in residual.iter_mut().zip(target).enumerate() {
        let fit = projection
            .columns
            .iter()
            .zip(reduced.iter())
            .try_fold(Q::ZERO, |sum, (&col, &x)| {
                sum.checked_add(cell(projection.design, row, col).checked_mul(x)?)
            })?;
        *slot = value.checked_sub(fit)?;
    }
    metric_apply(projection.metric.original(), residual, weighted)?;
    for col in 0..projection.design.cols() {
        if column_product(projection.design, col, weighted)? != Q::ZERO {
            return Err(ProjectionError::ReconstructionMismatch);
        }
    }
    Ok(())
}

/// Apply the verified metric projector without materializing its dense matrix.
/// Output has one entry per row. Uses the `apply` workspace length, except
/// for a verified zero range which has no workspace cost. The
/// projection has an orthogonal residual against every original design
/// column. Discard output and scratch on late arithmetic failure.
pub fn project_into(
    projection: &PreparedProjection<'_>,
    target: &[Rational128],
    output: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<(), ProjectionError> {
    if projection.rank() == 0 {
        if target.len() != projection.design.rows() || output.len() != target.len() {
            return Err(WideError::DimensionMismatch.into());
        }
        output.fill(Q::ZERO);
        return Ok(());
    }
    coefficients_and_residual(projection, target, output, scratch)?;
    for (value, &input) in output.iter_mut().zip(target) {
        *value = input.checked_sub(*value)?;
    }
    Ok(())
}

/// Return one exact least-squares coefficient vector, residual and squared norm.
/// Free coefficients are deterministically zero. In a rank-deficient design
/// another coefficient vector can represent the same unique projected point.
/// The residual is checked in original coordinates against every design column.
/// Discard both outputs and scratch on a late error.
pub fn least_squares_into(
    projection: &PreparedProjection<'_>,
    target: &[Rational128],
    coefficients: &mut [Rational128],
    residual: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<Rational128, ProjectionError> {
    if coefficients.len() != projection.design.cols() {
        return Err(WideError::DimensionMismatch.into());
    }
    coefficients_and_residual(projection, target, residual, scratch)?;
    let start = 2 * projection.rank();
    let squared_norm = dot(residual, &scratch[start..start + residual.len()])?;
    if squared_norm < Q::ZERO {
        return Err(ProjectionError::ReconstructionMismatch);
    }
    coefficients.fill(Q::ZERO);
    for (&column, &value) in projection.columns.iter().zip(scratch.iter()) {
        coefficients[column] = value;
    }
    Ok(squared_norm)
}

/// Independently check the actual residual, full normal equation, and squared norm.
/// Uses one scratch entry per data row. Does not require a prepared projection or
/// a rank claim. Stationarity in the verified metric proves least-squares optimality.
pub fn check_least_squares(
    design: Rational128Matrix<'_>,
    metric: PreparedMetric<'_>,
    target: &[Rational128],
    coefficients: &[Rational128],
    residual: &[Rational128],
    squared_norm: Rational128,
    scratch: &mut [Rational128],
) -> Result<bool, WideError> {
    check_metric_shape(design, metric)?;
    if target.len() != design.rows()
        || residual.len() != design.rows()
        || coefficients.len() != design.cols()
        || scratch.len() < design.rows()
    {
        return Err(WideError::DimensionMismatch);
    }
    for (row, (&input, &claimed)) in target.iter().zip(residual).enumerate() {
        let fitted = coefficients
            .iter()
            .enumerate()
            .try_fold(Q::ZERO, |sum, (col, &a)| {
                sum.checked_add(cell(design, row, col).checked_mul(a)?)
            })?;
        if input.checked_sub(fitted)? != claimed {
            return Ok(false);
        }
    }
    let weighted = &mut scratch[..design.rows()];
    metric_apply(metric.original(), residual, weighted)?;
    for col in 0..design.cols() {
        if column_product(design, col, weighted)? != Q::ZERO {
            return Ok(false);
        }
    }
    Ok(squared_norm >= Q::ZERO && dot(residual, weighted)? == squared_norm)
}
