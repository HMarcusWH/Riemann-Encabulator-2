//! Verification-only codimension-one completion over bounded exact rationals.

#![no_std]
#![forbid(unsafe_code)]

use riemann_encabulator::{matrix::RationalMatrix, rational::Rational, Error};

const TWO: Rational = Rational::from_integer(2);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CompletionError {
    NotSquare,
    Empty,
    Asymmetric,
    PivotOutOfBounds,
    OutputLength,
    CandidateLength,
    VectorLength,
    InsufficientScratch,
    Arithmetic(Error),
    ReconstructionMismatch,
}

impl From<Error> for CompletionError {
    fn from(error: Error) -> Self {
        Self::Arithmetic(error)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct NonzeroPairing {
    pub row: usize,
    pub column: usize,
    pub value: Rational,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Restriction {
    Vanishes,
    Nonzero(NonzeroPairing),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RankBound {
    Zero,
    One,
    AtMostTwo,
}

/// A dense checked representation of the matrix as `A[i,j] = a[i] + a[j]`.
/// The verification lifetime covers both the matrix and the coefficients.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CertifiedCompletion<'a> {
    vector: &'a [Rational],
    rank_bound: RankBound,
}

impl<'a> CertifiedCompletion<'a> {
    fn from_verified(vector: &'a [Rational]) -> Self {
        let first = vector[0];
        let rank_bound = if vector.iter().any(|&entry| entry != first) {
            RankBound::AtMostTwo
        } else if first == Rational::ZERO {
            RankBound::Zero
        } else {
            RankBound::One
        };
        Self { vector, rank_bound }
    }

    pub fn vector(self) -> &'a [Rational] {
        self.vector
    }

    pub fn rank_bound(self) -> RankBound {
        self.rank_bound
    }

    /// Evaluate `x^T A x = 2 (sum x_i) (sum a_i x_i)` in linear scalar work.
    pub fn quadratic(self, x: &[Rational]) -> Result<Rational, CompletionError> {
        if x.len() != self.vector.len() {
            return Err(CompletionError::VectorLength);
        }
        let sum = x
            .iter()
            .try_fold(Rational::ZERO, |sum, &entry| sum.checked_add(entry))?;
        if sum == Rational::ZERO {
            return Ok(Rational::ZERO);
        }
        let mut pairing = Rational::ZERO;
        for (&coefficient, &entry) in self.vector.iter().zip(x) {
            pairing = pairing.checked_add(coefficient.checked_mul(entry)?)?;
        }
        Ok(sum.checked_mul(pairing)?.checked_mul(TWO)?)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Completion<'a> {
    Complete(CertifiedCompletion<'a>),
    Nonmatching(NonzeroPairing),
}

fn validate_square(matrix: RationalMatrix<'_>) -> Result<usize, CompletionError> {
    let order = matrix.rows();
    if order != matrix.cols() {
        return Err(CompletionError::NotSquare);
    }
    if order == 0 {
        return Err(CompletionError::Empty);
    }
    if !matrix.is_symmetric() {
        return Err(CompletionError::Asymmetric);
    }
    Ok(order)
}

fn validate_pivot(order: usize, pivot: usize) -> Result<(), CompletionError> {
    if pivot < order {
        Ok(())
    } else {
        Err(CompletionError::PivotOutOfBounds)
    }
}

fn entry(matrix: RationalMatrix<'_>, row: usize, column: usize) -> Rational {
    matrix.get(row, column).expect("validated matrix index")
}

fn restriction(
    matrix: RationalMatrix<'_>,
    order: usize,
    pivot: usize,
) -> Result<Restriction, CompletionError> {
    let diagonal = entry(matrix, pivot, pivot);
    // Symmetry covers the opposite triangle. Pivot rows and columns vanish
    // algebraically, which also covers the whole restriction at order one.
    for row in 0..order {
        if row == pivot {
            continue;
        }
        let row_pivot = entry(matrix, row, pivot);
        for column in row..order {
            if column == pivot {
                continue;
            }
            let left = entry(matrix, row, column).checked_sub(row_pivot)?;
            let right = entry(matrix, pivot, column).checked_sub(diagonal)?;
            let value = left.checked_sub(right)?;
            if value != Rational::ZERO {
                return Ok(Restriction::Nonzero(NonzeroPairing { row, column, value }));
            }
        }
    }
    Ok(Restriction::Vanishes)
}

pub fn check_zero_sum_restriction(
    matrix: RationalMatrix<'_>,
    pivot: usize,
) -> Result<Restriction, CompletionError> {
    let order = validate_square(matrix)?;
    validate_pivot(order, pivot)?;
    restriction(matrix, order, pivot)
}

fn reconstructs(
    matrix: RationalMatrix<'_>,
    candidate: &[Rational],
) -> Result<bool, CompletionError> {
    for (row, &left) in candidate.iter().enumerate() {
        for (column, &right) in candidate.iter().enumerate() {
            if left.checked_add(right)? != entry(matrix, row, column) {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Verify every matrix entry, including the diagonal, independently of any pivot.
pub fn check_completion<'a>(
    matrix: RationalMatrix<'a>,
    candidate: &'a [Rational],
) -> Result<Option<CertifiedCompletion<'a>>, CompletionError> {
    let order = validate_square(matrix)?;
    if candidate.len() != order {
        return Err(CompletionError::CandidateLength);
    }
    Ok(reconstructs(matrix, candidate)?.then(|| CertifiedCompletion::from_verified(candidate)))
}

/// Stage coefficients in the first `n` scratch entries, then independently
/// check the dense reconstruction. Output changes only on completion.
/// Scratch contents may change on arithmetic or reconstruction failure.
pub fn completion_vector_into<'a>(
    matrix: RationalMatrix<'a>,
    pivot: usize,
    output: &'a mut [Rational],
    scratch: &mut [Rational],
) -> Result<Completion<'a>, CompletionError> {
    let order = validate_square(matrix)?;
    validate_pivot(order, pivot)?;
    if output.len() != order {
        return Err(CompletionError::OutputLength);
    }
    let stage = scratch
        .get_mut(..order)
        .ok_or(CompletionError::InsufficientScratch)?;
    if let Restriction::Nonzero(pairing) = restriction(matrix, order, pivot)? {
        return Ok(Completion::Nonmatching(pairing));
    }
    let half_diagonal = entry(matrix, pivot, pivot).checked_div(TWO)?;
    for (row, coefficient) in stage.iter_mut().enumerate() {
        *coefficient = entry(matrix, row, pivot).checked_sub(half_diagonal)?;
    }
    if !reconstructs(matrix, stage)? {
        return Err(CompletionError::ReconstructionMismatch);
    }
    output.copy_from_slice(stage);
    Ok(Completion::Complete(CertifiedCompletion::from_verified(
        output,
    )))
}
