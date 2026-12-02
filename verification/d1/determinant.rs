//! Normalize a row-cleared determinant one positive scale at a time.

use super::bareiss::Rational;
use super::integer::{Error, Int};

pub fn recover(numerator: &Int, scales: &[Int]) -> Result<(Rational, usize), Error> {
    let mut numerator = numerator.clone();
    let mut denominator = Int::one();
    let mut peak_bits = numerator.bits().max(1);
    for scale in scales {
        // The determinant fixture validates positive scales. The current
        // denominator is coprime to the numerator, so only the new factor
        // can share divisors with it. Cancel before multiplying.
        let divisor = numerator.gcd(scale)?;
        let factor = scale.div_exact(&divisor)?;
        numerator = numerator.div_exact(&divisor)?;
        denominator = denominator.mul(&factor)?;
        peak_bits = peak_bits.max(scale.bits()).max(denominator.bits());
    }
    Ok((
        Rational {
            numerator,
            denominator,
        },
        peak_bits,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::integer::{Word, MAX_BITS, MAX_WORDS};

    #[test]
    fn cancel_before_overflowing_scale_product() {
        let mut words = [0; MAX_WORDS];
        words[MAX_WORDS - 1] = (1 as Word) << (Word::BITS - 1);
        let large_scale = Int::from_magnitude(&words, false).unwrap();
        let two = Int::parse("2").unwrap();
        assert_eq!(large_scale.mul(&two), Err(Error::Overflow));
        let (reduce, peak_bits) = recover(&two.neg(), &[large_scale.clone(), two]).unwrap();
        assert_eq!(reduce.numerator, Int::one().neg());
        assert_eq!(reduce.denominator, large_scale);
        assert_eq!(peak_bits, MAX_BITS);
    }
}
