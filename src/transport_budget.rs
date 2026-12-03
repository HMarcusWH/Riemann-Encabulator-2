//! Verified force, direct-energy and physical shift transport allowances.

use crate::{
    metric::PreparedMetric,
    projection::dot,
    residual_bounds::{
        abs_within, cell, matrices_equal, square, validate_nonnegative, vector_difference_square,
        ResidualBoundError,
    },
    wide::{Rational128, Rational128Matrix, WideError},
};
type Q = Rational128;

/// A bound on the Euclidean operator norm of this actual borrowed operator.
#[derive(Clone, Copy, Debug)]
pub struct VerifiedTransportOperator<'a> {
    operator: Rational128Matrix<'a>,
    norm: Rational128,
}

impl<'a> VerifiedTransportOperator<'a> {
    /// Original matrix checked at preparation.
    pub const fn original(self) -> Rational128Matrix<'a> {
        self.operator
    }

    /// Verified upper bound on the Euclidean operator norm.
    pub const fn norm_upper(self) -> Rational128 {
        self.norm
    }
}

/// One supplied side of a Schur comparison.
#[derive(Clone, Copy, Debug)]
pub struct TransportSide<'a> {
    /// Operator used in this side's forcing term.
    pub operator: Rational128Matrix<'a>,
    /// Forcing in the operator's Euclidean coordinates.
    pub force: &'a [Rational128],
    /// Direct energy, in the same units on both sides.
    pub direct: Rational128,
    /// Vector in the shared physical metric used for the shift term.
    pub vector: &'a [Rational128],
    /// Signed scalar shift. It must agree on both sides.
    pub shift: Rational128,
}

/// Nonnegative upper bounds checked against the actual supplied sides.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransportAllowances {
    /// Euclidean norm of the baseline force.
    pub base_force_norm: Rational128,
    /// Euclidean norm of the force difference.
    pub force_difference: Rational128,
    /// Absolute difference in direct energy.
    pub direct_difference: Rational128,
    /// Metric norm of the baseline vector.
    pub base_metric_norm: Rational128,
    /// Metric norm of the vector difference.
    pub metric_difference: Rational128,
}

/// Verified separate bounds and their sum for the transfer difference.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransportBudget {
    pub forcing: Rational128,
    pub direct: Rational128,
    pub metric_shift: Rational128,
    pub total: Rational128,
}

/// Prove an operator norm upper bound using the actual squared Frobenius norm.
/// The square operator need not be symmetric or positive. A larger Frobenius
/// value means this sufficient check did not establish the supplied norm.
pub fn verify_transport_operator(
    operator: Rational128Matrix<'_>,
    norm: Rational128,
) -> Result<VerifiedTransportOperator<'_>, ResidualBoundError> {
    if operator.rows() != operator.cols() {
        return Err(WideError::DimensionMismatch.into());
    }
    validate_nonnegative(&[norm])?;
    let mut norm_squared = Q::ZERO;
    for i in 0..operator.rows() {
        for j in 0..operator.cols() {
            norm_squared = norm_squared.checked_add(square(cell(operator, i, j))?)?;
        }
    }
    if norm_squared > square(norm)? {
        return Err(ResidualBoundError::InsufficientAllowance);
    }
    Ok(VerifiedTransportOperator { operator, norm })
}

/// Check the actual inverse identity and prove an upper bound on its norm.
/// A verified right inverse of an exact square matrix is its two-sided inverse.
/// No positive-definiteness premise is required for this absolute estimate.
pub fn verify_transport_inverse<'a>(
    original: Rational128Matrix<'_>,
    inverse: Rational128Matrix<'a>,
    norm: Rational128,
) -> Result<VerifiedTransportOperator<'a>, ResidualBoundError> {
    let n = original.rows();
    if (original.cols(), inverse.rows(), inverse.cols()) != (n, n, n) {
        return Err(WideError::DimensionMismatch.into());
    }
    validate_nonnegative(&[norm])?;
    for i in 0..n {
        for j in 0..n {
            let product = (0..n).try_fold(Q::ZERO, |sum, k| {
                sum.checked_add(cell(original, i, k).checked_mul(cell(inverse, k, j))?)
            })?;
            if product != if i == j { Q::ONE } else { Q::ZERO } {
                return Err(ResidualBoundError::MismatchedInput);
            }
        }
    }
    verify_transport_operator(inverse, norm)
}

/// Verify all three actual channels and return their additive absolute bound.
///
/// Both sides must use the exact same verified operator and signed shift.
/// A common positive-definite metric measures the baseline vector and change.
/// Uses one scratch entry per physical vector coordinate. Returns
/// `R d (2 B + d) + D + |η| e (2 M + e)` and its three separate summands.
/// No sign assumption applies to the actual differences or to `η`.
pub fn verify_transport_budget(
    before: TransportSide<'_>,
    after: TransportSide<'_>,
    operator: VerifiedTransportOperator<'_>,
    metric: PreparedMetric<'_>,
    allowances: TransportAllowances,
    scratch: &mut [Rational128],
) -> Result<TransportBudget, ResidualBoundError> {
    let force_len = operator.operator.rows();
    let physical = metric.original();
    let vector_len = physical.rows();
    if [before.force.len(), after.force.len()] != [force_len; 2]
        || [before.vector.len(), after.vector.len()] != [vector_len; 2]
        || scratch.len() < vector_len
    {
        return Err(WideError::DimensionMismatch.into());
    }
    if !matrices_equal(before.operator, operator.operator)
        || !matrices_equal(after.operator, operator.operator)
        || before.shift != after.shift
    {
        return Err(ResidualBoundError::MismatchedInput);
    }
    validate_nonnegative(&[
        allowances.base_force_norm,
        allowances.force_difference,
        allowances.direct_difference,
        allowances.base_metric_norm,
        allowances.metric_difference,
    ])?;
    if dot(before.force, before.force)? > square(allowances.base_force_norm)?
        || vector_difference_square(after.force, before.force)?
            > square(allowances.force_difference)?
        || !abs_within(
            after.direct.checked_sub(before.direct)?,
            allowances.direct_difference,
        )?
        || physical.quadratic(before.vector)? > square(allowances.base_metric_norm)?
    {
        return Err(ResidualBoundError::InsufficientAllowance);
    }
    let difference = &mut scratch[..vector_len];
    for (slot, (&a, &b)) in difference
        .iter_mut()
        .zip(after.vector.iter().zip(before.vector))
    {
        *slot = a.checked_sub(b)?;
    }
    if physical.quadratic(difference)? > square(allowances.metric_difference)? {
        return Err(ResidualBoundError::InsufficientAllowance);
    }
    let twice_force = allowances
        .base_force_norm
        .checked_add(allowances.base_force_norm)?;
    let twice_metric = allowances
        .base_metric_norm
        .checked_add(allowances.base_metric_norm)?;
    let forcing = operator
        .norm
        .checked_mul(allowances.force_difference)?
        .checked_mul(twice_force.checked_add(allowances.force_difference)?)?;
    let shift = if before.shift < Q::ZERO {
        before.shift.checked_neg()?
    } else {
        before.shift
    };
    let metric_shift = shift
        .checked_mul(allowances.metric_difference)?
        .checked_mul(twice_metric.checked_add(allowances.metric_difference)?)?;
    let direct = allowances.direct_difference;
    Ok(TransportBudget {
        forcing,
        direct,
        metric_shift,
        total: forcing.checked_add(direct)?.checked_add(metric_shift)?,
    })
}
