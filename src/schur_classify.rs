//! Exact classification of a one-coordinate extension of a PSD form, and
//! determinant and inertia ledgers for regular nested principal prefixes.

use core::fmt;

use crate::{
    canonical_response::{canonical_response_into, check_canonical_response, CanonicalWorkspace},
    elimination::RankWorkspace,
    inertia::{inertia_from_certificate, CongruenceCertificate, Inertia, InertiaError},
    schur_construct::{check_target, dot, regular_witness_into, resonant_witness_into},
    solve::{check_inconsistency_witness, LinearSystem, SolveError, SolveOutcome},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// A checked soluble coupling or a coupling to the predecessor kernel.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ShellBranch {
    /// The coupling is in the image of the predecessor.
    Compatible { scalar: Rational128 },
    /// The coupling has nonzero pairing with a predecessor kernel vector.
    Resonant,
}

/// Checked classification and inertia of the actual one-coordinate target.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ShellClassification {
    /// The branch established by the canonical response or kernel obstruction.
    pub branch: ShellBranch,
    /// The exact inertia of the full target.
    pub inertia: Inertia,
    /// The full-matrix quadratic value of the verified negative witness.
    pub negative_energy: Option<Rational128>,
}

/// Borrowed evidence for an independent classification check.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ShellEvidence<'a> {
    /// A canonical solution, its range coordinates, and the claimed scalar.
    /// Supply a negative direction exactly when the scalar is negative.
    Compatible {
        response: &'a [Rational128],
        range_coordinates: &'a [Rational128],
        scalar: Rational128,
        negative_witness: Option<&'a [Rational128]>,
    },
    /// A predecessor kernel vector with nonzero coupling and a full negative direction.
    Resonant {
        obstruction: &'a [Rational128],
        negative_witness: &'a [Rational128],
    },
}

/// Caller-owned classification outputs.
pub struct ShellOutput<'a> {
    /// On compatibility, the canonical solution of the predecessor system.
    pub response: &'a mut [Rational128],
    /// On compatibility, the solution's certified range coordinates.
    pub range_coordinates: &'a mut [Rational128],
    /// On resonance, a predecessor kernel vector with nonzero coupling.
    pub obstruction: &'a mut [Rational128],
    /// A strict full-target negative direction, when one exists.
    pub negative_witness: &'a mut [Rational128],
}

/// Domain, capacity or failed premise when classifying a shell or a ledger.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ShellError {
    /// A supplied array has the wrong extent or the ledger scratch is short.
    DimensionMismatch,
    /// The nested principal matrix must be symmetric.
    NotSymmetric,
    /// The verified predecessor has a negative direction.
    PsdPremiseFailed(Inertia),
    /// A leading principal prefix is singular. The order is one-based.
    SingularPrefix { order: usize },
    /// The supplied predecessor congruence could not be verified.
    Inertia(InertiaError),
    /// The canonical-response or original-target check did not complete.
    Solve(SolveError),
    /// A fixed-order contraction, pivot or determinant exceeded capacity.
    Arithmetic(WideError),
}

impl fmt::Display for ShellError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("shell dimensions or workspace do not agree"),
            Self::NotSymmetric => out.write_str("nested shell matrix must be symmetric"),
            Self::PsdPremiseFailed(_) => out.write_str("verified predecessor has negative inertia"),
            Self::SingularPrefix { order } => {
                write!(out, "leading prefix of order {order} is singular")
            }
            Self::Inertia(error) => error.fmt(out),
            Self::Solve(error) => error.fmt(out),
            Self::Arithmetic(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for ShellError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Inertia(error) => Some(error),
            Self::Solve(error) => Some(error),
            Self::Arithmetic(error) => Some(error),
            _ => None,
        }
    }
}

impl From<InertiaError> for ShellError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl From<SolveError> for ShellError {
    fn from(error: SolveError) -> Self {
        Self::Solve(error)
    }
}

impl From<WideError> for ShellError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

fn checked_predecessor(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Q],
    certificate: CongruenceCertificate<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<(Inertia, Q), ShellError> {
    let terminal = check_target(system, full, coupling)?;
    let predecessor = inertia_from_certificate(system.matrix(), certificate, workspace)?;
    if predecessor.negative != 0 {
        return Err(ShellError::PsdPremiseFailed(predecessor));
    }
    Ok((predecessor, terminal))
}

fn compatible(predecessor: Inertia, scalar: Q, negative_energy: Option<Q>) -> ShellClassification {
    ShellClassification {
        branch: ShellBranch::Compatible { scalar },
        inertia: Inertia {
            positive: predecessor.positive + usize::from(scalar > Q::ZERO),
            negative: usize::from(scalar < Q::ZERO),
            zero: predecessor.zero + usize::from(scalar == Q::ZERO),
        },
        negative_energy,
    }
}

fn resonant(predecessor: Inertia, negative_energy: Q) -> ShellClassification {
    // A nonzero coupling with a kernel vector leaves a nonsingular indefinite
    // two-dimensional block after removing the couplings to the range.
    ShellClassification {
        branch: ShellBranch::Resonant,
        inertia: Inertia {
            positive: predecessor.positive + 1,
            negative: 1,
            zero: predecessor.zero - 1,
        },
        negative_energy: Some(negative_energy),
    }
}

/// Classify a supplied one-coordinate symmetric target with a PSD predecessor.
///
/// The checked predecessor certificate must match the actual prepared matrix.
/// For predecessor order `n` and rank `r`, response and obstruction each
/// have length `n`, range coordinates have length `r`, and the negative
/// witness has length `n + 1`. On success only the applicable outputs are
/// written. After a late error discard outputs. The two workspaces follow
/// the checked congruence and canonical response contracts.
pub fn classify_psd_shell(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Rational128],
    predecessor_certificate: CongruenceCertificate<'_>,
    predecessor_workspace: RankWorkspace<'_>,
    output: ShellOutput<'_>,
    response_workspace: CanonicalWorkspace<'_>,
) -> Result<ShellClassification, ShellError> {
    let order = system.matrix().rows();
    if output.response.len() != order
        || output.obstruction.len() != order
        || output.range_coordinates.len() != system.rank()
        || output.negative_witness.len() != full.rows()
    {
        return Err(ShellError::DimensionMismatch);
    }
    let (predecessor, terminal) = checked_predecessor(
        system,
        full,
        coupling,
        predecessor_certificate,
        predecessor_workspace,
    )?;
    let outcome = canonical_response_into(
        system,
        coupling,
        output.response,
        output.range_coordinates,
        output.obstruction,
        response_workspace,
    )?;
    match outcome {
        SolveOutcome::Consistent => {
            let scalar = terminal.checked_sub(dot(coupling, output.response)?)?;
            let energy = if scalar < Q::ZERO {
                Some(
                    regular_witness_into(
                        system,
                        full,
                        coupling,
                        output.response,
                        output.range_coordinates,
                        output.negative_witness,
                    )?
                    .ok_or(SolveError::RankCertificateRejected)?,
                )
            } else {
                None
            };
            Ok(compatible(predecessor, scalar, energy))
        }
        SolveOutcome::Inconsistent => {
            let energy = resonant_witness_into(
                system,
                full,
                coupling,
                output.obstruction,
                output.negative_witness,
            )?;
            Ok(resonant(predecessor, energy))
        }
    }
}

fn verified_negative_energy(
    matrix: Rational128Matrix<'_>,
    witness: &[Q],
) -> Result<Option<Q>, WideError> {
    if witness.len() != matrix.rows() {
        return Ok(None);
    }
    let energy = matrix.quadratic(witness)?;
    Ok((energy < Q::ZERO).then_some(energy))
}

/// Independently check the supplied branch and actual target, including the
/// predecessor congruence and strict original-coordinate witness energy.
///
/// A negative direction may be any vector of strict negative energy. A
/// compatible claim still requires its canonical response and exact Schur
/// scalar. Invalid branch evidence yields `Ok(None)`. A failed predecessor
/// premise or an arithmetic or workspace failure yields an error.
pub fn check_shell_classification(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Rational128],
    predecessor_certificate: CongruenceCertificate<'_>,
    predecessor_workspace: RankWorkspace<'_>,
    evidence: ShellEvidence<'_>,
) -> Result<Option<ShellClassification>, ShellError> {
    let (predecessor, terminal) = checked_predecessor(
        system,
        full,
        coupling,
        predecessor_certificate,
        predecessor_workspace,
    )?;
    match evidence {
        ShellEvidence::Compatible {
            response,
            range_coordinates,
            scalar,
            negative_witness,
        } => {
            if response.len() != coupling.len()
                || range_coordinates.len() != system.rank()
                || !check_canonical_response(system, coupling, response, range_coordinates)?
                || scalar != terminal.checked_sub(dot(coupling, response)?)?
            {
                return Ok(None);
            }
            let energy = match (scalar < Q::ZERO, negative_witness) {
                (false, None) => None,
                (true, Some(witness)) => {
                    let Some(energy) = verified_negative_energy(full, witness)? else {
                        return Ok(None);
                    };
                    Some(energy)
                }
                _ => return Ok(None),
            };
            Ok(Some(compatible(predecessor, scalar, energy)))
        }
        ShellEvidence::Resonant {
            obstruction,
            negative_witness,
        } => {
            if obstruction.len() != coupling.len()
                || !check_inconsistency_witness(system.matrix(), coupling, obstruction)?
            {
                return Ok(None);
            }
            let Some(energy) = verified_negative_energy(full, negative_witness)? else {
                return Ok(None);
            };
            Ok(Some(resonant(predecessor, energy)))
        }
    }
}

/// Exact fixed-order data at one nonempty leading principal prefix.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RegularShellEntry {
    /// Schur scalar in the supplied coordinate frame.
    pub scalar: Rational128,
    /// Determinant of this leading principal prefix.
    pub determinant: Rational128,
    /// Inertia of this leading principal prefix.
    pub inertia: Inertia,
}

/// The rational workspace for a regular ledger of the given order.
pub fn regular_shell_workspace_size(order: usize) -> Result<usize, ShellError> {
    order
        .checked_mul(order)
        .and_then(|square| square.checked_add(order))
        .ok_or(WideError::Overflow.into())
}

fn regular_prefixes<'a>(
    matrix: Rational128Matrix<'_>,
    scratch: &'a mut [Q],
) -> Result<impl Iterator<Item = RegularShellEntry> + 'a, ShellError> {
    let n = matrix.rows();
    if matrix.cols() != n {
        return Err(ShellError::DimensionMismatch);
    }
    if !matrix.is_symmetric() {
        return Err(ShellError::NotSymmetric);
    }
    let needed = regular_shell_workspace_size(n)?;
    let (lower, determinants) = scratch
        .get_mut(..needed)
        .ok_or(ShellError::DimensionMismatch)?
        .split_at_mut(needed - n);
    let mut determinant = Q::ONE;
    for row in 0..n {
        for column in 0..=row {
            let mut remainder = matrix.get(row, column).expect("checked square index");
            for k in 0..column {
                let product = lower[row * n + k]
                    .checked_mul(lower[k * n + k])?
                    .checked_mul(lower[column * n + k])?;
                remainder = remainder.checked_sub(product)?;
            }
            if row == column {
                if remainder == Q::ZERO {
                    return Err(ShellError::SingularPrefix { order: row + 1 });
                }
                lower[row * n + row] = remainder;
                determinant = determinant.checked_mul(remainder)?;
                determinants[row] = determinant;
            } else {
                lower[row * n + column] = remainder.checked_div(lower[column * n + column])?;
            }
        }
    }
    let mut negative = 0;
    Ok(determinants
        .iter()
        .enumerate()
        .map(move |(row, &determinant)| {
            let scalar = lower[row * n + row];
            negative += usize::from(scalar < Q::ZERO);
            RegularShellEntry {
                scalar,
                determinant,
                inertia: Inertia {
                    positive: row + 1 - negative,
                    negative,
                    zero: 0,
                },
            }
        }))
}

/// Construct the exact ledger of all regular leading principal prefixes.
///
/// A zero pivot rejects its prefix even if a later prefix is invertible.
/// The order-zero input has no entries and corresponds to determinant one
/// and zero inertia. Each entry pertains to the supplied coordinate frame.
/// The `out` length must equal the order. The workspace holds
/// [`regular_shell_workspace_size`] rationals. Work is cubic in the order.
/// Only scratch may change on error.
///
/// ```
/// use riemann_encabulator::{
///     inertia::Inertia, schur_classify::{check_regular_shell_ledger, regular_shell_ledger,
///     RegularShellEntry}, wide::{Rational128 as Q, Rational128Matrix},
/// };
///
/// let entries = [2, 4, 4, 5].map(Q::from_i128);
/// let matrix = Rational128Matrix::new(2, 2, &entries)?;
/// let mut ledger = [RegularShellEntry {
///     scalar: Q::ZERO, determinant: Q::ONE,
///     inertia: Inertia { positive: 0, negative: 0, zero: 0 },
/// }; 2];
/// let mut scratch = [Q::ZERO; 6];
/// regular_shell_ledger(matrix, &mut ledger, &mut scratch)?;
/// assert_eq!(ledger[1].scalar, Q::from_i128(-3));
/// assert_eq!(ledger[1].determinant, Q::from_i128(-6));
/// assert!(check_regular_shell_ledger(matrix, &ledger, &mut scratch)?);
/// # Ok::<(), riemann_encabulator::schur_classify::ShellError>(())
/// ```
pub fn regular_shell_ledger(
    matrix: Rational128Matrix<'_>,
    out: &mut [RegularShellEntry],
    scratch: &mut [Rational128],
) -> Result<(), ShellError> {
    if out.len() != matrix.rows() {
        return Err(ShellError::DimensionMismatch);
    }
    for (slot, entry) in out.iter_mut().zip(regular_prefixes(matrix, scratch)?) {
        *slot = entry;
    }
    Ok(())
}

/// Check every supplied pivot, determinant and inertia against the entries
/// of the original matrix by exact fixed-order elimination.
///
/// A wrong candidate returns false, and invalid input, a singular prefix or
/// a computational failure returns an error.
pub fn check_regular_shell_ledger(
    matrix: Rational128Matrix<'_>,
    ledger: &[RegularShellEntry],
    scratch: &mut [Rational128],
) -> Result<bool, ShellError> {
    Ok(regular_prefixes(matrix, scratch)?.eq(ledger.iter().copied()))
}
