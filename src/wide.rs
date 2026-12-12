//! Bounded exact rational arithmetic with signed 128-bit components.

use core::{cmp::Ordering, fmt};

use crate::rational::Rational;

// The standalone evidence harness also uses parsing errors and observations.
#[allow(dead_code)]
#[path = "arithmetic/rational128.rs"]
mod rational128;
use rational128::{Failure, Rational128 as Kernel, Widths};

/// Errors from arithmetic, matrix input, and scaled certificates in the wide profile.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum WideError {
    /// A rational denominator or common denominator must be positive.
    NonPositiveDenominator,
    /// The divisor is zero.
    DivisionByZero,
    /// A checked arithmetic intermediate, result, or dimension exceeds capacity.
    Overflow,
    /// The input lengths or matrix shapes do not agree.
    DimensionMismatch,
    /// A mathematical premise for the operation is invalid.
    InvalidDomain,
    /// A supplied common denominator or scaled entry violates its exact relation.
    InvalidScaling,
}

fn wide_error(error: Failure) -> WideError {
    match error {
        Failure::Capacity(_) => WideError::Overflow,
        Failure::NonPositiveDenominator => WideError::NonPositiveDenominator,
        Failure::DivisionByZero => WideError::DivisionByZero,
        Failure::Invalid(_) => WideError::InvalidDomain,
    }
}

impl fmt::Display for WideError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        out.write_str(match self {
            Self::NonPositiveDenominator => "denominator must be positive",
            Self::DivisionByZero => "division by zero",
            Self::Overflow => "wide arithmetic capacity exceeded",
            Self::DimensionMismatch => "dimension mismatch",
            Self::InvalidDomain => "invalid mathematical domain",
            Self::InvalidScaling => "invalid exact scaling relation",
        })
    }
}

impl core::error::Error for WideError {}

/// An exact reduced fraction with a signed `i128` numerator and a positive `i128`
/// denominator. Zero is exactly `0/1`.
///
/// Addition uses the denominator gcd, and multiplication and division cancel
/// common factors before forming products. The fixed width can reject an
/// intermediate even when the final mathematical result would fit.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(transparent)]
pub struct Rational128(Kernel);

impl Rational128 {
    /// The exact additive identity.
    pub const ZERO: Self = Self(Kernel::ZERO);

    /// The exact multiplicative identity.
    pub const ONE: Self = Self::from_i128(1);

    /// Reduce a fraction with a strictly positive denominator.
    pub fn new(numerator: i128, denominator: i128) -> Result<Self, WideError> {
        Kernel::new(numerator, denominator, &mut Widths::default())
            .map(Self)
            .map_err(wide_error)
    }

    /// Embed an integer exactly, including `i128::MIN`.
    pub const fn from_i128(numerator: i128) -> Self {
        Self(Kernel { n: numerator, d: 1 })
    }

    /// Return the reduced signed numerator.
    pub const fn numerator(self) -> i128 {
        self.0.numerator()
    }

    /// Return the reduced positive denominator.
    pub const fn denominator(self) -> i128 {
        self.0.denominator()
    }

    /// Add two fractions using the gcd of their denominators.
    pub fn checked_add(self, other: Self) -> Result<Self, WideError> {
        // Only these wrappers discard width observations. Keep the metered
        // arithmetic kernel intact for callers that inspect intermediates.
        if self == Self::ZERO {
            return Ok(other);
        }
        if other == Self::ZERO {
            return Ok(self);
        }
        self.0
            .add(other.0, &mut Widths::default())
            .map(Self)
            .map_err(wide_error)
    }

    /// Subtract two fractions without first negating the subtrahend.
    pub fn checked_sub(self, other: Self) -> Result<Self, WideError> {
        if other == Self::ZERO {
            return Ok(self);
        }
        self.0
            .sub(other.0, &mut Widths::default())
            .map(Self)
            .map_err(wide_error)
    }

    /// Multiply two fractions after canceling their cross factors.
    pub fn checked_mul(self, other: Self) -> Result<Self, WideError> {
        if self == Self::ZERO || other == Self::ZERO {
            return Ok(Self::ZERO);
        }
        self.0
            .mul(other.0, &mut Widths::default())
            .map(Self)
            .map_err(wide_error)
    }

    /// Divide by a nonzero fraction using unsigned magnitudes for cancellation.
    pub fn checked_div(self, other: Self) -> Result<Self, WideError> {
        self.0
            .div(other.0, &mut Widths::default())
            .map(Self)
            .map_err(wide_error)
    }

    /// Negate exactly, or return [`WideError::Overflow`] for `i128::MIN`.
    pub fn checked_neg(self) -> Result<Self, WideError> {
        self.0
            .neg(&mut Widths::default())
            .map(Self)
            .map_err(wide_error)
    }

    /// Narrow only when both reduced components fit the legacy fraction.
    pub fn try_into_rational(self) -> Result<Rational, WideError> {
        let numerator = i64::try_from(self.numerator()).map_err(|_| WideError::Overflow)?;
        let denominator = i64::try_from(self.denominator()).map_err(|_| WideError::Overflow)?;
        Rational::new(numerator, denominator).map_err(|_| WideError::InvalidDomain)
    }
}

impl Ord for Rational128 {
    fn cmp(&self, other: &Self) -> Ordering {
        self.0.cmp(other.0, &mut Widths::default())
    }
}

impl PartialOrd for Rational128 {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl fmt::Display for Rational128 {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        self.0.fmt(out)
    }
}

impl From<Rational> for Rational128 {
    /// Widen a legacy fraction exactly.
    fn from(value: Rational) -> Self {
        Self(Kernel {
            n: i128::from(value.numerator()),
            d: i128::from(value.denominator()),
        })
    }
}

/// A read-only view over row-major exact wide rational entries.
#[derive(Clone, Copy, Debug)]
pub struct Rational128Matrix<'a> {
    base_rows: usize,
    base_cols: usize,
    entries: &'a [Rational128],
    transposed: bool,
}

impl<'a> Rational128Matrix<'a> {
    /// Validate the shape and borrow its entries. Empty dimensions are valid.
    pub fn new(rows: usize, cols: usize, entries: &'a [Rational128]) -> Result<Self, WideError> {
        if rows.checked_mul(cols).ok_or(WideError::Overflow)? != entries.len() {
            return Err(WideError::DimensionMismatch);
        }
        Ok(Self {
            base_rows: rows,
            base_cols: cols,
            entries,
            transposed: false,
        })
    }

    /// Return the logical row count.
    pub const fn rows(self) -> usize {
        if self.transposed {
            self.base_cols
        } else {
            self.base_rows
        }
    }

    /// Return the logical column count.
    pub const fn cols(self) -> usize {
        if self.transposed {
            self.base_rows
        } else {
            self.base_cols
        }
    }

    /// Read one logical entry, returning `None` outside the matrix.
    pub fn get(self, row: usize, col: usize) -> Option<Rational128> {
        if row >= self.rows() || col >= self.cols() {
            return None;
        }
        let index = if self.transposed {
            col * self.base_cols + row
        } else {
            row * self.base_cols + col
        };
        self.entries.get(index).copied()
    }

    /// Swap logical axes without copying the entries.
    pub const fn transpose(mut self) -> Self {
        self.transposed = !self.transposed;
        self
    }

    /// Check exact symmetry. The empty square is symmetric.
    pub fn is_symmetric(self) -> bool {
        self.rows() == self.cols()
            && (0..self.rows()).all(|i| (0..i).all(|j| self.get(i, j) == self.get(j, i)))
    }

    /// Evaluate `x^T A x` by forming each row dot product before its outer term.
    /// The matrix may be nonsymmetric. The empty quadratic form is zero.
    /// This operation uses constant auxiliary storage.
    pub fn quadratic(self, x: &[Rational128]) -> Result<Rational128, WideError> {
        if self.rows() != self.cols() || self.cols() != x.len() {
            return Err(WideError::DimensionMismatch);
        }
        let mut sum = Rational128::ZERO;
        for (row, &left) in x.iter().enumerate() {
            let mut dot = Rational128::ZERO;
            for (col, &right) in x.iter().enumerate() {
                dot = dot.checked_add(
                    self.get(row, col)
                        .ok_or(WideError::DimensionMismatch)?
                        .checked_mul(right)?,
                )?;
            }
            sum = sum.checked_add(left.checked_mul(dot)?)?;
        }
        Ok(sum)
    }
}

pub(crate) fn common_denominator_gcd(a: i128, b: i128) -> Result<i128, WideError> {
    i128::try_from(rational128::gcd(a.unsigned_abs(), b.unsigned_abs()))
        .map_err(|_| WideError::Overflow)
}
