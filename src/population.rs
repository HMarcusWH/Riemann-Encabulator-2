//! Complete finite cell, fingerprint, and removal ledgers.

use core::fmt;

use crate::{
    energy_bounds::{bipolar_transfer, BipolarTransfer},
    selector::{absolute, Failure, Polarity},
    survivor::{conservation_terms, ConservationTerms, PopulationCounts, TransferCell},
    wide::{Rational128, WideError},
};

type Q = Rational128;

/// Failure to check the supplied finite population.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PopulationError {
    /// Cells fail to partition the declared regions or cross the split threshold.
    InvalidPartition,
    /// A label lies outside its declared cell or has an unknown fingerprint.
    InvalidMembership,
    /// A label ID occurs more than once in the universe.
    DuplicateId,
    /// Reference keys, normalization, or a cell's expected mass are invalid.
    InvalidReference,
    /// Removal coverage, nonreuse, or a paired cancellation premise fails.
    InvalidRemoval,
    /// Exact arithmetic or caller workspace failure.
    Arithmetic(WideError),
    /// A failed inherited scalar transfer check.
    Transfer(Failure),
}

impl fmt::Display for PopulationError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::InvalidPartition => out.write_str("invalid finite cell partition"),
            Self::InvalidMembership => out.write_str("invalid finite label membership"),
            Self::DuplicateId => out.write_str("duplicate finite label ID"),
            Self::InvalidReference => out.write_str("invalid fingerprint reference"),
            Self::InvalidRemoval => out.write_str("invalid finite removal ledger"),
            Self::Arithmetic(error) => error.fmt(out),
            Self::Transfer(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for PopulationError {}

impl From<WideError> for PopulationError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<Failure> for PopulationError {
    fn from(error: Failure) -> Self {
        Self::Transfer(error)
    }
}

/// A half-open integer interval `[lo, hi)`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct IntegerRegion {
    pub lo: i128,
    pub hi: i128,
}

/// Ownership of a cell at an optional old/late threshold.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ThresholdSide {
    /// The entire half-open interval lies below the threshold.
    Old,
    /// The lower endpoint is at or above the threshold.
    Late,
}

/// A declared partition cell with exact reference mass and transfer weight.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PopulationCell {
    pub region: IntegerRegion,
    pub reference_mass: Q,
    pub weight: Q,
}

/// One supplied label and its claimed position in the partition.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PopulationLabel {
    pub id: u64,
    pub coordinate: i128,
    pub cell: usize,
    pub fingerprint: u64,
    pub polarity: Polarity,
}

/// One entry of the complete common fingerprint reference vector.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FingerprintReference {
    pub fingerprint: u64,
    pub density: Q,
}

/// One target and its optional actually spent partner.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RemovalRecord {
    pub target: u64,
    pub spent_partner: Option<u64>,
    /// Require and record cancellation in the same partition cell.
    pub credit_local_cancellation: bool,
}

/// Complete supplied finite population and reference ledger.
#[derive(Clone, Copy, Debug)]
pub struct PopulationInput<'a> {
    /// Ordered disjoint declared regions, covered exactly by the cells.
    pub regions: &'a [IntegerRegion],
    pub cells: &'a [PopulationCell],
    pub labels: &'a [PopulationLabel],
    /// Strictly increasing fingerprint keys and their nonnegative densities.
    pub reference: &'a [FingerprintReference],
    /// Declared sum of the common fingerprint densities.
    pub reference_density: Q,
    pub removals: &'a [RemovalRecord],
    /// Declared complete union of targets and actually spent partners.
    pub removed_ids: &'a [u64],
    /// If supplied, partition cells must respect the threshold, with equality late.
    pub late_threshold: Option<i128>,
}

/// Caller-owned scratch record for copying and sorting label indices.
#[derive(Clone, Copy, Debug)]
pub struct PopulationLabelSlot {
    label: PopulationLabel,
    removed: bool,
    seen_in_union: bool,
}

impl PopulationLabelSlot {
    pub const EMPTY_SLOT: Self = Self {
        label: PopulationLabel {
            id: 0,
            coordinate: 0,
            cell: 0,
            fingerprint: 0,
            polarity: Polarity::Positive,
        },
        removed: false,
        seen_in_union: false,
    };
}

/// Mutable workspace with one slot per label and one transfer slot per cell.
pub struct PopulationWorkspace<'a> {
    pub labels: &'a mut [PopulationLabelSlot],
    pub transfers: &'a mut [TransferCell],
}

/// One occupied unsigned fingerprint bin of the original population.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FingerprintCount {
    pub cell: usize,
    pub fingerprint: u64,
    pub count: usize,
}

impl FingerprintCount {
    pub const EMPTY_SLOT: Self = Self {
        cell: 0,
        fingerprint: 0,
        count: 0,
    };
}

/// Verified cell-specific conservation and full fingerprint discrepancy.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CellPopulation {
    pub transfer: TransferCell,
    pub conservation: ConservationTerms,
    pub fingerprint_l1: Q,
    pub credited_pairs: usize,
    pub threshold_side: Option<ThresholdSide>,
}

impl CellPopulation {
    pub const EMPTY_SLOT: Self = Self {
        transfer: TransferCell {
            counts: PopulationCounts {
                original: 0,
                removed: 0,
                positive: 0,
                negative: 0,
            },
            reference_mass: Q::ZERO,
            raw_charge: 0,
            removed_charge: 0,
            height: Q::ZERO,
            weight: Q::ZERO,
        },
        conservation: ConservationTerms {
            center: Q::ZERO,
            even_deviation: Q::ZERO,
            odd_deviation: Q::ZERO,
            survivor_charge: Q::ZERO,
            discrepancy: Q::ZERO,
        },
        fingerprint_l1: Q::ZERO,
        credited_pairs: 0,
        threshold_side: None,
    };
}

/// Output buffers for per-cell summaries and sparse occupied bins.
pub struct PopulationOutput<'a> {
    pub cells: &'a mut [CellPopulation],
    pub occupied_bins: &'a mut [FingerprintCount],
}

/// Verified complete finite results, with immutable histogram and reference keys.
#[derive(Clone, Copy, Debug)]
pub struct PopulationLedger<'a> {
    cells: &'a [CellPopulation],
    occupied_bins: &'a [FingerprintCount],
    reference: &'a [FingerprintReference],
    /// Sum over cells of the square of each complete fingerprint L1 discrepancy.
    pub fingerprint_discrepancy: Q,
    /// Combined two-polarity transfer, with a single shared remainder.
    pub bipolar: BipolarTransfer,
}

impl<'a> PopulationLedger<'a> {
    pub const fn cells(&self) -> &'a [CellPopulation] {
        self.cells
    }

    pub const fn occupied_bins(&self) -> &'a [FingerprintCount] {
        self.occupied_bins
    }

    /// Counts for every reference key, including absent bins with count zero.
    /// Returns None for an unknown cell or fingerprint.
    pub fn fingerprint_count(&self, cell: usize, fingerprint: u64) -> Option<usize> {
        if cell >= self.cells.len()
            || self
                .reference
                .binary_search_by_key(&fingerprint, |entry| entry.fingerprint)
                .is_err()
        {
            return None;
        }
        Some(
            self.occupied_bins
                .binary_search_by_key(&(cell, fingerprint), |entry| {
                    (entry.cell, entry.fingerprint)
                })
                .ok()
                .map_or(0, |index| self.occupied_bins[index].count),
        )
    }
}

/// Check all supplied labels, reference bins, half-open cells and removals.
///
/// The workspace label length matches the complete supplied universe.
/// The two cell-length buffers match the number of cells. These lengths
/// are checked before writes. The sparse histogram needs one slot per
/// occupied original bin, checked during the fill. Discard workspaces and
/// outputs on a late failure.
///
/// Work uses two in-place label sorts plus binary searches for fingerprint
/// keys, removal IDs and occupied-bin reference lookups. The discrepancy
/// uses a complete common reference baseline and replaces each occupied
/// bin's contribution. No dense cell-by-key storage is required. The result
/// covers the supplied universe and claims cancellation only when checked.
pub fn verify_population_into<'a>(
    input: PopulationInput<'a>,
    workspace: PopulationWorkspace<'_>,
    out: PopulationOutput<'a>,
) -> Result<PopulationLedger<'a>, PopulationError> {
    if input.labels.len() != workspace.labels.len()
        || input.cells.len() != workspace.transfers.len()
        || input.cells.len() != out.cells.len()
    {
        return Err(WideError::DimensionMismatch.into());
    }
    validate_reference(input.reference, input.reference_density)?;
    validate_partition(input.regions, input.cells)?;
    for cell in input.cells {
        if cell.reference_mass != width(cell.region)?.checked_mul(input.reference_density)? {
            return Err(PopulationError::InvalidReference);
        }
        if cell.weight < Q::ZERO {
            return Err(Failure::NegativeWeight.into());
        }
        threshold_side(cell.region, input.late_threshold)?;
    }
    for (slot, &label) in workspace.labels.iter_mut().zip(input.labels) {
        let cell = input
            .cells
            .get(label.cell)
            .ok_or(PopulationError::InvalidMembership)?;
        if label.coordinate < cell.region.lo
            || label.coordinate >= cell.region.hi
            || find_reference(input.reference, label.fingerprint).is_none()
        {
            return Err(PopulationError::InvalidMembership);
        }
        *slot = PopulationLabelSlot {
            label,
            removed: false,
            seen_in_union: false,
        };
    }
    workspace.labels.sort_unstable_by_key(|slot| slot.label.id);
    if workspace
        .labels
        .windows(2)
        .any(|pair| pair[0].label.id == pair[1].label.id)
    {
        return Err(PopulationError::DuplicateId);
    }
    for ((transfer, result), cell) in workspace
        .transfers
        .iter_mut()
        .zip(out.cells.iter_mut())
        .zip(input.cells)
    {
        *transfer = TransferCell {
            reference_mass: cell.reference_mass,
            weight: cell.weight,
            ..CellPopulation::EMPTY_SLOT.transfer
        };
        *result = CellPopulation {
            fingerprint_l1: cell.reference_mass,
            threshold_side: threshold_side(cell.region, input.late_threshold)?,
            ..CellPopulation::EMPTY_SLOT
        };
    }
    validate_removals(
        input.removals,
        input.removed_ids,
        workspace.labels,
        out.cells,
    )?;
    for slot in workspace.labels.iter() {
        count_label(slot, &mut workspace.transfers[slot.label.cell])?;
    }
    for (result, transfer) in out.cells.iter_mut().zip(workspace.transfers.iter_mut()) {
        result.conservation = conservation_terms(transfer.counts, transfer.reference_mass)?;
        transfer.height = absolute(Q::from_i128(transfer.raw_charge))?
            .max(absolute(result.conservation.survivor_charge)?);
        result.transfer = *transfer;
    }

    workspace.labels.sort_unstable_by_key(group_key);
    let written = fill_histogram(
        workspace.labels,
        input.reference,
        input.cells,
        out.cells,
        out.occupied_bins,
    )?;
    let mut fingerprint_discrepancy = Q::ZERO;
    for cell in out.cells.iter() {
        let local = cell.fingerprint_l1;
        fingerprint_discrepancy = fingerprint_discrepancy.checked_add(local.checked_mul(local)?)?;
    }
    let bipolar = bipolar_transfer(workspace.transfers)?;
    Ok(PopulationLedger {
        cells: out.cells,
        occupied_bins: &out.occupied_bins[..written],
        reference: input.reference,
        fingerprint_discrepancy,
        bipolar,
    })
}

fn validate_reference(
    reference: &[FingerprintReference],
    density: Q,
) -> Result<(), PopulationError> {
    let mut sum = Q::ZERO;
    for (i, entry) in reference.iter().enumerate() {
        if entry.density < Q::ZERO || i > 0 && reference[i - 1].fingerprint >= entry.fingerprint {
            return Err(PopulationError::InvalidReference);
        }
        sum = sum.checked_add(entry.density)?;
    }
    if sum != density {
        return Err(PopulationError::InvalidReference);
    }
    Ok(())
}

fn validate_partition(
    regions: &[IntegerRegion],
    cells: &[PopulationCell],
) -> Result<(), PopulationError> {
    let mut cells = cells.iter();
    for (i, region) in regions.iter().enumerate() {
        if region.lo >= region.hi || i > 0 && regions[i - 1].hi > region.lo {
            return Err(PopulationError::InvalidPartition);
        }
        let mut edge = region.lo;
        while edge < region.hi {
            let cell = cells
                .next()
                .ok_or(PopulationError::InvalidPartition)?
                .region;
            if cell.lo != edge || cell.hi <= cell.lo || cell.hi > region.hi {
                return Err(PopulationError::InvalidPartition);
            }
            edge = cell.hi;
        }
    }
    if cells.next().is_some() {
        return Err(PopulationError::InvalidPartition);
    }
    Ok(())
}

fn threshold_side(
    region: IntegerRegion,
    threshold: Option<i128>,
) -> Result<Option<ThresholdSide>, PopulationError> {
    match threshold {
        None => Ok(None),
        Some(cutoff) if region.hi <= cutoff => Ok(Some(ThresholdSide::Old)),
        Some(cutoff) if region.lo >= cutoff => Ok(Some(ThresholdSide::Late)),
        Some(_) => Err(PopulationError::InvalidPartition),
    }
}

fn width(region: IntegerRegion) -> Result<Q, WideError> {
    Ok(Q::from_i128(
        region
            .hi
            .checked_sub(region.lo)
            .ok_or(WideError::Overflow)?,
    ))
}

fn find_reference(reference: &[FingerprintReference], key: u64) -> Option<Q> {
    reference
        .binary_search_by_key(&key, |entry| entry.fingerprint)
        .ok()
        .map(|i| reference[i].density)
}

fn find_label(labels: &[PopulationLabelSlot], id: u64) -> Result<usize, PopulationError> {
    labels
        .binary_search_by_key(&id, |slot| slot.label.id)
        .map_err(|_| PopulationError::InvalidRemoval)
}

fn validate_removals(
    removals: &[RemovalRecord],
    declared: &[u64],
    labels: &mut [PopulationLabelSlot],
    cells: &mut [CellPopulation],
) -> Result<(), PopulationError> {
    let mut removed = 0_usize;
    for record in removals {
        let target = find_label(labels, record.target)?;
        if labels[target].removed {
            return Err(PopulationError::InvalidRemoval);
        }
        labels[target].removed = true;
        removed = removed.checked_add(1).ok_or(WideError::Overflow)?;
        if let Some(partner) = record.spent_partner {
            let partner = find_label(labels, partner)?;
            let target_label = labels[target].label;
            let partner_label = labels[partner].label;
            if labels[partner].removed || target_label.polarity == partner_label.polarity {
                return Err(PopulationError::InvalidRemoval);
            }
            if record.credit_local_cancellation {
                if target_label.cell != partner_label.cell {
                    return Err(PopulationError::InvalidRemoval);
                }
                let count = &mut cells[target_label.cell].credited_pairs;
                *count = count.checked_add(1).ok_or(WideError::Overflow)?;
            }
            labels[partner].removed = true;
            removed = removed.checked_add(1).ok_or(WideError::Overflow)?;
        } else if record.credit_local_cancellation {
            return Err(PopulationError::InvalidRemoval);
        }
    }
    if removed != declared.len() {
        return Err(PopulationError::InvalidRemoval);
    }
    for &id in declared {
        let index = find_label(labels, id)?;
        let slot = &mut labels[index];
        if !slot.removed || slot.seen_in_union {
            return Err(PopulationError::InvalidRemoval);
        }
        slot.seen_in_union = true;
    }
    Ok(())
}

fn count_label(slot: &PopulationLabelSlot, transfer: &mut TransferCell) -> Result<(), WideError> {
    let sign = if slot.label.polarity == Polarity::Positive {
        1
    } else {
        -1
    };
    let counts = &mut transfer.counts;
    counts.original = counts.original.checked_add(1).ok_or(WideError::Overflow)?;
    transfer.raw_charge = transfer
        .raw_charge
        .checked_add(sign)
        .ok_or(WideError::Overflow)?;
    let count = if slot.removed {
        transfer.removed_charge = transfer
            .removed_charge
            .checked_add(sign)
            .ok_or(WideError::Overflow)?;
        &mut counts.removed
    } else if sign > 0 {
        &mut counts.positive
    } else {
        &mut counts.negative
    };
    *count = count.checked_add(1).ok_or(WideError::Overflow)?;
    Ok(())
}

fn group_key(slot: &PopulationLabelSlot) -> (usize, u64) {
    (slot.label.cell, slot.label.fingerprint)
}

fn fill_histogram(
    mut labels: &[PopulationLabelSlot],
    reference: &[FingerprintReference],
    cells: &[PopulationCell],
    results: &mut [CellPopulation],
    bins: &mut [FingerprintCount],
) -> Result<usize, PopulationError> {
    let mut written = 0;
    while let Some(first) = labels.first() {
        let (cell, fingerprint) = group_key(first);
        let count = labels
            .iter()
            .take_while(|slot| group_key(slot) == (cell, fingerprint))
            .count();
        let expected = width(cells[cell].region)?.checked_mul(
            find_reference(reference, fingerprint).ok_or(PopulationError::InvalidMembership)?,
        )?;
        let actual = Q::from_i128(i128::try_from(count).map_err(|_| WideError::Overflow)?);
        let excess = absolute(actual.checked_sub(expected)?)?.checked_sub(expected)?;
        results[cell].fingerprint_l1 = results[cell].fingerprint_l1.checked_add(excess)?;
        *bins.get_mut(written).ok_or(WideError::DimensionMismatch)? = FingerprintCount {
            cell,
            fingerprint,
            count,
        };
        labels = &labels[count..];
        written += 1;
    }
    Ok(written)
}
