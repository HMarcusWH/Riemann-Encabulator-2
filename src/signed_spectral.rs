//! Exact rational evaluation of supplied finite signed spectral atoms.

use core::fmt;

use crate::wide::{Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;

/// One supplied pole and its signed residue.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SpectralAtom {
    /// Real rational pole coordinate.
    pub pole: Rational128,
    /// Signed coefficient of `1 / (pole − shift)`.
    pub residue: Rational128,
}

/// Errors from finite signed spectral operations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SpectralError {
    /// The grouping output length differs from the original atom count.
    DimensionMismatch,
    /// The shift equals a supplied pole, including a zero-residue pole.
    ShiftAtPole {
        /// The first atom with a pole equal to the shift.
        index: usize,
    },
    /// The shift is at or above the lower bound, or a pole is below the lower bound.
    InvalidGap,
    /// A checked exact arithmetic operation failed.
    Arithmetic(WideError),
}

impl From<WideError> for SpectralError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl fmt::Display for SpectralError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("grouping output length differs from input"),
            Self::ShiftAtPole { index } => write!(out, "shift equals pole at atom {index}"),
            Self::InvalidGap => out.write_str("expected shift < lower bound <= every pole"),
            Self::Arithmetic(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for SpectralError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Arithmetic(error) => Some(error),
            _ => None,
        }
    }
}

/// Group all equal poles and compact their signed sums in increasing pole order.
///
/// `out` must have exactly `atoms.len()` elements. On success it contains the
/// groups in `out[..count]`, where `count` is the returned number of distinct
/// poles. Exact zero groups are retained. Shape validation leaves `out`
/// untouched on failure. Discard its contents if checked arithmetic fails.
/// Grouping uses an in-place sort of the caller buffer and linear reduction.
pub fn group_residues_into(
    atoms: &[SpectralAtom],
    out: &mut [SpectralAtom],
) -> Result<usize, SpectralError> {
    if atoms.len() != out.len() {
        return Err(SpectralError::DimensionMismatch);
    }
    out.copy_from_slice(atoms);
    out.sort_unstable_by_key(|atom| (atom.pole, atom.residue));

    let mut start = 0;
    let mut written = 0;
    while start < out.len() {
        let pole = out[start].pole;
        let count = out[start..]
            .iter()
            .take_while(|atom| atom.pole == pole)
            .count();
        let end = start + count;
        let mut group = &out[start..end];
        let mut residue = ZERO;
        // Equal poles arrive in signed residue order. Add from the end opposite
        // to the current sum to cancel large terms before taking same-sign sums.
        while let Some((first, rest)) = group.split_first() {
            let (atom, remaining) = if residue < ZERO {
                let last = group.len() - 1;
                (&group[last], &group[..last])
            } else {
                (first, rest)
            };
            residue = residue.checked_add(atom.residue)?;
            group = remaining;
        }
        out[written] = SpectralAtom { pole, residue };
        written += 1;
        start = end;
    }
    Ok(written)
}

fn evaluate(
    atoms: &[SpectralAtom],
    shift: Rational128,
    derivative: bool,
) -> Result<Rational128, SpectralError> {
    if let Some(index) = atoms.iter().position(|atom| atom.pole == shift) {
        return Err(SpectralError::ShiftAtPole { index });
    }
    let mut sum = ZERO;
    for atom in atoms.iter().filter(|atom| atom.residue != ZERO) {
        let denominator = atom.pole.checked_sub(shift)?;
        let quotient = atom.residue.checked_div(denominator)?;
        let term = if derivative {
            quotient.checked_div(denominator)?
        } else {
            quotient
        };
        sum = sum.checked_add(term)?;
    }
    Ok(sum)
}

/// Evaluate `Σ residue / (pole − shift)` away from every supplied pole.
///
/// The strict domain applies to original and grouped inputs, including exact
/// zero residues. The empty family has value zero.
pub fn response(atoms: &[SpectralAtom], shift: Rational128) -> Result<Rational128, SpectralError> {
    evaluate(atoms, shift, false)
}

/// Evaluate the exact derivative `Σ residue / (pole − shift)^2`.
///
/// The domain is the same as [`response`]. Signed residues can give either sign.
pub fn response_derivative(
    atoms: &[SpectralAtom],
    shift: Rational128,
) -> Result<Rational128, SpectralError> {
    evaluate(atoms, shift, true)
}

/// One-sided budget for a response below all supplied poles.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GapBudget {
    /// Positive separation between the supplied lower bound and the shift.
    pub gap: Rational128,
    /// The signed response multiplied by the gap.
    pub scaled_response: Rational128,
    /// The sum of the positive parts of the supplied residues.
    pub positive_mass: Rational128,
    /// The result of comparing the exact scaled response with this budget.
    pub within_budget: bool,
    /// Whether the positive mass budget proves the response strictly below one.
    pub certifies_response_below_one: bool,
}

/// Bound `gap × response` by the positive parts of the supplied residues.
///
/// Every pole must be at least `lower_bound`, and `shift` must be strictly
/// lower. A strict budget comparison against the gap proves `response < 1`.
/// This works on original or grouped atoms. Grouping can lower positive mass
/// by canceling signed contributions at the same pole.
pub fn signed_gap_budget(
    atoms: &[SpectralAtom],
    shift: Rational128,
    lower_bound: Rational128,
) -> Result<GapBudget, SpectralError> {
    if lower_bound <= shift || atoms.iter().any(|atom| atom.pole < lower_bound) {
        return Err(SpectralError::InvalidGap);
    }
    let gap = lower_bound.checked_sub(shift)?;
    let mut scaled_response = ZERO;
    let mut positive_mass = ZERO;
    for atom in atoms.iter().filter(|atom| atom.residue != ZERO) {
        let kernel = gap.checked_div(atom.pole.checked_sub(shift)?)?;
        scaled_response = scaled_response.checked_add(kernel.checked_mul(atom.residue)?)?;
        positive_mass = positive_mass.checked_add(atom.residue.max(ZERO))?;
    }
    let within_budget = scaled_response <= positive_mass;
    Ok(GapBudget {
        gap,
        scaled_response,
        positive_mass,
        within_budget,
        certifies_response_below_one: within_budget && positive_mass < gap,
    })
}
