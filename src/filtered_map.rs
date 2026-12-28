//! Finite decreasing filtrations. A basis vector of level p belongs to F^s
//! exactly for s <= p. A missing basis vector cannot be inferred to be zero.
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Check preservation of a decreasing filtration with the specified shift.
/// Rows index the target, columns index the source.
pub fn preserves(
    source: &[i32],
    target: &[i32],
    map: Rational128Matrix<'_>,
    shift: i32,
) -> Result<bool, WideError> {
    if map.rows() != target.len() || map.cols() != source.len() {
        return Err(WideError::DimensionMismatch);
    }
    for (i, &p) in target.iter().enumerate() {
        for (j, &q) in source.iter().enumerate() {
            if i64::from(p) - i64::from(q) < i64::from(shift)
                && map.get(i, j) != Some(Rational128::ZERO)
            {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Source of the incoming differential and target of the outgoing
/// differential on a cohomological page r at (p,q). Both may be required.
pub fn neighbors(p: i32, q: i32, r: u32) -> Result<[(i32, i32); 2], WideError> {
    let (a, b, t) = (i64::from(p), i64::from(q), i64::from(r));
    let idx = |x: i64| i32::try_from(x).map_err(|_| WideError::Overflow);
    Ok([
        (idx(a - t)?, idx(b + t - 1)?),
        (idx(a + t)?, idx(b + 1 - t)?),
    ])
}
