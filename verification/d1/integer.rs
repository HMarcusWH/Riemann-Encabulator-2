//! Bounded reference integer for the D1 workload and storage experiments.
//!
//! Words are little-endian. `used` excludes all trailing zero words and zero
//! always has a positive sign. Arithmetic uses the active words only.

use core::{cmp::Ordering, fmt};

#[cfg(not(d1_u32_limbs))]
pub type Word = u64;
#[cfg(not(d1_u32_limbs))]
type Wide = u128;
#[cfg(d1_u32_limbs)]
pub type Word = u32;
#[cfg(d1_u32_limbs)]
type Wide = u64;

pub const WORD_BITS: usize = Word::BITS as usize;
#[cfg(not(d1_compact))]
pub const MAX_BITS: usize = 4096;
#[cfg(d1_compact)]
pub const MAX_BITS: usize = 2048;
pub const MAX_WORDS: usize = MAX_BITS / WORD_BITS;
#[cfg(not(d1_u32_limbs))]
const DECIMAL_DIGITS: usize = 19;
#[cfg(d1_u32_limbs)]
const DECIMAL_DIGITS: usize = 9;
const DECIMAL_BASE: Word = Word::pow(10, DECIMAL_DIGITS as u32);
const DECIMAL_CHUNKS: usize = MAX_BITS.div_ceil(DECIMAL_BASE.ilog2() as usize);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    Overflow,
    InvalidDecimal,
    DivisionByZero,
    NonExactDivision,
}

impl fmt::Display for Error {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        out.write_str(match self {
            Self::Overflow => "integer capacity exceeded",
            Self::InvalidDecimal => "invalid decimal integer",
            Self::DivisionByZero => "division by zero",
            Self::NonExactDivision => "division has a nonzero remainder",
        })
    }
}

impl core::error::Error for Error {}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Int {
    words: [Word; MAX_WORDS],
    used: usize,
    negative: bool,
}

impl Int {
    pub const fn zero() -> Self {
        Self {
            words: [0; MAX_WORDS],
            used: 0,
            negative: false,
        }
    }

    pub const fn one() -> Self {
        let mut result = Self::zero();
        result.words[0] = 1;
        result.used = 1;
        result
    }

    pub fn from_magnitude(words: &[Word], negative: bool) -> Result<Self, Error> {
        if words.len() > MAX_WORDS {
            return Err(Error::Overflow);
        }
        let mut result = Self::zero();
        result.words[..words.len()].copy_from_slice(words);
        result.used = words.len();
        result.negative = negative;
        result.normalize();
        Ok(result)
    }

    pub fn parse(decimal: &str) -> Result<Self, Error> {
        let (negative, digits) = match decimal.as_bytes() {
            [b'-', digits @ ..] => (true, digits),
            [b'+', digits @ ..] => (false, digits),
            digits => (false, digits),
        };
        if digits.is_empty() || !digits.iter().all(u8::is_ascii_digit) {
            return Err(Error::InvalidDecimal);
        }
        let mut result = Self::zero();
        for digit in digits {
            let mut carry = Wide::from(digit - b'0');
            for word in &mut result.words[..result.used] {
                let part = Wide::from(*word) * 10 + carry;
                *word = part as Word;
                carry = part >> WORD_BITS;
            }
            result.push_carry(carry as Word)?;
        }
        result.negative = negative && !result.is_zero();
        Ok(result)
    }

    pub fn magnitude(&self) -> &[Word] {
        &self.words[..self.used]
    }

    pub fn is_zero(&self) -> bool {
        self.used == 0
    }

    pub fn is_negative(&self) -> bool {
        self.negative
    }

    pub fn bits(&self) -> usize {
        self.magnitude().last().map_or(0, |high| {
            self.used * WORD_BITS - high.leading_zeros() as usize
        })
    }

    pub fn neg(&self) -> Self {
        let mut result = self.clone();
        result.negative = !self.negative && !self.is_zero();
        result
    }

    pub fn cmp_abs(&self, other: &Self) -> Ordering {
        self.used.cmp(&other.used).then_with(|| {
            self.magnitude()
                .iter()
                .rev()
                .cmp(other.magnitude().iter().rev())
        })
    }

    pub fn add(&self, other: &Self) -> Result<Self, Error> {
        self.add_signed(other, other.negative)
    }

    pub fn sub(&self, other: &Self) -> Result<Self, Error> {
        self.add_signed(other, !other.negative)
    }

    pub fn mul(&self, other: &Self) -> Result<Self, Error> {
        if self.is_zero() || other.is_zero() {
            return Ok(Self::zero());
        }
        // A nonzero product needs at least this many bits, with no possible
        // cancellation among its unsigned schoolbook terms.
        if self.bits() + other.bits() - 1 > MAX_BITS {
            return Err(Error::Overflow);
        }
        let mut product = Self::zero();
        for (i, &lhs) in self.magnitude().iter().enumerate() {
            let mut carry = 0;
            for (j, &rhs) in other.magnitude().iter().enumerate() {
                let word = &mut product.words[i + j];
                let part = Wide::from(lhs) * Wide::from(rhs) + Wide::from(*word) + carry;
                *word = part as Word;
                carry = part >> WORD_BITS;
            }
            if carry != 0 {
                let word = product
                    .words
                    .get_mut(i + other.used)
                    .ok_or(Error::Overflow)?;
                *word = carry as Word;
            }
        }
        product.used = (self.used + other.used).min(MAX_WORDS);
        product.negative = self.negative != other.negative;
        product.normalize();
        Ok(product)
    }

    /// Truncate the quotient toward zero. A nonzero remainder has the dividend's sign.
    pub fn div_rem(&self, divisor: &Self) -> Result<(Self, Self), Error> {
        if divisor.is_zero() {
            return Err(Error::DivisionByZero);
        }
        let mut remainder = self.clone();
        if self.cmp_abs(divisor) == Ordering::Less {
            return Ok((Self::zero(), remainder));
        }
        let mut quotient;
        if divisor.used == 1 {
            quotient = remainder;
            let word = quotient.div_word(divisor.words[0]);
            remainder = Self::from_magnitude(&[word], self.negative)?;
        } else {
            let distance = self.bits() - divisor.bits();
            let mut shifted = divisor.shift_left(distance)?;
            quotient = Self::zero();
            quotient.used = distance / WORD_BITS + 1;
            for bit in (0..=distance).rev() {
                if remainder.cmp_abs(&shifted) != Ordering::Less {
                    remainder.subtract_abs(&shifted);
                    quotient.words[bit / WORD_BITS] |= 1 << (bit % WORD_BITS);
                }
                shifted.shift_right(1);
            }
        }
        quotient.negative = self.negative != divisor.negative;
        quotient.normalize();
        Ok((quotient, remainder))
    }

    pub fn div_exact(&self, divisor: &Self) -> Result<Self, Error> {
        let (quotient, remainder) = self.div_rem(divisor)?;
        if !remainder.is_zero() {
            return Err(Error::NonExactDivision);
        }
        Ok(quotient)
    }

    /// Nonnegative gcd, including gcd(0, 0) = 0.
    pub fn gcd(&self, other: &Self) -> Result<Self, Error> {
        let mut a = self.clone();
        let mut b = other.clone();
        a.negative = false;
        b.negative = false;
        if a.is_zero() {
            return Ok(b);
        }
        if b.is_zero() {
            return Ok(a);
        }
        let trailing_a = a.trailing_zeros_nonzero();
        let common = trailing_a.min(b.trailing_zeros_nonzero());
        a.shift_right(trailing_a);
        while !b.is_zero() {
            b.shift_right(b.trailing_zeros_nonzero());
            if a.cmp_abs(&b) == Ordering::Greater {
                core::mem::swap(&mut a, &mut b);
            }
            b.subtract_abs(&a);
        }
        a.shift_left(common)
    }

    /// Euclidean residue for a positive modulus.
    pub fn rem_small(&self, modulus: u32) -> u32 {
        assert!(modulus > 0, "modulus must be positive");
        let mut remainder = 0;
        for &word in self.magnitude().iter().rev() {
            let part = (Wide::from(remainder) << WORD_BITS) | Wide::from(word);
            remainder = (part % Wide::from(modulus)) as u32;
        }
        if self.negative && remainder != 0 {
            modulus - remainder
        } else {
            remainder
        }
    }

    fn add_signed(&self, other: &Self, other_negative: bool) -> Result<Self, Error> {
        if self.negative == other_negative {
            let mut result = Self::zero();
            result.used = self.used.max(other.used);
            result.negative = self.negative;
            let mut carry = 0;
            for (index, word) in result.words[..result.used].iter_mut().enumerate() {
                let part = Wide::from(self.words[index]) + Wide::from(other.words[index]) + carry;
                *word = part as Word;
                carry = part >> WORD_BITS;
            }
            result.push_carry(carry as Word)?;
            result.normalize();
            return Ok(result);
        }

        let (mut larger, smaller, negative) = match self.cmp_abs(other) {
            Ordering::Greater => (self.clone(), other, self.negative),
            Ordering::Less => (other.clone(), self, other_negative),
            Ordering::Equal => return Ok(Self::zero()),
        };
        larger.negative = negative;
        larger.subtract_abs(smaller);
        Ok(larger)
    }

    fn push_carry(&mut self, carry: Word) -> Result<(), Error> {
        if carry != 0 {
            *self.words.get_mut(self.used).ok_or(Error::Overflow)? = carry;
            self.used += 1;
        }
        Ok(())
    }

    fn normalize(&mut self) {
        while self.used != 0 && self.words[self.used - 1] == 0 {
            self.used -= 1;
        }
        self.negative = self.negative && !self.is_zero();
    }

    fn subtract_abs(&mut self, other: &Self) {
        let mut borrow = false;
        for (i, lhs) in self.words[..self.used].iter_mut().enumerate() {
            let (difference, first) = lhs.overflowing_sub(other.words[i]);
            let (word, second) = difference.overflowing_sub(Word::from(borrow));
            *lhs = word;
            borrow = first || second;
        }
        debug_assert!(!borrow);
        self.normalize();
    }

    fn div_word(&mut self, divisor: Word) -> Word {
        let divisor = Wide::from(divisor);
        let mut remainder = 0;
        for word in self.words[..self.used].iter_mut().rev() {
            let part = (remainder << WORD_BITS) | Wide::from(*word);
            *word = (part / divisor) as Word;
            remainder = part % divisor;
        }
        self.normalize();
        remainder as Word
    }

    fn trailing_zeros_nonzero(&self) -> usize {
        let index = self
            .magnitude()
            .iter()
            .position(|&word| word != 0)
            .expect("nonzero magnitude");
        index * WORD_BITS + self.words[index].trailing_zeros() as usize
    }

    fn shift_left(&self, distance: usize) -> Result<Self, Error> {
        if self.is_zero() {
            return Ok(Self::zero());
        }
        let bits = self.bits().checked_add(distance).ok_or(Error::Overflow)?;
        if bits > MAX_BITS {
            return Err(Error::Overflow);
        }
        let mut result = Self::zero();
        result.used = bits.div_ceil(WORD_BITS);
        result.negative = self.negative;
        let whole = distance / WORD_BITS;
        let offset = distance % WORD_BITS;
        for (index, &word) in self.magnitude().iter().enumerate() {
            let part = Wide::from(word) << offset;
            let carry = (part >> WORD_BITS) as Word;
            result.words[index + whole] |= part as Word;
            if carry != 0 {
                result.words[index + whole + 1] = carry;
            }
        }
        Ok(result)
    }

    fn shift_right(&mut self, distance: usize) {
        let whole = distance / WORD_BITS;
        let offset = distance % WORD_BITS;
        let before = self.used;
        self.used = before.saturating_sub(whole);
        for index in 0..self.used {
            let source = index + whole;
            let mut word = self.words[source] >> offset;
            if offset != 0 && source + 1 < before {
                word |= self.words[source + 1] << (WORD_BITS - offset);
            }
            self.words[index] = word;
        }
        self.words[self.used..before].fill(0);
        self.normalize();
    }
}

impl Ord for Int {
    fn cmp(&self, other: &Self) -> Ordering {
        match (self.negative, other.negative) {
            (true, true) => other.cmp_abs(self),
            (true, false) => Ordering::Less,
            (false, true) => Ordering::Greater,
            (false, false) => self.cmp_abs(other),
        }
    }
}

impl PartialOrd for Int {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl fmt::Display for Int {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        if self.is_zero() {
            return out.write_str("0");
        }
        if self.negative {
            out.write_str("-")?;
        }
        let mut magnitude = self.clone();
        let mut digits = [0; DECIMAL_CHUNKS];
        let mut used = 0;
        while !magnitude.is_zero() {
            digits[used] = magnitude.div_word(DECIMAL_BASE);
            used += 1;
        }
        write!(out, "{}", digits[used - 1])?;
        for chunk in digits[..used - 1].iter().rev() {
            write!(out, "{chunk:0width$}", width = DECIMAL_DIGITS)?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parse(decimal: &str) -> Int {
        Int::parse(decimal).unwrap()
    }

    #[test]
    fn decimal_and_magnitude_roundtrip() {
        for decimal in [
            "0",
            "1",
            "-9223372036854775808",
            "18446744073709551616",
            "-170141183460469231731687303715884105728",
            "340282366920938463463374607431768211456",
        ] {
            let value = parse(decimal);
            assert_eq!(value.to_string(), decimal);
            assert_eq!(
                Int::from_magnitude(value.magnitude(), value.is_negative()),
                Ok(value)
            );
        }
        for invalid in ["", "+", "-", " 0", "0 ", "12e5", "1_000", "−1", "１２"] {
            assert_eq!(Int::parse(invalid), Err(Error::InvalidDecimal));
        }
        assert_eq!(parse("+0001"), Int::one());
        assert_eq!(parse("-0"), Int::zero());
        assert_eq!(Int::zero().neg(), Int::zero());
        assert_eq!(Int::from_magnitude(&[0, 0], true), Ok(Int::zero()));
        assert_eq!(Int::from_magnitude(&[5, 0, 0], true), Ok(parse("-5")));
    }

    #[test]
    fn small_signed_arithmetic_matches_native() {
        for a in -20i64..=20 {
            let left = parse(&a.to_string());
            assert_eq!(left.rem_small(97), a.rem_euclid(97) as u32);
            for b in -20i64..=20 {
                let right = parse(&b.to_string());
                assert_eq!(left.cmp(&right), a.cmp(&b));
                assert_eq!(left.add(&right).unwrap().to_string(), (a + b).to_string());
                assert_eq!(left.sub(&right).unwrap().to_string(), (a - b).to_string());
                assert_eq!(left.mul(&right).unwrap().to_string(), (a * b).to_string());
                if b != 0 {
                    let (q, r) = left.div_rem(&right).unwrap();
                    assert_eq!(q.to_string(), (a / b).to_string());
                    assert_eq!(r.to_string(), (a % b).to_string());
                } else {
                    assert_eq!(left.div_rem(&right), Err(Error::DivisionByZero));
                }
                let (mut x, mut y) = (a.unsigned_abs(), b.unsigned_abs());
                while y != 0 {
                    (x, y) = (y, x % y);
                }
                assert_eq!(left.gcd(&right).unwrap().to_string(), x.to_string());
            }
        }
    }

    #[test]
    fn wide_carries_borrows_and_exact_division() {
        let low = parse("18446744073709551615");
        let high = parse("18446744073709551616");
        let square = parse("340282366920938463426481119284349108225");
        assert_eq!(low.add(&Int::one()), Ok(high.clone()));
        assert_eq!(high.sub(&Int::one()), Ok(low.clone()));
        assert_eq!(low.mul(&low), Ok(square));

        let left = parse("340282366920938463463374607431768211457");
        let right = parse("18446744073709551617");
        let quotient = parse("18446744073709551615");
        assert_eq!(left.div_rem(&right), Ok((quotient.clone(), parse("2"))));
        assert_eq!(
            left.neg().div_rem(&right),
            Ok((quotient.neg(), parse("-2")))
        );
        assert_eq!(left.div_exact(&right), Err(Error::NonExactDivision));
        let multiple = left.mul(&right).unwrap();
        assert_eq!(multiple.neg().div_exact(&right.neg()), Ok(left.clone()));
        assert_eq!(multiple.gcd(&left.neg()), Ok(left));
        assert_eq!(high.gcd(&high.mul(&parse("6")).unwrap()), Ok(high));
    }

    #[test]
    fn exact_capacity_boundary() {
        let max = Int::from_magnitude(&[Word::MAX; MAX_WORDS], false).unwrap();
        assert_eq!(max.bits(), MAX_BITS);
        assert_eq!(Int::parse(&max.to_string()), Ok(max.clone()));
        assert_eq!(max.add(&Int::one()), Err(Error::Overflow));
        assert_eq!(max.mul(&parse("2")), Err(Error::Overflow));
        assert_eq!(max.mul(&Int::one()), Ok(max.clone()));
        assert_eq!(max.neg().sub(&Int::one()), Err(Error::Overflow));
        assert_eq!(max.add(&max.neg()), Ok(Int::zero()));
        assert_eq!(
            Int::from_magnitude(&[0; MAX_WORDS + 1], false),
            Err(Error::Overflow)
        );
        assert_eq!(Int::parse(&format!("{max}0")), Err(Error::Overflow));

        let low = Int::one().shift_left(MAX_BITS / 2).unwrap();
        let high = Int::one().shift_left(MAX_BITS - 1).unwrap();
        assert_eq!(low.mul(&low), Err(Error::Overflow));
        assert_eq!(
            high.div_exact(&low),
            Int::one().shift_left(MAX_BITS / 2 - 1)
        );
        let (q, r) = max.div_rem(&high).unwrap();
        assert_eq!(q, Int::one());
        assert_eq!(r, high.sub(&Int::one()).unwrap());
    }
}
