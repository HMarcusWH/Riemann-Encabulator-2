use core::cmp::Ordering;

use num_bigint::BigInt;
use num_rational::BigRational;

use crate::{Arithmetic, ArithmeticError};

/// A separate exhaustion result from the optional work-limited interface.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum MeteredArithmeticError {
    Arithmetic(ArithmeticError),
    WorkLimitExceeded,
}

/// An exact arithmetic session with a decreasing caller-selected work budget.
///
/// Each arithmetic call costs one unit. Decimal parsing costs one unit per
/// input byte, with a minimum of one. A call that reaches the underlying
/// arithmetic consumes its charge even if the arithmetic returns an error.
/// The meter counts calls and input bytes. Magnitude is bounded separately by
/// the underlying [`Arithmetic`] policy.
#[derive(Debug)]
pub struct MeteredArithmetic {
    arithmetic: Arithmetic,
    remaining: u64,
}

type MeteredResult<T> = Result<T, MeteredArithmeticError>;

impl MeteredArithmetic {
    pub(super) const fn new(arithmetic: Arithmetic, remaining: u64) -> Self {
        Self {
            arithmetic,
            remaining,
        }
    }

    pub const fn remaining_work(&self) -> u64 {
        self.remaining
    }

    pub fn parse_integer(&mut self, input: &str) -> MeteredResult<BigInt> {
        let charge = u64::try_from(input.len().max(1))
            .map_err(|_| MeteredArithmeticError::WorkLimitExceeded)?;
        self.run(charge, |arithmetic| arithmetic.parse_integer(input))
    }

    pub fn add_integer(&mut self, left: &BigInt, right: &BigInt) -> MeteredResult<BigInt> {
        self.run(1, |arithmetic| arithmetic.add_integer(left, right))
    }

    pub fn subtract_integer(&mut self, left: &BigInt, right: &BigInt) -> MeteredResult<BigInt> {
        self.run(1, |arithmetic| arithmetic.subtract_integer(left, right))
    }

    pub fn multiply_integer(&mut self, left: &BigInt, right: &BigInt) -> MeteredResult<BigInt> {
        self.run(1, |arithmetic| arithmetic.multiply_integer(left, right))
    }

    pub fn div_rem_integer(
        &mut self,
        dividend: &BigInt,
        divisor: &BigInt,
    ) -> MeteredResult<(BigInt, BigInt)> {
        self.run(1, |arithmetic| {
            arithmetic.div_rem_integer(dividend, divisor)
        })
    }

    pub fn gcd(&mut self, left: &BigInt, right: &BigInt) -> MeteredResult<BigInt> {
        self.run(1, |arithmetic| arithmetic.gcd(left, right))
    }

    // Check borrowed inputs before cloning potentially large user values.
    pub(crate) fn fraction(&mut self, n: &BigInt, d: &BigInt) -> MeteredResult<BigRational> {
        self.run(1, |a| {
            a.check_pair(n, d)?;
            a.rational(n.clone(), d.clone())
        })
    }

    pub fn rational(
        &mut self,
        numerator: BigInt,
        denominator: BigInt,
    ) -> MeteredResult<BigRational> {
        self.run(1, |arithmetic| arithmetic.rational(numerator, denominator))
    }

    pub fn add_rational(
        &mut self,
        left: &BigRational,
        right: &BigRational,
    ) -> MeteredResult<BigRational> {
        self.run(1, |arithmetic| arithmetic.add_rational(left, right))
    }

    pub fn subtract_rational(
        &mut self,
        left: &BigRational,
        right: &BigRational,
    ) -> MeteredResult<BigRational> {
        self.run(1, |arithmetic| arithmetic.subtract_rational(left, right))
    }

    pub fn multiply_rational(
        &mut self,
        left: &BigRational,
        right: &BigRational,
    ) -> MeteredResult<BigRational> {
        self.run(1, |arithmetic| arithmetic.multiply_rational(left, right))
    }

    pub fn divide_rational(
        &mut self,
        left: &BigRational,
        right: &BigRational,
    ) -> MeteredResult<BigRational> {
        self.run(1, |arithmetic| arithmetic.divide_rational(left, right))
    }

    pub fn compare_rational(
        &mut self,
        left: &BigRational,
        right: &BigRational,
    ) -> MeteredResult<Ordering> {
        self.run(1, |arithmetic| arithmetic.compare_rational(left, right))
    }

    fn run<T>(
        &mut self,
        charge: u64,
        operation: impl FnOnce(Arithmetic) -> Result<T, ArithmeticError>,
    ) -> MeteredResult<T> {
        self.remaining = self
            .remaining
            .checked_sub(charge)
            .ok_or(MeteredArithmeticError::WorkLimitExceeded)?;
        operation(self.arithmetic).map_err(MeteredArithmeticError::Arithmetic)
    }
}
