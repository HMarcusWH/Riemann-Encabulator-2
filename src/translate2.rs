//! Exact two-by-two equal-diagonal real rational forms.
//!
//! The entries are the common diagonal `d` and the upper-right coupling
//! `c`, with lower-left entry `c`. The two eigenvalues have signs given by
//! `d + c` and `d - c`. Their signs need only exact comparisons.
//!
//! ```
//! use riemann_encabulator::{translate2::EqualDiagonalBlock, wide::Rational128 as Q};
//!
//! let block = EqualDiagonalBlock::new(Q::from_i128(-2), Q::ONE);
//! assert_eq!(block.determinant()?, Q::from_i128(3));
//! assert_eq!(block.inertia().negative, 2);
//! let witness = block.negative_witness()?.expect("negative diagonal");
//! assert!(block.check_negative_witness(witness)?);
//! assert_eq!(witness.energy, Q::from_i128(-2));
//! # Ok::<(), riemann_encabulator::wide::WideError>(())
//! ```

use core::cmp::Ordering::{self, Equal, Greater, Less};

use crate::{
    gram_witness::BlockInertia,
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// A real rational symmetric block `[[d,c],[c,d]]`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct EqualDiagonalBlock {
    diagonal: Rational128,
    coupling: Rational128,
}

/// Exact determinant and inertia of an equal-diagonal block.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TranslateClassification {
    /// The determinant `d² - c²`.
    pub determinant: Rational128,
    /// Counts of positive, negative, and zero eigenvalues.
    pub inertia: BlockInertia,
}

/// A direction and its claimed strict negative value on the block.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TranslateWitness {
    /// A direction in the original two coordinates.
    pub direction: [Rational128; 2],
    /// The quadratic value on the actual block.
    pub energy: Rational128,
}

fn sum_sign(left: Q, right: Q) -> Ordering {
    match (left.cmp(&Q::ZERO), right.cmp(&Q::ZERO)) {
        (Greater, Less) => right.cmp(&left.checked_neg().expect("positive rational negation")),
        (Less, Greater) => left.cmp(&right.checked_neg().expect("positive rational negation")),
        (Equal, sign) | (sign, Equal) => sign,
        (sign, _) => sign,
    }
}

impl EqualDiagonalBlock {
    /// Form the block from its common diagonal and real coupling.
    pub const fn new(diagonal: Rational128, coupling: Rational128) -> Self {
        Self { diagonal, coupling }
    }

    /// Check that an actual matrix has order two, a common diagonal, and
    /// matching off-diagonal entries before reading the block parameters.
    pub fn from_matrix(matrix: Rational128Matrix<'_>) -> Result<Self, WideError> {
        if matrix.rows() != 2 || matrix.cols() != 2 {
            return Err(WideError::DimensionMismatch);
        }
        let diagonal = matrix.get(0, 0).expect("checked matrix order");
        let coupling = matrix.get(0, 1).expect("checked matrix order");
        if matrix.get(1, 1) != Some(diagonal) || matrix.get(1, 0) != Some(coupling) {
            return Err(WideError::InvalidDomain);
        }
        Ok(Self::new(diagonal, coupling))
    }

    /// Compute the exact determinant via `(d-c)(d+c)).
    ///
    /// Either zero factor is detected before computing the other. Nonzero
    /// factors and the result are subject to the checked rational capacity.
    pub fn determinant(self) -> Result<Rational128, WideError> {
        if self.diagonal == self.coupling || sum_sign(self.diagonal, self.coupling) == Equal {
            return Ok(Q::ZERO);
        }
        self.diagonal
            .checked_sub(self.coupling)?
            .checked_mul(self.diagonal.checked_add(self.coupling)?)
    }

    /// Classify both eigenvalue signs without forming their numerical values.
    pub fn inertia(self) -> BlockInertia {
        let first = sum_sign(self.diagonal, self.coupling);
        let second = self.diagonal.cmp(&self.coupling);
        BlockInertia {
            positive: usize::from(first == Greater) + usize::from(second == Greater),
            negative: usize::from(first == Less) + usize::from(second == Less),
            zero: usize::from(first == Equal) + usize::from(second == Equal),
        }
    }

    /// Whether both eigenvalues are nonnegative.
    pub fn is_psd(self) -> bool {
        self.inertia().negative == 0
    }

    /// Return the determinant together with the exact inertia.
    pub fn classify(self) -> Result<TranslateClassification, WideError> {
        Ok(TranslateClassification {
            determinant: self.determinant()?,
            inertia: self.inertia(),
        })
    }

    /// Evaluate a direction against the actual two-by-two symmetric form.
    pub fn energy(self, direction: [Rational128; 2]) -> Result<Rational128, WideError> {
        let entries = [self.diagonal, self.coupling, self.coupling, self.diagonal];
        Rational128Matrix::new(2, 2, &entries)?.quadratic(&direction)
    }

    /// Construct and check the rational principal or Schur direction.
    ///
    /// A negative diagonal gives `(1,0)`. A zero diagonal with nonzero
    /// coupling gives `(-c,1)`. The remaining negative branch gives
    /// `(-c,d)`. A PSD block returns `Ok(None)`. Arithmetic failure has
    /// a distinct error outcome.
    pub fn negative_witness(self) -> Result<Option<TranslateWitness>, WideError> {
        let direction = if self.diagonal < Q::ZERO {
            [Q::ONE, Q::ZERO]
        } else if self.is_psd() {
            return Ok(None);
        } else if self.diagonal == Q::ZERO {
            [self.coupling.checked_neg()?, Q::ONE]
        } else {
            [self.coupling.checked_neg()?, self.diagonal]
        };
        let energy = self.energy(direction)?;
        if energy >= Q::ZERO {
            return Err(WideError::InvalidDomain);
        }
        Ok(Some(TranslateWitness { direction, energy }))
    }

    /// Independently test the claimed strict energy in the original coordinates.
    pub fn check_negative_witness(self, witness: TranslateWitness) -> Result<bool, WideError> {
        Ok(witness.energy < Q::ZERO && self.energy(witness.direction)? == witness.energy)
    }
}
