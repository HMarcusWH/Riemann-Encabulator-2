//! Finite real channels of the pinned compact exponential literal ramp.

use crate::{Interval, Rational128 as Q, WideError};

/// Wire prefix binding the source revision and the test, autocorrelation,
/// and explicit formula blobs, in that order. The suffix is specified in the README.
pub const LITERAL_RAMP_PREFIX: &[u8] = concat!(
    "encabulator/literal-ramp-v1\n",
    "a8f2c5930e79a26657fffeabb6833f68ba0d917b\n",
    "86cbdf8328abc88da8f388dd24429cabc9cd1c38\n",
    "d98805ad85c39092756f31bac33c181a11d02851\n",
    "4d61d3a0e77bd1770091d16747e380504637e4a3\n",
)
.as_bytes();

const MAX_WINDOW: u8 = 64;
const MAX_BYTES: usize = LITERAL_RAMP_PREFIX.len() + 1 + 2 * (MAX_WINDOW as usize - 1);
const GRID: i128 = 1 << 20;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LiteralRampError {
    ResourceLimit,
    InvalidWindow,
    PinMismatch,
    WrongDictionary,
    InvalidSupport,
    Arithmetic(WideError),
}

impl From<WideError> for LiteralRampError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// Enclosures for the finite arithmetic side at an integer window and a
/// logarithmic shift. The retained evidence is exactly the matched record.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct LiteralRampEnclosure<'a> {
    pub evidence: &'a [u8],
    pub window: u8,
    pub exp_abs_shift: Q,
    pub frequency: Q,
    pub half_autocorrelation: Interval,
    pub zero_frequency: Interval,
    pub real_frequency: Interval,
    pub pole_sum: Interval,
    pub prime_sum: Interval,
    pub normalized_literal: Interval,
}

fn point(value: i128) -> Interval {
    Interval::point(Q::from_i128(value))
}

fn grid_endpoint(value: Q, grid: i128, up: bool) -> Result<Q, WideError> {
    let scaled = value.checked_mul(Q::from_i128(grid))?;
    let n = scaled.numerator();
    let d = scaled.denominator();
    let quotient = n.div_euclid(d);
    let increment = i128::from(up && n.rem_euclid(d) != 0);
    let numerator = quotient.checked_add(increment).ok_or(WideError::Overflow)?;
    Q::new(numerator, grid)
}

// Keep denominators bounded as rigorous enclosures from different logarithms are added.
fn round_out(value: Interval) -> Result<Interval, WideError> {
    let (lo, hi) = value.endpoints();
    Interval::new(
        grid_endpoint(lo, GRID, false)?,
        grid_endpoint(hi, GRID, true)?,
    )
}

fn logarithm(n: u8) -> Result<Interval, WideError> {
    round_out(point(i128::from(n)).ln(4)?)
}

fn inverse_root(value: Q) -> Result<Interval, WideError> {
    Interval::point(value)
        .sqrt(24)?
        .checked_reciprocal()?
        .ok_or(WideError::InvalidDomain)
}

fn cosine(mut angle: Interval) -> Result<Interval, WideError> {
    let minus_one = Q::from_i128(-1);
    let mut halves = 0;
    while angle.lower < minus_one || angle.upper > Q::ONE {
        angle = angle.checked_scale(Q::new(1, 2)?)?;
        halves += 1;
    }
    let reduced = Interval::new(
        grid_endpoint(angle.lower, 1024, false)?,
        grid_endpoint(angle.upper, 1024, true)?,
    )?;
    let mut value = round_out(reduced.cos_small(2)?)?;
    for _ in 0..halves {
        value = round_out(
            value
                .checked_square()?
                .checked_scale(Q::from_i128(2))?
                .checked_sub(point(1))?,
        )?;
        value = Interval::new(value.lower.max(minus_one), value.upper.min(Q::ONE))?;
    }
    Ok(value)
}

fn prime_power_base(n: u8) -> Option<u8> {
    let prime = (2..=n).find(|p| n % p == 0)?;
    let mut rest = n;
    while rest % prime == 0 {
        rest /= prime;
    }
    (rest == 1).then_some(prime)
}

fn prime_channel(window: u8, support: &[u8], inverse_x: Q) -> Result<Interval, LiteralRampError> {
    let mut remaining = support;
    let mut sum = point(0);
    for n in 2..=window {
        if let Some(prime) = prime_power_base(n) {
            remaining = remaining
                .strip_prefix(&[n, prime])
                .ok_or(LiteralRampError::InvalidSupport)?;
            let weight = Q::new(1, i128::from(n))?.checked_sub(inverse_x)?;
            if weight != Q::ZERO {
                let term = logarithm(prime)?.checked_scale(weight)?;
                sum = sum.checked_add(round_out(term)?)?;
            }
        }
    }
    if !remaining.is_empty() {
        return Err(LiteralRampError::InvalidSupport);
    }
    Ok(sum)
}

fn euler_constant() -> Result<Interval, WideError> {
    // H_N - ln(N+1) <= gamma <= H_N - ln(N), by the integral comparison
    // for the decreasing function 1/t. Use N=32 and both logarithm endpoints.
    let mut harmonic = Q::ZERO;
    for k in 1..=32 {
        harmonic = harmonic.checked_add(Q::new(1, k)?)?;
    }
    let lo = harmonic.checked_sub(logarithm(33)?.endpoints().1)?;
    let hi = harmonic.checked_sub(logarithm(32)?.endpoints().0)?;
    round_out(Interval::new(lo, hi)?)
}

fn check_frequency(frequency: Q) -> Result<(), LiteralRampError> {
    if frequency < Q::from_i128(-32) || frequency > Q::from_i128(32) {
        return Err(LiteralRampError::ResourceLimit);
    }
    Ok(())
}

fn frequency_channel(
    frequency: Q,
    inverse_x: Q,
    inverse_sqrt_x: Interval,
    log_x: Interval,
    zero_frequency: Interval,
) -> Result<Interval, WideError> {
    if frequency == Q::ZERO {
        return Ok(zero_frequency);
    }
    let oscillation = cosine(log_x.checked_scale(frequency)?)?;
    let numerator = Interval::point(Q::ONE.checked_add(inverse_x)?).checked_sub(
        inverse_sqrt_x
            .checked_mul(oscillation)?
            .checked_scale(Q::from_i128(2))?,
    )?;
    let denominator = frequency
        .checked_mul(frequency)?
        .checked_add(Q::new(1, 4)?)?
        .checked_mul(Q::from_i128(2))?;
    numerator.checked_scale(Q::ONE.checked_div(denominator)?)
}

/// Replay the finite channels of the closed literal-ramp dictionary.
///
/// The caller selects the target and supplies a trusted exact byte pin out of band.
/// The candidate includes every prime power through the requested integer window.
/// The shift is plus or minus ln(exp_abs_shift), with exp_abs_shift at least one.
pub fn replay_literal_ramp<'a>(
    window: u8,
    exp_abs_shift: Q,
    frequency: Q,
    trusted_record: &[u8],
    evidence: &'a [u8],
) -> Result<LiteralRampEnclosure<'a>, LiteralRampError> {
    if window > MAX_WINDOW || trusted_record.len() > MAX_BYTES || evidence.len() > MAX_BYTES {
        return Err(LiteralRampError::ResourceLimit);
    }
    if window < 2 || exp_abs_shift < Q::ONE {
        return Err(LiteralRampError::InvalidWindow);
    }
    check_frequency(frequency)?;
    if trusted_record != evidence {
        return Err(LiteralRampError::PinMismatch);
    }
    let payload = evidence
        .strip_prefix(LITERAL_RAMP_PREFIX)
        .ok_or(LiteralRampError::WrongDictionary)?;
    let support = payload
        .strip_prefix(&[window])
        .ok_or(LiteralRampError::InvalidSupport)?;
    let x = Q::from_i128(i128::from(window));
    let inverse_x = Q::ONE.checked_div(x)?;
    let prime_sum = prime_channel(window, support, inverse_x)?;
    let half_autocorrelation = if exp_abs_shift >= x {
        point(0)
    } else {
        let weight = Q::ONE.checked_sub(exp_abs_shift.checked_mul(inverse_x)?)?;
        inverse_root(exp_abs_shift)?.checked_scale(weight.checked_div(Q::from_i128(2))?)?
    };
    let inverse_sqrt_x = inverse_root(x)?;
    let zero_frequency = point(1)
        .checked_sub(inverse_sqrt_x)?
        .checked_square()?
        .checked_scale(Q::from_i128(2))?;
    let log_x = logarithm(window)?;
    let real_frequency =
        frequency_channel(frequency, inverse_x, inverse_sqrt_x, log_x, zero_frequency)?;
    let pole_sum = log_x.checked_scale(Q::ONE.checked_sub(inverse_x)?)?;
    let normalized_literal = prime_sum
        .checked_sub(log_x)?
        .checked_add(point(1))?
        .checked_add(euler_constant()?)?;
    Ok(LiteralRampEnclosure {
        evidence,
        window,
        exp_abs_shift,
        frequency,
        half_autocorrelation,
        zero_frequency,
        real_frequency,
        pole_sum,
        prime_sum,
        normalized_literal,
    })
}

/// Replay independent frequencies against the same checked record, shift
/// and window. Evidence validation, the prime channel and the gamma bound
/// run once. Earlier outputs stay valid if a later frequency fails.
pub fn replay_literal_ramp_batch<'a>(
    window: u8,
    exp_abs_shift: Q,
    frequencies: &[Q],
    trusted_record: &[u8],
    evidence: &'a [u8],
    out: &mut [Option<LiteralRampEnclosure<'a>>],
) -> Result<(), LiteralRampError> {
    if frequencies.len() != out.len() {
        return Err(WideError::DimensionMismatch.into());
    }
    let Some((&first, remaining)) = frequencies.split_first() else {
        return Ok(());
    };
    let checked = replay_literal_ramp(window, exp_abs_shift, first, trusted_record, evidence)?;
    out[0] = Some(checked);
    if remaining.is_empty() {
        return Ok(());
    }
    let x = Q::from_i128(i128::from(window));
    let inverse_x = Q::ONE.checked_div(x)?;
    let inverse_sqrt_x = inverse_root(x)?;
    let log_x = logarithm(window)?;
    for (&frequency, slot) in remaining.iter().zip(&mut out[1..]) {
        check_frequency(frequency)?;
        let real_frequency = frequency_channel(
            frequency,
            inverse_x,
            inverse_sqrt_x,
            log_x,
            checked.zero_frequency,
        )?;
        *slot = Some(LiteralRampEnclosure {
            frequency,
            real_frequency,
            ..checked
        });
    }
    Ok(())
}
