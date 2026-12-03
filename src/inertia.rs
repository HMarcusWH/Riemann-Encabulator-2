//! Checked symmetric block congruence and inertia over bounded exact rationals.

use core::fmt;

use crate::elimination::{
    rank_with_certificate, rank_workspace_size, EliminationError, RankWorkspace, RankWorkspaceSize,
};
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// The positive, negative, and zero indices of a symmetric quadratic form.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Inertia {
    pub positive: usize,
    pub negative: usize,
    pub zero: usize,
}

/// One position in the canonical block-diagonal factor.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PivotBlock {
    /// A one-by-one nonzero diagonal pivot.
    Scalar(Rational128),
    /// The first position of a two-by-two zero-diagonal block with nonzero coupling.
    ZeroDiagonalPair(Rational128),
    /// The second position of a two-by-two block.
    PairContinuation,
    /// One position in the trailing zero block.
    Zero,
}

/// Borrowed representation of `Pᵀ A P = L D Lᵀ` for a square matrix of order `n`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CongruenceCertificate<'a> {
    /// The original index at every position in the permuted matrix.
    pub permutation: &'a [usize],
    /// Row-major `n`-by-`n` unit block-lower triangular factor.
    pub lower: &'a [Rational128],
    /// The `n` positions of the block-diagonal factor, in permuted order.
    pub pivots: &'a [PivotBlock],
}

/// Decomposition accepted against the input by an independent checker.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CertifiedCongruence<'a> {
    certificate: CongruenceCertificate<'a>,
    inertia: Inertia,
}

impl<'a> CertifiedCongruence<'a> {
    /// The exact factors, borrowing the caller-provided output storage.
    pub const fn certificate(self) -> CongruenceCertificate<'a> {
        self.certificate
    }

    /// Inertia measured by the verified block factors.
    pub const fn inertia(self) -> Inertia {
        self.inertia
    }
}

/// Caller-owned factor storage for the producer.
pub struct CongruenceOutput<'a> {
    pub permutation: &'a mut [usize],
    pub lower: &'a mut [Rational128],
    pub pivots: &'a mut [PivotBlock],
}

/// Required output and scratch extents, measured in entries.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CongruenceWorkspaceSize {
    pub permutation: usize,
    pub lower: usize,
    pub pivots: usize,
    /// The rational area also holds the Schur matrix during construction.
    pub scratch: RankWorkspaceSize,
}

/// Which caller-owned area was too short.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CongruenceScratch {
    Permutation,
    LowerFactor,
    PivotBlocks,
    Integer,
    Index,
    Rational,
}

/// Why a claimed decomposition failed verification.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CongruenceRejection {
    Shape,
    Permutation,
    LowerFactor,
    PivotBlocks,
    Reconstruction { row: usize, column: usize },
    RankMismatch,
}

/// The result of checking a well-defined symmetric input and supplied factors.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CongruenceVerdict {
    Verified(Inertia),
    Rejected(CongruenceRejection),
}

/// A domain, resource, arithmetic, or certificate error.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum InertiaError {
    NotSquare,
    NotSymmetric,
    InsufficientWorkspace {
        scratch: CongruenceScratch,
        required: usize,
        available: usize,
    },
    Arithmetic(WideError),
    IndependentRank(EliminationError),
    Rejected(CongruenceRejection),
}

impl From<WideError> for InertiaError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for InertiaError {
    fn from(error: EliminationError) -> Self {
        Self::IndependentRank(error)
    }
}

impl fmt::Display for InertiaError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotSquare => out.write_str("matrix must be square"),
            Self::NotSymmetric => out.write_str("matrix must be symmetric"),
            Self::InsufficientWorkspace {
                scratch,
                required,
                available,
            } => write!(
                out,
                "{scratch:?} requires {required} entries, got {available}"
            ),
            Self::Arithmetic(error) => write!(out, "congruence arithmetic failed: {error}"),
            Self::IndependentRank(error) => write!(out, "independent rank failed: {error}"),
            Self::Rejected(rejection) => {
                write!(out, "congruence certificate rejected: {rejection:?}")
            }
        }
    }
}

impl core::error::Error for InertiaError {}

/// Compute sufficient output and scratch sizes. Order zero requires no storage.
pub fn congruence_workspace_size(order: usize) -> Result<CongruenceWorkspaceSize, InertiaError> {
    let scratch = rank_workspace_size(order, order)?;
    Ok(CongruenceWorkspaceSize {
        permutation: order,
        lower: scratch.rationals,
        pivots: order,
        scratch,
    })
}

fn require_space(
    kind: CongruenceScratch,
    need: usize,
    available: usize,
) -> Result<(), InertiaError> {
    if available < need {
        return Err(InertiaError::InsufficientWorkspace {
            scratch: kind,
            required: need,
            available,
        });
    }
    Ok(())
}

fn check_scratch(
    need: RankWorkspaceSize,
    workspace: &RankWorkspace<'_>,
) -> Result<(), InertiaError> {
    require_space(
        CongruenceScratch::Integer,
        need.integers,
        workspace.integers.len(),
    )?;
    require_space(
        CongruenceScratch::Index,
        need.indices,
        workspace.indices.len(),
    )?;
    require_space(
        CongruenceScratch::Rational,
        need.rationals,
        workspace.rationals.len(),
    )
}

fn symmetric_order(matrix: Rational128Matrix<'_>) -> Result<usize, InertiaError> {
    let order = matrix.rows();
    if order != matrix.cols() {
        return Err(InertiaError::NotSquare);
    }
    if !matrix.is_symmetric() {
        return Err(InertiaError::NotSymmetric);
    }
    Ok(order)
}

fn entry(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the symmetric matrix")
}

fn swap_positions(
    schur: &mut [Rational128],
    lower: &mut [Rational128],
    permutation: &mut [usize],
    first: usize,
    second: usize,
    completed: usize,
) {
    if first == second {
        return;
    }
    let n = permutation.len();
    for i in 0..n {
        schur.swap(first * n + i, second * n + i);
    }
    for i in 0..n {
        schur.swap(i * n + first, i * n + second);
    }
    for i in 0..completed {
        lower.swap(first * n + i, second * n + i);
    }
    permutation.swap(first, second);
}

fn schur_step(
    schur: &mut [Rational128],
    lower: &mut [Rational128],
    n: usize,
    start: usize,
    end: usize,
    pivot: Rational128,
) -> Result<(), WideError> {
    for row in end..n {
        // The inverse of a zero-diagonal pair exchanges its two columns.
        for (column, paired) in (start..end).zip((start..end).rev()) {
            lower[row * n + column] = schur[row * n + paired].checked_div(pivot)?;
        }
    }
    for row in end..n {
        for column in row..n {
            let mut value = schur[row * n + column];
            for k in start..end {
                let update = lower[row * n + k].checked_mul(schur[k * n + column])?;
                value = value.checked_sub(update)?;
            }
            schur[row * n + column] = value;
            schur[column * n + row] = value;
        }
    }
    Ok(())
}

fn factor(
    schur: &mut [Rational128],
    lower: &mut [Rational128],
    permutation: &mut [usize],
    pivots: &mut [PivotBlock],
) -> Result<(), WideError> {
    let n = permutation.len();
    let mut at = 0;
    while at < n {
        let diagonal = (at..n).find(|&i| schur[i * n + i] != Rational128::ZERO);
        if let Some(i) = diagonal {
            swap_positions(schur, lower, permutation, at, i, at);
            let pivot = schur[at * n + at];
            pivots[at] = PivotBlock::Scalar(pivot);
            schur_step(schur, lower, n, at, at + 1, pivot)?;
            at += 1;
            continue;
        }
        let pair = (at..n).find_map(|i| {
            (i + 1..n)
                .find(|&j| schur[i * n + j] != Rational128::ZERO)
                .map(|j| (i, j))
        });
        let Some((i, j)) = pair else {
            break;
        };
        // Since i < j, moving i to `at` leaves the second index j in place.
        swap_positions(schur, lower, permutation, at, i, at);
        swap_positions(schur, lower, permutation, at + 1, j, at);
        let pivot = schur[at * n + at + 1];
        pivots[at] = PivotBlock::ZeroDiagonalPair(pivot);
        pivots[at + 1] = PivotBlock::PairContinuation;
        schur_step(schur, lower, n, at, at + 2, pivot)?;
        at += 2;
    }
    Ok(())
}

fn check_structure(
    n: usize,
    certificate: CongruenceCertificate<'_>,
) -> Result<Inertia, CongruenceRejection> {
    let CongruenceCertificate {
        permutation,
        lower,
        pivots,
    } = certificate;
    if permutation.len() != n || lower.len() != n * n || pivots.len() != n {
        return Err(CongruenceRejection::Shape);
    }
    for (i, &original) in permutation.iter().enumerate() {
        if original >= n || permutation[..i].contains(&original) {
            return Err(CongruenceRejection::Permutation);
        }
        if lower[i * n + i] != Rational128::ONE
            || lower[i * n + i + 1..(i + 1) * n]
                .iter()
                .any(|&v| v != Rational128::ZERO)
        {
            return Err(CongruenceRejection::LowerFactor);
        }
    }
    let mut inertia = Inertia {
        positive: 0,
        negative: 0,
        zero: 0,
    };
    let mut at = 0;
    while at < n {
        match pivots[at] {
            PivotBlock::Scalar(value) if value > Rational128::ZERO => inertia.positive += 1,
            PivotBlock::Scalar(value) if value < Rational128::ZERO => inertia.negative += 1,
            PivotBlock::ZeroDiagonalPair(value)
                if value != Rational128::ZERO
                    && pivots.get(at + 1) == Some(&PivotBlock::PairContinuation) =>
            {
                if lower[(at + 1) * n + at] != Rational128::ZERO {
                    return Err(CongruenceRejection::LowerFactor);
                }
                inertia.positive += 1;
                inertia.negative += 1;
                at += 1;
            }
            PivotBlock::Zero => {
                if pivots[at..].iter().any(|&pivot| pivot != PivotBlock::Zero) {
                    return Err(CongruenceRejection::PivotBlocks);
                }
                for row in at..n {
                    if lower[row * n + at..row * n + row]
                        .iter()
                        .any(|&v| v != Rational128::ZERO)
                    {
                        return Err(CongruenceRejection::LowerFactor);
                    }
                }
                inertia.zero = n - at;
                break;
            }
            _ => return Err(CongruenceRejection::PivotBlocks),
        }
        at += 1;
    }
    Ok(inertia)
}

fn reconstruct(
    pivot_row: &[Rational128],
    pivot_col: &[Rational128],
    pivots: &[PivotBlock],
) -> Result<Rational128, WideError> {
    let mut value = Rational128::ZERO;
    for (k, &pivot) in pivots.iter().enumerate() {
        match pivot {
            PivotBlock::Scalar(diagonal) => {
                let contribution = diagonal
                    .checked_mul(pivot_row[k])?
                    .checked_mul(pivot_col[k])?;
                value = value.checked_add(contribution)?;
            }
            PivotBlock::ZeroDiagonalPair(coupling) => {
                let cross_1 = coupling
                    .checked_mul(pivot_row[k])?
                    .checked_mul(pivot_col[k + 1])?;
                let cross_2 = coupling
                    .checked_mul(pivot_row[k + 1])?
                    .checked_mul(pivot_col[k])?;
                value = value.checked_add(cross_1)?.checked_add(cross_2)?;
            }
            PivotBlock::PairContinuation => (),
            PivotBlock::Zero => break,
        }
    }
    Ok(value)
}

/// Independently check factor shapes, permutation, blocks, original-coordinate
/// reconstruction, and exact rank. Resource failures are distinct from rejection.
pub fn check_congruence(
    matrix: Rational128Matrix<'_>,
    certificate: CongruenceCertificate<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<CongruenceVerdict, InertiaError> {
    let n = symmetric_order(matrix)?;
    let size = congruence_workspace_size(n)?;
    let inertia = match check_structure(n, certificate) {
        Ok(inertia) => inertia,
        Err(reason) => return Ok(CongruenceVerdict::Rejected(reason)),
    };
    check_scratch(size.scratch, &workspace)?;
    let CongruenceCertificate {
        permutation,
        lower,
        pivots,
    } = certificate;
    for row in 0..n {
        for column in 0..=row {
            let obtained = reconstruct(
                &lower[row * n..(row + 1) * n],
                &lower[column * n..(column + 1) * n],
                pivots,
            )?;
            let row = permutation[row];
            let column = permutation[column];
            if obtained != entry(matrix, row, column) {
                return Ok(CongruenceVerdict::Rejected(
                    CongruenceRejection::Reconstruction { row, column },
                ));
            }
        }
    }
    let rank = rank_with_certificate(matrix, workspace)?.rank();
    if rank != inertia.positive + inertia.negative {
        return Ok(CongruenceVerdict::Rejected(
            CongruenceRejection::RankMismatch,
        ));
    }
    Ok(CongruenceVerdict::Verified(inertia))
}

/// Return the inertia only after checking the supplied factors against the matrix.
pub fn inertia_from_certificate(
    matrix: Rational128Matrix<'_>,
    certificate: CongruenceCertificate<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<Inertia, InertiaError> {
    match check_congruence(matrix, certificate, workspace)? {
        CongruenceVerdict::Verified(inertia) => Ok(inertia),
        CongruenceVerdict::Rejected(reason) => Err(InertiaError::Rejected(reason)),
    }
}

/// Construct and check a deterministic symmetric block congruence.
///
/// The producer selects the first available nonzero diagonal. When every
/// active diagonal is zero, it selects the first nonzero pair in row-major
/// order. An all-zero trailing block is kept explicitly. Workspace and output
/// extents are checked before writing. A later error can modify those arrays.
pub fn symmetric_congruence_into<'a>(
    matrix: Rational128Matrix<'_>,
    output: CongruenceOutput<'a>,
    workspace: RankWorkspace<'_>,
) -> Result<CertifiedCongruence<'a>, InertiaError> {
    let n = symmetric_order(matrix)?;
    let needed = congruence_workspace_size(n)?;
    require_space(
        CongruenceScratch::Permutation,
        needed.permutation,
        output.permutation.len(),
    )?;
    require_space(
        CongruenceScratch::LowerFactor,
        needed.lower,
        output.lower.len(),
    )?;
    require_space(
        CongruenceScratch::PivotBlocks,
        needed.pivots,
        output.pivots.len(),
    )?;
    check_scratch(needed.scratch, &workspace)?;
    let permutation = &mut output.permutation[..n];
    let lower = &mut output.lower[..needed.lower];
    let pivots = &mut output.pivots[..n];
    let schur = &mut workspace.rationals[..needed.scratch.rationals];
    lower.fill(Rational128::ZERO);
    pivots.fill(PivotBlock::Zero);
    for (row, index) in permutation.iter_mut().enumerate() {
        *index = row;
        lower[row * n + row] = Rational128::ONE;
        for column in 0..n {
            schur[row * n + column] = entry(matrix, row, column);
        }
    }
    factor(schur, lower, permutation, pivots)?;
    let certificate = CongruenceCertificate {
        permutation,
        lower,
        pivots,
    };
    let inertia = inertia_from_certificate(matrix, certificate, workspace)?;
    Ok(CertifiedCongruence {
        certificate,
        inertia,
    })
}
