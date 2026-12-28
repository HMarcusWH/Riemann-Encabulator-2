//! Permutation actions on a finite ordered basis and its graded tensors.
use crate::Error;

/// Sign for interchanging two homogeneous elements, including negative degrees.
pub const fn koszul(a: i32, b: i32) -> i8 {
    if a % 2 != 0 && b % 2 != 0 {
        -1
    } else {
        1
    }
}

/// Sign of the action on the listed degrees in input order. The permutation
/// lists original positions in output order. Pass all ones for ordinary sign.
/// Repeated or out-of-range indices are invalid. Uses quadratic time.
pub fn permutation_sign(degrees: &[i32], permutation: &[usize]) -> Result<i8, Error> {
    if degrees.len() != permutation.len() {
        return Err(Error::DimensionMismatch);
    }
    let mut sign = 1;
    for (i, &p) in permutation.iter().enumerate() {
        if p >= degrees.len() {
            return Err(Error::InvalidDomain);
        }
        for &q in &permutation[..i] {
            if q == p {
                return Err(Error::InvalidDomain);
            }
            if q > p {
                sign *= koszul(degrees[q], degrees[p])
            }
        }
    }
    Ok(sign)
}

/// Delete a slot in a list of basis indices with the alternating face sign.
/// Repeated labels are allowed. The output is untouched on error.
pub fn face_into(input: &[usize], index: usize, out: &mut [usize]) -> Result<i8, Error> {
    if index >= input.len() {
        return Err(Error::InvalidDomain);
    }
    if out.len() != input.len() - 1 {
        return Err(Error::DimensionMismatch);
    }
    out[..index].copy_from_slice(&input[..index]);
    out[index..].copy_from_slice(&input[index + 1..]);
    Ok(if index % 2 == 0 { 1 } else { -1 })
}

/// Complement a strictly increasing subset of 0..n in increasing order and
/// return the ordinary permutation sign of (subset, complement).
/// Input is fully validated before writes.
pub fn complement_into(n: usize, subset: &[usize], out: &mut [usize]) -> Result<i8, Error> {
    if subset.len().checked_add(out.len()) != Some(n) {
        return Err(Error::DimensionMismatch);
    }
    if subset.last().is_some_and(|&i| i >= n) || subset.windows(2).any(|p| p[1] <= p[0]) {
        return Err(Error::InvalidDomain);
    }
    let mut sign = 1;
    let mut j = 0;
    for i in 0..n {
        if subset.get(j) == Some(&i) {
            if (i - j) % 2 == 1 {
                sign *= -1
            }
            j += 1;
        } else {
            out[i - j] = i
        }
    }
    Ok(sign)
}
