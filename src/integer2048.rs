//! The D1 active-length unsigned-magnitude kernel specialized to 2,048 bits.
//!
//! The sign and used length are separate from the little-endian magnitude.
//! All arithmetic uses the active words. No allocator or recursion is used.

use core::{cmp::Ordering, fmt};

type Word = u64;
type Wide = u128;
const WORD_BITS: usize = Word::BITS as usize;
const MAX_WORDS: usize = 2048 / WORD_BITS;
const WORD_BASE: Wide = 1 << WORD_BITS;
// Below two quotient-shift bits, normalizing both operands has no consistent
// advantage over a subtraction or the existing short shift loop.
const LIMB_DIVISION_MIN_SHIFT: usize = 2;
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
        if self.cmp_abs(divisor) == Ordering::Less {
            return Ok((Self::ZERO, self.clone()));
        }
        let (mut quotient, mut remainder) = if divisor.used == 1 {
            let mut quotient = self.clone();
            let word = quotient.div_word(divisor.words[0]);
            (quotient, Self::from_i128(i128::from(word)))
        } else {
            let distance = self.bits() - divisor.bits();
            if distance == 0 {
                // Equal bit lengths and a non-smaller dividend imply quotient one.
                let mut remainder = self.clone();
                remainder.subtract_abs(divisor);
                (Self::ONE, remainder)
            } else if distance < LIMB_DIVISION_MIN_SHIFT {
                self.div_rem_bitwise(divisor, distance)?
            } else {
                self.div_rem_limbs(divisor)
            }
        };
        quotient.negative = !quotient.is_zero() && self.negative != divisor.negative;
        remainder.negative = !remainder.is_zero() && self.negative;
        Ok((quotient, remainder))
    }

    #[inline]
    fn div_rem_bitwise(
        &self,
        divisor: &Self,
        distance: usize,
    ) -> Result<(Self, Self), KernelError> {
        let mut shifted = divisor.shift_left(distance)?;
        let mut remainder = self.clone();
        let mut quotient = Self::ZERO;
        quotient.used = distance / WORD_BITS + 1;
        for bit in (0..=distance).rev() {
            if remainder.cmp_abs(&shifted) != Ordering::Less {
                remainder.subtract_abs(&shifted);
                quotient.words[bit / WORD_BITS] |= 1 << (bit % WORD_BITS);
            }
            shifted.shift_right(1);
        }
        quotient.normalize();
        Ok((quotient, remainder))
    }

    fn div_rem_limbs(&self, divisor: &Self) -> (Self, Self) {
        // Knuth's normalized long division in radix 2^64. The extra dividend
        // limb carries normalization bits even for a full-width magnitude.
        let n = divisor.used;
        let shift = divisor.words[n - 1].leading_zeros();
        let mut denominator = [0; MAX_WORDS];
        let carry = normalize_words(divisor.magnitude_words(), &mut denominator, shift);
        debug_assert_eq!(carry, 0);
        let mut dividend = [0; MAX_WORDS + 1];
        dividend[self.used] = normalize_words(self.magnitude_words(), &mut dividend, shift);

        let mut quotient = Self::ZERO;
        quotient.used = self.used - n + 1;
        for (index, word) in quotient.words[..quotient.used].iter_mut().enumerate().rev() {
            *word = divide_limb(&mut dividend[index..=index + n], &denominator[..n]);
        }
        quotient.normalize();

        let mut remainder = Self::ZERO;
        remainder.used = n;
        for (index, word) in remainder.words[..n].iter_mut().enumerate() {
            let pair = join_words(dividend[index + 1], dividend[index]);
            *word = (pair >> shift) as Word;
        }
        remainder.normalize();
        (quotient, remainder)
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

fn join_words(high: Word, low: Word) -> Wide {
    (Wide::from(high) << WORD_BITS) | Wide::from(low)
}

fn normalize_words(source: &[Word], target: &mut [Word], shift: u32) -> Word {
    let mut carry = 0;
    for (&word, output) in source.iter().zip(target) {
        let shifted = (Wide::from(word) << shift) | carry;
        *output = shifted as Word;
        carry = shifted >> WORD_BITS;
    }
    carry as Word
}

fn divide_limb(dividend: &mut [Word], divisor: &[Word]) -> Word {
    let n = divisor.len();
    let divisor_high = divisor[n - 1];
    let head = dividend[n];
    debug_assert!(head <= divisor_high && divisor_high >= 1 << (WORD_BITS - 1));
    let (mut quotient, mut excess) = if head == divisor_high {
        (
            Word::MAX,
            Wide::from(dividend[n - 1]) + Wide::from(divisor_high),
        )
    } else {
        let top = join_words(head, dividend[n - 1]);
        let high = Wide::from(divisor_high);
        ((top / high) as Word, top % high)
    };
    // Include the second divisor limb before subtracting the full product.
    let divisor_next = Wide::from(divisor[n - 2]);
    while excess < WORD_BASE
        && Wide::from(quotient) * divisor_next > join_words(excess as Word, dividend[n - 2])
    {
        quotient -= 1;
        excess += Wide::from(divisor_high);
    }

    // The carried borrow stays at most `quotient`, so the product fits in Wide.
    let mut borrow = 0;
    for (word, &factor) in dividend.iter_mut().zip(divisor) {
        let part = Wide::from(quotient) * Wide::from(factor) + borrow;
        let (difference, underflow) = word.overflowing_sub(part as Word);
        *word = difference;
        borrow = (part >> WORD_BITS) + Wide::from(underflow);
    }
    let (high, overestimated) = dividend[n].overflowing_sub(borrow as Word);
    dividend[n] = high;
    // The top-limb correction leaves at most a one-digit overestimate.
    if overestimated {
        quotient -= 1;
        let mut carry = 0;
        for (word, &factor) in dividend.iter_mut().zip(divisor) {
            let part = Wide::from(*word) + Wide::from(factor) + carry;
            *word = part as Word;
            carry = part >> WORD_BITS;
        }
        dividend[n] = dividend[n].wrapping_add(carry as Word);
    }
    debug_assert_eq!(dividend[n], 0);
    quotient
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

#[cfg(test)]
mod tests {
    use super::*;

    fn integer(words: &[Word], negative: bool) -> Integer2048 {
        let mut value = Integer2048::ZERO;
        value.words[..words.len()].copy_from_slice(words);
        value.used = words.len();
        value.negative = negative;
        value.normalize();
        value
    }

    fn check_signed_division(
        dividend: &[Word],
        divisor: &[Word],
        quotient: &[Word],
        remainder: &[Word],
    ) {
        for dividend_negative in [false, true] {
            for divisor_negative in [false, true] {
                let a = integer(dividend, dividend_negative);
                let b = integer(divisor, divisor_negative);
                let q = integer(quotient, dividend_negative != divisor_negative);
                let r = integer(remainder, dividend_negative);
                assert_eq!(a.div_rem(&b), Ok((q.clone(), r.clone())));
                assert_eq!(
                    a.div_exact(&b),
                    if r.is_zero() {
                        Ok(q)
                    } else {
                        Err(KernelError::InexactDivision)
                    },
                );
            }
        }
    }

    #[test]
    fn normalized_quotient_estimates_saturate_and_correct() {
        let high = 1 << (WORD_BITS - 1);
        // The second quotient digit starts with head == divisor_high.
        check_signed_division(
            &[0, Word::MAX - 1, high],
            &[Word::MAX, high],
            &[Word::MAX],
            &[Word::MAX, high - 1],
        );
        // The estimate exceeds the quotient digit by two.
        check_signed_division(
            &[
                0x575F_F9F9_6436_AB2F,
                0x0295_B22D_EDDA_A0CC,
                0x7B32_7FB3_E77A_71CC,
            ],
            &[0xFD3F_E108_1968_EBC6, 0x8293_B57B_6BC3_2F51],
            &[0xF188_2600_BD3C_ED23],
            &[0xA177_E7AF_5830_211D, 0x75E6_6B7C_388C_438E],
        );
        // The second quotient digit needs the full-product add-back.
        check_signed_division(
            &[0, 2, high + 1, high],
            &[1, 1, high],
            &[0, 1],
            &[0, 1, high],
        );
    }

    #[test]
    fn normalized_full_width_division_uses_the_extra_limb() {
        let dividend = [Word::MAX; MAX_WORDS];
        let quotient: [Word; MAX_WORDS - 1] =
            core::array::from_fn(|i| if i % 2 == 0 { Word::MAX } else { 0 });
        check_signed_division(&dividend, &[1, 1], &quotient, &[]);
        check_signed_division(
            &dividend,
            &[0, 1],
            &[Word::MAX; MAX_WORDS - 1],
            &[Word::MAX],
        );
    }

    #[test]
    fn narrow_division_retains_exact_residual_and_error_behavior() {
        check_signed_division(&[4, 17], &[2, 17], &[1], &[2]);
        check_signed_division(&[8, 34], &[2, 17], &[2], &[4]);
        check_signed_division(&[0, 1], &[4], &[1 << (WORD_BITS - 2)], &[]);
        check_signed_division(&[1, 1], &[3, 5], &[], &[1, 1]);
        assert_eq!(
            Integer2048::ONE.div_rem(&Integer2048::ZERO),
            Err(KernelError::InexactDivision)
        );
    }
}
