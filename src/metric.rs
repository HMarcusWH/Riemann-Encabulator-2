//! Physical Gram matrices, form compression and metric adjoints over exact rationals.

use core::fmt;

use crate::elimination::RankWorkspace;
use crate::inertia::{
    symmetric_congruence_into, CertifiedCongruence, CongruenceOutput, InertiaError, PivotBlock,
};
use crate::moment_space::{centered_len, check_beta, diagonal, MomentBasis, Q};
use crate::wide::{Rational128, Rational128Matrix, WideError};

fn extent(rows: usize, columns: usize) -> Result<usize, WideError> {
    rows.checked_mul(columns).ok_or(WideError::Overflow)
}

fn exact_length(out: &[Q], rows: usize, columns: usize) -> Result<(), WideError> {
    if out.len() != extent(rows, columns)? {
        return Err(WideError::DimensionMismatch);
    }
    Ok(())
}

fn entry(matrix: Rational128Matrix<'_>, row: usize, column: usize) -> Q {
    matrix.get(row, column).expect("validated matrix index")
}

fn free(basis: MomentBasis<'_>, column: usize) -> usize {
    basis.free_node(column).expect("validated basis index")
}

fn anchors(basis: MomentBasis<'_>, column: usize) -> [Q; 4] {
    basis
        .anchor_coefficients(column)
        .expect("validated basis index")
}

fn coordinate_weight(beta: Q, index: usize) -> Result<Q, WideError> {
    let scale = diagonal(beta, index)?;
    let norm_multiplicity = Q::from_i128(if index == 0 { 1 } else { 2 });
    scale.checked_mul(scale)?.checked_mul(norm_multiplicity)
}

fn anchor_weights(beta: Q) -> Result<[Q; 4], WideError> {
    Ok([
        coordinate_weight(beta, 1)?,
        coordinate_weight(beta, 2)?,
        coordinate_weight(beta, 3)?,
        coordinate_weight(beta, 4)?,
    ])
}

/// Form the complete row-major Gram `B^T B` of the physical basis `B = D S`.
/// The result has a positive free-coordinate diagonal and the four-anchor
/// correction. Requires positive `beta` and exactly `dimension²` output entries.
/// Validation precedes writes. Discard `out` on checked arithmetic error.
pub fn physical_gram_into(
    basis: MomentBasis<'_>,
    beta: Rational128,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let dimension = basis.dimension();
    exact_length(out, dimension, dimension)?;
    check_beta(beta)?;
    if dimension == 0 {
        return Ok(());
    }
    let weights = anchor_weights(beta)?;
    for i in 0..dimension {
        let left = anchors(basis, i);
        for j in i..dimension {
            let mut value = if i == j {
                coordinate_weight(beta, free(basis, i))?
            } else {
                Q::ZERO
            };
            let right = anchors(basis, j);
            for k in 0..4 {
                value =
                    value.checked_add(weights[k].checked_mul(left[k])?.checked_mul(right[k])?)?;
            }
            out[i * dimension + j] = value;
            out[j * dimension + i] = value;
        }
    }
    Ok(())
}

/// Apply the full physical Gram using the four-anchor correction in linear time.
/// Both slices must match the basis dimension. Validation precedes writes.
/// Discard `out` on arithmetic error.
pub fn physical_gram_apply_into(
    basis: MomentBasis<'_>,
    beta: Rational128,
    input: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let dimension = basis.dimension();
    if input.len() != dimension || out.len() != dimension {
        return Err(WideError::DimensionMismatch);
    }
    check_beta(beta)?;
    if dimension == 0 {
        return Ok(());
    }
    let mut projected = [Q::ZERO; 4];
    for (column, &value) in input.iter().enumerate() {
        let coefficients = anchors(basis, column);
        for (total, coefficient) in projected.iter_mut().zip(coefficients) {
            *total = total.checked_add(coefficient.checked_mul(value)?)?;
        }
    }
    for (component, weight) in projected.iter_mut().zip(anchor_weights(beta)?) {
        *component = component.checked_mul(weight)?;
    }
    for (column, (&input, output)) in input.iter().zip(out.iter_mut()).enumerate() {
        let mut value = coordinate_weight(beta, free(basis, column))?.checked_mul(input)?;
        for (coefficient, component) in anchors(basis, column).into_iter().zip(projected) {
            value = value.checked_add(coefficient.checked_mul(component)?)?;
        }
        *output = value;
    }
    Ok(())
}

/// Compress a symmetric supplied physical form as `B^T A B` in row-major order.
/// For each output entry, the contractions use at most ten supported entries
/// per column. Size, symmetry and chart validation precede writes. Discard
/// `out` on arithmetic error.
pub fn compress_form_into(
    basis: MomentBasis<'_>,
    beta: Rational128,
    physical: Rational128Matrix<'_>,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let dimension = basis.dimension();
    exact_length(out, dimension, dimension)?;
    check_beta(beta)?;
    if physical.rows() != basis.ambient_len() || physical.cols() != basis.ambient_len() {
        return Err(WideError::DimensionMismatch);
    }
    if !physical.is_symmetric() {
        return Err(WideError::InvalidDomain);
    }
    for i in 0..dimension {
        let left = basis.support(i, Some(beta))?;
        for j in i..dimension {
            let right = basis.support(j, Some(beta))?;
            let mut value = Q::ZERO;
            for &(row, a) in left.entries() {
                let mut row_value = Q::ZERO;
                for &(column, b) in right.entries() {
                    row_value =
                        row_value.checked_add(entry(physical, row, column).checked_mul(b)?)?;
                }
                value = value.checked_add(a.checked_mul(row_value)?)?;
            }
            out[i * dimension + j] = value;
            out[j * dimension + i] = value;
        }
    }
    Ok(())
}

/// Return valid lower and upper bounds on `||D y||²` given `||y||²`.
/// The multipliers are `beta²` and `(beta + cutoff²)²` respectively.
pub fn chart_norm_bounds(
    cutoff: usize,
    beta: Rational128,
    seed_norm_squared: Rational128,
) -> Result<(Rational128, Rational128), WideError> {
    centered_len(cutoff)?;
    check_beta(beta)?;
    if seed_norm_squared < Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    if seed_norm_squared == Q::ZERO {
        return Ok((Q::ZERO, Q::ZERO));
    }
    let upper = diagonal(beta, cutoff)?;
    Ok((
        seed_norm_squared.checked_mul(beta)?.checked_mul(beta)?,
        seed_norm_squared.checked_mul(upper)?.checked_mul(upper)?,
    ))
}

/// Transfer a nonnegative seed-unit allowance to physical units, dividing by `beta²`.
pub fn seed_to_physical_tolerance(
    beta: Rational128,
    tolerance: Rational128,
) -> Result<Rational128, WideError> {
    check_beta(beta)?;
    if tolerance < Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    tolerance.checked_div(beta)?.checked_div(beta)
}

/// Transfer a nonnegative physical allowance to seed units, multiplying by `(beta + cutoff²)²`.
pub fn physical_to_seed_tolerance(
    cutoff: usize,
    beta: Rational128,
    tolerance: Rational128,
) -> Result<Rational128, WideError> {
    centered_len(cutoff)?;
    check_beta(beta)?;
    if tolerance < Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    if tolerance == Q::ZERO {
        return Ok(Q::ZERO);
    }
    let scale = diagonal(beta, cutoff)?;
    tolerance.checked_mul(scale)?.checked_mul(scale)
}

/// Invalid input, unusable workspace, or an arithmetic or certificate error.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MetricError {
    /// A shape, chart premise, or checked arithmetic step failed.
    Arithmetic(WideError),
    /// Symmetric factorization or its certificate was rejected.
    Inertia(InertiaError),
    /// The supplied Gram matrix has a nonpositive direction.
    NotPositiveDefinite,
    /// The exact reconstructed adjoint equation did not match the output.
    AdjointVerification,
}

impl From<WideError> for MetricError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<InertiaError> for MetricError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl fmt::Display for MetricError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => error.fmt(out),
            Self::Inertia(error) => error.fmt(out),
            Self::NotPositiveDefinite => {
                out.write_str("the supplied metric must be positive definite")
            }
            Self::AdjointVerification => {
                out.write_str("the metric adjoint equation failed verification")
            }
        }
    }
}

impl core::error::Error for MetricError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Arithmetic(error) => Some(error),
            Self::Inertia(error) => Some(error),
            _ => None,
        }
    }
}

/// An original symmetric metric and its independently verified positive factors.
#[derive(Clone, Copy, Debug)]
pub struct PreparedMetric<'a> {
    original: Rational128Matrix<'a>,
    factors: CertifiedCongruence<'a>,
}

impl<'a> PreparedMetric<'a> {
    /// The original-coordinate Gram used to verify this factor.
    pub const fn original(self) -> Rational128Matrix<'a> {
        self.original
    }
}

/// Check a symmetric positive-definite metric using shared exact inertia.
/// The empty square is a valid metric on the zero-dimensional space.
/// Use `inertia::congruence_workspace_size` to size the factors and workspace.
/// On error after initial validation, discard the contents of the buffers.
pub fn prepare_metric<'a>(
    matrix: Rational128Matrix<'a>,
    factors: CongruenceOutput<'a>,
    scratch: RankWorkspace<'_>,
) -> Result<PreparedMetric<'a>, MetricError> {
    let checked = symmetric_congruence_into(matrix, factors, scratch)?;
    if checked.inertia().positive != matrix.rows() {
        return Err(MetricError::NotPositiveDefinite);
    }
    Ok(PreparedMetric {
        original: matrix,
        factors: checked,
    })
}

fn check_operator_shape(
    operator: Rational128Matrix<'_>,
    domain: PreparedMetric<'_>,
    codomain: PreparedMetric<'_>,
) -> Result<(), WideError> {
    if operator.rows() != codomain.original.rows() || operator.cols() != domain.original.rows() {
        return Err(WideError::DimensionMismatch);
    }
    Ok(())
}

fn rhs_entry(
    operator: Rational128Matrix<'_>,
    metric: Rational128Matrix<'_>,
    row: usize,
    column: usize,
) -> Result<Q, WideError> {
    let mut sum = Q::ZERO;
    for k in 0..operator.rows() {
        sum = sum.checked_add(entry(operator, k, row).checked_mul(entry(metric, k, column))?)?;
    }
    Ok(sum)
}

/// Check the exact defining equation `G_domain adjoint = T^T G_codomain`.
/// The operator is codomain-by-domain and the adjoint is domain-by-codomain.
pub fn check_metric_adjoint(
    operator: Rational128Matrix<'_>,
    domain: PreparedMetric<'_>,
    codomain: PreparedMetric<'_>,
    adjoint: Rational128Matrix<'_>,
) -> Result<bool, WideError> {
    check_operator_shape(operator, domain, codomain)?;
    let (n, m) = (operator.cols(), operator.rows());
    if adjoint.rows() != n || adjoint.cols() != m {
        return Err(WideError::DimensionMismatch);
    }
    for row in 0..n {
        for column in 0..m {
            let mut obtained = Q::ZERO;
            for k in 0..n {
                obtained = obtained.checked_add(
                    entry(domain.original, row, k).checked_mul(entry(adjoint, k, column))?,
                )?;
            }
            if obtained != rhs_entry(operator, codomain.original, row, column)? {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Compute the metric adjoint by solving with verified domain Gram factors.
/// `out` is row-major with shape `domain × codomain`. Scratch needs one entry
/// per domain dimension for nonempty operators. Shape checks precede writes. Discard both arrays on
/// a later error. The original matrix equation is verified before success.
pub fn metric_adjoint_into(
    operator: Rational128Matrix<'_>,
    domain: PreparedMetric<'_>,
    codomain: PreparedMetric<'_>,
    out: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<(), MetricError> {
    check_operator_shape(operator, domain, codomain)?;
    let (n, m) = (operator.cols(), operator.rows());
    exact_length(out, n, m)?;
    if n == 0 || m == 0 {
        return Ok(());
    }
    if scratch.len() < n {
        return Err(WideError::DimensionMismatch.into());
    }
    let factors = domain.factors.certificate();
    let work = &mut scratch[..n];
    for column in 0..m {
        solve_metric_factors(
            domain,
            |row| rhs_entry(operator, codomain.original, row, column),
            work,
        )?;
        for (&original, &value) in factors.permutation.iter().zip(work.iter()) {
            out[original * m + column] = value;
        }
    }
    let adjoint = Rational128Matrix::new(n, m, out)?;
    if !check_metric_adjoint(operator, domain, codomain, adjoint)? {
        return Err(MetricError::AdjointVerification);
    }
    Ok(())
}

fn solve_metric_factors(
    metric: PreparedMetric<'_>,
    rhs: impl Fn(usize) -> Result<Q, WideError>,
    work: &mut [Q],
) -> Result<(), MetricError> {
    let factors = metric.factors.certificate();
    let n = factors.permutation.len();
    for (i, &original) in factors.permutation.iter().enumerate() {
        let mut value = rhs(original)?;
        for (j, &solved) in work[..i].iter().enumerate() {
            value = value.checked_sub(factors.lower[i * n + j].checked_mul(solved)?)?;
        }
        work[i] = value;
    }
    for (value, factor) in work.iter_mut().zip(factors.pivots) {
        let PivotBlock::Scalar(diagonal) = *factor else {
            return Err(MetricError::NotPositiveDefinite);
        };
        *value = value.checked_div(diagonal)?;
    }
    for i in (0..n).rev() {
        let mut value = work[i];
        for (offset, &solved) in work[i + 1..].iter().enumerate() {
            let j = i + 1 + offset;
            value = value.checked_sub(factors.lower[j * n + i].checked_mul(solved)?)?;
        }
        work[i] = value;
    }
    Ok(())
}

pub(crate) fn solve_metric_vector(
    metric: PreparedMetric<'_>,
    rhs: &[Q],
    output: &mut [Q],
    scratch: &mut [Q],
) -> Result<bool, MetricError> {
    let n = metric.original.rows();
    if rhs.len() != n || output.len() != n || scratch.len() < n {
        return Err(WideError::DimensionMismatch.into());
    }
    let work = &mut scratch[..n];
    solve_metric_factors(metric, |row| Ok(rhs[row]), work)?;
    for (&original, &value) in metric
        .factors
        .certificate()
        .permutation
        .iter()
        .zip(work.iter())
    {
        output[original] = value;
    }
    Ok(check_metric_vector(metric, rhs, output)?)
}

pub(crate) fn check_metric_vector(
    metric: PreparedMetric<'_>,
    rhs: &[Q],
    candidate: &[Q],
) -> Result<bool, WideError> {
    let order = metric.original.rows();
    if rhs.len() != order || candidate.len() != order {
        return Err(WideError::DimensionMismatch);
    }
    for (row, &expected) in rhs.iter().enumerate() {
        let actual = candidate
            .iter()
            .enumerate()
            .try_fold(Q::ZERO, |sum, (column, &value)| {
                sum.checked_add(entry(metric.original, row, column).checked_mul(value)?)
            })?;
        if actual != expected {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Caller-owned buffers to check a whole-slice physical lower bound.
pub struct PhysicalBoundWorkspace<'a> {
    /// Exact `dimension²` entries for the full physical Gram.
    pub gram: &'a mut [Rational128],
    /// Exact `dimension²` entries for the compressed form, then the shifted form.
    pub shifted: &'a mut [Rational128],
    /// Factor certificate output for the shifted form.
    pub factors: CongruenceOutput<'a>,
    /// Shared exact rank and factorization scratch.
    pub inertia: RankWorkspace<'a>,
}

/// Check `u^T A u >= -tolerance ||u||²` on the entire physical slice.
/// Tolerance must be nonnegative and `beta` positive. The vacuous zero slice
/// is accepted. Successful evaluation uses the exact inertia of `B^T A B +
/// tolerance * B^T B`. Discard workspace contents on a late error.
pub fn physical_lower_bound_into(
    basis: MomentBasis<'_>,
    beta: Rational128,
    physical: Rational128Matrix<'_>,
    tolerance: Rational128,
    work: PhysicalBoundWorkspace<'_>,
) -> Result<bool, MetricError> {
    let n = basis.dimension();
    exact_length(work.gram, n, n)?;
    exact_length(work.shifted, n, n)?;
    if tolerance < Q::ZERO {
        return Err(WideError::InvalidDomain.into());
    }
    compress_form_into(basis, beta, physical, work.shifted)?;
    physical_gram_into(basis, beta, work.gram)?;
    for (value, &gram) in work.shifted.iter_mut().zip(work.gram.iter()) {
        *value = value.checked_add(tolerance.checked_mul(gram)?)?;
    }
    let shifted = Rational128Matrix::new(n, n, work.shifted)?;
    let inertia = symmetric_congruence_into(shifted, work.factors, work.inertia)?.inertia();
    Ok(inertia.negative == 0)
}
