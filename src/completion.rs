//! Exact codimension-one completion of supplied symmetric rational matrices.
//!
//! For a nonempty square `A` and a pivot `p`, the sum-zero restriction
//! vanishes precisely when every pairing `Aᵢⱼ − Aᵢₚ − Aₚⱼ + Aₚₚ` is zero.
//! Then the unique vector `aᵢ = Aᵢₚ − Aₚₚ/2` gives `Aᵢⱼ = aᵢ + aⱼ`.
//! Factoring through the two columns `1` and `a` bounds the rank by two.

use crate::wide::{Rational128, Rational128Matrix, WideError};

const TWO: Rational128 = Rational128::from_i128(2);

/// Shape, premise, workspace or arithmetic failure in the completion operations.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CompletionError {
    /// A rectangular matrix has no symmetric completion in this domain.
    NotSquare,
    /// The empty square has no valid pivot.
    Empty,
    /// The matrix is not transpose-symmetric.
    Asymmetric,
    /// The pivot is outside the matrix.
    PivotOutOfBounds,
    /// The output length must agree with the order of the matrix.
    OutputLength,
    /// The candidate length must agree with the order of the matrix.
    CandidateLength,
    /// The vector length must agree with the certified completion.
    VectorLength,
    /// Scratch has fewer entries than the order of the matrix.
    InsufficientScratch,
    /// A checked scalar operation failed.
    Arithmetic(WideError),
    /// The constructed vector failed independent dense reconstruction.
    ReconstructionMismatch,
}

impl core::fmt::Display for CompletionError {
    fn fmt(&self, out: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Self::NotSquare => out.write_str("the completion matrix must be square"),
            Self::Empty => out.write_str("the completion matrix is empty"),
            Self::Asymmetric => out.write_str("the completion matrix is not transpose-symmetric"),
            Self::PivotOutOfBounds => out.write_str("the pivot is outside the completion matrix"),
            Self::OutputLength => {
                out.write_str("the completion output length does not match the matrix")
            }
            Self::CandidateLength => {
                out.write_str("the candidate length does not match the matrix")
            }
            Self::VectorLength => {
                out.write_str("the quadratic vector length does not match the completion")
            }
            Self::InsufficientScratch => out.write_str("insufficient completion scratch"),
            Self::ReconstructionMismatch => {
                out.write_str("the completion failed dense reconstruction")
            }
            Self::Arithmetic(error) => core::fmt::Display::fmt(error, out),
        }
    }
}

impl core::error::Error for CompletionError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Arithmetic(error) => Some(error),
            _ => None,
        }
    }
}

impl From<WideError> for CompletionError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// An exact nonzero pairing of two pivoted basis differences.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct NonzeroPairing {
    /// Index of the first basis difference.
    pub row: usize,
    /// Index of the second basis difference.
    pub column: usize,
    /// Value of the pairing in the original matrix coordinates.
    pub value: Rational128,
}

/// Verified outcome for the supplied sum-zero restriction.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Restriction {
    /// All basis-difference pairings vanish.
    Vanishes,
    /// A verified nonzero pairing disproves the vanishing restriction.
    Nonzero(NonzeroPairing),
}

/// Rank information from the exact entrywise factorization.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CompletionRankBound {
    /// The completed matrix is zero.
    Zero,
    /// The completed matrix is a nonzero constant matrix of rank one.
    One,
    /// The factorization bounds the rank by two.
    AtMostTwo,
}

/// A checked representation of the supplied matrix as `Aᵢⱼ = aᵢ + aⱼ`.
/// The verification lifetime covers both the matrix and the coefficients.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CertifiedCompletion<'a> {
    vector: &'a [Rational128],
    rank_bound: CompletionRankBound,
}

impl<'a> CertifiedCompletion<'a> {
    fn from_verified(vector: &'a [Rational128]) -> Self {
        let first = vector[0];
        let rank_bound = if vector.iter().any(|&entry| entry != first) {
            CompletionRankBound::AtMostTwo
        } else if first == Rational128::ZERO {
            CompletionRankBound::Zero
        } else {
            CompletionRankBound::One
        };
        Self { vector, rank_bound }
    }

    /// Borrow the verified coefficient vector.
    pub const fn vector(self) -> &'a [Rational128] {
        self.vector
    }

    /// Return the rank conclusion from the verified factorization.
    pub const fn rank_bound(self) -> CompletionRankBound {
        self.rank_bound
    }

    /// Evaluate `xᵀAx = 2(Σ xᵢ)(Σ aᵢxᵢ)` with linear scalar work.
    ///
    /// An exact zero coordinate sum returns zero before the second contraction.
    pub fn quadratic(self, x: &[Rational128]) -> Result<Rational128, CompletionError> {
        if x.len() != self.vector.len() {
            return Err(CompletionError::VectorLength);
        }
        let sum = x
            .iter()
            .try_fold(Rational128::ZERO, |sum, &entry| sum.checked_add(entry))?;
        if sum == Rational128::ZERO {
            return Ok(Rational128::ZERO);
        }
        let mut pairing = Rational128::ZERO;
        for (&coefficient, &entry) in self.vector.iter().zip(x) {
            pairing = pairing.checked_add(coefficient.checked_mul(entry)?)?;
        }
        Ok(sum.checked_mul(pairing)?.checked_mul(TWO)?)
    }
}

/// The verified arithmetic outcome of constructing a completion.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Completion<'a> {
    /// A coefficient vector has been checked against the entire matrix.
    Complete(CertifiedCompletion<'a>),
    /// A nonzero pairing rules out the completion for this matrix.
    Nonmatching(NonzeroPairing),
}

fn order(matrix: Rational128Matrix<'_>) -> Result<usize, CompletionError> {
    let order = matrix.rows();
    if order != matrix.cols() {
        return Err(CompletionError::NotSquare);
    }
    if order == 0 {
        return Err(CompletionError::Empty);
    }
    Ok(order)
}

fn require_symmetric(matrix: Rational128Matrix<'_>) -> Result<(), CompletionError> {
    if matrix.is_symmetric() {
        Ok(())
    } else {
        Err(CompletionError::Asymmetric)
    }
}

fn validate_pivot(order: usize, pivot: usize) -> Result<(), CompletionError> {
    if pivot < order {
        Ok(())
    } else {
        Err(CompletionError::PivotOutOfBounds)
    }
}

fn entry(
    matrix: Rational128Matrix<'_>,
    row: usize,
    column: usize,
) -> Result<Rational128, WideError> {
    matrix.get(row, column).ok_or(WideError::DimensionMismatch)
}

fn restriction(
    matrix: Rational128Matrix<'_>,
    order: usize,
    pivot: usize,
) -> Result<Restriction, CompletionError> {
    let diagonal = entry(matrix, pivot, pivot)?;
    // Symmetry establishes the opposite triangle. Pairings involving the
    // pivot vanish algebraically, which covers the entire singleton case.
    for row in 0..order {
        if row == pivot {
            continue;
        }
        let row_pivot = entry(matrix, row, pivot)?;
        for column in row..order {
            if column == pivot {
                continue;
            }
            let left = entry(matrix, row, column)?.checked_sub(row_pivot)?;
            let right = entry(matrix, pivot, column)?.checked_sub(diagonal)?;
            let value = left.checked_sub(right)?;
            if value != Rational128::ZERO {
                return Ok(Restriction::Nonzero(NonzeroPairing { row, column, value }));
            }
        }
    }
    Ok(Restriction::Vanishes)
}

/// Check the exact sum-zero restriction at a supplied pivot.
///
/// This scan uses quadratic scalar work and constant auxiliary storage. A
/// nonzero result carries a pairing at the reported indices.
pub fn check_zero_sum_restriction(
    matrix: Rational128Matrix<'_>,
    pivot: usize,
) -> Result<Restriction, CompletionError> {
    let order = order(matrix)?;
    validate_pivot(order, pivot)?;
    require_symmetric(matrix)?;
    restriction(matrix, order, pivot)
}

fn reconstructs(
    matrix: Rational128Matrix<'_>,
    candidate: &[Rational128],
) -> Result<bool, CompletionError> {
    for (row, &left) in candidate.iter().enumerate() {
        for (column, &right) in candidate.iter().enumerate() {
            if left.checked_add(right)? != entry(matrix, row, column)? {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Verify every original matrix entry, including the diagonal, without a pivot.
///
/// A checked mismatch returns `Ok(None)`. Arithmetic failures have a distinct
/// error result.
pub fn check_completion<'a>(
    matrix: Rational128Matrix<'a>,
    candidate: &'a [Rational128],
) -> Result<Option<CertifiedCompletion<'a>>, CompletionError> {
    let order = order(matrix)?;
    if candidate.len() != order {
        return Err(CompletionError::CandidateLength);
    }
    require_symmetric(matrix)?;
    Ok(reconstructs(matrix, candidate)?.then(|| CertifiedCompletion::from_verified(candidate)))
}

/// Construct and densely verify the exact completion vector at `pivot`.
///
/// The output has exact length `n` and scratch has at least `n` entries. The
/// implementation stages coefficients in the first `n` scratch entries until
/// dense reconstruction succeeds. Output changes on success only. Scratch
/// may have changed on a capacity or reconstruction error. The constructor
/// uses quadratic scalar work and no workspace allocation.
///
/// ```
/// use riemann_encabulator::{
///     completion::{completion_vector_into, Completion, CompletionRankBound},
///     wide::{Rational128, Rational128Matrix},
/// };
///
/// let matrix_entries = [Rational128::ONE; 4];
/// let matrix = Rational128Matrix::new(2, 2, &matrix_entries).unwrap();
/// let mut output = [Rational128::ZERO; 2];
/// let mut scratch = [Rational128::ZERO; 2];
/// let Completion::Complete(completion) =
///     completion_vector_into(matrix, 1, &mut output, &mut scratch).unwrap()
/// else {
///     panic!("expected a completion");
/// };
/// assert_eq!(completion.vector(), &[Rational128::new(1, 2).unwrap(); 2]);
/// assert_eq!(completion.rank_bound(), CompletionRankBound::One);
/// ```
pub fn completion_vector_into<'a>(
    matrix: Rational128Matrix<'a>,
    pivot: usize,
    output: &'a mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<Completion<'a>, CompletionError> {
    let order = order(matrix)?;
    validate_pivot(order, pivot)?;
    if output.len() != order {
        return Err(CompletionError::OutputLength);
    }
    let stage = scratch
        .get_mut(..order)
        .ok_or(CompletionError::InsufficientScratch)?;
    require_symmetric(matrix)?;
    if let Restriction::Nonzero(pairing) = restriction(matrix, order, pivot)? {
        return Ok(Completion::Nonmatching(pairing));
    }
    let half_diagonal = entry(matrix, pivot, pivot)?.checked_div(TWO)?;
    for (row, coefficient) in stage.iter_mut().enumerate() {
        *coefficient = entry(matrix, row, pivot)?.checked_sub(half_diagonal)?;
    }
    if !reconstructs(matrix, stage)? {
        return Err(CompletionError::ReconstructionMismatch);
    }
    output.copy_from_slice(stage);
    Ok(Completion::Complete(CertifiedCompletion::from_verified(
        output,
    )))
}
