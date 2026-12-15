//! Exact first-order rational-ratio fitting on integer observations.
//!
//! The sign convention is `Q(n) a[n+1] = P(n) a[n]`. The research worker
//! writes the equivalent zero-sum equation with coefficients `[-P, Q]`.
//! A finite fit does not establish a law outside the supplied observations.

use crate::{MeteredArithmetic, MeteredArithmeticError};
use num_bigint::BigInt;
use num_rational::BigRational;
use num_traits::{One, Signed, Zero};

type Result<T> = core::result::Result<T, MeteredArithmeticError>;

/// Candidate with ascending rational coefficients, Q(0) = 1 and Q's
/// coefficients nonnegative. Thus division is safe for every natural index.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RatioLaw {
    numerator: Vec<BigRational>,
    denominator: Vec<BigRational>,
}

impl RatioLaw {
    /// Coefficients of P starting at the constant term.
    pub fn numerator(&self) -> &[BigRational] {
        &self.numerator
    }

    /// Coefficients of Q starting at the constant term.
    pub fn denominator(&self) -> &[BigRational] {
        &self.denominator
    }

    /// Compute the exact next term. A nonintegral forecast is returned as
    /// a rational. An exhausted budget is an error, never a rounded value.
    pub fn next(
        &self,
        n: usize,
        term: &BigInt,
        meter: &mut MeteredArithmetic,
    ) -> Result<BigRational> {
        let x = meter.rational(n.into(), BigInt::one())?;
        let p = evaluate(&self.numerator, &x, meter)?;
        let q = evaluate(&self.denominator, &x, meter)?;
        let ratio = meter.divide_rational(&p, &q)?;
        let value = meter.fraction(term, &BigInt::one())?;
        meter.multiply_rational(&value, &ratio)
    }
}

fn evaluate(
    coeffs: &[BigRational],
    x: &BigRational,
    meter: &mut MeteredArithmetic,
) -> Result<BigRational> {
    let mut value = BigRational::zero();
    for c in coeffs.iter().rev() {
        let product = meter.multiply_rational(&value, x)?;
        value = meter.add_rational(&product, c)?;
    }
    Ok(value)
}

/// Search degrees zero through three, in order, for a uniquely determined
/// ratio. Degree d needs at least 2d+2 samples. The first 2d+1 transitions
/// determine the coefficients. Every transition must agree. Returns
/// `Ok(None)` on insufficient, ambiguous or incompatible data. A failure
/// of the bit or work budget ends the search immediately.
///
/// At most seven equations of eight entries are stored. Work is linear in
/// the prefix length in metered operations. The work meter counts rational
/// operations and input conversions. Its bit limit applies throughout.
///
/// ```
/// use riemann_encabulator_arbitrary_precision::{Arithmetic, ratio::discover_ratio};
/// let mut m = Arithmetic::new(256).unwrap().with_work_limit(10_000);
/// let terms = [1, 1, 2, 6, 24, 120].map(Into::into);
/// let law = discover_ratio(&terms, &mut m).unwrap().unwrap();
/// assert_eq!(law.next(5, &terms[5], &mut m).unwrap().to_string(), "720");
/// ```
pub fn discover_ratio(
    samples: &[BigInt],
    meter: &mut MeteredArithmetic,
) -> Result<Option<RatioLaw>> {
    'degree: for degree in 0..=3 {
        let width = 2 * degree + 1;
        if samples.len() <= width {
            break;
        }
        let Some(law) = interpolate(&samples[..=width], degree, meter)? else {
            continue;
        };
        for (n, pair) in samples.windows(2).enumerate() {
            let prediction = law.next(n, &pair[0], meter)?;
            if !prediction.is_integer() || prediction.numer() != &pair[1] {
                continue 'degree;
            }
        }
        return Ok(Some(law));
    }
    Ok(None)
}

fn interpolate(
    prefix: &[BigInt],
    degree: usize,
    meter: &mut MeteredArithmetic,
) -> Result<Option<RatioLaw>> {
    let width = prefix.len() - 1;
    let mut rows = Vec::with_capacity(width);
    for (n, pair) in prefix.windows(2).enumerate() {
        // With Q strictly positive, a zero must propagate forever. Such a
        // transition contributes no rank to a consistent system.
        if pair[0].is_zero() {
            return Ok(None);
        }
        let ratio = meter.fraction(&pair[1], &pair[0])?;
        let x = meter.rational(n.into(), BigInt::one())?;
        let mut row = Vec::with_capacity(width + 1);
        row.push(BigRational::one());
        for j in 1..=degree {
            row.push(meter.multiply_rational(&row[j - 1], &x)?);
        }
        let neg = -&ratio;
        for j in 1..=degree {
            row.push(meter.multiply_rational(&row[j], &neg)?);
        }
        row.push(ratio);
        rows.push(row);
    }
    // Normalize Q(0) rather than a leading coefficient. A missing pivot
    // means the square system cannot select a unique normalized law.
    for j in 0..width {
        let Some(p) = (j..width).find(|&i| !rows[i][j].is_zero()) else {
            return Ok(None);
        };
        rows.swap(p, j);
        let pivot = rows[j][j].clone();
        for v in &mut rows[j][j..] {
            *v = meter.divide_rational(v, &pivot)?;
        }
        let (top, below) = rows.split_at_mut(j + 1);
        for row in below.iter_mut().filter(|r| !r[j].is_zero()) {
            let factor = row[j].clone();
            for (v, c) in row[j..].iter_mut().zip(&top[j][j..]) {
                let product = meter.multiply_rational(&factor, c)?;
                *v = meter.subtract_rational(v, &product)?;
            }
        }
    }
    let mut solution = vec![BigRational::zero(); width];
    for j in (0..width).rev() {
        let mut component = rows[j][width].clone();
        for (a, b) in rows[j][j + 1..width].iter().zip(&solution[j + 1..]) {
            let product = meter.multiply_rational(a, b)?;
            component = meter.subtract_rational(&component, &product)?;
        }
        solution[j] = component;
    }
    let mut denominator = solution.split_off(degree + 1);
    if denominator.iter().any(Signed::is_negative) {
        return Ok(None);
    }
    denominator.insert(0, BigRational::one());
    Ok(Some(RatioLaw {
        numerator: solution,
        denominator,
    }))
}
