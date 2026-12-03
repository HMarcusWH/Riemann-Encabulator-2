//! Exact Gram, metric residual, and spectral certificates.

use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{CongruenceCertificate, InertiaError},
    residual_bounds::DataErrorBounds,
};

use crate::{
    inertia::check_hermitian_inertia, matrix::ComplexMatrix, GaussianRational as G,
    HermitianMatrix, Rational128 as Q, Rational128Matrix, WideError,
};

fn real(value: Q) -> G {
    G::new(value, Q::ZERO)
}

fn square(value: Q) -> Result<Q, WideError> {
    value.checked_mul(value)
}

fn inner(left: &[G], right: &[G]) -> Result<G, WideError> {
    if left.len() != right.len() {
        return Err(WideError::DimensionMismatch);
    }
    left.iter().zip(right).try_fold(G::ZERO, |sum, (&a, &b)| {
        sum.checked_add(a.checked_conj()?.checked_mul(b)?)
    })
}

fn norm_squared(vector: &[G]) -> Result<Q, WideError> {
    vector.iter().try_fold(Q::ZERO, |sum, value| {
        sum.checked_add(value.checked_norm_squared()?)
    })
}

fn exact_real(value: G) -> Result<Q, WideError> {
    if value.imaginary() != Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    Ok(value.real())
}

fn column_pairing(matrix: ComplexMatrix<'_>, column: usize, vector: &[G]) -> Result<G, WideError> {
    vector
        .iter()
        .enumerate()
        .try_fold(G::ZERO, |sum, (row, &v)| {
            sum.checked_add(matrix.entry(row, column).checked_conj()?.checked_mul(v)?)
        })
}

/// Evaluate the actual signed rank-two block at a supplied vector,
/// `weight * (|x* witness|² - |y* witness|²)`.
pub fn signed_gram_energy(x: &[G], y: &[G], weight: Q, witness: &[G]) -> Result<Q, WideError> {
    let positive = inner(x, witness)?.checked_norm_squared()?;
    let negative = inner(y, witness)?.checked_norm_squared()?;
    weight.checked_mul(positive.checked_sub(negative)?)
}

/// Build the signed rank-two negative direction `||x||² y - x (x* y)`.
/// The returned negative energy is checked against the actual block. A
/// dependent pair yields no strict witness and leaves the output untouched.
/// Discard the output on arithmetic error.
pub fn negative_gram_witness_into(
    x: &[G],
    y: &[G],
    weight: Q,
    out: &mut [G],
) -> Result<Option<Q>, WideError> {
    if x.len() != y.len() || x.len() != out.len() {
        return Err(WideError::DimensionMismatch);
    }
    if weight <= Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    let a = norm_squared(x)?;
    let b = norm_squared(y)?;
    let g = inner(x, y)?;
    let gram = a.checked_mul(b)?.checked_sub(g.checked_norm_squared()?)?;
    if gram == Q::ZERO {
        return Ok(None);
    }
    for ((slot, &x), &y) in out.iter_mut().zip(x).zip(y) {
        *slot = real(a).checked_mul(y)?.checked_sub(x.checked_mul(g)?)?;
    }
    let energy = signed_gram_energy(x, y, weight, out)?;
    if energy >= Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    Ok(Some(energy))
}

/// Positive definiteness checked for one particular borrowed Hermitian matrix.
#[derive(Clone, Copy, Debug)]
pub struct PositiveMetric<'a>(HermitianMatrix<'a>);

impl<'a> PositiveMetric<'a> {
    /// Verify the actual realification and its positive-definite congruence.
    pub fn from_congruence(
        matrix: HermitianMatrix<'a>,
        realification: Rational128Matrix<'_>,
        evidence: CongruenceCertificate<'_>,
        workspace: RankWorkspace<'_>,
    ) -> Result<Option<Self>, InertiaError> {
        let inertia = check_hermitian_inertia(matrix, realification, evidence, workspace)?;
        Ok(inertia
            .filter(|counts| counts.positive == matrix.order())
            .map(|_| Self(matrix)))
    }

    /// Borrow the certified metric in its original complex coordinates.
    pub const fn matrix(self) -> HermitianMatrix<'a> {
        self.0
    }
}

/// A candidate fit and the corresponding claimed original-coordinate residual.
#[derive(Clone, Copy, Debug)]
pub struct LeastSquaresClaim<'a> {
    pub coefficients: &'a [G],
    pub residual: &'a [G],
    pub residual_energy: Q,
}

/// Verify a global least-squares minimum in the Euclidean metric.
/// Checks `r=b-A x`, `A* r=0`, and the claimed `||r||²`.
pub fn check_least_squares(
    design: ComplexMatrix<'_>,
    target: &[G],
    claim: LeastSquaresClaim<'_>,
) -> Result<bool, WideError> {
    if !check_residual(design, target, claim)? {
        return Ok(false);
    }
    check_normal(design, claim, claim.residual)
}

/// Verify a global least-squares minimum in a certified metric.
/// Scratch needs one entry per row. The minimum follows from `A* H r=0`
/// and `r* H r` is the claimed residual energy.
pub fn check_metric_least_squares(
    design: ComplexMatrix<'_>,
    target: &[G],
    metric: PositiveMetric<'_>,
    claim: LeastSquaresClaim<'_>,
    scratch: &mut [G],
) -> Result<bool, WideError> {
    let rows = design.rows();
    if metric.0.order() != rows || scratch.len() < rows {
        return Err(WideError::DimensionMismatch);
    }
    if !check_residual(design, target, claim)? {
        return Ok(false);
    }
    let scratch = &mut scratch[..rows];
    metric.0.as_matrix().apply_into(claim.residual, scratch)?;
    check_normal(design, claim, scratch)
}

fn check_residual(
    design: ComplexMatrix<'_>,
    target: &[G],
    claim: LeastSquaresClaim<'_>,
) -> Result<bool, WideError> {
    if design.rows() != target.len()
        || claim.residual.len() != target.len()
        || design.cols() != claim.coefficients.len()
    {
        return Err(WideError::DimensionMismatch);
    }
    for (row, (&value, &residual)) in target.iter().zip(claim.residual).enumerate() {
        if value.checked_sub(design.row_dot(row, claim.coefficients)?)? != residual {
            return Ok(false);
        }
    }
    Ok(true)
}

fn check_normal(
    design: ComplexMatrix<'_>,
    claim: LeastSquaresClaim<'_>,
    weighted_residual: &[G],
) -> Result<bool, WideError> {
    if inner(claim.residual, weighted_residual)? != real(claim.residual_energy) {
        return Ok(false);
    }
    for col in 0..design.cols() {
        if column_pairing(design, col, weighted_residual)? != G::ZERO {
            return Ok(false);
        }
    }
    Ok(true)
}

/// A Hermitian energy `scalar - 2 Re(forcing* x) + x* form x`.
#[derive(Clone, Copy, Debug)]
pub struct EnergyProblem<'a> {
    pub form: HermitianMatrix<'a>,
    pub forcing: &'a [G],
    pub scalar: Q,
}

/// Evaluate the supplied finite energy in its original coordinates.
pub fn exact_energy(problem: EnergyProblem<'_>, candidate: &[G]) -> Result<Q, WideError> {
    let form = problem.form.as_matrix();
    if candidate.len() != form.rows() || problem.forcing.len() != form.rows() {
        return Err(WideError::DimensionMismatch);
    }
    let quadratic = candidate
        .iter()
        .enumerate()
        .try_fold(G::ZERO, |sum, (row, &x)| {
            sum.checked_add(
                x.checked_conj()?
                    .checked_mul(form.row_dot(row, candidate)?)?,
            )
        })?;
    let forcing = inner(problem.forcing, candidate)?.real();
    problem
        .scalar
        .checked_sub(forcing)?
        .checked_sub(forcing)?
        .checked_add(exact_real(quadratic)?)
}

/// Verify supplied nonnegative perturbation allowances against the original
/// scalar and the full squared complex vector and matrix differences.
/// The squared Frobenius bound suffices for the complex operator norm.
pub fn check_data_error_bounds(
    actual: EnergyProblem<'_>,
    nominal: EnergyProblem<'_>,
    bounds: DataErrorBounds,
) -> Result<bool, WideError> {
    let n = actual.form.order();
    if nominal.form.order() != n || actual.forcing.len() != n || nominal.forcing.len() != n {
        return Err(WideError::DimensionMismatch);
    }
    if [bounds.scalar, bounds.forcing, bounds.operator]
        .iter()
        .any(|&bound| bound < Q::ZERO)
    {
        return Err(WideError::InvalidDomain);
    }
    let scalar = actual.scalar.checked_sub(nominal.scalar)?;
    if scalar > bounds.scalar || scalar < bounds.scalar.checked_neg()? {
        return Ok(false);
    }
    let mut forcing = Q::ZERO;
    for (&a, &b) in actual.forcing.iter().zip(nominal.forcing) {
        forcing = forcing.checked_add(a.checked_sub(b)?.checked_norm_squared()?)?;
    }
    if forcing > square(bounds.forcing)? {
        return Ok(false);
    }
    let mut frobenius = Q::ZERO;
    let a = actual.form.as_matrix();
    let b = nominal.form.as_matrix();
    for row in 0..n {
        for col in 0..n {
            let square = a
                .entry(row, col)
                .checked_sub(b.entry(row, col))?
                .checked_norm_squared()?;
            frobenius = frobenius.checked_add(square)?;
        }
    }
    Ok(frobenius <= square(bounds.operator)?)
}

/// All columns of a proposed orthogonal eigenbasis, with real rational
/// eigenvalues in column order. Repeated eigenvalues are allowed.
#[derive(Clone, Copy, Debug)]
pub struct Eigenbasis<'a> {
    pub vectors: ComplexMatrix<'a>,
    pub eigenvalues: &'a [Q],
}

/// Verify every eigen equation and the nonzero orthogonal Gram of a full
/// square basis. The basis columns need no square-root normalization.
pub fn check_eigenbasis(
    form: HermitianMatrix<'_>,
    evidence: Eigenbasis<'_>,
    scratch: &mut [G],
) -> Result<bool, WideError> {
    let n = form.order();
    if evidence.vectors.rows() != n
        || evidence.vectors.cols() != n
        || evidence.eigenvalues.len() != n
    {
        return Ok(false);
    }
    if scratch.len() < n {
        return Err(WideError::DimensionMismatch);
    }
    let form = form.as_matrix();
    let column = &mut scratch[..n];
    for (j, &value) in evidence.eigenvalues.iter().enumerate() {
        for (row, slot) in column.iter_mut().enumerate() {
            *slot = evidence.vectors.entry(row, j);
        }
        if norm_squared(column)? <= Q::ZERO {
            return Ok(false);
        }
        for k in 0..j {
            if column_pairing(evidence.vectors, k, column)? != G::ZERO {
                return Ok(false);
            }
        }
        for (row, &x) in column.iter().enumerate() {
            if form.row_dot(row, column)? != real(value).checked_mul(x)? {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Verify a claimed rational ground level and its complex multiplicity from
/// the complete orthogonal eigenbasis of the actual Hermitian form.
pub fn check_ground_level(
    form: HermitianMatrix<'_>,
    evidence: Eigenbasis<'_>,
    level: Q,
    multiplicity: usize,
    scratch: &mut [G],
) -> Result<bool, WideError> {
    if evidence.eigenvalues.iter().min() != Some(&level)
        || evidence
            .eigenvalues
            .iter()
            .filter(|&&value| value == level)
            .count()
            != multiplicity
    {
        return Ok(false);
    }
    check_eigenbasis(form, evidence, scratch)
}

/// A squared positive-part lower gap and its squared upper bound.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct DiskSupport {
    pub gap_squared: Q,
    pub support_squared: Q,
}

/// Check `|point-center|² <= radius_squared` and
/// `lower_plane <= Re(coefficient*point)`. The support bound uses
/// `max(lower_plane-Re(coefficient*center),0)²` on its left.
pub fn disk_support_bound(
    point: G,
    center: G,
    coefficient: G,
    radius_squared: Q,
    lower_plane: Q,
) -> Result<DiskSupport, WideError> {
    if radius_squared < Q::ZERO
        || point.checked_sub(center)?.checked_norm_squared()? > radius_squared
        || coefficient.checked_mul(point)?.real() < lower_plane
    {
        return Err(WideError::InvalidDomain);
    }
    let gap = lower_plane
        .checked_sub(coefficient.checked_mul(center)?.real())?
        .max(Q::ZERO);
    let gap_squared = square(gap)?;
    let support_squared = coefficient
        .checked_norm_squared()?
        .checked_mul(radius_squared)?;
    if gap_squared > support_squared {
        return Err(WideError::InvalidDomain);
    }
    Ok(DiskSupport {
        gap_squared,
        support_squared,
    })
}
