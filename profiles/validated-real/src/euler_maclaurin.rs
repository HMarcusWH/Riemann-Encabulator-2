//! Right-endpoint Euler–Maclaurin for positive integer exponents and rational cutoffs.

use crate::{Interval, Rational128 as Q, WideError};

/// Version, source revision and blob for the right-continuous Bernoulli convention.
pub const EULER_MACLAURIN_PREFIX: &[u8] = concat!(
    "encabulator/right-power-sum-v1\n",
    "a8f2c5930e79a26657fffeabb6833f68ba0d917b\n",
    "3de2243c14159d56ad109b644bcdd487073cb4a7\n",
)
.as_bytes();

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EulerMaclaurinError {
    InvalidDomain,
    ResourceLimit,
    PinMismatch,
    InvalidEvidence,
    /// A reduced zeta endpoint exceeds the public signed 128-bit components.
    EndpointOutOfRange,
    /// A different arithmetic step failed before the endpoint test.
    Arithmetic(WideError),
}

impl From<WideError> for EulerMaclaurinError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PowerSumEnclosure<'a> {
    pub evidence: &'a [u8],
    pub exponent: u8,
    pub cutoff: Q,
    pub partial_sum: Q,
    pub bernoulli: [Q; 3],
    pub remainder: Interval,
    pub zeta: Interval,
}

fn power(base: Q, exponent: u8) -> Result<Q, WideError> {
    let mut result = Q::ONE;
    for _ in 0..exponent {
        result = result.checked_mul(base)?;
    }
    Ok(result)
}

fn gcd(mut x: u128, mut y: u128) -> u128 {
    while y != 0 {
        (x, y) = (y, x % y);
    }
    x
}

// The partial sum and one tail separately fit. Their unreduced common
// numerator need not fit even when both reduced components do. Split off
// whole parts, then cancel the last common factor before multiplying.
//
// With d=g*u, e=g*v and reduced fractions p/d, q/e, the cross-sum
// p*v+q*u is coprime to u and v. Only g can still divide it. Each term
// computed modulo g is bounded by the opposite denominator, so their sum
// fits u128 even if the signed cross-sum would overflow.
fn zeta_endpoint(a: Q, b: Q) -> Result<Q, EulerMaclaurinError> {
    use EulerMaclaurinError::EndpointOutOfRange;
    if let Ok(value) = a.checked_add(b) {
        return Ok(value);
    }
    let split = |f: Q| {
        let n = f.numerator();
        let d = f.denominator();
        (n.div_euclid(d), n.rem_euclid(d) as u128, d as u128)
    };
    let (a0, p, d) = split(a);
    let (b0, q, e) = split(b);
    let g = gcd(d, e);
    let (u, v) = (d / g, e / g);
    let r = gcd((p % g) * v + (q % g) * u, g);
    let den = u
        .checked_mul(e / r)
        .and_then(|n| i128::try_from(n).ok())
        .ok_or(EndpointOutOfRange)?;
    // The fractional parts sum to less than two. The scaled sum after
    // reduction is therefore < 2*den and all three terms are nonnegative.
    let sum = (p / r) * v + (q / r) * u + ((p % r) * v + (q % r) * u) / r;
    let rem = (sum % den as u128) as i128;
    // In this adapter a0 is one, and b0 is bounded by the small tail.
    let whole = a0 + b0 + (sum / den as u128) as i128;
    let num = if whole < 0 {
        (whole + 1)
            .checked_mul(den)
            .and_then(|n| n.checked_sub(den - rem))
    } else {
        whole.checked_mul(den).and_then(|n| n.checked_add(rem))
    }
    .ok_or(EndpointOutOfRange)?;
    Ok(Q::new(num, den)?)
}

/// Recompute the right-endpoint sum and enclose the B3 integral tail.
/// The externally supplied exact-byte pin and target refer to the same candidate.
pub fn replay_euler_maclaurin<'a>(
    exponent: u8,
    cutoff: Q,
    trusted_record: &[u8],
    evidence: &'a [u8],
) -> Result<PowerSumEnclosure<'a>, EulerMaclaurinError> {
    use EulerMaclaurinError as Error;
    const SIZE: usize = EULER_MACLAURIN_PREFIX.len() + 65;
    if trusted_record.len() > SIZE || evidence.len() > SIZE {
        return Err(Error::ResourceLimit);
    }
    if exponent < 2 || cutoff < Q::ONE {
        return Err(Error::InvalidDomain);
    }
    if exponent > 6 || cutoff > Q::from_i128(16) || cutoff.denominator() > 256 {
        return Err(Error::ResourceLimit);
    }
    if trusted_record != evidence {
        return Err(Error::PinMismatch);
    }
    let payload = evidence
        .strip_prefix(EULER_MACLAURIN_PREFIX)
        .ok_or(Error::InvalidEvidence)?;
    if payload.len() != 65 || payload[0] != exponent {
        return Err(Error::InvalidEvidence);
    }
    let floor = cutoff.numerator() / cutoff.denominator();
    let mut partial_sum = Q::ZERO;
    for n in 1..=floor {
        partial_sum = partial_sum.checked_add(power(Q::new(1, n)?, exponent)?)?;
    }
    let fields = [
        cutoff.numerator(),
        cutoff.denominator(),
        partial_sum.numerator(),
        partial_sum.denominator(),
    ];
    if !payload[1..]
        .chunks_exact(16)
        .zip(fields)
        .all(|(bytes, value)| bytes == value.to_be_bytes())
    {
        return Err(Error::InvalidEvidence);
    }

    let s = i128::from(exponent);
    let frac = cutoff.checked_sub(Q::from_i128(floor))?;
    let b1 = frac.checked_sub(Q::new(1, 2)?)?;
    let product = frac.checked_mul(frac.checked_sub(Q::ONE)?)?;
    let b2 = product.checked_add(Q::new(1, 6)?)?;
    let b3 = product.checked_mul(b1)?;
    let inverse = Q::ONE.checked_div(cutoff)?;
    let x_s = power(inverse, exponent)?;
    let x_s1 = x_s.checked_mul(inverse)?;
    let x_s2 = x_s1.checked_mul(inverse)?;
    let endpoint = Q::new(-s * (s + 1), 6)?
        .checked_mul(b3)?
        .checked_mul(x_s2)?;
    // |B3(t)| = t(1-t)|t-1/2| <= 1/8 on [0,1]. Integrating t^(-s-3)
    // from x to infinity cancels the factor s+2 in the source integral.
    let radius = Q::new(s * (s + 1), 48)?.checked_mul(x_s2)?;
    let remainder = Interval::new(endpoint.checked_sub(radius)?, endpoint.checked_add(radius)?)?;
    // For x=p/q, the tail terms share a denominator dividing
    // 48*(s-1)*p^(s+2) with p <= 4096. Combine them before the
    // harmonic sum, whose denominator divides lcm(1,...,16)^6.
    let tail = x_s
        .checked_mul(cutoff)?
        .checked_div(Q::from_i128(s - 1))?
        .checked_add(b1.checked_mul(x_s)?)?
        .checked_add(Q::new(s, 2)?.checked_mul(b2)?.checked_mul(x_s1)?)?;
    let (lo, hi) = remainder.endpoints();
    Ok(PowerSumEnclosure {
        evidence,
        exponent,
        cutoff,
        partial_sum,
        bernoulli: [b1, b2, b3],
        remainder,
        zeta: Interval::new(
            zeta_endpoint(partial_sum, tail.checked_sub(hi)?)?,
            zeta_endpoint(partial_sum, tail.checked_sub(lo)?)?,
        )?,
    })
}
