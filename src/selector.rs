//! Exact finite selector and opposed-sign comparisons with wide rationals.

use core::fmt;

use crate::wide::{Rational128 as Rational, WideError};

const ZERO: Rational = Rational::ZERO;
const TWO: Rational = Rational::from_i128(2);

/// Errors in the finite selector, transfer, and calibration operations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Failure {
    /// A finite family uses slices of different lengths.
    Shape,
    /// A polarity other than `1` or `-1` was supplied.
    Polarity,
    /// The height is negative or does not bound both supplied magnitudes.
    Height,
    /// A weighted bound that requires nonnegative weights received a negative one.
    NegativeWeight,
    /// The supplied counts do not partition the original population.
    CountConservation,
    /// The supplied charges do not agree with the corresponding signed counts.
    ChargeConservation,
    /// A checked exact arithmetic operation failed.
    Arithmetic(WideError),
}

impl fmt::Display for Failure {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Shape => out.write_str("finite family lengths differ"),
            Self::Polarity => out.write_str("polarity must be 1 or -1"),
            Self::Height => out.write_str("height must bound both magnitudes"),
            Self::NegativeWeight => out.write_str("weight must be nonnegative"),
            Self::CountConservation => out.write_str("population counts do not agree"),
            Self::ChargeConservation => out.write_str("signed charges do not agree"),
            Self::Arithmetic(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for Failure {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Arithmetic(error) => Some(error),
            _ => None,
        }
    }
}

impl From<WideError> for Failure {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// Fixed orientation for a one-sided selection over a finite family.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Polarity {
    /// Select `max(value, 0)`.
    Positive,
    /// Select `max(-value, 0)`.
    Negative,
}

impl TryFrom<i8> for Polarity {
    type Error = Failure;

    fn try_from(value: i8) -> Result<Self, Self::Error> {
        match value {
            1 => Ok(Self::Positive),
            -1 => Ok(Self::Negative),
            _ => Err(Failure::Polarity),
        }
    }
}

impl Polarity {
    fn orient(self, left: Rational, right: Rational) -> (Rational, Rational) {
        match self {
            Self::Positive => (left, right),
            Self::Negative => (right, left),
        }
    }

    pub(crate) fn select(self, value: Rational) -> Result<Rational, Failure> {
        match self {
            Self::Positive => Ok(value.max(ZERO)),
            Self::Negative => Ok(value.min(ZERO).checked_neg()?),
        }
    }
}

/// A signed selected-energy change and a budget on its absolute value.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct EnergyChange {
    /// Weighted selected energy on the left minus that on the right.
    pub change: Rational,
    /// Upper bound for the magnitude of the change.
    pub budget: Rational,
    /// The result of comparing the exact change magnitude with the budget.
    pub within_budget: bool,
}

impl EnergyChange {
    fn new(change: Rational, budget: Rational) -> Result<Self, Failure> {
        Ok(Self {
            change,
            budget,
            within_budget: budget >= ZERO && change >= budget.checked_neg()? && change <= budget,
        })
    }
}

/// A comparison of two nonnegative quantities, with their exact inequality result.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Bound {
    /// The quantity being bounded.
    pub value: Rational,
    /// Its upper bound.
    pub budget: Rational,
    /// The result of checking `0 <= value <= budget`.
    pub within_budget: bool,
}

impl Bound {
    pub(crate) fn new(value: Rational, budget: Rational) -> Self {
        Self {
            value,
            budget,
            within_budget: value >= ZERO && value <= budget,
        }
    }
}

/// Oriented charge, discrepancy, and its opposed-sign decomposition.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Opposed {
    /// Difference of the deviations in the selected order.
    pub charge: Rational,
    /// Sum of both deviations.
    pub discrepancy: Rational,
    /// Four times the opposed positive and negative parts.
    pub cost: Rational,
    /// The selected charge square minus the cost, bounded by discrepancy squared.
    pub remainder: Bound,
}

pub(crate) fn absolute(value: Rational) -> Result<Rational, Failure> {
    if value < ZERO {
        return Ok(value.checked_neg()?);
    }
    Ok(value)
}

pub(crate) fn check_height(
    left: Rational,
    right: Rational,
    height: Rational,
) -> Result<(), Failure> {
    if height < ZERO {
        return Err(Failure::Height);
    }
    let lower = height.checked_neg()?;
    if left < lower || left > height || right < lower || right > height {
        return Err(Failure::Height);
    }
    Ok(())
}

fn weighted_change(
    weight: Rational,
    left: Rational,
    right: Rational,
    height: Rational,
    polarity: Polarity,
) -> Result<(Rational, Rational), Failure> {
    if weight == ZERO || left == right {
        return Ok((ZERO, ZERO));
    }
    let selected_left = polarity.select(left)?;
    let selected_right = polarity.select(right)?;
    let change = if selected_left == selected_right {
        ZERO
    } else {
        // A small difference of large squares can fit without both squares fitting.
        weight
            .checked_mul(selected_left.checked_sub(selected_right)?)?
            .checked_mul(selected_left.checked_add(selected_right)?)?
    };
    let scaled = weight
        .checked_mul(height)?
        .checked_mul(left.checked_sub(right)?)?
        .checked_mul(TWO)?;
    Ok((change, absolute(scaled)?))
}

/// Compare positive-part squares over the supplied symmetric height interval.
/// The algebraic change is left minus right.
pub fn positive_square_change(
    left: Rational,
    right: Rational,
    height: Rational,
) -> Result<EnergyChange, Failure> {
    check_height(left, right, height)?;
    let (change, budget) = weighted_change(Rational::ONE, left, right, height, Polarity::Positive)?;
    EnergyChange::new(change, budget)
}

/// Compare signed energies with one fixed polarity and a height per observation.
pub fn signed_selector_comparison(
    weights: &[Rational],
    left: &[Rational],
    right: &[Rational],
    heights: &[Rational],
    polarity: Polarity,
) -> Result<EnergyChange, Failure> {
    let n = weights.len();
    if [left.len(), right.len(), heights.len()] != [n; 3] {
        return Err(Failure::Shape);
    }
    for ((&left, &right), &height) in left.iter().zip(right).zip(heights) {
        check_height(left, right, height)?;
    }
    let mut change = ZERO;
    let mut budget = ZERO;
    for (((&weight, &left), &right), &height) in weights.iter().zip(left).zip(right).zip(heights) {
        let (term, local_budget) = weighted_change(weight, left, right, height, polarity)?;
        change = change.checked_add(term)?;
        budget = budget.checked_add(local_budget)?;
    }
    EnergyChange::new(change, budget)
}

fn check_nonnegative_weights(
    weights: &[Rational],
    left: usize,
    right: usize,
) -> Result<(), Failure> {
    if left != weights.len() || right != weights.len() {
        return Err(Failure::Shape);
    }
    if weights.iter().any(|&weight| weight < ZERO) {
        return Err(Failure::NegativeWeight);
    }
    Ok(())
}

pub(crate) fn weighted_square(weight: Rational, value: Rational) -> Result<Rational, Failure> {
    Ok(weight.checked_mul(value)?.checked_mul(value)?)
}

/// Compare weighted squared distances under one-sided selection.
pub fn weighted_selector_distance(
    weights: &[Rational],
    left: &[Rational],
    right: &[Rational],
    polarity: Polarity,
) -> Result<Bound, Failure> {
    check_nonnegative_weights(weights, left.len(), right.len())?;
    let mut selected = ZERO;
    let mut raw = ZERO;
    for ((&weight, &left), &right) in weights.iter().zip(left).zip(right) {
        if weight == ZERO || left == right {
            continue;
        }
        let difference = polarity
            .select(left)?
            .checked_sub(polarity.select(right)?)?;
        selected = selected.checked_add(weighted_square(weight, difference)?)?;
        raw = raw.checked_add(weighted_square(weight, left.checked_sub(right)?)?)?;
    }
    Ok(Bound::new(selected, raw))
}

/// Evaluate the oriented product and its exact remainder.
/// The charge uses `e - o` for positive polarity and `o - e` for negative polarity.
pub fn opposed_product(e: Rational, o: Rational, polarity: Polarity) -> Result<Opposed, Failure> {
    let (charge, discrepancy) = oriented_balances(e, o, polarity)?;
    let excess = charge.max(ZERO);
    let bound = weighted_square(Rational::ONE, discrepancy)?;
    // The pinned quadrant result and the difference-of-squares identity yield
    // 4[e]_+[-o]_+ = max([e-o]_+^2 - (e+o)^2, 0).
    let remainder = if discrepancy >= excess.checked_neg()? && discrepancy <= excess {
        bound
    } else {
        weighted_square(Rational::ONE, excess)?
    };
    let cost = weighted_opposed_cost(Rational::ONE, e, o, polarity)?;
    Ok(Opposed {
        charge,
        discrepancy,
        cost,
        remainder: Bound::new(remainder, bound),
    })
}

fn oriented_balances(
    e: Rational,
    o: Rational,
    polarity: Polarity,
) -> Result<(Rational, Rational), Failure> {
    let (e, o) = polarity.orient(e, o);
    Ok((e.checked_sub(o)?, e.checked_add(o)?))
}

pub(crate) fn weighted_opposed_cost(
    weight: Rational,
    e: Rational,
    o: Rational,
    polarity: Polarity,
) -> Result<Rational, Failure> {
    let (e, o) = polarity.orient(e, o);
    if e <= ZERO || o >= ZERO || weight == ZERO {
        return Ok(ZERO);
    }
    Ok(weight
        .checked_mul(e)?
        .checked_mul(o)?
        .checked_mul(Rational::from_i128(-4))?)
}

/// Sum the exact nonnegative remainders and their discrepancy-square budgets.
pub fn weighted_opposed_remainder(
    weights: &[Rational],
    e: &[Rational],
    o: &[Rational],
    polarity: Polarity,
) -> Result<Bound, Failure> {
    check_nonnegative_weights(weights, e.len(), o.len())?;
    let mut remainder = ZERO;
    let mut budget = ZERO;
    for ((&weight, &e), &o) in weights.iter().zip(e).zip(o) {
        if weight == ZERO {
            continue;
        }
        let (charge, discrepancy) = oriented_balances(e, o, polarity)?;
        let selected = charge.max(ZERO);
        let local_budget = weighted_square(weight, discrepancy)?;
        // Compare magnitudes before squaring. A large selected square is
        // unnecessary when the discrepancy square gives the minimum.
        let local_remainder = if discrepancy >= selected.checked_neg()? && discrepancy <= selected {
            local_budget
        } else {
            weighted_square(weight, selected)?
        };
        remainder = remainder.checked_add(local_remainder)?;
        budget = budget.checked_add(local_budget)?;
    }
    Ok(Bound::new(remainder, budget))
}
