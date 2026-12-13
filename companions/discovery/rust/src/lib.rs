#![doc = include_str!("../README.md")]
#![forbid(unsafe_code)]
#![deny(missing_docs)]

use std::fmt;

/// Maximum number of coordinates in the original state.
pub const MAX_DIMENSION: usize = 128;
/// Maximum observations returned by a single request.
pub const MAX_SAMPLES: usize = 4096;

/// Failure while constructing, replaying or applying an observable reduction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    /// Empty, non-square or incompatible matrix, output or state.
    Shape,
    /// Matrix dimension or requested sample count exceeds a public limit.
    Limit,
    /// An exact intermediate value exceeded the arithmetic budget.
    Overflow,
    /// The certificate is malformed, nonminimal or fails its row identity.
    InvalidCertificate,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Shape => "incompatible observable system dimensions",
            Self::Limit => "discovery dimension or sample limit exceeded",
            Self::Overflow => "discovery arithmetic overflow",
            Self::InvalidCertificate => "invalid or nonminimal observable certificate",
        })
    }
}

impl std::error::Error for Error {}

fn validate(matrix: &[Vec<i128>], output: &[i128]) -> Result<usize, Error> {
    let n = matrix.len();
    if n > MAX_DIMENSION {
        return Err(Error::Limit);
    }
    if n == 0 || output.len() != n || matrix.iter().any(|row| row.len() != n) {
        return Err(Error::Shape);
    }
    Ok(n)
}

fn query(n: usize, initial: &[i128], count: usize) -> Result<(), Error> {
    if initial.len() != n {
        return Err(Error::Shape);
    }
    if count > MAX_SAMPLES {
        return Err(Error::Limit);
    }
    Ok(())
}

fn dot(x: &[i128], y: &[i128]) -> Result<i128, Error> {
    debug_assert_eq!(x.len(), y.len());
    x.iter().zip(y).try_fold(0i128, |s, (&a, &b)| {
        s.checked_add(a.checked_mul(b).ok_or(Error::Overflow)?)
            .ok_or(Error::Overflow)
    })
}

/// Simulate the original state directly, starting with `output * initial`.
/// The state advances as `x <- matrix * x` between observations.
pub fn samples(
    matrix: &[Vec<i128>],
    output: &[i128],
    initial: &[i128],
    count: usize,
) -> Result<Vec<i128>, Error> {
    let n = validate(matrix, output)?;
    query(n, initial, count)?;
    let mut state = initial.to_vec();
    let mut next = vec![0; n];
    let mut values = Vec::with_capacity(count);
    for t in 0..count {
        if t != 0 {
            for (dst, row) in next.iter_mut().zip(matrix) {
                *dst = dot(row, &state)?;
            }
            std::mem::swap(&mut state, &mut next);
        }
        values.push(dot(output, &state)?);
    }
    Ok(values)
}

fn advance(row: &[i128], matrix: &[Vec<i128>]) -> Result<Vec<i128>, Error> {
    let mut result = vec![0i128; row.len()];
    for (&a, source) in row.iter().zip(matrix) {
        for (sum, &b) in result.iter_mut().zip(source) {
            let term = a.checked_mul(b).ok_or(Error::Overflow)?;
            *sum = sum.checked_add(term).ok_or(Error::Overflow)?;
        }
    }
    Ok(result)
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// A divisor of 2^127 is possible when a coefficient is i128::MIN.
fn divide(value: i128, divisor: u128) -> i128 {
    if divisor > i128::MAX as u128 {
        debug_assert!(value == 0 || value == i128::MIN);
        return if value == 0 { 0 } else { -1 };
    }
    value / divisor as i128
}

// Include any appended history coefficients in every row operation.
fn eliminate(row: &mut [i128], pivot: &[i128], p: usize) -> Result<(), Error> {
    if row[p] == 0 {
        return Ok(());
    }
    let g = gcd(pivot[p].unsigned_abs(), row[p].unsigned_abs());
    let a = divide(pivot[p], g);
    let b = divide(row[p], g);
    let mut common = 0;
    for (j, (x, &y)) in row.iter_mut().zip(pivot).enumerate() {
        if j == p {
            // Avoid forming two identical, potentially unrepresentable products.
            *x = 0;
            continue;
        }
        let left = a.checked_mul(*x).ok_or(Error::Overflow)?;
        let right = b.checked_mul(y).ok_or(Error::Overflow)?;
        *x = left.checked_sub(right).ok_or(Error::Overflow)?;
        common = gcd(common, x.unsigned_abs());
    }
    if common > 1 {
        for x in row {
            *x = divide(*x, common);
        }
    }
    Ok(())
}

/// A minimal reusable linear projection for the specified observation.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Reduction {
    dimension: usize,
    basis: Vec<Vec<i128>>,
    taps: Vec<i128>,
}

impl Reduction {
    /// Number of independent history rows over the rational numbers.
    pub fn rank(&self) -> usize {
        self.basis.len()
    }

    /// Integer linear projection. Row `i` is `output * matrix^i`.
    pub fn basis(&self) -> &[Vec<i128>] {
        &self.basis
    }

    /// Minimal monic annihilating polynomial in ascending powers of the shift.
    pub fn taps(&self) -> &[i128] {
        &self.taps
    }

    /// Recheck the stored projection, recurrence and rank against a caller's goal.
    pub fn verify(&self, matrix: &[Vec<i128>], output: &[i128]) -> Result<(), Error> {
        if *self != replay(matrix, output, &self.taps)? {
            return Err(Error::InvalidCertificate);
        }
        Ok(())
    }

    /// Compute the first `count` observations using the reduced recurrence.
    pub fn samples(&self, initial: &[i128], count: usize) -> Result<Vec<i128>, Error> {
        query(self.dimension, initial, count)?;
        let r = self.rank();
        let mut values = Vec::with_capacity(count);
        for row in self.basis.iter().take(count) {
            values.push(dot(row, initial)?);
        }
        for i in r..count {
            let sum = dot(&self.taps[..r], &values[i - r..i])?;
            values.push(sum.checked_neg().ok_or(Error::Overflow)?);
        }
        Ok(values)
    }
}

/// Find the first dependence of `output * matrix^i` by fraction-free elimination.
/// The returned reduction can be checked separately with [Reduction::verify].
pub fn discover(matrix: &[Vec<i128>], output: &[i128]) -> Result<Reduction, Error> {
    let n = validate(matrix, output)?;
    let mut basis = Vec::new();
    let mut pivots: Vec<(usize, Vec<i128>)> = Vec::new();
    let mut history = output.to_vec();
    for r in 0..=n {
        // The left side is a weighted sum of history rows. The right side
        // tracks its weights, initially just the coefficient on the new row.
        let mut row = history.clone();
        row.resize(2 * n + 1, 0);
        row[n + r] = 1;
        for (p, pivot) in &pivots {
            eliminate(&mut row, pivot, *p)?;
        }
        if let Some(p) = row[..n].iter().position(|&x| x != 0) {
            pivots.push((p, row));
            let next = advance(&history, matrix)?;
            basis.push(history);
            history = next;
        } else {
            // The primitive integral relation must have leading sign ±1.
            let mut taps = row[n..=n + r].to_vec();
            match taps[r] {
                1 => {}
                -1 => {
                    for tap in &mut taps {
                        *tap = tap.checked_neg().ok_or(Error::Overflow)?;
                    }
                }
                _ => return Err(Error::InvalidCertificate),
            }
            return Ok(Reduction {
                dimension: n,
                basis,
                taps,
            });
        }
    }
    Err(Error::InvalidCertificate)
}

// Check the lower bound on the transpose. Each independent column admits
// a pivot among the remaining rows, irrespective of discovery's choices.
fn independent(basis: &[Vec<i128>], n: usize) -> Result<(), Error> {
    let mut rows: Vec<Vec<i128>> = (0..n)
        .map(|j| basis.iter().map(|row| row[j]).collect())
        .collect();
    for p in 0..basis.len() {
        let (_, remaining) = rows.split_at_mut(p);
        let index = remaining
            .iter()
            .position(|row| row[p] != 0)
            .ok_or(Error::InvalidCertificate)?;
        remaining.swap(0, index);
        let (pivot, rest) = remaining.split_at_mut(1);
        for row in rest {
            eliminate(row, &pivot[0], p)?;
        }
    }
    Ok(())
}

/// Check a supplied polynomial against the full matrix and output.
/// Rejects nonmonic, false and nonminimal relations, even when they fit
/// observations from a particular initial state.
pub fn replay(matrix: &[Vec<i128>], output: &[i128], taps: &[i128]) -> Result<Reduction, Error> {
    let n = validate(matrix, output)?;
    if taps.last() != Some(&1) || taps.len() > n + 1 {
        return Err(Error::InvalidCertificate);
    }
    let mut basis = Vec::new();
    let mut history = output.to_vec();
    let mut residual = vec![0i128; n];
    for &tap in &taps[..taps.len() - 1] {
        for (sum, &value) in residual.iter_mut().zip(&history) {
            let term = value.checked_mul(tap).ok_or(Error::Overflow)?;
            *sum = sum.checked_add(term).ok_or(Error::Overflow)?;
        }
        let next = advance(&history, matrix)?;
        basis.push(history);
        history = next;
    }
    for (sum, value) in residual.iter().zip(history) {
        if sum.checked_add(value).ok_or(Error::Overflow)? != 0 {
            return Err(Error::InvalidCertificate);
        }
    }
    independent(&basis, n)?;
    Ok(Reduction {
        dimension: n,
        basis,
        taps: taps.to_vec(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn elimination_handles_extreme_negative_pivot() {
        let mut row = [i128::MIN, 2, 1];
        eliminate(&mut row, &[i128::MIN, 0, 3], 0).unwrap();
        assert_eq!(row, [0, -1, 1]);
    }

    #[test]
    fn altered_history_fails_even_when_taps_are_intact() {
        let a = vec![vec![0, 1], vec![1, 0]];
        let mut model = discover(&a, &[1, 0]).unwrap();
        model.basis[1][0] = 7;
        assert_eq!(model.verify(&a, &[1, 0]), Err(Error::InvalidCertificate));
    }
}
