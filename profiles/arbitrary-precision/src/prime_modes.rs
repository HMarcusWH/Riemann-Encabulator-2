//! Streaming weighted Fourier modes on a fixed dyadic grid.
//!
//! The caller certifies every phase against the source and encloses each
//! coordinate of the unit rotor and each weight to within one grid unit.
//! This kernel checks the domain and accounts for every subsequent rounding.
//! It returns cosine sums with the diagonal weights and sine sums with the
//! independent mode weights. No division by pi is included.
use num_bigint::BigInt as Z;

/// Number of fractional bits in phases, weights and returned sums.
pub const BITS: usize = 116;
/// One in the common grid.
pub const UNIT: i128 = 1 << BITS;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Event {
    pub cos: i128,
    pub sin: i128,
    pub diagonal: i128,
    pub mode: i128,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Modes {
    /// Include frequency zero. Both vectors are in increasing frequency order.
    pub diagonal: Vec<i128>,
    pub modes: Vec<i128>,
    /// Absolute error for each component in units of the common grid.
    pub radii: Vec<i128>,
    pub work: usize,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    Shape,
    Capacity,
    Phase,
    Budget,
    Mismatch,
}

// Truncate the absolute product toward zero, without losing the low carry.
// Each absolute input is at most 2*UNIT, so the two cross products together
// need at most 119 bits. The shifted result fits in 119 bits.
#[inline]
fn product(a: i128, b: i128) -> i128 {
    debug_assert!(a.unsigned_abs() <= 2 * UNIT as u128 && b.unsigned_abs() <= 2 * UNIT as u128);
    let (x, y) = (a.unsigned_abs(), b.unsigned_abs());
    let (xl, yl) = (x & u64::MAX as u128, y & u64::MAX as u128);
    let (xh, yh) = (x >> 64, y >> 64);
    let cross = xh * yl + xl * yh + ((xl * yl) >> 64);
    let v = ((xh * yh) << (128 - BITS)) + (cross >> (BITS - 64));
    if (a ^ b) < 0 {
        -(v as i128)
    } else {
        v as i128
    }
}

/// Enclose the first k positive modes, with an explicit charge for each
/// event at frequency zero as well. At most 200 million positive pairs.
/// The weight magnitude limit is two, the total mass limit is 2046.
///
/// A direct phase error is at most 2 grid units in Euclidean norm. Each
/// rotation introduces fewer than 4 more units by truncation. For the
/// supplied rotor q and exact unit rotor z, the error recurrence is
/// E(j+1) <= (1+2/UNIT) E(j) + 2 + 4. Thus E(j) <= 7j for the admitted j.
/// A weighted coordinate costs at most 14j + 2 units, including the final
/// product and the initial weight enclosure. The fixed mass check leaves
/// more than one whole unit of headroom for every partial sum.
///
/// ~~~
/// use riemann_encabulator_arbitrary_precision::prime_modes::{Event, UNIT, sum};
/// let rotor = Event { cos: 0, sin: UNIT, diagonal: UNIT, mode: UNIT };
/// let r = sum(&[rotor], 2, 3).unwrap();
/// assert_eq!(r.modes, [0, UNIT, 0]);
/// assert_eq!(r.diagonal, [UNIT, 0, -UNIT]);
/// ~~~
pub fn sum(events: &[Event], k: usize, work: usize) -> Result<Modes, Error> {
    if events.is_empty() || events.len() > 250_000 || k > 17_211 {
        return Err(Error::Shape);
    }
    let used = events.len().checked_mul(k + 1).ok_or(Error::Budget)?;
    if used > work || used - events.len() > 200_000_000 {
        return Err(Error::Budget);
    }
    let min = Z::from(UNIT - 2).pow(2);
    let max = Z::from(UNIT + 2).pow(2);
    let mut mass = 0u128;
    for event in events {
        if event.cos.unsigned_abs() > (UNIT + 1) as u128
            || event.sin.unsigned_abs() > (UNIT + 1) as u128
        {
            return Err(Error::Phase);
        }
        let norm = Z::from(event.cos).pow(2) + Z::from(event.sin).pow(2);
        if norm < min || norm > max {
            return Err(Error::Phase);
        }
        let upper = event.mode.unsigned_abs().max(event.diagonal.unsigned_abs());
        if upper > 2 * UNIT as u128 {
            return Err(Error::Capacity);
        }
        mass += upper;
        if mass > 2046 * UNIT as u128 {
            return Err(Error::Capacity);
        }
    }
    let mut diagonal = vec![0; k + 1];
    let mut modes = vec![0; k + 1];
    for e in events {
        diagonal[0] += e.diagonal;
        let (mut c, mut s) = (e.cos, e.sin);
        for j in 1..=k {
            diagonal[j] += product(c, e.diagonal);
            modes[j] += product(s, e.mode);
            if j < k {
                (c, s) = (
                    product(c, e.cos) - product(s, e.sin),
                    product(c, e.sin) + product(s, e.cos),
                );
            }
        }
    }
    let radii = (0..=k)
        .map(|j| events.len() as i128 * (14 * j as i128 + 2))
        .collect();
    Ok(Modes {
        diagonal,
        modes,
        radii,
        work: used,
    })
}

/// Recompute the complete sequence, allowances and charge from the same
/// source intervals. The caller separately checks each event against its source.
pub fn review(events: &[Event], k: usize, work: usize, proof: &Modes) -> Result<(), Error> {
    if sum(events, k, work)? == *proof {
        Ok(())
    } else {
        Err(Error::Mismatch)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use num_traits::ToPrimitive;

    #[test]
    fn exact_truncation_including_low_limb_carry() {
        let v = [
            -2 * UNIT,
            -UNIT + 1,
            -(1i128 << 64) - 4,
            -11,
            0,
            3,
            (1 << 64) - 1,
            UNIT / 7,
            UNIT - 1,
            UNIT,
            2 * UNIT,
        ];
        for a in v {
            for b in v {
                assert_eq!(
                    product(a, b),
                    (Z::from(a) * Z::from(b) / Z::from(UNIT)).to_i128().unwrap()
                );
            }
        }
    }

    #[test]
    fn errors_and_opposite_phases() {
        let event = Event {
            cos: 0,
            sin: UNIT,
            diagonal: 2 * UNIT,
            mode: -UNIT,
        };
        let conjugate = Event {
            sin: -UNIT,
            ..event
        };
        let pair = [event, conjugate];
        assert_eq!(sum(&pair, 4, 9), Err(Error::Budget));
        let result = sum(&pair, 4, 10).unwrap();
        assert_eq!(result.diagonal, [4 * UNIT, 0, -4 * UNIT, 0, 4 * UNIT]);
        assert_eq!(result.modes, [0; 5]);
        assert_eq!(result.radii[4], 116);
        review(&pair, 4, 10, &result).unwrap();
        let mut changed = result.clone();
        changed.radii[4] -= 1;
        assert_eq!(review(&pair, 4, 10, &changed), Err(Error::Mismatch));
        assert_eq!(review(&pair, 4, 9, &result), Err(Error::Budget));
        assert_eq!(
            sum(&[Event { cos: UNIT, ..event }], 1, 2),
            Err(Error::Phase)
        );
        assert_eq!(
            sum(
                &[Event {
                    sin: i128::MIN,
                    ..event
                }],
                1,
                2
            ),
            Err(Error::Phase)
        );
        assert_eq!(
            sum(
                &[Event {
                    mode: i128::MIN,
                    ..event
                }],
                1,
                2
            ),
            Err(Error::Capacity)
        );
        assert_eq!(sum(&[event; 1024], 1, 2048), Err(Error::Capacity));
        assert_eq!(sum(&[event], 17_212, usize::MAX), Err(Error::Shape));
        assert_eq!(sum(&[], 1, 1), Err(Error::Shape));
    }
}
