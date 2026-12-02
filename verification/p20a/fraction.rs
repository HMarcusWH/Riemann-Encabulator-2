//! Checked ordinary rational operations for the independent rank checker.

use crate::bareiss::Rational;
use crate::integer::{Error, Int};

pub fn zero() -> Rational {
    Rational {
        numerator: Int::zero(),
        denominator: Int::one(),
    }
}

pub fn is_canonical(value: &Rational) -> Result<bool, Error> {
    Ok(!value.denominator.is_zero()
        && !value.denominator.is_negative()
        && value.numerator.gcd(&value.denominator)? == Int::one())
}

pub fn normalize(numerator: Int, denominator: &Int) -> Result<Rational, Error> {
    if denominator.is_zero() {
        return Err(Error::DivisionByZero);
    }
    let divisor = numerator.gcd(denominator)?;
    let numerator = numerator.div_exact(&divisor)?;
    let denominator = denominator.div_exact(&divisor)?;
    Ok(if denominator.is_negative() {
        Rational {
            numerator: numerator.neg(),
            denominator: denominator.neg(),
        }
    } else {
        Rational {
            numerator,
            denominator,
        }
    })
}

pub fn add(a: &Rational, b: &Rational) -> Result<Rational, Error> {
    let common = a.denominator.gcd(&b.denominator)?;
    let scale_a = b.denominator.div_exact(&common)?;
    let scale_b = a.denominator.div_exact(&common)?;
    let left = a.numerator.mul(&scale_a)?;
    let right = b.numerator.mul(&scale_b)?;
    let sum = left.add(&right)?;
    let reduction = sum.gcd(&common)?;
    let numerator = sum.div_exact(&reduction)?;
    let denominator = scale_b.mul(&b.denominator.div_exact(&reduction)?)?;
    Ok(Rational {
        numerator,
        denominator,
    })
}

pub fn sub(a: &Rational, b: &Rational) -> Result<Rational, Error> {
    add(
        a,
        &Rational {
            numerator: b.numerator.neg(),
            denominator: b.denominator.clone(),
        },
    )
}

pub fn mul(a: &Rational, b: &Rational) -> Result<Rational, Error> {
    let lhs = a.numerator.gcd(&b.denominator)?;
    let rhs = b.numerator.gcd(&a.denominator)?;
    let numerator = a
        .numerator
        .div_exact(&lhs)?
        .mul(&b.numerator.div_exact(&rhs)?)?;
    let denominator = a
        .denominator
        .div_exact(&rhs)?
        .mul(&b.denominator.div_exact(&lhs)?)?;
    Ok(Rational {
        numerator,
        denominator,
    })
}

pub fn div(a: &Rational, b: &Rational) -> Result<Rational, Error> {
    if b.numerator.is_zero() {
        return Err(Error::DivisionByZero);
    }
    let reciprocal = if b.numerator.is_negative() {
        Rational {
            numerator: b.denominator.neg(),
            denominator: b.numerator.neg(),
        }
    } else {
        Rational {
            numerator: b.denominator.clone(),
            denominator: b.numerator.clone(),
        }
    };
    mul(a, &reciprocal)
}
