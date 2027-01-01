//! Canonical tables of finite signed rational atom masses.

use crate::wide::{Rational128, WideError};

type Q = Rational128;

/// An atom at an exact rational coordinate with signed mass.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Atom {
    pub coordinate: Rational128,
    pub mass: Rational128,
}

/// A borrowed, strictly ordered table with one nonzero mass per coordinate.
pub struct CanonicalAtoms<'a> {
    entries: &'a [Atom],
}

impl<'a> CanonicalAtoms<'a> {
    /// Actual coalesced entries in increasing coordinate order.
    pub const fn entries(&self) -> &'a [Atom] {
        self.entries
    }
}

/// Build the mathematical support and coalesced signed masses from supplied
/// atoms. The output must match the input length. Only the returned prefix
/// is defined on success. A late arithmetic failure invalidates the buffer.
pub fn canonical_atoms_into<'a>(
    supplied: &[Atom],
    out: &'a mut [Atom],
) -> Result<CanonicalAtoms<'a>, WideError> {
    if supplied.len() != out.len() {
        return Err(WideError::DimensionMismatch);
    }
    let count = crate::atom_group::coalesce(
        supplied,
        out,
        |atom| (atom.coordinate, atom.mass),
        |coordinate, mass| Atom { coordinate, mass },
        false,
    )?;
    Ok(CanonicalAtoms {
        entries: &out[..count],
    })
}

fn local_mass(supplied: &[Atom], coordinate: Q) -> Result<Q, WideError> {
    let terms = || {
        supplied
            .iter()
            .enumerate()
            .filter(|(_, atom)| atom.coordinate == coordinate)
            .map(|(index, atom)| (atom.mass, index))
    };
    let direct = terms().try_fold(Q::ZERO, |sum, (mass, _)| sum.checked_add(mass));
    if direct != Err(WideError::Overflow) {
        return direct;
    }

    // Replay the cancellation order without sorting or borrowing the producer's
    // output. The original slot distinguishes equal masses. Across all groups
    // there are at most n selections, each costing one scan of the input.
    let (mut lower, mut upper) = (None, None);
    let mut sum = Q::ZERO;
    loop {
        let remaining = terms()
            .filter(|key| lower.is_none_or(|lo| *key > lo) && upper.is_none_or(|hi| *key < hi));
        let (chosen, boundary) = if sum < Q::ZERO {
            (remaining.max(), &mut upper)
        } else {
            (remaining.min(), &mut lower)
        };
        let Some((mass, index)) = chosen else {
            return Ok(sum);
        };
        *boundary = Some((mass, index));
        sum = sum.checked_add(mass)?;
    }
}

/// Independently validate a supplied coalesced table against all input
/// coordinates. Strictly ordered inputs take linear time. Other inputs take
/// quadratic time with constant storage. On intermediate overflow, replay
/// cancels extreme masses before reporting a capacity error.
pub fn check_canonical_atoms<'a>(
    supplied: &[Atom],
    proposed: &'a [Atom],
) -> Result<Option<CanonicalAtoms<'a>>, WideError> {
    if proposed.iter().any(|entry| entry.mass == Q::ZERO)
        || proposed
            .windows(2)
            .any(|adjacent| adjacent[0].coordinate >= adjacent[1].coordinate)
    {
        return Ok(None);
    }
    if supplied
        .windows(2)
        .all(|adjacent| adjacent[0].coordinate < adjacent[1].coordinate)
    {
        if supplied
            .iter()
            .filter(|atom| atom.mass != Q::ZERO)
            .eq(proposed.iter())
        {
            return Ok(Some(CanonicalAtoms { entries: proposed }));
        }
        return Ok(None);
    }
    for atom in proposed {
        if local_mass(supplied, atom.coordinate)? != atom.mass {
            return Ok(None);
        }
    }
    for (i, atom) in supplied.iter().enumerate() {
        let coordinate = atom.coordinate;
        if proposed
            .binary_search_by_key(&coordinate, |entry| entry.coordinate)
            .is_err()
            && !supplied[..i]
                .iter()
                .any(|entry| entry.coordinate == coordinate)
            && local_mass(supplied, coordinate)? != Q::ZERO
        {
            return Ok(None);
        }
    }
    Ok(Some(CanonicalAtoms { entries: proposed }))
}

/// Positive and negative Jordan masses, both expressed as nonnegative values.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct JordanMass {
    pub positive: Rational128,
    pub negative: Rational128,
    pub variation: Rational128,
}

/// Split only after exact coincident coordinates have been coalesced.
pub fn jordan_mass(table: &CanonicalAtoms<'_>) -> Result<JordanMass, WideError> {
    let (mut positive, mut negative) = (Q::ZERO, Q::ZERO);
    for &Atom { mass, .. } in table.entries() {
        if mass >= Q::ZERO {
            positive = positive.checked_add(mass)?;
        } else {
            negative = negative.checked_sub(mass)?;
        }
    }
    Ok(JordanMass {
        positive,
        negative,
        variation: positive.checked_add(negative)?,
    })
}

/// Whether an endpoint belongs to the supplied gap.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Endpoint {
    Open,
    Closed,
}

/// Verify absence of nonzero atoms in the supplied finite-coordinate interval.
/// Both closed endpoints of a singleton include that point. An inverted
/// interval is invalid.
pub fn support_gap_empty(
    table: &CanonicalAtoms<'_>,
    lower: Rational128,
    lower_end: Endpoint,
    upper: Rational128,
    upper_end: Endpoint,
) -> Result<bool, WideError> {
    if lower > upper {
        return Err(WideError::InvalidDomain);
    }
    let left = table.entries().partition_point(|atom| {
        atom.coordinate < lower || (atom.coordinate == lower && lower_end == Endpoint::Open)
    });
    let outside = table.entries().get(left).is_none_or(|atom| {
        atom.coordinate > upper || (atom.coordinate == upper && upper_end == Endpoint::Open)
    });
    Ok(outside)
}

/// Weighted signed total and its absolute variation budget.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct WeightedMass {
    pub signed: Rational128,
    pub variation: Rational128,
}

/// Evaluate exactly one supplied weight per canonical coordinate.
/// Signed weights contribute their absolute magnitudes to the variation.
pub fn weighted_atomic_mass(
    table: &CanonicalAtoms<'_>,
    weights: &[Rational128],
) -> Result<WeightedMass, WideError> {
    if table.entries().len() != weights.len() {
        return Err(WideError::DimensionMismatch);
    }
    let (mut signed, mut variation) = (Q::ZERO, Q::ZERO);
    for (atom, &weight) in table.entries().iter().zip(weights) {
        let contribution = atom.mass.checked_mul(weight)?;
        signed = signed.checked_add(contribution)?;
        variation = if contribution < Q::ZERO {
            variation.checked_sub(contribution)?
        } else {
            variation.checked_add(contribution)?
        };
    }
    Ok(WeightedMass { signed, variation })
}
