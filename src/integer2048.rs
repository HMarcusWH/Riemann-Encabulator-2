//! The D1 active-length unsigned-magnitude kernel specialized to 2,048 bits.
//!
//! The sign and used length are separate from the little-endian magnitude.
//! All arithmetic uses the active words. No allocator or recursion is used.

use core::{cmp::Ordering, fmt};

type Word = u64;
type Wide = u128;
const WORD_BITS: usize = Word::BITS as usize;
const MAX_WORDS: usize = 2048 / WORD_BITS;
const DECIMAL_DIGITS: usize = 19;
const DECIMAL_BASE: Word = Word::pow(10, DECIMAL_DIGITS as u32);
const DECIMAL_CHUNKS: usize = 2048_usize.div_ceil(DECIMAL_BASE.ilog2() as usize);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum KernelError {
    Capacity,
    InexactDivision,
}

fn signed_magnitude(magnitude: u128, negative: bool) -> Option<i128> {
    if negative && magnitude == i128::MIN.unsigned_abs() {
        return Some(i128::MIN);
    }
    let value = i128::try_from(magnitude).ok()?;
    Some(if negative { -value } else { value })
}

/// A signed integer with a bounded 2,048-bit magnitude and 64-bit limbs.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Integer2048 {
    words: [Word; MAX_WORDS],
    used: usize,
    negative: bool,
}

impl Integer2048 {
    /// Maximum supported magnitude width.
    pub const BITS: usize = 2048;

    /// The canonical representation of zero.
    pub const ZERO: Self = Self {
        words: [0; MAX_WORDS],
        used: 0,
        negative: false,
    };

    /// The canonical representation of one.
    pub const ONE: Self = Self::from_i128(1);

    /// Widen a signed integer exactly, including its minimum value.
    pub const fn from_i128(value: i128) -> Self {
        let mut result = Self::ZERO;
        let magnitude = value.unsigned_abs();
        result.words[0] = magnitude as Word;
        result.words[1] = (magnitude >> WORD_BITS) as Word;
        result.used = if result.words[1] != 0 {
            2
        } else if magnitude != 0 {
            1
        } else {
            0
        };
        result.negative = value < 0;
        result
    }

    /// Narrow only when the signed value is representable.
    pub fn to_i128(&self) -> Option<i128> {
        if self.used > 2 {
            return None;
        }
        let magnitude = Wide::from(self.words[0]) | (Wide::from(self.words[1]) << WORD_BITS);
        signed_magnitude(magnitude, self.negative)
    }

    /// Little-endian nonzero-prefix magnitude words, empty for zero.
    pub fn magnitude_words(&self) -> &[u64] {
        &self.words[..self.used]
    }

    /// Whether the integer is exactly zero.
    pub const fn is_zero(&self) -> bool {
        self.used == 0
    }

    /// Whether the integer is strictly negative.
    pub const fn is_negative(&self) -> bool {
        self.negative
    }

    /// The active magnitude width in bits, zero for zero.
    pub fn bits(&self) -> usize {
        self.magnitude_words().last().map_or(0, |high| {
            self.used * WORD_BITS - high.leading_zeros() as usize
        })
    }

    pub(crate) fn neg(&self) -> Self {
        let mut result = self.clone();
        result.negative = !self.negative && !self.is_zero();
        result
    }

    pub(crate) fn sub(&self, other: &Self) -> Result<Self, KernelError> {
        self.add_signed(other, !other.negative)
    }

    fn cmp_abs(&self, other: &Self) -> Ordering {
        self.used.cmp(&other.used).then_with(|| {
            self.magnitude_words()
                .iter()
                .rev()
                .cmp(other.magnitude_words().iter().rev())
        })
    }

    pub(crate) fn mul(&self, other: &Self) -> Result<Self, KernelError> {
        if self.is_zero() || other.is_zero() {
            return Ok(Self::ZERO);
        }
        // A nonzero product needs at least this many bits, with no possible
        // cancellation among its unsigned schoolbook terms.
        if self.bits() + other.bits() - 1 > Self::BITS {
            return Err(KernelError::Capacity);
        }
        let mut product = Self::ZERO;
        for (i, &lhs) in self.magnitude_words().iter().enumerate() {
            let mut carry = 0;
            for (j, &rhs) in other.magnitude_words().iter().enumerate() {
                let word = &mut product.words[i + j];
                let part = Wide::from(lhs) * Wide::from(rhs) + Wide::from(*word) + carry;
                *word = part as Word;
                carry = part >> WORD_BITS;
            }
            if carry != 0 {
                let word = product
                    .words
                    .get_mut(i + other.used)
                    .ok_or(KernelError::Capacity)?;
                *word = carry as Word;
            }
        }
        product.used = (self.used + other.used).min(MAX_WORDS);
        product.negative = self.negative != other.negative;
        product.normalize();
        Ok(product)
    }

    /// Truncate the quotient toward zero. A nonzero remainder has the dividend's sign.
    fn div_rem(&self, divisor: &Self) -> Result<(Self, Self), KernelError> {
        if divisor.is_zero() {
            return Err(KernelError::InexactDivision);
        }
        let mut remainder = self.clone();
        if self.cmp_abs(divisor) == Ordering::Less {
            return Ok((Self::ZERO, remainder));
        }
        let mut quotient;
        if divisor.used == 1 {
            quotient = remainder;
            let word = quotient.div_word(divisor.words[0]);
            let mut magnitude = Self::from_i128(i128::from(word));
            magnitude.negative = self.negative && !magnitude.is_zero();
            remainder = magnitude;
        } else {
            let distance = self.bits() - divisor.bits();
            let mut shifted = divisor.shift_left(distance)?;
            quotient = Self::ZERO;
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

    pub(crate) fn div_exact(&self, divisor: &Self) -> Result<Self, KernelError> {
        let (quotient, remainder) = self.div_rem(divisor)?;
        if !remainder.is_zero() {
            return Err(KernelError::InexactDivision);
        }
        Ok(quotient)
    }

    /// Nonnegative gcd, including gcd(0, 0) = 0.
    pub(crate) fn gcd(&self, other: &Self) -> Result<Self, KernelError> {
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

    fn add_signed(&self, other: &Self, other_negative: bool) -> Result<Self, KernelError> {
        if self.negative == other_negative {
            let mut result = Self::ZERO;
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
            Ordering::Equal => return Ok(Self::ZERO),
        };
        larger.negative = negative;
        larger.subtract_abs(smaller);
        Ok(larger)
    }

    fn push_carry(&mut self, carry: Word) -> Result<(), KernelError> {
        if carry != 0 {
            *self.words.get_mut(self.used).ok_or(KernelError::Capacity)? = carry;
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
            .magnitude_words()
            .iter()
            .position(|&word| word != 0)
            .expect("nonzero magnitude");
        index * WORD_BITS + self.words[index].trailing_zeros() as usize
    }

    fn shift_left(&self, distance: usize) -> Result<Self, KernelError> {
        if self.is_zero() {
            return Ok(Self::ZERO);
        }
        let bits = self
            .bits()
            .checked_add(distance)
            .ok_or(KernelError::Capacity)?;
        if bits > Self::BITS {
            return Err(KernelError::Capacity);
        }
        let mut result = Self::ZERO;
        result.used = bits.div_ceil(WORD_BITS);
        result.negative = self.negative;
        let whole = distance / WORD_BITS;
        let offset = distance % WORD_BITS;
        for (index, &word) in self.magnitude_words().iter().enumerate() {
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
impl fmt::Display for Integer2048 {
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
