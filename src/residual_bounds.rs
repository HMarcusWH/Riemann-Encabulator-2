//! Exact candidate-energy intervals and coercive primal/dual residual bounds.

use core::fmt;

use crate::{
    elimination::RankWorkspace,
    inertia::{symmetric_congruence_into, CongruenceOutput, InertiaError},
    projection::dot,
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Failure to check the data or evaluate a residual allowance.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ResidualBoundError {
    /// A bounded scalar, size or scratch calculation failed.
    Arithmetic(WideError),
    /// The shared inertia calculation or its checker failed.
    Inertia(InertiaError),
    /// A required supplied norm allowance was insufficient.
    InsufficientAllowance,
    /// The claimed positive coercivity lower bound fails on the actual matrix.
    NotCoercive,
    /// Required common input or supplied certificate identity differs.
    MismatchedInput,
}

impl From<WideError> for ResidualBoundError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<InertiaError> for ResidualBoundError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl fmt::Display for ResidualBoundError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => fmt::Display::fmt(error, out),
            Self::Inertia(error) => fmt::Display::fmt(error, out),
            Self::InsufficientAllowance => {
                out.write_str("supplied residual allowance is insufficient")
            }
            Self::NotCoercive => {
                out.write_str("actual matrix does not meet the positive lower bound")
            }
            Self::MismatchedInput => {
                out.write_str("residual inputs do not share verified identity")
            }
        }
    }
}

impl core::error::Error for ResidualBoundError {}

/// Supplied scalar, vector and symmetric matrix in `q - 2 bᵀa + aᵀ H a`.
#[derive(Clone, Copy, Debug)]
pub struct EnergyProblem<'a> {
    /// Symmetric coefficient matrix in the original Euclidean coordinates.
    pub matrix: Rational128Matrix<'a>,
    /// Linear forcing vector.
    pub forcing: &'a [Rational128],
    /// Constant value at zero.
    pub scalar: Rational128,
}

/// Nonnegative absolute scalar, Euclidean vector and operator norm allowances.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct DataErrorBounds {
    pub scalar: Rational128,
    pub forcing: Rational128,
    pub operator: Rational128,
}

/// Norm allowances for the candidate and its nominal normal residual.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct NominalResidualBounds {
    pub data: DataErrorBounds,
    pub coefficient_norm: Rational128,
    pub nominal_gradient_norm: Rational128,
}

/// Two-sided finite bounds for a supplied energy or its optimum.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct EnergyBounds {
    pub lower: Rational128,
    pub upper: Rational128,
}

/// Verified inequality `H ≥ lower I` for this borrowed original matrix.
#[derive(Clone, Copy, Debug)]
pub struct VerifiedCoercivity<'a> {
    matrix: Rational128Matrix<'a>,
    lower: Rational128,
}

impl<'a> VerifiedCoercivity<'a> {
    /// Exact matrix to which the checked lower bound applies.
    pub const fn original(self) -> Rational128Matrix<'a> {
        self.matrix
    }

    /// Strictly positive certified lower bound in the Euclidean metric.
    pub const fn lower(self) -> Rational128 {
        self.lower
    }
}

/// Caller-owned scratch for the shifted matrix and its shared inertia checks.
pub struct CoercivityWorkspace<'a> {
    /// Row-major square shifted matrix.
    pub shifted: &'a mut [Rational128],
    /// Temporary congruence factor outputs.
    pub factors: CongruenceOutput<'a>,
    /// Temporary independent rank workspace.
    pub rank: RankWorkspace<'a>,
}

pub(crate) fn cell(matrix: Rational128Matrix<'_>, row: usize, column: usize) -> Q {
    matrix
        .get(row, column)
        .expect("validated matrix coordinates")
}

pub(crate) fn matrices_equal(a: Rational128Matrix<'_>, b: Rational128Matrix<'_>) -> bool {
    a.rows() == b.rows()
        && a.cols() == b.cols()
        && (0..a.rows()).all(|i| (0..a.cols()).all(|j| cell(a, i, j) == cell(b, i, j)))
}

pub(crate) fn validate_nonnegative(values: &[Q]) -> Result<(), WideError> {
    if values.iter().any(|&value| value < Q::ZERO) {
        return Err(WideError::InvalidDomain);
    }
    Ok(())
}

pub(crate) fn square(value: Q) -> Result<Q, WideError> {
    value.checked_mul(value)
}

pub(crate) fn abs_within(value: Q, bound: Q) -> Result<bool, WideError> {
    Ok(value >= bound.checked_neg()? && value <= bound)
}

pub(crate) fn vector_difference_square(a: &[Q], b: &[Q]) -> Result<Q, WideError> {
    a.iter().zip(b).try_fold(Q::ZERO, |sum, (&left, &right)| {
        sum.checked_add(square(left.checked_sub(right)?)?)
    })
}

pub(crate) fn frobenius_difference_square(
    a: Rational128Matrix<'_>,
    b: Rational128Matrix<'_>,
) -> Result<Q, WideError> {
    let mut norm = Q::ZERO;
    for i in 0..a.rows() {
        for j in 0..a.cols() {
            norm = norm.checked_add(square(cell(a, i, j).checked_sub(cell(b, i, j))?)?)?;
        }
    }
    Ok(norm)
}

fn validate_problem(problem: EnergyProblem<'_>) -> Result<usize, WideError> {
    let n = problem.matrix.rows();
    if problem.matrix.cols() != n || problem.forcing.len() != n {
        return Err(WideError::DimensionMismatch);
    }
    if !problem.matrix.is_symmetric() {
        return Err(WideError::InvalidDomain);
    }
    Ok(n)
}

fn validate_problem_candidate(
    problem: EnergyProblem<'_>,
    candidate: &[Q],
) -> Result<(), WideError> {
    if validate_problem(problem)? != candidate.len() {
        return Err(WideError::DimensionMismatch);
    }
    Ok(())
}

fn row_product(matrix: Rational128Matrix<'_>, row: usize, candidate: &[Q]) -> Result<Q, WideError> {
    candidate
        .iter()
        .enumerate()
        .try_fold(Q::ZERO, |sum, (column, &value)| {
            sum.checked_add(cell(matrix, row, column).checked_mul(value)?)
        })
}

fn energy(scalar: Q, linear: Q, quadratic: Q) -> Result<Q, WideError> {
    scalar
        .checked_sub(linear)?
        .checked_sub(linear)?
        .checked_add(quadratic)
}

fn evaluate(problem: EnergyProblem<'_>, candidate: &[Q]) -> Result<Q, WideError> {
    let linear = dot(problem.forcing, candidate)?;
    energy(problem.scalar, linear, problem.matrix.quadratic(candidate)?)
}

// Stream H a once, retaining the two reductions separately. The true interval
// checks the gap first. The conditional interval checks energy and the supplied
// gradient allowance before reporting a gradient overflow.
fn energy_and_gradient_square(
    problem: EnergyProblem<'_>,
    candidate: &[Q],
) -> (Result<Q, WideError>, Result<Q, WideError>) {
    let linear = dot(problem.forcing, candidate);
    let mut quadratic = Ok(Q::ZERO);
    let mut gradient = Ok(Q::ZERO);
    for (row, (&left, &force)) in candidate.iter().zip(problem.forcing).enumerate() {
        let product = row_product(problem.matrix, row, candidate);
        quadratic = quadratic.and_then(|sum| sum.checked_add(left.checked_mul(product?)?));
        gradient = gradient.and_then(|sum| sum.checked_add(square(force.checked_sub(product?)?)?));
        if quadratic.is_err() && gradient.is_err() {
            break;
        }
    }
    let value = linear.and_then(|linear| energy(problem.scalar, linear, quadratic?));
    (value, gradient)
}

/// Evaluate the exact supplied energy in its original coordinates.
/// The result may be negative if a separate squared-residual premise is absent.
pub fn exact_energy(
    problem: EnergyProblem<'_>,
    candidate: &[Rational128],
) -> Result<Rational128, WideError> {
    validate_problem_candidate(problem, candidate)?;
    evaluate(problem, candidate)
}

/// Check actual perturbations through exact scalar, squared vector and
/// Frobenius bounds. The Frobenius test is sufficient for the operator-norm
/// allowance. `false` means this sufficient check did not establish the bound.
pub fn check_data_error_bounds(
    actual: EnergyProblem<'_>,
    nominal: EnergyProblem<'_>,
    bounds: DataErrorBounds,
) -> Result<bool, WideError> {
    if validate_problem(actual)? != validate_problem(nominal)? {
        return Err(WideError::DimensionMismatch);
    }
    validate_nonnegative(&[bounds.scalar, bounds.forcing, bounds.operator])?;
    Ok(
        abs_within(actual.scalar.checked_sub(nominal.scalar)?, bounds.scalar)?
            && vector_difference_square(actual.forcing, nominal.forcing)?
                <= square(bounds.forcing)?
            && frobenius_difference_square(actual.matrix, nominal.matrix)?
                <= square(bounds.operator)?,
    )
}

fn energy_error(candidate: &[Q], data: DataErrorBounds, norm: Q) -> Result<Q, ResidualBoundError> {
    validate_nonnegative(&[data.scalar, data.forcing, data.operator, norm])?;
    if dot(candidate, candidate)? > square(norm)? {
        return Err(ResidualBoundError::InsufficientAllowance);
    }
    let forcing = data.forcing.checked_mul(norm)?;
    let operator = data.operator.checked_mul(norm)?.checked_mul(norm)?;
    Ok(data
        .scalar
        .checked_add(forcing)?
        .checked_add(forcing)?
        .checked_add(operator)?)
}

/// Conditional candidate energy interval under the supplied true-data allowances.
/// The candidate norm is checked directly. The true perturbations themselves
/// are hypotheses when they have not been independently checked.
pub fn conditional_energy_interval(
    nominal: EnergyProblem<'_>,
    candidate: &[Rational128],
    bounds: DataErrorBounds,
    coefficient_norm: Rational128,
) -> Result<EnergyBounds, ResidualBoundError> {
    validate_problem_candidate(nominal, candidate)?;
    let allowance = energy_error(candidate, bounds, coefficient_norm)?;
    energy_interval(evaluate(nominal, candidate)?, allowance)
}

fn energy_interval(value: Q, allowance: Q) -> Result<EnergyBounds, ResidualBoundError> {
    Ok(EnergyBounds {
        lower: value.checked_sub(allowance)?,
        upper: value.checked_add(allowance)?,
    })
}

/// Candidate energy interval after checking the actual supplied true-data differences.
pub fn checked_perturbed_energy_interval(
    actual: EnergyProblem<'_>,
    nominal: EnergyProblem<'_>,
    candidate: &[Rational128],
    bounds: DataErrorBounds,
    coefficient_norm: Rational128,
) -> Result<EnergyBounds, ResidualBoundError> {
    if !check_data_error_bounds(actual, nominal, bounds)? {
        return Err(ResidualBoundError::InsufficientAllowance);
    }
    conditional_energy_interval(nominal, candidate, bounds, coefficient_norm)
}

/// Prove a strictly positive lower bound by checking `H - lower I` is PSD.
/// Uses exactly `n*n` shifted entries and P21b congruence workspace of order `n`.
/// Scratch is not retained by the result. The zero-dimensional case is valid.
pub fn verify_coercivity<'a>(
    matrix: Rational128Matrix<'a>,
    lower: Rational128,
    workspace: CoercivityWorkspace<'_>,
) -> Result<VerifiedCoercivity<'a>, ResidualBoundError> {
    let n = matrix.rows();
    let size = n.checked_mul(n).ok_or(WideError::Overflow)?;
    if matrix.cols() != n || workspace.shifted.len() != size {
        return Err(WideError::DimensionMismatch.into());
    }
    if lower <= Q::ZERO || !matrix.is_symmetric() {
        return Err(WideError::InvalidDomain.into());
    }
    for (index, slot) in workspace.shifted.iter_mut().enumerate() {
        let (row, column) = (index / n, index % n);
        let value = cell(matrix, row, column);
        *slot = if row == column {
            value.checked_sub(lower)?
        } else {
            value
        };
    }
    let shifted = Rational128Matrix::new(n, n, workspace.shifted)?;
    if symmetric_congruence_into(shifted, workspace.factors, workspace.rank)?
        .inertia()
        .negative
        != 0
    {
        return Err(ResidualBoundError::NotCoercive);
    }
    Ok(VerifiedCoercivity { matrix, lower })
}

/// Conditional true lower bound from verified nominal coercivity and a
/// supplied operator-norm perturbation bound. The error bound remains a
/// hypothesis when the actual perturbation has not been checked separately.
pub fn conditional_true_lower(
    nominal: VerifiedCoercivity<'_>,
    operator_error: Rational128,
) -> Result<Rational128, ResidualBoundError> {
    validate_nonnegative(&[operator_error])?;
    let lower = nominal.lower.checked_sub(operator_error)?;
    if lower <= Q::ZERO {
        return Err(ResidualBoundError::NotCoercive);
    }
    Ok(lower)
}

fn validate_coercive_candidate(
    actual: EnergyProblem<'_>,
    coercivity: VerifiedCoercivity<'_>,
    candidate: &[Q],
) -> Result<(), ResidualBoundError> {
    validate_problem_candidate(actual, candidate)?;
    if !matrices_equal(actual.matrix, coercivity.matrix) {
        return Err(ResidualBoundError::MismatchedInput);
    }
    Ok(())
}

/// Bound the actual gap to the true optimum by `||b - H a||² / lower`.
/// The verified lower bound must apply to the actual original matrix.
pub fn true_optimum_gap_upper(
    actual: EnergyProblem<'_>,
    coercivity: VerifiedCoercivity<'_>,
    candidate: &[Rational128],
) -> Result<Rational128, ResidualBoundError> {
    validate_coercive_candidate(actual, coercivity, candidate)?;
    let mut gradient = Q::ZERO;
    for (row, &force) in actual.forcing.iter().enumerate() {
        let product = row_product(actual.matrix, row, candidate)?;
        gradient = gradient.checked_add(square(force.checked_sub(product)?)?)?;
    }
    Ok(gradient.checked_div(coercivity.lower)?)
}

/// Return the checked primal candidate energy and a dual lower bound from
/// the exact true normal residual and exact true coercivity.
pub fn true_optimum_interval(
    actual: EnergyProblem<'_>,
    coercivity: VerifiedCoercivity<'_>,
    candidate: &[Rational128],
) -> Result<EnergyBounds, ResidualBoundError> {
    validate_coercive_candidate(actual, coercivity, candidate)?;
    let (value, gradient) = energy_and_gradient_square(actual, candidate);
    let gap = gradient?.checked_div(coercivity.lower)?;
    let upper = value?;
    Ok(EnergyBounds {
        lower: upper.checked_sub(gap)?,
        upper,
    })
}

/// Conditional optimum interval under supplied true-data and coercivity premises.
/// Checks both supplied nominal norm bounds. The nominal normal residual is
/// enlarged by the forcing and operator errors before bounding the true gap.
pub fn conditional_optimum_interval(
    nominal: EnergyProblem<'_>,
    candidate: &[Rational128],
    bounds: NominalResidualBounds,
    true_lower: Rational128,
) -> Result<EnergyBounds, ResidualBoundError> {
    if true_lower <= Q::ZERO {
        return Err(WideError::InvalidDomain.into());
    }
    validate_problem_candidate(nominal, candidate)?;
    let allowance = energy_error(candidate, bounds.data, bounds.coefficient_norm)?;
    let (value, gradient_square) = energy_and_gradient_square(nominal, candidate);
    let interval = energy_interval(value?, allowance)?;
    validate_nonnegative(&[bounds.nominal_gradient_norm])?;
    if gradient_square? > square(bounds.nominal_gradient_norm)? {
        return Err(ResidualBoundError::InsufficientAllowance);
    }
    let gradient = bounds
        .nominal_gradient_norm
        .checked_add(bounds.data.forcing)?
        .checked_add(bounds.data.operator.checked_mul(bounds.coefficient_norm)?)?;
    let gap = square(gradient)?.checked_div(true_lower)?;
    Ok(EnergyBounds {
        lower: interval.lower.checked_sub(gap)?,
        upper: interval.upper,
    })
}

/// Nominal-based optimum interval after checking the actual data allowances
/// and matching the actual matrix to a verified true coercivity certificate.
pub fn checked_perturbed_optimum_interval(
    actual: EnergyProblem<'_>,
    nominal: EnergyProblem<'_>,
    coercivity: VerifiedCoercivity<'_>,
    candidate: &[Rational128],
    bounds: NominalResidualBounds,
) -> Result<EnergyBounds, ResidualBoundError> {
    if !matrices_equal(actual.matrix, coercivity.matrix) {
        return Err(ResidualBoundError::MismatchedInput);
    }
    if !check_data_error_bounds(actual, nominal, bounds.data)? {
        return Err(ResidualBoundError::InsufficientAllowance);
    }
    conditional_optimum_interval(nominal, candidate, bounds, coercivity.lower)
}
