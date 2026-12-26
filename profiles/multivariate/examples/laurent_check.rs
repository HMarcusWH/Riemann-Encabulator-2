//! Cross-check small shifted, four-variable Laurent products using the sparse profile.
//! Reads factor count, each factor and finally the expected product on stdin.
//! A table starts with its length and each row is four i32 exponents, numerator,
//! denominator. Python checks the full public Laurent grammar before conversion.
use riemann_encabulator::wide::Rational128;
use riemann_encabulator_multivariate::sparse::{multiply_into, Limits, Polynomial, Term};
use riemann_encabulator_multivariate::PolynomialError;
use std::io::{self, Read};
use std::str::{FromStr, SplitWhitespace};

type Result<T> = core::result::Result<T, PolynomialError>;
const LIMITS: Limits = Limits {
    degree: 2048,
    terms: 8192,
    work: 400_000_000,
};
type Table = ([i32; 4], Vec<Term<4>>);

fn next<T: FromStr>(tokens: &mut SplitWhitespace<'_>) -> Result<T> {
    tokens
        .next()
        .and_then(|v| v.parse().ok())
        .ok_or(PolynomialError::InvalidDomain)
}

fn table(tokens: &mut SplitWhitespace<'_>) -> Result<Table> {
    let count: usize = next(tokens)?;
    if count > LIMITS.terms {
        return Err(PolynomialError::Capacity);
    }
    let mut raw = Vec::with_capacity(count);
    let mut shift = [i32::MAX; 4];
    for _ in 0..count {
        let mut exponents = [0i32; 4];
        for (x, lo) in exponents.iter_mut().zip(&mut shift) {
            *x = next(tokens)?;
            *lo = (*lo).min(*x);
        }
        let (p, q) = (next(tokens)?, next(tokens)?);
        if q <= 0 {
            return Err(PolynomialError::InvalidDomain);
        }
        let coeff = Rational128::new(p, q)?;
        if (p, q) != (coeff.numerator(), coeff.denominator()) {
            return Err(PolynomialError::NonCanonicalTerms);
        }
        raw.push((exponents, coeff));
    }
    let mut terms = Vec::with_capacity(count);
    for (x, coefficient) in raw {
        let mut exponents = [0u32; 4];
        for i in 0..4 {
            exponents[i] = u32::try_from(i64::from(x[i]) - i64::from(shift[i]))
                .map_err(|_| PolynomialError::Capacity)?;
        }
        terms.push(Term {
            exponents,
            coefficient,
        });
    }
    Polynomial::new(&terms, LIMITS)?;
    Ok((shift, terms))
}

fn verify(input: &str) -> Result<usize> {
    let mut tokens = input.split_whitespace();
    let count: usize = next(&mut tokens)?;
    if !(1..=64).contains(&count) {
        return Err(PolynomialError::InvalidDomain);
    }
    let (mut offset, mut terms) = table(&mut tokens)?;
    for _ in 1..count {
        let (shift, factor) = table(&mut tokens)?;
        let mut out = vec![Term::ZERO; LIMITS.terms];
        let n = multiply_into(
            Polynomial::new(&terms, LIMITS)?,
            Polynomial::new(&factor, LIMITS)?,
            &mut out,
            LIMITS,
        )?;
        if n > 0 {
            for i in 0..4 {
                offset[i] = offset[i]
                    .checked_add(shift[i])
                    .ok_or(PolynomialError::Capacity)?;
                for t in &out[..n] {
                    i32::try_from(i64::from(offset[i]) + i64::from(t.exponents[i]))
                        .map_err(|_| PolynomialError::Capacity)?;
                }
            }
        }
        out.truncate(n);
        terms = out;
    }
    let (wanted, result) = table(&mut tokens)?;
    if tokens.next().is_some() || result != terms || (!terms.is_empty() && offset != wanted) {
        return Err(PolynomialError::InvalidDomain);
    }
    Ok(terms.len())
}

fn main() -> Result<()> {
    let mut raw = String::new();
    io::stdin()
        .take(4_194_305)
        .read_to_string(&mut raw)
        .map_err(|_| PolynomialError::InvalidDomain)?;
    if raw.len() > 4_194_304 {
        return Err(PolynomialError::Capacity);
    }
    println!("{}", verify(&raw)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn shifted_nonunit_and_overflow() {
        let input = "2 1 -2 0 0 0 1 2 1 3 0 0 0 2 1 1 1 0 0 0 1 1";
        assert_eq!(verify(input), Ok(1));
        assert_eq!(
            verify(&input.replace("-2 ", "-3 ")),
            Err(PolynomialError::InvalidDomain)
        );
        assert_eq!(
            verify(&input.replace("-2 ", "2147483647 ")),
            Err(PolynomialError::Capacity)
        );
    }
}
