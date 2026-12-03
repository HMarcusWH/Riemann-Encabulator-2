//! Checked finite power, metric-energy, and terminal budgets.

use crate::{
    metric::PreparedMetric,
    selector::{Bound, Failure, Polarity},
    survivor::{finite_transfer_budget, TransferCell},
    wide::{Rational128, WideError},
};

type Q = Rational128;

/// Caller-declared matching context for comparisons between finite ledgers.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BudgetIdentity {
    pub source: u64,
    pub horizon: u64,
    pub index: u64,
    pub metric: u64,
}

/// Classification of the intended nonnegative sample.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SampleMode {
    Nonnegative,
    PositivePart,
    NegativePart,
}

fn sample(value: Q, mode: SampleMode) -> Result<Q, WideError> {
    match mode {
        SampleMode::Nonnegative if value < Q::ZERO => Err(WideError::InvalidDomain),
        SampleMode::Nonnegative => Ok(value),
        SampleMode::PositivePart => Ok(value.max(Q::ZERO)),
        SampleMode::NegativePart => value.min(Q::ZERO).checked_neg(),
    }
}

fn power(mut base: Q, mut exponent: u64) -> Result<Q, WideError> {
    let mut result = Q::ONE;
    while exponent > 0 {
        if exponent % 2 == 1 {
            result = result.checked_mul(base)?;
        }
        exponent /= 2;
        if exponent > 0 {
            base = base.checked_mul(base)?;
        }
    }
    Ok(result)
}

fn square(value: Q) -> Result<Q, WideError> {
    value.checked_mul(value)
}

fn positive_difference(left: Q, right: Q) -> Result<Q, WideError> {
    if left <= right {
        Ok(Q::ZERO)
    } else {
        left.checked_sub(right)
    }
}

/// The actual mass and moment sums and exact cross-powered Jensen bound.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct JensenBudget {
    pub mass: Rational128,
    pub first_moment: Rational128,
    pub power_moment: Rational128,
    pub inequality: Bound,
}

/// Verify the finite weighted Jensen inequality on the supplied data.
/// The mode determines whether signed observations are clipped first.
pub fn weighted_jensen(
    weights: &[Rational128],
    samples: &[Rational128],
    mode: SampleMode,
    order: u64,
) -> Result<JensenBudget, WideError> {
    if weights.len() != samples.len() {
        return Err(WideError::DimensionMismatch);
    }
    if order == 0
        || weights.iter().any(|&w| w < Q::ZERO)
        || (mode == SampleMode::Nonnegative && samples.iter().any(|&value| value < Q::ZERO))
    {
        return Err(WideError::InvalidDomain);
    }
    let (mut mass, mut first, mut moment) = (Q::ZERO, Q::ZERO, Q::ZERO);
    for (&weight, &value) in weights.iter().zip(samples) {
        if weight == Q::ZERO {
            continue;
        }
        let value = sample(value, mode)?;
        let weighted = weight.checked_mul(value)?;
        mass = mass.checked_add(weight)?;
        first = first.checked_add(weighted)?;
        if order > 1 {
            moment = moment.checked_add(weighted.checked_mul(power(value, order - 1)?)?)?;
        }
    }
    let inequality = if order == 1 {
        moment = first;
        Bound::new(first, first)
    } else if moment == Q::ZERO {
        Bound::new(Q::ZERO, Q::ZERO)
    } else {
        Bound::new(
            power(first, order)?,
            power(mass, order - 1)?.checked_mul(moment)?,
        )
    };
    Ok(JensenBudget {
        mass,
        first_moment: first,
        power_moment: moment,
        inequality,
    })
}

/// The three actual moments and the checked finite weighted Hölder bound.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct MomentInterpolation {
    pub moments: [Rational128; 3],
    pub inequality: Bound,
}

/// Compare positive integer orders `p < r < q` on the same weights and samples.
pub fn moment_interpolate(
    weights: &[Rational128],
    samples: &[Rational128],
    orders: [u64; 3],
) -> Result<MomentInterpolation, WideError> {
    let [p, r, q] = orders;
    if weights.len() != samples.len() {
        return Err(WideError::DimensionMismatch);
    }
    if p == 0 || p >= r || r >= q || weights.iter().chain(samples).any(|&x| x < Q::ZERO) {
        return Err(WideError::InvalidDomain);
    }
    let mut moments = [Q::ZERO; 3];
    for (&w, &x) in weights.iter().zip(samples) {
        if w == Q::ZERO || x == Q::ZERO {
            continue;
        }
        let left = power(x, p)?;
        let center = left.checked_mul(power(x, r - p)?)?;
        let right = center.checked_mul(power(x, q - r)?)?;
        for (total, observed) in moments.iter_mut().zip([left, center, right]) {
            *total = total.checked_add(w.checked_mul(observed)?)?;
        }
    }
    let [low, center, high] = moments;
    let bound = power(low, q - r)?.checked_mul(power(high, r - p)?)?;
    Ok(MomentInterpolation {
        moments,
        inequality: Bound::new(power(center, q - p)?, bound),
    })
}

/// Check the actual real point and lower-plane premise; then return the
/// positive-part squared gap and the support budget. Invalid premises yield
/// no bound. No division by the support coefficient is needed.
pub fn disk_support_bound(
    point: Rational128,
    center: Rational128,
    coefficient: Rational128,
    radius_squared: Rational128,
    lower_plane: Rational128,
) -> Result<Bound, WideError> {
    if radius_squared < Q::ZERO
        || square(point.checked_sub(center)?)? > radius_squared
        || coefficient.checked_mul(point)? < lower_plane
    {
        return Err(WideError::InvalidDomain);
    }
    let gap = positive_difference(lower_plane, coefficient.checked_mul(center)?)?;
    Ok(Bound::new(
        square(gap)?,
        coefficient
            .checked_mul(radius_squared)?
            .checked_mul(coefficient)?,
    ))
}

/// A combined two-polarity finite survivor energy bound. Discrepancy and
/// removed-charge allowances are shared.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BipolarTransfer {
    pub opposed_positive: Rational128,
    pub opposed_negative: Rational128,
    pub shared_discrepancy: Rational128,
    pub shared_removal: Rational128,
    pub energy: Bound,
}

/// Check both polarities on the single actual field. Count the discrepancy
/// allowance and the signed raw-to-survivor removal budget once.
pub fn bipolar_transfer(cells: &[TransferCell]) -> Result<BipolarTransfer, Failure> {
    let positive = finite_transfer_budget(cells, Polarity::Positive)?;
    let negative = finite_transfer_budget(cells, Polarity::Negative)?;
    let total = positive
        .raw_energy
        .value
        .checked_add(negative.raw_energy.value)?;
    let upper = positive
        .opposed_cost
        .checked_add(negative.opposed_cost)?
        .checked_add(positive.discrepancy_budget)?
        .checked_add(positive.removal_budget)?;
    Ok(BipolarTransfer {
        opposed_positive: positive.opposed_cost,
        opposed_negative: negative.opposed_cost,
        shared_discrepancy: positive.discrepancy_budget,
        shared_removal: positive.removal_budget,
        energy: Bound::new(total, upper),
    })
}

/// Actual norms in a single verified metric and the signed offset energy q.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct NormRatio {
    pub total_norm_squared: Rational128,
    pub source_norm_squared: Rational128,
    pub signed_offset_energy: Rational128,
    pub common_factor: Rational128,
    pub total_ratio: Bound,
    pub offset_ratio: Bound,
}

/// Verify F=S+B and a source norm bound with the actual SPD metric.
/// Compare the two quantities after adding one, using a common rational
/// factor. This is a linear comparison of shifted squared energies.
pub fn norm_ratio(
    metric: PreparedMetric<'_>,
    total: &[Rational128],
    source: &[Rational128],
    background: &[Rational128],
    offset: Rational128,
    source_upper: Rational128,
) -> Result<NormRatio, WideError> {
    let gram = metric.original();
    if [total.len(), source.len(), background.len()]
        .iter()
        .any(|&n| n != gram.rows())
    {
        return Err(WideError::DimensionMismatch);
    }
    for ((&f, &s), &b) in total.iter().zip(source).zip(background) {
        if f != s.checked_add(b)? {
            return Err(WideError::InvalidDomain);
        }
    }
    let source_norm_squared = gram.quadratic(source)?;
    if source_upper < Q::ZERO || square(source_upper)? < source_norm_squared {
        return Err(WideError::InvalidDomain);
    }
    let total_norm_squared = gram.quadratic(total)?;
    let signed_offset_energy = gram.quadratic(background)?.checked_sub(offset)?;
    let absolute_offset = if offset < Q::ZERO {
        offset.checked_neg()?
    } else {
        offset
    };
    let common_factor = square(Q::ONE.checked_add(source_upper)?)?
        .checked_mul(Q::ONE.checked_add(absolute_offset)?)?;
    let t = Q::ONE.checked_add(total_norm_squared)?;
    let b = Q::ONE.checked_add(signed_offset_energy.max(Q::ZERO))?;
    Ok(NormRatio {
        total_norm_squared,
        source_norm_squared,
        signed_offset_energy,
        common_factor,
        total_ratio: Bound::new(t, common_factor.checked_mul(b)?),
        offset_ratio: Bound::new(b, common_factor.checked_mul(t)?),
    })
}

/// Exact allocation bound and a lower bound for the larger allocated term.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Allocation {
    pub upper: Bound,
    pub larger_term_lower: Rational128,
}

/// Independently validate a norm-first comparison and calculate its
/// allocation inequality with the actual source and background vectors.
pub fn allocation(
    metric: PreparedMetric<'_>,
    total: &[Rational128],
    source: &[Rational128],
    background: &[Rational128],
    offset: Rational128,
    source_upper: Rational128,
) -> Result<Allocation, WideError> {
    let data = norm_ratio(metric, total, source, background, offset, source_upper)?;
    let two = Q::from_i128(2);
    let absolute = if offset < Q::ZERO {
        offset.checked_neg()?
    } else {
        offset
    };
    let upper = data
        .source_norm_squared
        .checked_add(data.signed_offset_energy.max(Q::ZERO))?
        .checked_add(absolute)?
        .checked_mul(two)?;
    let allowance = positive_difference(data.total_norm_squared, absolute.checked_mul(two)?)?;
    Ok(Allocation {
        upper: Bound::new(data.total_norm_squared, upper),
        larger_term_lower: allowance.checked_div(Q::from_i128(4))?,
    })
}

/// Two checked scalar energies with the same declared comparison context.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct HorizonBudget {
    pub identity: BudgetIdentity,
    pub displacement: Rational128,
    pub rate: Rational128,
}

/// Compare the actual signed displacement budgets only at matching identity
/// and rate. Both candidate and baseline are required to be nonnegative.
pub fn check_horizon_transfer(
    source: HorizonBudget,
    target: HorizonBudget,
) -> Result<bool, WideError> {
    if source.identity != target.identity
        || source.rate != target.rate
        || source.rate < Q::ZERO
        || source.displacement < Q::ZERO
        || target.displacement < Q::ZERO
    {
        return Err(WideError::InvalidDomain);
    }
    Ok(target.displacement <= source.displacement)
}

/// Actual finite multiplicity comparison with positive rational power orders.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Tradeoff {
    pub point: Rational128,
    pub radius: Rational128,
    pub amplitude: Rational128,
    pub coefficient: Rational128,
    pub force: Rational128,
    pub residual: Rational128,
    /// Positive numerator of the two exponents p,m.
    pub orders: [u64; 2],
    /// The common positive denominator of p,m.
    pub denominator: u64,
}

fn validate_tradeoff(input: Tradeoff, exponent_cap: u64) -> Result<(), WideError> {
    let [p, m] = input.orders;
    if input.point <= Q::ZERO
        || input.radius < input.point
        || input.amplitude <= Q::ZERO
        || input.coefficient <= Q::ZERO
        || input.force < Q::ZERO
        || input.residual < Q::ZERO
        || p == 0
        || p >= m
        || input.denominator == 0
    {
        return Err(WideError::InvalidDomain);
    }
    if exponent_cap < m.max(input.denominator) {
        return Err(WideError::Overflow);
    }
    Ok(())
}

/// Check the balance guard via integer powers, including fractional orders.
/// This guard alone does not verify the additive tradeoff premise.
pub fn power_guard_holds(input: Tradeoff, exponent_cap: u64) -> Result<bool, WideError> {
    validate_tradeoff(input, exponent_cap)?;
    if input.force == Q::ZERO {
        return Ok(true);
    }
    let twice = input
        .coefficient
        .checked_mul(input.force)?
        .checked_mul(Q::from_i128(2))?;
    let lhs = power(twice, input.denominator)?
        .checked_mul(power(input.point, input.orders[1] - input.orders[0])?)?;
    Ok(lhs <= power(input.amplitude, input.denominator)?)
}

/// Check a supplied positive rational root exactly before evaluating the
/// additive premise. Returns the certified lower residual bound when the
/// actual premise and balance both hold. Use `root=point` for integer orders.
pub fn balanced_tradeoff(
    input: Tradeoff,
    root: Rational128,
    exponent_cap: u64,
) -> Result<Option<Rational128>, WideError> {
    validate_tradeoff(input, exponent_cap)?;
    if root <= Q::ZERO || power(root, input.denominator)? != input.point {
        return Err(WideError::InvalidDomain);
    }
    let low = input.amplitude.checked_mul(power(root, input.orders[0])?)?;
    let high = if input.force == Q::ZERO {
        Q::ZERO
    } else {
        input
            .coefficient
            .checked_mul(input.force)?
            .checked_mul(power(root, input.orders[1])?)?
    };
    let half = low.checked_div(Q::from_i128(2))?;
    if high > half || low > input.residual.checked_add(high)? {
        return Ok(None);
    }
    Ok(Some(half))
}

/// Verify both actual terminal premises and return the squared adjusted
/// barrier. A zero window length is valid and requires no division.
pub fn terminal_barrier(
    barrier: Rational128,
    memory: Rational128,
    terminal: Rational128,
    length: Rational128,
    energy: Rational128,
) -> Result<Bound, WideError> {
    if [memory, terminal, length, energy]
        .iter()
        .any(|&value| value < Q::ZERO)
    {
        return Err(WideError::InvalidDomain);
    }
    let required = positive_difference(barrier, memory)?;
    let available = length.checked_mul(energy)?;
    if terminal < required || square(terminal)? > available {
        return Err(WideError::InvalidDomain);
    }
    Ok(Bound::new(square(required)?, available))
}

/// An exact rational root supplied for an oriented nonnegative power.
/// The root witnesses the denominator of the order on the selected part.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SelectedPower {
    pub observation: Rational128,
    pub mode: SampleMode,
    pub root: Rational128,
    pub numerator: u64,
    pub denominator: u64,
}

fn positive_power(input: SelectedPower, cap: u64) -> Result<(Q, Q, Q), WideError> {
    if input.denominator == 0 || input.numerator <= input.denominator || input.root < Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    if input.numerator > cap {
        return Err(WideError::Overflow);
    }
    let base = sample(input.observation, input.mode)?;
    if power(input.root, input.denominator)? != base {
        return Err(WideError::InvalidDomain);
    }
    let result = power(input.root, input.numerator)?;
    let reciprocal = Q::new(i128::from(input.denominator), i128::from(input.numerator))?;
    Ok((base, result, reciprocal))
}

/// Verify Young's inequality for two actual selected parts and rational
/// conjugate orders. Both roots and the conjugacy relation are checked
/// exactly. Roots that cannot be represented use a separately reviewed
/// enclosure profile.
pub fn selected_young(
    left: SelectedPower,
    right: SelectedPower,
    exponent_cap: u64,
) -> Result<Bound, WideError> {
    let (a, a_power, p_inv) = positive_power(left, exponent_cap)?;
    let (b, b_power, q_inv) = positive_power(right, exponent_cap)?;
    if p_inv.checked_add(q_inv)? != Q::ONE {
        return Err(WideError::InvalidDomain);
    }
    let allowance = p_inv
        .checked_mul(a_power)?
        .checked_add(q_inv.checked_mul(b_power)?)?;
    Ok(Bound::new(a.checked_mul(b)?, allowance))
}
