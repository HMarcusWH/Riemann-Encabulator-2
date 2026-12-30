#![forbid(unsafe_code)]

//! Owned integer and rational operations with an explicit magnitude budget.
//! Use [`ratio`] for metered first-order polynomial-ratio fits and exact forecasts.
//! Use [`linear`] for certified exact linear algebra on large sparse matrices.

use core::cmp::Ordering;
use num_bigint::BigInt;
use num_integer::Integer;
use num_rational::BigRational;
use num_traits::Zero;

pub mod divided_power;
pub mod linear;
mod metered;
pub mod prime_modes;
pub mod ramp;
pub mod ratio;

pub use metered::{MeteredArithmetic, MeteredArithmeticError};

/// All operands and individual arithmetic intermediates must fit this bit budget.
/// The bound controls numeric size, independent of allocator and wall-clock limits.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Arithmetic {
    max_bits: u64,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum ArithmeticError {
    InvalidBudget,
    Capacity,
    InvalidInteger,
    DivisionByZero,
}

impl Arithmetic {
    pub fn new(max_bits: u64) -> Result<Self, ArithmeticError> {
        if max_bits == 0 {
            return Err(ArithmeticError::InvalidBudget);
        }
        Ok(Self { max_bits })
    }

    pub const fn max_bits(self) -> u64 {
        self.max_bits
    }

    /// Add a caller-owned operation and decimal-input budget.
    pub const fn with_work_limit(self, work_limit: u64) -> MeteredArithmetic {
        MeteredArithmetic::new(self, work_limit)
    }

    pub fn parse_integer(self, input: &str) -> Result<BigInt, ArithmeticError> {
        // Count significant digits before handing the input to an allocating parser.
        // Fall back to an exact magnitude check for values near the boundary.
        let magnitude = input.strip_prefix(['+', '-']).unwrap_or(input);
        if magnitude.is_empty() || !magnitude.bytes().all(|byte| byte.is_ascii_digit()) {
            return Err(ArithmeticError::InvalidInteger);
        }
        let digits = magnitude.trim_start_matches('0');
        let lower_bound = u64::try_from(digits.len().saturating_sub(1))
            .map_err(|_| ArithmeticError::Capacity)?
            .saturating_mul(3);
        if lower_bound >= self.max_bits {
            return Err(ArithmeticError::Capacity);
        }
        if digits.is_empty() {
            return Ok(BigInt::ZERO);
        }
        let mut value = digits
            .parse::<BigInt>()
            .map_err(|_| ArithmeticError::InvalidInteger)?;
        if input.starts_with('-') {
            value = -value;
        }
        self.accept(value)
    }

    pub fn add_integer(self, left: &BigInt, right: &BigInt) -> Result<BigInt, ArithmeticError> {
        self.check_pair(left, right)?;
        self.accept(left + right)
    }

    pub fn subtract_integer(
        self,
        left: &BigInt,
        right: &BigInt,
    ) -> Result<BigInt, ArithmeticError> {
        self.check_pair(left, right)?;
        self.accept(left - right)
    }

    pub fn multiply_integer(
        self,
        left: &BigInt,
        right: &BigInt,
    ) -> Result<BigInt, ArithmeticError> {
        self.check_pair(left, right)?;
        if left.is_zero() || right.is_zero() {
            return Ok(BigInt::ZERO);
        }
        if left.bits().saturating_add(right.bits()).saturating_sub(1) > self.max_bits {
            return Err(ArithmeticError::Capacity);
        }
        self.accept(left * right)
    }

    /// Euclidean division with a nonnegative remainder smaller than the absolute divisor.
    pub fn div_rem_integer(
        self,
        dividend: &BigInt,
        divisor: &BigInt,
    ) -> Result<(BigInt, BigInt), ArithmeticError> {
        self.check_pair(dividend, divisor)?;
        if divisor.is_zero() {
            return Err(ArithmeticError::DivisionByZero);
        }
        if divisor.sign() == num_bigint::Sign::Minus {
            let (quotient, remainder) = dividend.div_mod_floor(&-divisor);
            return Ok((-quotient, remainder));
        }
        Ok(dividend.div_mod_floor(divisor))
    }

    pub fn gcd(self, left: &BigInt, right: &BigInt) -> Result<BigInt, ArithmeticError> {
        self.check_pair(left, right)?;
        Ok(left.gcd(right))
    }

    /// Construct a reduced fraction with positive denominator.
    pub fn rational(
        self,
        numerator: BigInt,
        denominator: BigInt,
    ) -> Result<BigRational, ArithmeticError> {
        self.check_pair(&numerator, &denominator)?;
        if denominator.is_zero() {
            return Err(ArithmeticError::DivisionByZero);
        }
        Ok(BigRational::new(numerator, denominator))
    }

    pub fn add_rational(
        self,
        left: &BigRational,
        right: &BigRational,
    ) -> Result<BigRational, ArithmeticError> {
        self.add_fractions(left, right, false)
    }

    pub fn subtract_rational(
        self,
        left: &BigRational,
        right: &BigRational,
    ) -> Result<BigRational, ArithmeticError> {
        self.add_fractions(left, right, true)
    }

    pub fn multiply_rational(
        self,
        left: &BigRational,
        right: &BigRational,
    ) -> Result<BigRational, ArithmeticError> {
        self.check_fractions(left, right)?;
        self.multiply_fractions(left.numer(), left.denom(), right.numer(), right.denom())
    }

    pub fn divide_rational(
        self,
        left: &BigRational,
        right: &BigRational,
    ) -> Result<BigRational, ArithmeticError> {
        self.check_fractions(left, right)?;
        if right.numer().is_zero() {
            return Err(ArithmeticError::DivisionByZero);
        }
        self.multiply_fractions(left.numer(), left.denom(), right.denom(), right.numer())
    }

    pub fn compare_rational(
        self,
        left: &BigRational,
        right: &BigRational,
    ) -> Result<Ordering, ArithmeticError> {
        self.check_fractions(left, right)?;
        if left.denom().sign() == num_bigint::Sign::Minus {
            return self.compare_rational(
                &self.rational(left.numer().clone(), left.denom().clone())?,
                right,
            );
        }
        if right.denom().sign() == num_bigint::Sign::Minus {
            return self.compare_rational(
                left,
                &self.rational(right.numer().clone(), right.denom().clone())?,
            );
        }
        let shared = left.denom().gcd(right.denom());
        let left_scaled = self.multiply_integer(left.numer(), &(right.denom() / &shared))?;
        let right_scaled = self.multiply_integer(right.numer(), &(left.denom() / shared))?;
        Ok(left_scaled.cmp(&right_scaled))
    }

    fn add_fractions(
        self,
        left: &BigRational,
        right: &BigRational,
        subtract: bool,
    ) -> Result<BigRational, ArithmeticError> {
        self.check_fractions(left, right)?;
        if left.denom() == right.denom() && left.denom().sign() == num_bigint::Sign::Plus {
            let numerator = if subtract {
                self.subtract_integer(left.numer(), right.numer())?
            } else {
                self.add_integer(left.numer(), right.numer())?
            };
            return self.rational(numerator, left.denom().clone());
        }
        let shared = left.denom().gcd(right.denom());
        let left_scale = right.denom() / &shared;
        let right_scale = left.denom() / shared;
        let left_scaled = self.multiply_integer(left.numer(), &left_scale)?;
        let right_scaled = self.multiply_integer(right.numer(), &right_scale)?;
        let numerator = if subtract {
            self.subtract_integer(&left_scaled, &right_scaled)?
        } else {
            self.add_integer(&left_scaled, &right_scaled)?
        };
        let denominator = self.multiply_integer(left.denom(), &left_scale)?;
        self.rational(numerator, denominator)
    }

    fn multiply_fractions(
        self,
        left_num: &BigInt,
        left_den: &BigInt,
        right_num: &BigInt,
        right_den: &BigInt,
    ) -> Result<BigRational, ArithmeticError> {
        let first = left_num.gcd(right_den);
        let second = right_num.gcd(left_den);
        let numerator = self.multiply_integer(&(left_num / &first), &(right_num / &second))?;
        let denominator = self.multiply_integer(&(left_den / second), &(right_den / first))?;
        self.rational(numerator, denominator)
    }

    fn check_pair(self, left: &BigInt, right: &BigInt) -> Result<(), ArithmeticError> {
        if left.bits().max(right.bits()) > self.max_bits {
            return Err(ArithmeticError::Capacity);
        }
        Ok(())
    }

    fn check_fractions(
        self,
        left: &BigRational,
        right: &BigRational,
    ) -> Result<(), ArithmeticError> {
        self.check_pair(left.numer(), left.denom())?;
        self.check_pair(right.numer(), right.denom())?;
        if left.denom().is_zero() || right.denom().is_zero() {
            return Err(ArithmeticError::DivisionByZero);
        }
        Ok(())
    }

    fn accept(self, value: BigInt) -> Result<BigInt, ArithmeticError> {
        if value.bits() > self.max_bits {
            return Err(ArithmeticError::Capacity);
        }
        Ok(value)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn arithmetic_beyond_the_bounded_profiles() {
        let arithmetic = Arithmetic::new(9000).unwrap();
        let a = BigInt::from(1u8) << 4097usize;
        assert_eq!(arithmetic.parse_integer(&a.to_string()), Ok(a.clone()));
        let b = arithmetic.multiply_integer(&a, &a).unwrap();
        assert_eq!(b.bits(), 8195);
        assert_eq!(
            arithmetic.div_rem_integer(&b, &a).unwrap(),
            (a, BigInt::ZERO)
        );
    }

    #[test]
    fn sign_cancellation_and_capacity_are_exact() {
        let arithmetic = Arithmetic::new(130).unwrap();
        let bits = BigInt::from(1u8) << 129usize;
        let left = arithmetic.rational(bits.clone(), 3.into()).unwrap();
        let right = arithmetic.rational((-3).into(), bits.clone()).unwrap();
        assert_eq!(
            arithmetic.multiply_rational(&left, &right).unwrap(),
            BigRational::from_integer((-1).into())
        );
        assert_eq!(
            arithmetic.add_rational(&left, &left),
            Err(ArithmeticError::Capacity)
        );
        assert_eq!(
            arithmetic.multiply_integer(&bits, &bits),
            Err(ArithmeticError::Capacity)
        );
        assert_eq!(arithmetic.parse_integer("0").unwrap(), BigInt::ZERO);
        assert_eq!(
            arithmetic
                .div_rem_integer(&(-9).into(), &(-4).into())
                .unwrap(),
            (3.into(), 3.into())
        );
        assert_eq!(
            arithmetic.divide_rational(&left, &BigRational::zero()),
            Err(ArithmeticError::DivisionByZero)
        );
    }

    #[test]
    fn malformed_supplied_fraction_cannot_panic_or_change_sign() {
        let arithmetic = Arithmetic::new(32).unwrap();
        let bad = BigRational::new_raw(0.into(), 0.into());
        let negative = BigRational::new_raw(1.into(), (-2).into());
        let zero = BigRational::zero();
        assert_eq!(
            arithmetic.compare_rational(&bad, &zero),
            Err(ArithmeticError::DivisionByZero)
        );
        assert_eq!(
            arithmetic.compare_rational(&negative, &zero),
            Ok(Ordering::Less)
        );
        assert_eq!(
            arithmetic.subtract_rational(&negative, &negative).unwrap(),
            zero
        );
    }
}
pub mod secant;
