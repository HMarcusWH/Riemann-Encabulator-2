//! Fixed-capacity integer windows and rational powers.
//!
//! Every bound uses integer arithmetic. The window uses 56 fractional bits
//! internally and encloses logarithms on a 26-bit grid before taking fourth
//! powers. A threshold straddled by the enclosure is left undecided.

use crate::{Interval, Rational128 as Q};

/// Why an enclosure or a supplied certificate could not be accepted.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    /// Outside the specified real branch or the finite input domain.
    Domain,
    /// The chosen grid or a checked intermediate exceeded fixed capacity.
    Capacity,
    /// The endpoint comparisons do not give a single decision.
    Undecided,
    /// The evidence differs from the canonical enclosure for these inputs.
    Mismatch,
}

/// Simultaneous outward bounds and decisions for one cubic window.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Window {
    pub y: u64,
    pub x: u64,
    /// log(y).
    pub aperture: Interval,
    /// x / log(x)^2.
    pub lower_endpoint: Interval,
    /// Ceiling of the fourth power of the aperture.
    pub cutoff: u64,
    /// The previous index convention applies only when log(y) >= 2.
    pub raw_cutoff: Option<u64>,
    pub dimension: u64,
    /// The lower endpoint is at least y.
    pub contained: bool,
    /// The aperture is at least n + 2.
    pub aperture_ok: bool,
    /// log(x) >= 4 and the lower endpoint is at least 2.
    pub green_ok: bool,
}

const UNIT: u128 = 1 << 56;
const GRID: u128 = 1 << 26;

// log(a/b) = 2 atanh(u), 0 <= u = (a-b)/(a+b) <= 1/3.
// The omitted tail at degree 41 is at most 3 * u^41 / 41.
// Products of grid values need at most 112 bits.
fn series(a: u128, b: u128) -> (u128, u128) {
    debug_assert!(b <= a && a <= 2 * b && b != 0 && a <= 2_000_000);
    let num = (a - b) * UNIT;
    let (ul, uh) = (num / (a + b), num.div_ceil(a + b));
    let (sl, sh) = (ul * ul / UNIT, (uh * uh).div_ceil(UNIT));
    let (mut pl, mut ph) = (ul, uh);
    let (mut l, mut h) = (0, 0);
    for j in 0..20 {
        let d = 2 * j + 1;
        l += 2 * pl / d;
        h += (2 * ph).div_ceil(d);
        pl = pl * sl / UNIT;
        ph = (ph * sh).div_ceil(UNIT);
    }
    (l, h + (3 * ph).div_ceil(41))
}

fn rational(a: u128, b: u128) -> Result<Q, Error> {
    Q::new(
        i128::try_from(a).map_err(|_| Error::Capacity)?,
        i128::try_from(b).map_err(|_| Error::Capacity)?,
    )
    .map_err(|_| Error::Capacity)
}

fn decide(a: bool, b: bool) -> Result<bool, Error> {
    if a == b {
        Ok(a)
    } else {
        Err(Error::Undecided)
    }
}

/// Certify a level in 2..=2,000,000 and a positive threshold index up to one million.
///
/// The log calculation is independent of the arbitrary-precision solver.
/// Both endpoints must agree on every rounding and threshold.
///
/// ~~~
/// use riemann_encabulator_validated_real::scale::{window, review_window};
/// let data = window(307, 8).unwrap();
/// assert_eq!((data.cutoff, data.dimension), (17211, 34423));
/// review_window(307, 8, &data).unwrap();
/// ~~~
pub fn window(level: u64, n: u64) -> Result<Window, Error> {
    if !(2..=2_000_000).contains(&level) || !(1..=1_000_000).contains(&n) {
        return Err(Error::Domain);
    }
    let y = level * level;
    let x = y * level;
    let k = level.ilog2();
    let (l, h) = series(level.into(), 1u128 << k);
    let (two_l, two_h) = series(2, 1);
    let lo = l + u128::from(k) * two_l;
    let hi = h + u128::from(k) * two_h;
    let (al, ah) = (2 * lo / (UNIT / GRID), (2 * hi).div_ceil(UNIT / GRID));
    let (bl, bh) = (3 * lo / (UNIT / GRID), (3 * hi).div_ceil(UNIT / GRID));
    // log(y) < 30 and log(x) < 44 on this domain. Even (30*GRID)^4
    // and x*GRID^2 fit in signed 128-bit arithmetic.
    let cutoff = al.pow(4).div_ceil(GRID.pow(4));
    if cutoff != ah.pow(4).div_ceil(GRID.pow(4)) {
        return Err(Error::Undecided);
    }
    let cutoff = u64::try_from(cutoff).map_err(|_| Error::Capacity)?;
    let aperture =
        Interval::new(rational(al, GRID)?, rational(ah, GRID)?).map_err(|_| Error::Capacity)?;
    let top = u128::from(x) * GRID * GRID;
    let left = rational(top, bh * bh)?;
    let right = rational(top, bl * bl)?;
    let lower_endpoint = Interval::new(left, right).map_err(|_| Error::Capacity)?;
    let threshold = u128::from(n + 2) * GRID;
    let use_raw = decide(al >= 2 * GRID, ah >= 2 * GRID)?;
    Ok(Window {
        y,
        x,
        aperture,
        lower_endpoint,
        cutoff,
        dimension: 2 * cutoff + 1,
        raw_cutoff: use_raw.then(|| cutoff - 4),
        aperture_ok: decide(al >= threshold, ah >= threshold)?,
        contained: decide(
            left >= Q::from_i128(y.into()),
            right >= Q::from_i128(y.into()),
        )?,
        green_ok: decide(
            bl >= 4 * GRID && left >= Q::from_i128(2),
            bh >= 4 * GRID && right >= Q::from_i128(2),
        )?,
    })
}

/// Recompute the complete set of decisions from the original question.
pub fn review_window(level: u64, n: u64, proof: &Window) -> Result<(), Error> {
    if window(level, n)? == *proof {
        Ok(())
    } else {
        Err(Error::Mismatch)
    }
}

fn root(floor: u128, degree: u32) -> u128 {
    if degree == 1 || floor < 2 {
        return floor;
    }
    let mut low = 0;
    let mut high = 1u128 << (128 - floor.leading_zeros()).div_ceil(degree);
    while high - low > 1 {
        let m = (low + high) / 2;
        if m.checked_pow(degree).is_some_and(|p| p <= floor) {
            low = m;
        } else {
            high = m;
        }
    }
    low
}

/// Enclose a real rational power between adjacent grid points, retaining exact ties.
///
/// The reduced exponent is p/q with |p| <= 1024 and q <= 128. Use 1..=126
/// fractional bits, subject to a 128-bit capacity on the scaled numerator and
/// denominator. A negative base needs an odd root. Zero needs a positive exponent.
///
/// ~~~
/// use riemann_encabulator_validated_real::{Interval, Rational128 as Q, scale};
/// let e = Q::new(3,4).unwrap();
/// let result = scale::power(Q::from_i128(16), e, 16).unwrap();
/// assert_eq!(result, Interval::point(Q::from_i128(8)));
/// scale::review_power(Q::from_i128(16), e, 16, result).unwrap();
/// ~~~
pub fn power(base: Q, exponent: Q, bits: u8) -> Result<Interval, Error> {
    if bits == 0
        || bits > 126
        || exponent.numerator().unsigned_abs() > 1024
        || exponent.denominator() > 128
    {
        return Err(Error::Capacity);
    }
    let p = exponent.numerator();
    let degree = exponent.denominator() as u32;
    if base.numerator() < 0 && degree % 2 == 0 || base.numerator() == 0 && p <= 0 {
        return Err(Error::Domain);
    }
    let shift = u32::from(bits) * degree;
    if shift >= 128 {
        return Err(Error::Capacity);
    }
    let mag = p.unsigned_abs() as u32;
    let a = base.numerator().unsigned_abs();
    let b = base.denominator() as u128;
    let (a, b) = if p < 0 { (b, a) } else { (a, b) };
    let num = a
        .checked_pow(mag)
        .and_then(|v| v.checked_mul(1u128 << shift))
        .ok_or(Error::Capacity)?;
    let den = b.checked_pow(mag).ok_or(Error::Capacity)?;
    let floor = num / den;
    let low = root(floor, degree);
    let tie = num % den == 0 && low.checked_pow(degree) == Some(floor);
    let high = low.checked_add(u128::from(!tie)).ok_or(Error::Capacity)?;
    let grid = 1u128 << bits;
    let (lo, hi) = (rational(low, grid)?, rational(high, grid)?);
    let (lo, hi) = if base.numerator() < 0 && mag % 2 == 1 {
        (
            hi.checked_neg().map_err(|_| Error::Capacity)?,
            lo.checked_neg().map_err(|_| Error::Capacity)?,
        )
    } else {
        (lo, hi)
    };
    Interval::new(lo, hi).map_err(|_| Error::Capacity)
}

/// Replay an enclosure at the requested precision and reject changed endpoints.
pub fn review_power(base: Q, exponent: Q, bits: u8, proof: Interval) -> Result<(), Error> {
    if power(base, exponent, bits)? == proof {
        Ok(())
    } else {
        Err(Error::Mismatch)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn thresholds() {
        assert_eq!(window(1, 1), Err(Error::Domain));
        assert_eq!(window(2, 1).unwrap().raw_cutoff, None);
        assert_eq!(window(3, 1).unwrap().raw_cutoff, Some(20));
        for r in 2..=332 {
            let w = window(r, 8).unwrap();
            assert_eq!(w.contained, r >= 289);
            assert_eq!(w.aperture_ok, r >= 149);
            assert_eq!(w.green_ok, r >= 4);
            review_window(r, 8, &w).unwrap();
            let mut changed = w;
            changed.cutoff += 1;
            assert_eq!(review_window(r, 8, &changed), Err(Error::Mismatch));
        }
        let max = window(2_000_000, 1_000_000);
        assert!(max.is_ok() || max == Err(Error::Undecided));
        assert_eq!(window(2_000_001, 8), Err(Error::Domain));
    }

    #[test]
    fn branches_and_capacity() {
        let q = |a, b| Q::new(a, b).unwrap();
        let pt = |v| Interval::point(Q::from_i128(v));
        assert_eq!(power(q(-8, 1), q(1, 3), 20), Ok(pt(-2)));
        assert_eq!(power(q(-8, 1), q(2, 3), 20), Ok(pt(4)));
        assert_eq!(power(q(-8, 1), q(-1, 3), 20), Ok(Interval::point(q(-1, 2))));
        assert_eq!(power(q(-8, 1), q(1, 2), 20), Err(Error::Domain));
        assert_eq!(power(q(0, 1), q(0, 1), 1), Err(Error::Domain));
        assert_eq!(
            power(q(2, 1), q(1, 2), 3).unwrap().endpoints(),
            (q(11, 8), q(3, 2))
        );
        assert_eq!(power(q(2, 1), q(1, 2), 64), Err(Error::Capacity));
        assert_eq!(power(q(0, 1), q(3, 2), 1), Ok(pt(0)));
        assert_eq!(
            review_power(q(2, 1), q(1, 2), 3, pt(1)),
            Err(Error::Mismatch)
        );
        assert_eq!(root(u128::MAX, 2), u64::MAX as u128);
        assert_eq!(root(u128::MAX, 128), 1);
    }
}
