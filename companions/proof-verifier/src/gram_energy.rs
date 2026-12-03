use num_bigint::Sign;
use num_rational::BigRational;

pub(crate) fn accepts(energy: &BigRational, magnitude: &BigRational) -> bool {
    energy.numer().sign() == Sign::Minus
        && magnitude.numer().sign() == Sign::Plus
        && energy.numer().magnitude() == magnitude.numer().magnitude()
        && energy.denom() == magnitude.denom()
}
