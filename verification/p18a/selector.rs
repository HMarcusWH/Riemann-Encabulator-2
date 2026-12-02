//! Verification-only P18a finite selector algebra using the pinned Rational type.

#![no_std]
#![forbid(unsafe_code)]

use riemann_encabulator::rational::Rational;
use riemann_encabulator::Error;

const ZERO: Rational = Rational::ZERO;
const TWO: Rational = Rational::from_integer(2);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Failure {
    Shape,
    Polarity,
    Height,
    NegativeWeight,
    Arithmetic(Error),
}

impl From<Error> for Failure {
    fn from(error: Error) -> Self {
        Self::Arithmetic(error)
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Polarity {
    Positive,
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
    fn select(self, value: Rational) -> Result<Rational, Failure> {
        match self {
            Self::Positive => Ok(value.max(ZERO)),
            Self::Negative => Ok(value.min(ZERO).checked_neg()?),
        }
    }
}

/// A signed selected-energy change and a budget on its absolute value.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct EnergyChange {
    pub change: Rational,
    pub budget: Rational,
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
    pub value: Rational,
    pub budget: Rational,
    pub within_budget: bool,
}

impl Bound {
    fn new(value: Rational, budget: Rational) -> Self {
        Self {
            value,
            budget,
            within_budget: value >= ZERO && value <= budget,
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Opposed {
    pub charge: Rational,
    pub discrepancy: Rational,
    pub cost: Rational,
    pub remainder: Bound,
}

fn absolute(value: Rational) -> Result<Rational, Failure> {
    if value < ZERO {
        return Ok(value.checked_neg()?);
    }
    Ok(value)
}

fn check_height(left: Rational, right: Rational, height: Rational) -> Result<(), Failure> {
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

fn weighted_square(weight: Rational, value: Rational) -> Result<Rational, Failure> {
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
    let selected_square = excess.checked_mul(excess)?;
    let bound = discrepancy.checked_mul(discrepancy)?;
    // The pinned quadrant result and the difference-of-squares identity yield
    // 4[e]_+[-o]_+ = max([e-o]_+^2 - (e+o)^2, 0).
    let remainder = selected_square.min(bound);
    let cost = selected_square.checked_sub(remainder)?;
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
    let (e, o) = match polarity {
        Polarity::Positive => (e, o),
        Polarity::Negative => (o, e),
    };
    Ok((e.checked_sub(o)?, e.checked_add(o)?))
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

#[cfg(test)]
mod tests {
    use super::*;

    const POSITIVE: Polarity = Polarity::Positive;
    const NEGATIVE: Polarity = Polarity::Negative;
    const OVERFLOW: Failure = Failure::Arithmetic(Error::Overflow);

    fn integer(value: i64) -> Rational {
        Rational::from_integer(value)
    }

    #[test]
    fn factored_change_avoids_squaring_large_inputs() {
        let left = integer(3_100_000_001);
        let right = integer(3_100_000_000);
        assert_eq!(left.checked_mul(left), Err(Error::Overflow));
        assert_eq!(right.checked_mul(right), Err(Error::Overflow));
        let out = positive_square_change(left, right, left).unwrap();
        assert_eq!(out.change, integer(6_200_000_001));
        assert_eq!(out.budget, integer(6_200_000_002));
        assert!(out.within_budget);
        assert_eq!(
            positive_square_change(left, left, left),
            EnergyChange::new(ZERO, ZERO)
        );
    }

    #[test]
    fn energy_accepts_signed_weights_and_fixed_negative_polarity() {
        let weights = [integer(-2), integer(3)];
        let left = [integer(-2), integer(1)];
        let right = [ZERO, integer(-1)];
        let heights = [integer(2), integer(1)];
        assert_eq!(
            signed_selector_comparison(&weights, &left, &right, &heights, NEGATIVE),
            EnergyChange::new(integer(-11), integer(28)),
        );
        assert_eq!(
            signed_selector_comparison(&weights, &left, &right, &heights, POSITIVE),
            EnergyChange::new(integer(3), integer(28)),
        );
    }

    #[test]
    fn distance_rejects_the_signed_weight_counterexample() {
        // With weight -1 the selected and raw squared distances are -1 and -4.
        let weights = [integer(-1)];
        let left = [integer(-1)];
        let right = [integer(1)];
        assert_eq!(
            weighted_selector_distance(&weights, &left, &right, POSITIVE),
            Err(Failure::NegativeWeight),
        );
        assert_eq!(
            weighted_opposed_remainder(&weights, &left, &right, POSITIVE),
            Err(Failure::NegativeWeight),
        );
        let weights = [integer(1)];
        assert_eq!(
            weighted_selector_distance(&weights, &left, &right, POSITIVE),
            Ok(Bound::new(integer(1), integer(4))),
        );
        let (left, right, height) = (integer(2), integer(1), integer(2));
        assert_eq!(
            positive_square_change(left, right, height).unwrap().change,
            integer(3)
        );
        assert_eq!(
            weighted_selector_distance(&weights, &[left], &[right], POSITIVE)
                .unwrap()
                .value,
            integer(1),
        );
    }

    #[test]
    fn heights_and_shapes_are_validated_before_arithmetic() {
        let huge = integer(i64::MAX);
        assert_eq!(
            signed_selector_comparison(
                &[huge, ZERO],
                &[huge, integer(1)],
                &[ZERO, ZERO],
                &[huge, ZERO],
                POSITIVE,
            ),
            Err(Failure::Height),
        );
        assert_eq!(
            positive_square_change(ZERO, ZERO, integer(-1)),
            Err(Failure::Height)
        );
        assert_eq!(
            signed_selector_comparison(&[ZERO], &[], &[], &[], POSITIVE),
            Err(Failure::Shape),
        );
        assert_eq!(Polarity::try_from(0), Err(Failure::Polarity));
        assert_eq!(Polarity::try_from(2), Err(Failure::Polarity));
    }

    #[test]
    fn minimum_absolute_value_has_a_typed_overflow() {
        let min = integer(i64::MIN);
        let right = Rational::new(-1, 2).unwrap();
        // The selected change is zero and the bound is |MIN|, which cannot fit.
        assert_eq!(
            signed_selector_comparison(&[min], &[ZERO], &[right], &[integer(1)], POSITIVE),
            Err(OVERFLOW),
        );
        assert_eq!(
            positive_square_change(min, ZERO, integer(i64::MAX)),
            Err(Failure::Height)
        );
        assert_eq!(
            weighted_selector_distance(&[ZERO], &[min], &[integer(1)], NEGATIVE),
            Ok(Bound::new(ZERO, ZERO)),
        );
    }

    #[test]
    fn balanced_opposition_forces_four_in_one_orientation() {
        let e = integer(1);
        let o = integer(-1);
        let out = opposed_product(e, o, POSITIVE).unwrap();
        assert_eq!(out.charge, integer(2));
        assert_eq!(out.discrepancy, ZERO);
        assert_eq!(out.cost, integer(4));
        assert_eq!(out.remainder, Bound::new(ZERO, ZERO));
        let swapped = opposed_product(e, o, NEGATIVE).unwrap();
        assert_eq!(swapped.charge, integer(-2));
        assert_eq!(swapped.cost, ZERO);
        assert_eq!(swapped, opposed_product(o, e, POSITIVE).unwrap());
    }

    #[test]
    fn weighted_remainder_avoids_unneeded_unweighted_squares() {
        let magnitude = integer(3_100_000_000);
        let weight = Rational::new(1, 1_000_000_000).unwrap();
        assert_eq!(opposed_product(magnitude, ZERO, POSITIVE), Err(OVERFLOW));
        assert_eq!(
            weighted_opposed_remainder(&[weight], &[magnitude], &[ZERO], POSITIVE),
            Ok(Bound::new(integer(9_610_000_000), integer(9_610_000_000))),
        );
        assert_eq!(
            weighted_opposed_remainder(
                &[Rational::ONE],
                &[magnitude],
                &[magnitude.checked_neg().unwrap()],
                POSITIVE,
            ),
            Ok(Bound::new(ZERO, ZERO)),
        );
    }

    #[test]
    fn an_empty_family_returns_exact_zero() {
        assert_eq!(
            signed_selector_comparison(&[], &[], &[], &[], NEGATIVE),
            EnergyChange::new(ZERO, ZERO),
        );
        assert_eq!(
            weighted_selector_distance(&[], &[], &[], NEGATIVE),
            Ok(Bound::new(ZERO, ZERO))
        );
        assert_eq!(
            weighted_opposed_remainder(&[], &[], &[], NEGATIVE),
            Ok(Bound::new(ZERO, ZERO))
        );
    }
}
