//! Real finite sampled Stieltjes transforms and signed Pick forms.

use core::fmt;

use crate::{
    elimination::RankWorkspace,
    inertia::{inertia_from_certificate, CongruenceCertificate, Inertia, InertiaError},
    signed_spectral::{response, response_derivative, SpectralAtom, SpectralError},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Errors from exact real atomic sample operations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AtomicError {
    UnorderedOrRepeatedPoles,
    NegativeStieltjesWeight,
    Spectral(SpectralError),
    Arithmetic(WideError),
    Inertia(InertiaError),
}

impl From<WideError> for AtomicError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<SpectralError> for AtomicError {
    fn from(error: SpectralError) -> Self {
        Self::Spectral(error)
    }
}

impl From<InertiaError> for AtomicError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl fmt::Display for AtomicError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::UnorderedOrRepeatedPoles => {
                out.write_str("group atoms in strictly increasing pole order")
            }
            Self::NegativeStieltjesWeight => out.write_str("Stieltjes weights must be nonnegative"),
            Self::Spectral(e) => e.fmt(out),
            Self::Arithmetic(e) => e.fmt(out),
            Self::Inertia(e) => e.fmt(out),
        }
    }
}

impl core::error::Error for AtomicError {}

/// A real supplied finite pole inventory with distinct, increasing poles.
/// A zero residue preserves a pole for the strict sampling policy.
pub struct RealPoleTable<'a> {
    atoms: &'a [SpectralAtom],
}

impl<'a> RealPoleTable<'a> {
    /// Check the group order and borrow the exact input inventory.
    pub fn new(atoms: &'a [SpectralAtom]) -> Result<Self, AtomicError> {
        if atoms.windows(2).any(|pair| pair[0].pole >= pair[1].pole) {
            return Err(AtomicError::UnorderedOrRepeatedPoles);
        }
        Ok(Self { atoms })
    }

    /// Return the supplied grouped atoms, including any exact zero groups.
    pub const fn atoms(&self) -> &'a [SpectralAtom] {
        self.atoms
    }
}

fn check_samples(table: &RealPoleTable<'_>, samples: &[Q]) -> Result<(), AtomicError> {
    for &sample in samples {
        if let Ok(index) = table.atoms.binary_search_by_key(&sample, |atom| atom.pole) {
            return Err(SpectralError::ShiftAtPole { index }.into());
        }
    }
    Ok(())
}

fn size(rows: usize, cols: usize) -> Result<usize, AtomicError> {
    rows.checked_mul(cols)
        .ok_or_else(|| WideError::Overflow.into())
}

/// Evaluate a real finite Stieltjes transform for nonnegative weights.
/// The supplied point must be outside the complete retained pole inventory.
pub fn stieltjes_response(
    table: &RealPoleTable<'_>,
    point: Rational128,
) -> Result<Rational128, AtomicError> {
    if table.atoms.iter().any(|atom| atom.residue < Q::ZERO) {
        return Err(AtomicError::NegativeStieltjesWeight);
    }
    Ok(response(table.atoms, point)?)
}

/// A real divided difference of the signed atomic response. Repeated samples
/// use the exact derivative. A supplied pole is rejected in either slot.
pub fn signed_divided_difference(
    table: &RealPoleTable<'_>,
    left: Rational128,
    right: Rational128,
) -> Result<Rational128, AtomicError> {
    if left == right {
        return Ok(response_derivative(table.atoms, left)?);
    }
    let left_response = response(table.atoms, left)?;
    let right_response = response(table.atoms, right)?;
    Ok(right_response
        .checked_sub(left_response)?
        .checked_div(right.checked_sub(left)?)?)
}

/// Write the real Cauchy evaluation matrix `1 / (pole − sample)` in
/// row-major order with one row per retained pole. Late failures invalidate
/// the output.
pub fn cauchy_samples_into(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), AtomicError> {
    if out.len() != size(table.atoms.len(), samples.len())? {
        return Err(WideError::DimensionMismatch.into());
    }
    check_samples(table, samples)?;
    if samples.is_empty() {
        return Ok(());
    }
    for (row, atom) in out.chunks_exact_mut(samples.len()).zip(table.atoms) {
        for (slot, &sample) in row.iter_mut().zip(samples) {
            *slot = Q::ONE.checked_div(atom.pole.checked_sub(sample)?)?;
        }
    }
    Ok(())
}

/// Form the actual signed Gram matrix Cᵀ diag(residues) C. Both buffers
/// are caller-owned. C needs poles times samples entries and the square
/// output is row-major. A late arithmetic failure invalidates both buffers.
pub fn signed_pick_gram_into(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    out: &mut [Rational128],
    cauchy: &mut [Rational128],
) -> Result<(), AtomicError> {
    let order = samples.len();
    if out.len() != size(order, order)? {
        return Err(WideError::DimensionMismatch.into());
    }
    cauchy_samples_into(table, samples, cauchy)?;
    for i in 0..order {
        for j in i..order {
            let mut sum = Q::ZERO;
            for (row, atom) in cauchy.chunks_exact(order).zip(table.atoms) {
                let term = atom.residue.checked_mul(row[i])?.checked_mul(row[j])?;
                sum = sum.checked_add(term)?;
            }
            out[i * order + j] = sum;
            out[j * order + i] = sum;
        }
    }
    Ok(())
}

/// Independently check all matrix entries by the signed divided-difference
/// identity. Checks symmetry and all samples, including repeated samples.
pub fn check_signed_pick_gram(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    matrix: Rational128Matrix<'_>,
) -> Result<bool, AtomicError> {
    if matrix.rows() != samples.len() || matrix.cols() != samples.len() || !matrix.is_symmetric() {
        return Ok(false);
    }
    check_samples(table, samples)?;
    for (i, &left) in samples.iter().enumerate() {
        for (j, &right) in samples.iter().enumerate().skip(i) {
            if matrix.get(i, j) != Some(signed_divided_difference(table, left, right)?) {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Independently checked inertia and the residue-sign bounds for a supplied
/// sampled Pick form.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PickInertia {
    pub inertia: Inertia,
    pub positive_residues: usize,
    pub negative_residues: usize,
    pub evaluation_surjective: bool,
}

/// Verify the supplied Gram and congruence, then check the signed index
/// bounds and their equality when there are enough distinct samples.
/// Invalid Gram or analytical bounds reject the proposed result.
pub fn check_pick_inertia(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    matrix: Rational128Matrix<'_>,
    congruence: CongruenceCertificate<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<Option<PickInertia>, AtomicError> {
    if !check_signed_pick_gram(table, samples, matrix)? {
        return Ok(None);
    }
    let inertia = inertia_from_certificate(matrix, congruence, workspace)?;
    let positive_residues = table
        .atoms
        .iter()
        .filter(|atom| atom.residue > Q::ZERO)
        .count();
    let negative_residues = table
        .atoms
        .iter()
        .filter(|atom| atom.residue < Q::ZERO)
        .count();
    // Distinct real poles spanning r rows need r distinct columns. Any such
    // Cauchy minor is invertible: its kernel rational function would have
    // numerator degree < r with r distinct zeros away from all its poles.
    let distinct = samples
        .iter()
        .enumerate()
        .filter(|&(i, point)| !samples[..i].contains(point))
        .take(table.atoms.len())
        .count();
    let evaluation_surjective = distinct == table.atoms.len();
    if inertia.positive > positive_residues
        || inertia.negative > negative_residues
        || (evaluation_surjective
            && (inertia.positive != positive_residues || inertia.negative != negative_residues))
    {
        return Ok(None);
    }
    Ok(Some(PickInertia {
        inertia,
        positive_residues,
        negative_residues,
        evaluation_surjective,
    }))
}
