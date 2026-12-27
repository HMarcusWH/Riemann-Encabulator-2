//! Exact primitives of an exponential times a polynomial.
//!
//! Write `F(w) = sum f[i] w^i/i!`. For nonzero rational `k` there is a
//! unique `P` of degree at most that of `F` with `P' - k P = F`. Thus
//! `exp(-k w) P(w)` is an antiderivative of `exp(-k w) F(w)`. No
//! transcendental value is evaluated. Coefficients are in ascending order.
//!
//! Both calls require a nonempty coefficient slice (use one zero for the
//! zero polynomial). Zero rate has a different boundary condition and is
//! declined. Bit or work exhaustion is an error, never a negative answer.
//!
//! ```
//! use riemann_encabulator_arbitrary_precision::{
//!     Arithmetic, divided_power::{primitive, check_primitive}, linear::parse_rational,
//! };
//! let q = |s| parse_rational(s, 64).unwrap();
//! let mut meter = Arithmetic::new(64).unwrap().with_work_limit(32);
//! let f = [q("0"), q("0"), q("1")];
//! let p = primitive(&q("2"), &f, &mut meter).unwrap().unwrap();
//! assert_eq!(p, [q("-1/8"), q("-1/4"), q("-1/2")]);
//! assert!(check_primitive(&q("2"), &f, &p, &mut meter).unwrap());
//! ```

use crate::{MeteredArithmetic, MeteredArithmeticError};
use num_rational::BigRational;
use num_traits::Zero;

/// Solve by backward substitution with top boundary `p[len] = 0`.
/// Returns `Ok(None)` on empty input or zero rate. Each successful solve
/// uses 1 + 2n metered operations and n output fractions, without a matrix.
pub fn primitive(
    rate: &BigRational,
    rhs: &[BigRational],
    meter: &mut MeteredArithmetic,
) -> Result<Option<Vec<BigRational>>, MeteredArithmeticError> {
    let k = meter.fraction(rate.numer(), rate.denom())?;
    if k.is_zero() || rhs.is_empty() {
        return Ok(None);
    }
    let zero = BigRational::zero();
    let mut reversed = Vec::new();
    for b in rhs.iter().rev() {
        let residual = meter.subtract_rational(reversed.last().unwrap_or(&zero), b)?;
        reversed.push(meter.divide_rational(&residual, &k)?);
    }
    reversed.reverse();
    Ok(Some(reversed))
}

/// Replay from low degree to high using `p[i+1] - k p[i] = f[i]`.
/// A successful replay costs 1 + 3n metered calls. An empty or mismatched
/// shape, zero rate or wrong coefficient returns `Ok(false)`. Inputs are
/// magnitude checked when consumed. No dense matrix or proposal is needed.
pub fn check_primitive(
    rate: &BigRational,
    rhs: &[BigRational],
    proposed: &[BigRational],
    meter: &mut MeteredArithmetic,
) -> Result<bool, MeteredArithmeticError> {
    let k = meter.fraction(rate.numer(), rate.denom())?;
    if k.is_zero() || rhs.is_empty() || proposed.len() != rhs.len() {
        return Ok(false);
    }
    let zero = BigRational::zero();
    for (i, b) in rhs.iter().enumerate() {
        let term = meter.multiply_rational(&k, &proposed[i])?;
        let row = meter.subtract_rational(proposed.get(i + 1).unwrap_or(&zero), &term)?;
        if !meter.compare_rational(&row, b)?.is_eq() {
            return Ok(false);
        }
    }
    Ok(true)
}
