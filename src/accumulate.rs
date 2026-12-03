//! Exact common-denominator accumulation for the wide arithmetic profile.

use crate::wide::{common_denominator_gcd, Rational128, WideError};

/// Running exact sum `numerator / denominator` with a positive denominator.
///
/// The pair stays unreduced until [`Self::finish`]. An adaptive accumulator
/// grows its denominator by the checked least common multiple. A fixed
/// accumulator requires the supplied denominator to be a multiple of each
/// term's denominator. Both use constant auxiliary storage. A failed update
/// leaves the previous sum and denominator valid.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Rational128Accumulator {
    numerator: i128,
    denominator: i128,
    fixed: bool,
}

impl Rational128Accumulator {
    /// Start an adaptive sum at zero.
    pub const fn new() -> Self {
        Self {
            numerator: 0,
            denominator: 1,
            fixed: false,
        }
    }

    /// Start a zero sum with a caller-provided positive common denominator.
    pub fn with_denominator(denominator: i128) -> Result<Self, WideError> {
        if denominator <= 0 {
            return Err(WideError::NonPositiveDenominator);
        }
        Ok(Self {
            numerator: 0,
            denominator,
            fixed: true,
        })
    }

    /// Return the currently retained denominator before reduction.
    pub const fn denominator(self) -> i128 {
        self.denominator
    }

    /// Add a term, with all scale products and the sum checked.
    pub fn add(&mut self, value: Rational128) -> Result<(), WideError> {
        self.update(value, false)
    }

    /// Subtract a term without first negating its numerator.
    pub fn sub(&mut self, value: Rational128) -> Result<(), WideError> {
        self.update(value, true)
    }

    /// Finish by normalizing the exact sum. Zero is returned as `0/1`.
    pub fn finish(self) -> Result<Rational128, WideError> {
        Rational128::new(self.numerator, self.denominator)
    }

    fn update(&mut self, value: Rational128, subtract: bool) -> Result<(), WideError> {
        let other = value.denominator();
        let (left_scale, right_scale) = if self.fixed {
            if self.denominator % other != 0 {
                return Err(WideError::InvalidScaling);
            }
            (1, self.denominator / other)
        } else {
            let gcd = common_denominator_gcd(self.denominator, other)?;
            (other / gcd, self.denominator / gcd)
        };
        let left = self
            .numerator
            .checked_mul(left_scale)
            .ok_or(WideError::Overflow)?;
        let right = value
            .numerator()
            .checked_mul(right_scale)
            .ok_or(WideError::Overflow)?;
        let numerator = if subtract {
            left.checked_sub(right)
        } else {
            left.checked_add(right)
        }
        .ok_or(WideError::Overflow)?;
        let denominator = self
            .denominator
            .checked_mul(left_scale)
            .ok_or(WideError::Overflow)?;
        self.numerator = numerator;
        self.denominator = denominator;
        Ok(())
    }
}

impl Default for Rational128Accumulator {
    fn default() -> Self {
        Self::new()
    }
}
