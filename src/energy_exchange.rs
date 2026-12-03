//! Exact signed exchange and whole-operator concentration for supplied window maps.

use core::fmt;

use crate::elimination::RankWorkspace;
use crate::energy_bounds::BudgetIdentity;
use crate::inertia::{
    congruence_workspace_size, symmetric_congruence_into, CongruenceOutput,
    CongruenceWorkspaceSize, InertiaError,
};
use crate::metric::{solve_metric_vector, MetricError, PreparedMetric};
use crate::selector::Bound;
use crate::wide::{Rational128, Rational128Matrix, WideError};

type Q = Rational128;
type Matrix<'a> = Rational128Matrix<'a>;
const TWO: Q = Q::from_i128(2);

/// Errors from finite exchange certification or evaluation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ExchangeError {
    /// A shape, scalar domain or capacity check failed.
    Arithmetic(WideError),
    /// The whole-operator positive-semidefinite calculation failed.
    Inertia(InertiaError),
    /// The checked original-coordinate metric solve failed.
    Metric(MetricError),
    /// The supplied concentration constant is negative or its whole-form bound failed.
    InvalidConcentration,
    /// A weighted term uses a different original metric.
    MetricMismatch,
    /// The supplied old/late family disagrees with its complete inventory or regime.
    InventoryMismatch,
    /// A derived exact inequality or original-coordinate equation failed checking.
    Verification,
}

impl From<WideError> for ExchangeError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}
impl From<InertiaError> for ExchangeError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}
impl From<MetricError> for ExchangeError {
    fn from(error: MetricError) -> Self {
        Self::Metric(error)
    }
}
impl fmt::Display for ExchangeError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => error.fmt(out),
            Self::Inertia(error) => error.fmt(out),
            Self::Metric(error) => error.fmt(out),
            Self::InvalidConcentration => {
                out.write_str("the whole-operator concentration bound failed")
            }
            Self::MetricMismatch => {
                out.write_str("exchange terms must use the same original metrics")
            }
            Self::InventoryMismatch => out.write_str("exchange inventory or regime does not match"),
            Self::Verification => {
                out.write_str("the exchange equation or bound failed exact verification")
            }
        }
    }
}
impl core::error::Error for ExchangeError {}

fn extent(n: usize, k: usize) -> Result<usize, WideError> {
    n.checked_mul(k).ok_or(WideError::Overflow)
}

fn entry(matrix: Matrix<'_>, row: usize, column: usize) -> Q {
    matrix.get(row, column).expect("validated matrix index")
}

fn dot(left: &[Q], right: &[Q]) -> Result<Q, WideError> {
    left.iter()
        .zip(right)
        .try_fold(Q::ZERO, |sum, (&a, &b)| sum.checked_add(a.checked_mul(b)?))
}

fn row_apply(matrix: Matrix<'_>, row: usize, input: &[Q]) -> Result<Q, WideError> {
    input.iter().enumerate().try_fold(Q::ZERO, |sum, (j, &x)| {
        sum.checked_add(entry(matrix, row, j).checked_mul(x)?)
    })
}

fn apply(matrix: Matrix<'_>, input: &[Q], out: &mut [Q]) -> Result<(), WideError> {
    for (row, value) in out.iter_mut().enumerate() {
        *value = row_apply(matrix, row, input)?;
    }
    Ok(())
}

fn pairing(metric: Matrix<'_>, left: &[Q], right: &[Q]) -> Result<Q, WideError> {
    left.iter()
        .enumerate()
        .try_fold(Q::ZERO, |sum, (row, &value)| {
            sum.checked_add(value.checked_mul(row_apply(metric, row, right)?)?)
        })
}

fn same_entries(a: Matrix<'_>, b: Matrix<'_>) -> bool {
    a.rows() == b.rows()
        && a.cols() == b.cols()
        && (0..a.rows()).all(|i| (0..a.cols()).all(|j| a.get(i, j) == b.get(i, j)))
}

/// The two complete window maps with a single verified codomain metric.
#[derive(Clone, Copy, Debug)]
pub struct ExchangeWindows<'a> {
    left: Matrix<'a>,
    right: Matrix<'a>,
    codomain: PreparedMetric<'a>,
}

impl<'a> ExchangeWindows<'a> {
    /// Verify that both supplied maps have the same complete domain and codomain shape.
    pub fn new(
        left: Matrix<'a>,
        right: Matrix<'a>,
        codomain: PreparedMetric<'a>,
    ) -> Result<Self, WideError> {
        if left.rows() != codomain.original().rows()
            || right.rows() != left.rows()
            || right.cols() != left.cols()
        {
            return Err(WideError::DimensionMismatch);
        }
        Ok(Self {
            left,
            right,
            codomain,
        })
    }

    /// The shared logical domain size.
    pub const fn domain_size(self) -> usize {
        self.left.cols()
    }

    /// The shared logical codomain size.
    pub const fn codomain_size(self) -> usize {
        self.left.rows()
    }

    fn empty_axis(self) -> bool {
        self.domain_size() == 0 || self.codomain_size() == 0
    }

    fn images(self, input: &[Q], left: &mut [Q], right: &mut [Q]) -> Result<(), WideError> {
        apply(self.left, input, left)?;
        apply(self.right, input, right)
    }

    fn metric(self) -> Matrix<'a> {
        self.codomain.original()
    }
}

/// Scratch sizes for exchange preparation and repeated vector evaluations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ExchangeWorkspaceSize {
    /// Rational scratch for the two-window point components.
    pub components: usize,
    /// Rational scratch for a mixed pairing.
    pub mixed: usize,
    /// Rational scratch for a single verified vector action.
    pub action: usize,
    /// Rational scratch for a weighted combined vector action and mixed pairing.
    pub weighted: usize,
    /// Entries of `cG-C` for whole-operator certification.
    pub operator_form: usize,
    /// Codomain-sized temporary columns for the whole-operator check.
    pub operator_columns: usize,
    /// Reused inertia output and scratch requirements.
    pub inertia: CongruenceWorkspaceSize,
}

/// Size work arrays. Zero-dimensional domain or codomain images are structurally zero.
pub fn exchange_workspace_size(
    windows: ExchangeWindows<'_>,
) -> Result<ExchangeWorkspaceSize, ExchangeError> {
    let (n, m) = if windows.empty_axis() {
        (0, 0)
    } else {
        (windows.domain_size(), windows.codomain_size())
    };
    let components = extent(m, 2)?;
    let mixed = extent(m, 4)?;
    let action = mixed
        .checked_add(extent(n, 2)?)
        .ok_or(WideError::Overflow)?;
    let weighted = action.checked_add(components).ok_or(WideError::Overflow)?;
    Ok(ExchangeWorkspaceSize {
        components,
        mixed,
        action,
        weighted,
        operator_form: extent(n, n)?,
        operator_columns: components,
        inertia: congruence_workspace_size(n)?,
    })
}

/// Scratch for independently checking the complete operator inequality.
pub struct ExchangeCertificationWorkspace<'a> {
    /// Complete shifted form `cG-C` in domain coordinates.
    pub form: &'a mut [Rational128],
    /// Two codomain work columns, reused across the domain.
    pub columns: &'a mut [Rational128],
    /// Exact congruence certificate factors.
    pub factors: CongruenceOutput<'a>,
    /// Shared rank scratch.
    pub rank: RankWorkspace<'a>,
}

/// An immutable pair tied to both metrics and a certified global concentration constant.
#[derive(Clone, Copy, Debug)]
pub struct CertifiedExchange<'a> {
    windows: ExchangeWindows<'a>,
    domain: PreparedMetric<'a>,
    constant: Rational128,
}

impl CertifiedExchange<'_> {
    /// The nonnegative constant verified for the complete operator.
    pub const fn constant(self) -> Rational128 {
        self.constant
    }
}

fn weight_column(
    window: Matrix<'_>,
    metric: Matrix<'_>,
    j: usize,
    out: &mut [Q],
) -> Result<(), WideError> {
    for (row, value) in out.iter_mut().enumerate() {
        let mut sum = Q::ZERO;
        for k in 0..metric.cols() {
            sum = sum.checked_add(entry(metric, row, k).checked_mul(entry(window, k, j))?)?;
        }
        *value = sum;
    }
    Ok(())
}

fn column_pair(window: Matrix<'_>, column: usize, values: &[Q]) -> Result<Q, WideError> {
    values
        .iter()
        .enumerate()
        .try_fold(Q::ZERO, |sum, (i, &value)| {
            sum.checked_add(entry(window, i, column).checked_mul(value)?)
        })
}

/// Verify `c >= 0` and `cG - (J0^T W J0 + J1^T W J1)` positive semidefinite.
/// Every entry uses the complete supplied maps. The result remains borrowed
/// from the original maps and metrics so it can be reused for many vectors.
/// Use [`exchange_workspace_size`] for preflight storage.
pub fn certify_exchange<'a>(
    windows: ExchangeWindows<'a>,
    domain: PreparedMetric<'a>,
    constant: Rational128,
    workspace: ExchangeCertificationWorkspace<'_>,
) -> Result<CertifiedExchange<'a>, ExchangeError> {
    let n = windows.domain_size();
    if n != domain.original().rows() {
        return Err(WideError::DimensionMismatch.into());
    }
    if constant < Q::ZERO {
        return Err(ExchangeError::InvalidConcentration);
    }
    let exchange = CertifiedExchange {
        windows,
        domain,
        constant,
    };
    if windows.empty_axis() {
        return Ok(exchange);
    }
    let sizes = exchange_workspace_size(windows)?;
    if workspace.form.len() < sizes.operator_form
        || workspace.columns.len() < sizes.operator_columns
        || workspace.factors.permutation.len() < sizes.inertia.permutation
        || workspace.factors.lower.len() < sizes.inertia.lower
        || workspace.factors.pivots.len() < sizes.inertia.pivots
        || workspace.rank.integers.len() < sizes.inertia.scratch.integers
        || workspace.rank.indices.len() < sizes.inertia.scratch.indices
        || workspace.rank.rationals.len() < sizes.inertia.scratch.rationals
    {
        return Err(WideError::DimensionMismatch.into());
    }
    let m = windows.codomain_size();
    let (left, right) = workspace.columns[..sizes.operator_columns].split_at_mut(m);
    let form = &mut workspace.form[..sizes.operator_form];
    for j in 0..n {
        weight_column(windows.left, windows.metric(), j, left)?;
        weight_column(windows.right, windows.metric(), j, right)?;
        for i in j..n {
            let energy = column_pair(windows.left, i, left)?.checked_add(column_pair(
                windows.right,
                i,
                right,
            )?)?;
            let value = constant
                .checked_mul(entry(domain.original(), i, j))?
                .checked_sub(energy)?;
            form[i * n + j] = value;
            form[j * n + i] = value;
        }
    }
    let inertia =
        symmetric_congruence_into(Matrix::new(n, n, form)?, workspace.factors, workspace.rank)?
            .inertia();
    if inertia.negative != 0 {
        return Err(ExchangeError::InvalidConcentration);
    }
    Ok(exchange)
}

/// Exact point energies from the two exchange channels.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ExchangeComponents {
    /// Half the squared norm of the sum of the two window images.
    pub plus: Rational128,
    /// Half the squared norm of their difference.
    pub minus: Rational128,
    /// Their sum, equal to `u^T C u`.
    pub concentration: Rational128,
    /// Their signed difference, equal to `u^T H u`.
    pub signed: Rational128,
}

/// Compute nonnegative point components on a complete supplied vector.
/// Needs `2m` work entries for a nonempty pair, where `m` is the codomain size.
pub fn exchange_components(
    windows: ExchangeWindows<'_>,
    input: &[Rational128],
    scratch: &mut [Rational128],
) -> Result<ExchangeComponents, ExchangeError> {
    if input.len() != windows.domain_size() {
        return Err(WideError::DimensionMismatch.into());
    }
    if windows.empty_axis() {
        return Ok(ExchangeComponents {
            plus: Q::ZERO,
            minus: Q::ZERO,
            concentration: Q::ZERO,
            signed: Q::ZERO,
        });
    }
    let m = windows.codomain_size();
    let required = extent(m, 2)?;
    if scratch.len() < required {
        return Err(WideError::DimensionMismatch.into());
    }
    let (left, right) = scratch[..required].split_at_mut(m);
    windows.images(input, left, right)?;
    let metric = windows.metric();
    let concentration = metric
        .quadratic(left)?
        .checked_add(metric.quadratic(right)?)?;
    let cross = TWO.checked_mul(pairing(metric, left, right)?)?;
    let plus = concentration.checked_add(cross)?.checked_div(TWO)?;
    let minus = concentration.checked_sub(cross)?.checked_div(TWO)?;
    if plus < Q::ZERO || minus < Q::ZERO {
        return Err(ExchangeError::Verification);
    }
    Ok(ExchangeComponents {
        plus,
        minus,
        concentration,
        signed: cross,
    })
}

/// Actual signed mixed pairing and its squared concentration comparison.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ExchangeMixedBound {
    /// The unsquared signed mixed value `v^T H u`.
    pub signed: Rational128,
    /// Concentration of `u`.
    pub input_energy: Rational128,
    /// Concentration of `v`.
    pub test_energy: Rational128,
    /// Exact comparison `|v^T H u|^2 <= C(v) C(u)`.
    pub inequality: Bound,
}

fn checked_bound(value: Q, budget: Q) -> Result<Bound, ExchangeError> {
    let bound = Bound::new(value, budget);
    if !bound.within_budget {
        return Err(ExchangeError::Verification);
    }
    Ok(bound)
}

fn make_mixed(
    signed: Q,
    input_energy: Q,
    test_energy: Q,
) -> Result<ExchangeMixedBound, ExchangeError> {
    if input_energy < Q::ZERO || test_energy < Q::ZERO {
        return Err(ExchangeError::Verification);
    }
    Ok(ExchangeMixedBound {
        signed,
        input_energy,
        test_energy,
        inequality: checked_bound(
            signed.checked_mul(signed)?,
            input_energy.checked_mul(test_energy)?,
        )?,
    })
}

/// Verify the signed mixed square without materializing either domain form.
/// Needs `4m` work entries for a nonempty pair.
pub fn exchange_mixed_bound(
    windows: ExchangeWindows<'_>,
    input: &[Rational128],
    test: &[Rational128],
    scratch: &mut [Rational128],
) -> Result<ExchangeMixedBound, ExchangeError> {
    let n = windows.domain_size();
    if input.len() != n || test.len() != n {
        return Err(WideError::DimensionMismatch.into());
    }
    if windows.empty_axis() {
        return make_mixed(Q::ZERO, Q::ZERO, Q::ZERO);
    }
    let m = windows.codomain_size();
    let required = extent(m, 4)?;
    if scratch.len() < required {
        return Err(WideError::DimensionMismatch.into());
    }
    let (u0, rest) = scratch[..required].split_at_mut(m);
    let (u1, rest) = rest.split_at_mut(m);
    let (v0, v1) = rest.split_at_mut(m);
    windows.images(input, u0, u1)?;
    windows.images(test, v0, v1)?;
    let metric = windows.metric();
    let energy_u = metric.quadratic(u0)?.checked_add(metric.quadratic(u1)?)?;
    let energy_v = metric.quadratic(v0)?.checked_add(metric.quadratic(v1)?)?;
    let signed = pairing(metric, v0, u1)?.checked_add(pairing(metric, v1, u0)?)?;
    make_mixed(signed, energy_u, energy_v)
}

/// Squared norm of the checked original-coordinate action and its global budget.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ExchangeNormBound {
    /// Concentration of the supplied vector.
    pub input_energy: Rational128,
    /// Whole-operator concentration constant.
    pub constant: Rational128,
    /// Exact comparison `||T u||_G² <= constant × input_energy`.
    pub inequality: Bound,
}

fn action_scratch(n: usize, m: usize) -> Result<usize, WideError> {
    extent(m, 4)?
        .checked_add(extent(n, 2)?)
        .ok_or(WideError::Overflow)
}

/// Solve the actual equation `G out = H u` and verify the squared norm bound.
/// Requires `out.len() == domain_size` and the action scratch size. A later
/// arithmetic or certificate error can alter the output and scratch.
pub fn exchange_norm_bound(
    exchange: CertifiedExchange<'_>,
    input: &[Rational128],
    out: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<ExchangeNormBound, ExchangeError> {
    let windows = exchange.windows;
    let n = windows.domain_size();
    if input.len() != n || out.len() != n {
        return Err(WideError::DimensionMismatch.into());
    }
    if windows.empty_axis() {
        out.fill(Q::ZERO);
        return Ok(ExchangeNormBound {
            input_energy: Q::ZERO,
            constant: exchange.constant,
            inequality: Bound::new(Q::ZERO, Q::ZERO),
        });
    }
    let m = windows.codomain_size();
    let required = action_scratch(n, m)?;
    if scratch.len() < required {
        return Err(WideError::DimensionMismatch.into());
    }
    let (u0, rest) = scratch[..required].split_at_mut(m);
    let (u1, rest) = rest.split_at_mut(m);
    let (w0, rest) = rest.split_at_mut(m);
    let (w1, rest) = rest.split_at_mut(m);
    let (rhs, solve) = rest.split_at_mut(n);
    windows.images(input, u0, u1)?;
    apply(windows.metric(), u0, w0)?;
    apply(windows.metric(), u1, w1)?;
    let energy = dot(u0, w0)?.checked_add(dot(u1, w1)?)?;
    for (j, value) in rhs.iter_mut().enumerate() {
        *value =
            column_pair(windows.left, j, w1)?.checked_add(column_pair(windows.right, j, w0)?)?;
    }
    if !solve_metric_vector(exchange.domain, rhs, out, solve)? {
        return Err(ExchangeError::Verification);
    }
    let actual = exchange.domain.original().quadratic(out)?;
    if energy < Q::ZERO {
        return Err(ExchangeError::Verification);
    }
    Ok(ExchangeNormBound {
        input_energy: energy,
        constant: exchange.constant,
        inequality: checked_bound(actual, exchange.constant.checked_mul(energy)?)?,
    })
}

/// An independently certified pair and its signed weight.
#[derive(Clone, Copy, Debug)]
pub struct WeightedExchange<'a> {
    /// Sign-preserving coefficient in the actual combined exchange.
    pub weight: Rational128,
    /// Prepared individual pair and global constant.
    pub exchange: CertifiedExchange<'a>,
}

/// Combined mixed and norm budgets for a complete supplied signed family.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct WeightedExchangeBudget {
    /// Signed mixed pairing with absolute weights in its concentration bounds.
    pub mixed: ExchangeMixedBound,
    /// Squared combined norm and the absolute-weight concentration constant.
    pub norm: ExchangeNormBound,
}

fn check_common(
    exchange: CertifiedExchange<'_>,
    domain: PreparedMetric<'_>,
    codomain: PreparedMetric<'_>,
) -> Result<(), ExchangeError> {
    if !same_entries(exchange.domain.original(), domain.original())
        || !same_entries(exchange.windows.metric(), codomain.original())
    {
        return Err(ExchangeError::MetricMismatch);
    }
    Ok(())
}

/// Evaluate the actual signed family and verify its two squared inequalities.
/// The result vector is `Σ w_i T_i u`, computed by one checked solve in the
/// shared domain metric. Budgets use `|w_i|`. The actual original metric
/// entries must agree for all terms, even at zero weight. For a nonempty pair
/// the work size is `6m + 2n`. A late error can alter output and scratch.
pub fn weighted_exchange_budget(
    terms: &[WeightedExchange<'_>],
    domain: PreparedMetric<'_>,
    codomain: PreparedMetric<'_>,
    input: &[Rational128],
    test: &[Rational128],
    out: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<WeightedExchangeBudget, ExchangeError> {
    let n = domain.original().rows();
    let m = codomain.original().rows();
    if [input.len(), test.len(), out.len()] != [n; 3] {
        return Err(WideError::DimensionMismatch.into());
    }
    let mut constant = Q::ZERO;
    for &term in terms {
        check_common(term.exchange, domain, codomain)?;
        constant = constant
            .checked_add(signed_magnitude(term.weight)?.checked_mul(term.exchange.constant)?)?;
    }
    if n == 0 || m == 0 || terms.iter().all(|term| term.weight == Q::ZERO) {
        out.fill(Q::ZERO);
        return Ok(WeightedExchangeBudget {
            mixed: make_mixed(Q::ZERO, Q::ZERO, Q::ZERO)?,
            norm: ExchangeNormBound {
                input_energy: Q::ZERO,
                constant,
                inequality: Bound::new(Q::ZERO, Q::ZERO),
            },
        });
    }
    let required = action_scratch(n, m)?
        .checked_add(extent(m, 2)?)
        .ok_or(WideError::Overflow)?;
    if scratch.len() < required {
        return Err(WideError::DimensionMismatch.into());
    }
    let (u0, rest) = scratch[..required].split_at_mut(m);
    let (u1, rest) = rest.split_at_mut(m);
    let (w0, rest) = rest.split_at_mut(m);
    let (w1, rest) = rest.split_at_mut(m);
    let (v0, rest) = rest.split_at_mut(m);
    let (v1, rest) = rest.split_at_mut(m);
    let (rhs, solve) = rest.split_at_mut(n);
    rhs.fill(Q::ZERO);
    let (mut eu, mut ev, mut signed) = (Q::ZERO, Q::ZERO, Q::ZERO);
    let metric = codomain.original();
    for term in terms.iter().filter(|term| term.weight != Q::ZERO) {
        let windows = term.exchange.windows;
        windows.images(input, u0, u1)?;
        windows.images(test, v0, v1)?;
        apply(metric, u0, w0)?;
        apply(metric, u1, w1)?;
        let weight = signed_magnitude(term.weight)?;
        eu = eu.checked_add(weight.checked_mul(dot(u0, w0)?.checked_add(dot(u1, w1)?)?)?)?;
        ev = ev.checked_add(
            weight.checked_mul(metric.quadratic(v0)?.checked_add(metric.quadratic(v1)?)?)?,
        )?;
        signed = signed.checked_add(
            term.weight
                .checked_mul(dot(v0, w1)?.checked_add(dot(v1, w0)?)?)?,
        )?;
        for (j, value) in rhs.iter_mut().enumerate() {
            let local = column_pair(windows.left, j, w1)?.checked_add(column_pair(
                windows.right,
                j,
                w0,
            )?)?;
            *value = value.checked_add(term.weight.checked_mul(local)?)?;
        }
    }
    if !solve_metric_vector(domain, rhs, out, solve)? {
        return Err(ExchangeError::Verification);
    }
    if signed != dot(test, rhs)? {
        return Err(ExchangeError::Verification);
    }
    let norm = domain.original().quadratic(out)?;
    Ok(WeightedExchangeBudget {
        mixed: make_mixed(signed, eu, ev)?,
        norm: ExchangeNormBound {
            input_energy: eu,
            constant,
            inequality: checked_bound(norm, constant.checked_mul(eu)?)?,
        },
    })
}

fn signed_magnitude(value: Q) -> Result<Q, WideError> {
    if value < Q::ZERO {
        value.checked_neg()
    } else {
        Ok(value)
    }
}

/// A unique supplied label and its actual threshold coordinate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ExchangeIndex {
    /// Unique label in the declared finite inventory.
    pub label: u64,
    /// Exact supplied coordinate compared with the late threshold.
    pub coordinate: Rational128,
}

/// Old values are strictly below the threshold. Equality is late.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ExchangeRegime {
    /// Coordinate strictly below threshold, using certified constant at most two.
    Old,
    /// Coordinate at or above threshold, using certified constant at most one.
    Late,
}

/// Complete finite inventory supplied for one declared X20 comparison context.
pub struct ExchangeInventory<'a> {
    /// Declared source, horizon, index and metric identity.
    pub identity: BudgetIdentity,
    /// Lower coordinate boundary of the late set.
    pub late_threshold: Rational128,
    /// All active labels in strictly increasing label order.
    pub entries: &'a [ExchangeIndex],
}

/// A checked pair associated with a supplied label and declared regime.
#[derive(Clone, Copy, Debug)]
pub struct ClassifiedExchange<'a> {
    /// Declared comparison context of this term.
    pub identity: BudgetIdentity,
    /// The exact label and coordinate this choice belongs to.
    pub index: ExchangeIndex,
    /// The regime selected for this coordinate.
    pub regime: ExchangeRegime,
    /// The nonnegative weighted term of the finite partition.
    pub term: WeightedExchange<'a>,
}

/// The checked old/late mass ledger for a complete supplied family.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct OldLateExchangeBudget {
    /// The supplied context of this verified finite inventory.
    pub identity: BudgetIdentity,
    /// The sum of weights strictly below the threshold.
    pub old_mass: Rational128,
    /// The sum of weights at or above threshold.
    pub late_mass: Rational128,
    /// Total weight of the complete supplied inventory.
    pub total_mass: Rational128,
    /// Exact comparison of `Σ_i w_i c_i` with `late_mass + 2 old_mass`.
    pub concentration: Bound,
}

/// Check exact old/late coverage and the finite nonnegative concentration ledger.
/// `terms` must match every entry of the supplied ordered inventory exactly;
/// both original metrics, regime position, sign of weight, and each certified
/// constant are checked. The inventory establishes completeness relative to
/// supplied labels and exact coordinates.
pub fn old_late_exchange_budget(
    inventory: ExchangeInventory<'_>,
    terms: &[ClassifiedExchange<'_>],
    domain: PreparedMetric<'_>,
    codomain: PreparedMetric<'_>,
) -> Result<OldLateExchangeBudget, ExchangeError> {
    if inventory.entries.len() != terms.len()
        || inventory
            .entries
            .windows(2)
            .any(|pair| pair[0].label >= pair[1].label)
    {
        return Err(ExchangeError::InventoryMismatch);
    }
    let (mut old, mut late, mut actual) = (Q::ZERO, Q::ZERO, Q::ZERO);
    for (&index, term) in inventory.entries.iter().zip(terms) {
        let (expected, ceiling) = if index.coordinate < inventory.late_threshold {
            (ExchangeRegime::Old, TWO)
        } else {
            (ExchangeRegime::Late, Q::ONE)
        };
        if term.identity != inventory.identity
            || index != term.index
            || term.regime != expected
            || term.term.weight < Q::ZERO
            || term.term.exchange.constant > ceiling
        {
            return Err(ExchangeError::InventoryMismatch);
        }
        check_common(term.term.exchange, domain, codomain)?;
        let bucket = if expected == ExchangeRegime::Old {
            &mut old
        } else {
            &mut late
        };
        *bucket = bucket.checked_add(term.term.weight)?;
        actual = actual.checked_add(term.term.weight.checked_mul(term.term.exchange.constant)?)?;
    }
    Ok(OldLateExchangeBudget {
        identity: inventory.identity,
        old_mass: old,
        late_mass: late,
        total_mass: old.checked_add(late)?,
        concentration: checked_bound(actual, late.checked_add(TWO.checked_mul(old)?)?)?,
    })
}
