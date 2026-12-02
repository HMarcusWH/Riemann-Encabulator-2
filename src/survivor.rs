//! Scalar survivor conservation and finite signed-energy transfer.

use crate::selector::{
    absolute, check_height, weighted_opposed_cost, weighted_square, Bound, Failure, Polarity,
};
use crate::wide::{Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;
const TWO: Rational128 = Rational128::from_i128(2);

/// Supplied counts for a cell with labels of charge `+1` or `-1`.
///
/// The survivors are partitioned by sign, so `original = removed + positive + negative`.
/// The original count must fit in a signed wide integer.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PopulationCounts {
    /// Total before removal.
    pub original: u128,
    /// Total removed, including any removed partners.
    pub removed: u128,
    /// Remaining positive labels.
    pub positive: u128,
    /// Remaining negative labels.
    pub negative: u128,
}

/// Exact conservation terms for one complete count partition.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ConservationTerms {
    /// The unclamped survivor center `(reference_mass − removed) / 2`.
    pub center: Rational128,
    /// Positive survivor count minus the center.
    pub even_deviation: Rational128,
    /// Negative survivor count minus the center.
    pub odd_deviation: Rational128,
    /// Difference of the deviations, equal to `positive − negative`.
    pub survivor_charge: Rational128,
    /// Sum of the deviations, equal to `original − reference_mass`.
    pub discrepancy: Rational128,
}

fn check_counts(counts: PopulationCounts) -> Result<i128, Failure> {
    if counts
        .original
        .checked_sub(counts.removed)
        .and_then(|survivors| survivors.checked_sub(counts.positive))
        != Some(counts.negative)
    {
        return Err(Failure::CountConservation);
    }
    i128::try_from(counts.original).map_err(|_| WideError::Overflow.into())
}

/// Check the total and return the exact centered deviations and conservation terms.
///
/// `reference_mass` is supplied exact data. A negative center is allowed. The
/// checks apply to scalar counts, while label identities and removal coverage
/// belong to the separate label-verification contract.
pub fn conservation_terms(
    counts: PopulationCounts,
    reference_mass: Rational128,
) -> Result<ConservationTerms, Failure> {
    let original = check_counts(counts)?;
    exact_terms(counts, original, reference_mass)
}

fn exact_terms(
    counts: PopulationCounts,
    original: i128,
    reference_mass: Rational128,
) -> Result<ConservationTerms, Failure> {
    // The checked partition puts each count in 0..=original, which fits i128.
    let positive = Rational128::from_i128(counts.positive as i128);
    let negative = Rational128::from_i128(counts.negative as i128);
    let removed = Rational128::from_i128(counts.removed as i128);
    let center = reference_mass.checked_sub(removed)?.checked_div(TWO)?;
    Ok(ConservationTerms {
        center,
        even_deviation: positive.checked_sub(center)?,
        odd_deviation: negative.checked_sub(center)?,
        survivor_charge: positive.checked_sub(negative)?,
        discrepancy: Rational128::from_i128(original).checked_sub(reference_mass)?,
    })
}

/// Exact supplied data for one cell of a finite local transfer.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransferCell {
    /// Original, removed, and surviving counts for this cell.
    pub counts: PopulationCounts,
    /// Expected mass before removal.
    pub reference_mass: Rational128,
    /// Signed charge of the original labels.
    pub raw_charge: i128,
    /// Signed charge of every removed label in the cell.
    pub removed_charge: i128,
    /// A nonnegative upper bound on the absolute raw and survivor charges.
    pub height: Rational128,
    /// A nonnegative weight for this cell.
    pub weight: Rational128,
}

/// Exact components of the finite upper bound for raw selected energy.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransferBudget {
    /// Weighted sum of the oriented opposed-sign costs.
    pub opposed_cost: Rational128,
    /// Weighted sum of squared discrepancies.
    pub discrepancy_budget: Rational128,
    /// Weighted sum of `2 × height × |removed_charge|`.
    pub removal_budget: Rational128,
    /// Raw selected energy compared with the sum of the three budget terms.
    pub raw_energy: Bound,
}

fn charge_matches_count(charge: i128, count: u128) -> bool {
    let magnitude = charge.unsigned_abs();
    magnitude <= count && magnitude % 2 == count % 2
}

fn check_cell(cell: &TransferCell) -> Result<(), Failure> {
    let counts = cell.counts;
    check_counts(counts)?;
    // The checked partition makes both casts exact and their difference bounded.
    let survivor_charge = counts.positive as i128 - counts.negative as i128;
    if !charge_matches_count(cell.raw_charge, counts.original)
        || !charge_matches_count(cell.removed_charge, counts.removed)
        || cell.removed_charge.checked_add(survivor_charge) != Some(cell.raw_charge)
    {
        return Err(Failure::ChargeConservation);
    }
    if cell.weight < ZERO {
        return Err(Failure::NegativeWeight);
    }
    check_height(
        Rational128::from_i128(cell.raw_charge),
        Rational128::from_i128(survivor_charge),
        cell.height,
    )
}

/// Bound finite raw selected energy under one fixed polarity.
///
/// Every cell is checked for its count partition, feasible signed charges,
/// charge conservation, nonnegative weight, and valid height. The transfer
/// uses local removed charges before taking magnitudes. Its scalar values
/// depend on the caller's label partition, including removed partners.
/// The empty family has exact zero energy and budget.
pub fn finite_transfer_budget(
    cells: &[TransferCell],
    polarity: Polarity,
) -> Result<TransferBudget, Failure> {
    for cell in cells {
        check_cell(cell)?;
    }

    let mut raw = ZERO;
    let mut opposed = ZERO;
    let mut discrepancy = ZERO;
    let mut removal = ZERO;
    for cell in cells.iter().filter(|cell| cell.weight != ZERO) {
        let weight = cell.weight;
        let terms = exact_terms(
            cell.counts,
            cell.counts.original as i128,
            cell.reference_mass,
        )?;
        let selected_raw = polarity.select(Rational128::from_i128(cell.raw_charge))?;
        raw = raw.checked_add(weighted_square(weight, selected_raw)?)?;
        opposed = opposed.checked_add(weighted_opposed_cost(
            weight,
            terms.even_deviation,
            terms.odd_deviation,
            polarity,
        )?)?;
        discrepancy = discrepancy.checked_add(weighted_square(weight, terms.discrepancy)?)?;
        let local_removal = weight
            .checked_mul(Rational128::from_i128(cell.removed_charge))?
            .checked_mul(cell.height)?
            .checked_mul(TWO)?;
        removal = removal.checked_add(absolute(local_removal)?)?;
    }
    let budget = opposed.checked_add(discrepancy)?.checked_add(removal)?;
    Ok(TransferBudget {
        opposed_cost: opposed,
        discrepancy_budget: discrepancy,
        removal_budget: removal,
        raw_energy: Bound::new(raw, budget),
    })
}
