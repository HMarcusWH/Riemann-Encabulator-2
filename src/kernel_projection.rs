//! A bounded witness for the projector used in a delayed differential.
//! All shape checks precede arithmetic. Rows index target coordinates.

use crate::chain_map::zero_composite;
use crate::wide::{Rational128 as Q, Rational128Matrix as M, WideError as E};

/// Check D P = 0 and P + B D = I on the domain of D.
/// These identities imply P fixes ker D, hence P squared equals P.
/// A rational B suffices even for an integral D and integral P.
/// The caller separately establishes any integrality requirement.
pub fn verify(d: M<'_>, p: M<'_>, b: M<'_>) -> Result<bool, E> {
    let (m, n) = (d.rows(), d.cols());
    if (p.rows(), p.cols()) != (n, n) || (b.rows(), b.cols()) != (n, m) {
        return Err(E::DimensionMismatch);
    }
    if !zero_composite(d, p)? {
        return Ok(false);
    }
    for i in 0..n {
        for j in 0..n {
            let mut sum = p.get(i, j).ok_or(E::DimensionMismatch)?;
            for k in 0..m {
                let left = b.get(i, k).ok_or(E::DimensionMismatch)?;
                if left != Q::ZERO {
                    sum = sum
                        .checked_add(left.checked_mul(d.get(k, j).ok_or(E::DimensionMismatch)?)?)?;
                }
            }
            if sum != if i == j { Q::ONE } else { Q::ZERO } {
                return Ok(false);
            }
        }
    }
    Ok(true)
}
