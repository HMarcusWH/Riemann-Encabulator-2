//! Conjecture monic integer recurrences on samples and check them against a
//! caller-supplied linear model. Taps are in ascending order of shift.
//!
//! ```
//! use riemann_encabulator_theorems::{conjecture, verify_minimal, Error};
//!
//! // y(k+2) - y(k+1) - y(k) = 0.
//! let taps = conjecture(&[0, 1, 1, 2, 3, 5], 3)?.unwrap();
//! assert_eq!(taps, [-1, -1, 1]);
//! let matrix = [vec![0, 1], vec![1, 1]];
//! assert!(verify_minimal(&matrix, &[1, 0], &[0, 1], &taps)?);
//! # Ok::<(), Error>(())
//! ```
#![forbid(unsafe_code)]
#![deny(missing_docs)]

mod screen;
pub use screen::{screened_conjecture, Route, ScreenedLaw, MAX_SAVED_LAWS};

/// Maximum number of observations for a conjecture.
pub const MAX_SAMPLES: usize = 4096;
/// Maximum polynomial degree (one less than the number of taps).
pub const MAX_ORDER: usize = 64;
/// Maximum number of state coordinates in a proof.
pub const MAX_DIMENSION: usize = 64;

/// An error leaves the mathematical question undecided.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    /// A sample is empty, the matrix is empty or the dimensions disagree.
    InvalidShape,
    /// Expected at least one tap with final coefficient one.
    InvalidTaps,
    /// Expected a nonempty, strictly increasing list of powers.
    InvalidSupport,
    /// An input exceeds a documented size bound.
    LimitExceeded,
    /// An intermediate or result cannot be represented as an i128.
    Overflow,
}

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(match self {
            Self::InvalidShape => "empty input or incompatible dimensions",
            Self::InvalidTaps => "expected a monic polynomial",
            Self::InvalidSupport => "expected strictly increasing powers",
            Self::LimitExceeded => "recurrence size limit exceeded",
            Self::Overflow => "checked i128 arithmetic overflow",
        })
    }
}

impl std::error::Error for Error {}

fn add_product(sum: i128, a: i128, b: i128) -> Result<i128, Error> {
    let product = a.checked_mul(b).ok_or(Error::Overflow)?;
    sum.checked_add(product).ok_or(Error::Overflow)
}

fn dot(a: &[i128], b: &[i128]) -> Result<i128, Error> {
    debug_assert_eq!(a.len(), b.len());
    a.iter()
        .zip(b)
        .try_fold(0, |sum, (&x, &y)| add_product(sum, x, y))
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// The only possible unrepresentable magnitude is 2^127. Its negative
// divides the same entries and changes the sign of the whole equation.
fn divisor(magnitude: u128) -> i128 {
    debug_assert_ne!(magnitude, 0);
    i128::try_from(magnitude).unwrap_or(i128::MIN)
}

fn primitive(row: &mut [i128]) {
    let g = row.iter().fold(0, |d, v| gcd(d, v.unsigned_abs()));
    if g > 1 {
        let d = divisor(g);
        for x in row {
            *x /= d;
        }
    }
}

// Reduce the first 'cols' columns without fractions, preserving any
// additional column of right-hand sides. A missing pivot means non-unique
// coefficients, or a zero determinant in the minimality check.
fn full_rank(rows: &mut [Vec<i128>], cols: usize) -> Result<bool, Error> {
    for j in 0..cols {
        let Some(p) = (j..rows.len()).find(|&i| rows[i][j] != 0) else {
            return Ok(false);
        };
        rows.swap(j, p);
        let (top, below) = rows.split_at_mut(j + 1);
        let pivot = &mut top[j];
        primitive(&mut pivot[j..]);
        for row in below.iter_mut().filter(|r| r[j] != 0) {
            let g = divisor(gcd(pivot[j].unsigned_abs(), row[j].unsigned_abs()));
            let (a, b) = (pivot[j] / g, row[j] / g);
            row[j] = 0;
            for k in j + 1..pivot.len() {
                let x = a.checked_mul(row[k]).ok_or(Error::Overflow)?;
                let y = b.checked_mul(pivot[k]).ok_or(Error::Overflow)?;
                row[k] = x.checked_sub(y).ok_or(Error::Overflow)?;
            }
            primitive(&mut row[j + 1..]);
        }
    }
    Ok(true)
}

fn validate_samples(samples: &[i128], degree: usize) -> Result<(), Error> {
    if samples.is_empty() {
        return Err(Error::InvalidShape);
    }
    if samples.len() > MAX_SAMPLES || degree > MAX_ORDER {
        return Err(Error::LimitExceeded);
    }
    Ok(())
}

// The last column belongs to the monic term. Solve for coefficients on
// the permitted powers, filling in every omitted coefficient with zero.
fn fit(samples: &[i128], powers: &[usize], row_count: usize) -> Result<Option<Vec<i128>>, Error> {
    let width = powers.len() - 1;
    let degree = powers[width];
    let mut rows: Vec<Vec<_>> = (0..row_count)
        .map(|k| powers.iter().map(|&i| samples[k + i]).collect())
        .collect();
    if !full_rank(&mut rows, width)? {
        return Ok(None);
    }
    let mut taps = vec![0; degree + 1];
    taps[degree] = 1;
    for j in (0..width).rev() {
        let row = &rows[j];
        let mut tail = row[width];
        for i in j + 1..width {
            tail = add_product(tail, row[i], taps[powers[i]])?;
        }
        let pivot = row[j];
        taps[powers[j]] = if pivot == -1 {
            tail // Avoid i128::MIN / -1.
        } else if tail % pivot != 0 {
            return Ok(None);
        } else {
            (tail / pivot).checked_neg().ok_or(Error::Overflow)?
        };
    }
    Ok(matches_law(samples, &taps)?.then_some(taps))
}

fn matches_law(samples: &[i128], taps: &[i128]) -> Result<bool, Error> {
    for window in samples.windows(taps.len()) {
        if dot(window, taps)? != 0 {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Find the lowest-order monic integer recurrence supported by the prefix.
///
/// Searches through `min(max_order, samples.len()/2)`. A degree-r fit
/// requires a nonsingular leading r-by-r Hankel block and agreement on
/// every available window. The all-zero sample returns `[1]`. A prefix
/// may fit by chance. Use [`verify`] before relying on future predictions.
///
/// Requires 1 through [`MAX_SAMPLES`] terms and `max_order <= MAX_ORDER`.
pub fn conjecture(samples: &[i128], max_order: usize) -> Result<Option<Vec<i128>>, Error> {
    validate_samples(samples, max_order)?;
    search(samples, max_order, &[false; MAX_ORDER + 1])
}

// A single traversal lets the screened path extend its bound without
// retrying earlier degrees or blocks already known to be singular.
fn search(
    samples: &[i128],
    max_order: usize,
    singular: &[bool; MAX_ORDER + 1],
) -> Result<Option<Vec<i128>>, Error> {
    let limit = max_order.min(samples.len() / 2);
    let mut powers = Vec::with_capacity(limit + 1);
    for (degree, &skip) in singular.iter().enumerate().take(limit + 1) {
        powers.push(degree);
        if !skip {
            if let Some(taps) = fit(samples, &powers, degree)? {
                return Ok(Some(taps));
            }
        }
    }
    Ok(None)
}

/// Refit a learned support using the new data alone.
///
/// Powers are strictly increasing, nonnegative and at most [`MAX_ORDER`].
/// The last power fixes the monic degree. Earlier powers allow coefficients
/// which may turn out to be zero. Returns `None` if there is no complete
/// window or the equations do not uniquely identify integral coefficients.
/// A fit on selected powers need not have globally minimal degree.
///
/// ```
/// use riemann_encabulator_theorems::conjecture_on_support;
/// let law = conjecture_on_support(&[1, 0, 3, 0, 9], &[0, 2]).unwrap();
/// assert_eq!(law, Some(vec![-3, 0, 1]));
/// ```
pub fn conjecture_on_support(
    samples: &[i128],
    support: &[usize],
) -> Result<Option<Vec<i128>>, Error> {
    let &degree = support.last().ok_or(Error::InvalidSupport)?;
    validate_samples(samples, degree)?;
    if support.len() > MAX_ORDER + 1 || support.windows(2).any(|s| s[0] >= s[1]) {
        return Err(Error::InvalidSupport);
    }
    if samples.len() <= degree || samples.len() - degree < support.len() - 1 {
        return Ok(None);
    }
    fit(samples, support, samples.len() - degree)
}

fn step(matrix: &[Vec<i128>], state: &[i128]) -> Result<Vec<i128>, Error> {
    matrix.iter().map(|row| dot(row, state)).collect()
}

/// Check `sum_i taps[i] * y(k+i) == 0` for every nonnegative k, where
/// `y(k) = output * matrix^k * initial`. Inputs describe one fixed orbit.
///
/// Horner evaluation computes `v = p(matrix) * initial`. By Cayley–Hamilton
/// the first n zero outputs on v imply all later ones vanish in dimension n.
/// This test uses no samples or search history. It accepts valid multiples
/// of the least polynomial too. Use [`verify_minimal`] to reject them.
///
/// Requires a nonempty square matrix of size at most [`MAX_DIMENSION`],
/// matching vectors, and monic taps of degree at most [`MAX_ORDER`].
pub fn verify(
    matrix: &[Vec<i128>],
    output: &[i128],
    initial: &[i128],
    taps: &[i128],
) -> Result<bool, Error> {
    let n = matrix.len();
    if n > MAX_DIMENSION || taps.len() > MAX_ORDER + 1 {
        return Err(Error::LimitExceeded);
    }
    if n == 0 || output.len() != n || initial.len() != n || matrix.iter().any(|r| r.len() != n) {
        return Err(Error::InvalidShape);
    }
    if taps.last() != Some(&1) {
        return Err(Error::InvalidTaps);
    }
    let mut v = initial.to_vec();
    for &a in taps[..taps.len() - 1].iter().rev() {
        v = step(matrix, &v)?;
        for (u, &x) in v.iter_mut().zip(initial) {
            *u = add_product(*u, a, x)?;
        }
    }
    for k in 0..n {
        if dot(output, &v)? != 0 {
            return Ok(false);
        }
        if k + 1 < n {
            v = step(matrix, &v)?;
        }
    }
    Ok(true)
}

/// Check [`verify`] and prove that no lower-degree nonzero rational
/// polynomial annihilates this orbit's outputs. The leading r-by-r Hankel
/// block must have full rank for a minimal law of degree r. Otherwise a
/// nonzero kernel vector yields r initial zeros and the verified law
/// propagates them forever. Order zero is the constant polynomial one.
/// If exact rank elimination overflows, an invertible reduction modulo
/// 2^31 - 1 or 2^32 - 5 still proves full rank. Singular reductions leave
/// the error intact. Use [`classify`] to keep a proved validity when
/// minimality stays open.
pub fn verify_minimal(
    matrix: &[Vec<i128>],
    output: &[i128],
    initial: &[i128],
    taps: &[i128],
) -> Result<bool, Error> {
    if !verify(matrix, output, initial, taps)? {
        return Ok(false);
    }
    match minimality(matrix, output, initial, taps)? {
        Decision::Holds => Ok(true),
        Decision::Fails => Ok(false),
        Decision::Open | Decision::NotRun => Err(Error::Overflow),
    }
}

/// One part of a [`classify`] result.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Decision {
    /// The claim is proved.
    Holds,
    /// The claim is refuted.
    Fails,
    /// Checked arithmetic overflowed and no modular witness settled the claim.
    Open,
    /// The claim was not examined, because validity is not proved.
    NotRun,
}

impl Decision {
    /// The lower-case wire name: `holds`, `fails`, `open` or `not_run`.
    pub fn name(self) -> &'static str {
        match self {
            Self::Holds => "holds",
            Self::Fails => "fails",
            Self::Open => "open",
            Self::NotRun => "not_run",
        }
    }
}

/// Validity and degree-minimality of one orbit law, decided separately.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Classified {
    /// Whether the law annihilates every shift of the orbit's outputs.
    pub valid: Decision,
    /// Whether no nonzero lower-degree rational polynomial does. `NotRun`
    /// unless `valid` holds; an unknown minimum is `Open`, never `Fails`.
    pub minimal: Decision,
}

/// Decide [`verify`] and the minimality part of [`verify_minimal`] once
/// each, without letting an overflow in the second erase the first.
///
/// Shape, tap and size errors are returned as errors, as in [`verify`].
/// An overflow while checking validity gives `valid: Open`. A valid law
/// of degree above the dimension is never minimal.
///
/// ```
/// use riemann_encabulator_theorems::{classify, Decision};
/// let matrix = [vec![2, 0], vec![0, 3]];
/// let k = ((1i128 << 31) - 1) << 95; // 5k exceeds i128
/// let law = classify(&matrix, &[k, k], &[1, 1], &[6, -5, 1]).unwrap();
/// assert_eq!((law.valid, law.minimal), (Decision::Holds, Decision::Holds));
/// ```
pub fn classify(
    matrix: &[Vec<i128>],
    output: &[i128],
    initial: &[i128],
    taps: &[i128],
) -> Result<Classified, Error> {
    let valid = match verify(matrix, output, initial, taps) {
        Ok(true) => Decision::Holds,
        Ok(false) => Decision::Fails,
        Err(Error::Overflow) => Decision::Open,
        Err(error) => return Err(error),
    };
    let minimal = if valid == Decision::Holds {
        minimality(matrix, output, initial, taps)?
    } else {
        Decision::NotRun
    };
    Ok(Classified { valid, minimal })
}

// Primes whose nonzero Hankel determinant residue certifies full rank.
const WITNESS_PRIMES: [i128; 2] = [(1 << 31) - 1, (1 << 32) - 5];

// Minimality of a law already proved valid.
fn minimality(
    matrix: &[Vec<i128>],
    output: &[i128],
    initial: &[i128],
    taps: &[i128],
) -> Result<Decision, Error> {
    let r = taps.len() - 1;
    if r == 0 {
        return Ok(Decision::Holds);
    }
    if r > matrix.len() {
        return Ok(Decision::Fails);
    }
    match hankel_rank(matrix, output, initial, r) {
        Ok(true) => Ok(Decision::Holds),
        Ok(false) => Ok(Decision::Fails),
        Err(Error::Overflow) => Ok(
            if WITNESS_PRIMES
                .iter()
                .any(|&p| modular_witness(matrix, output, initial, r, p))
            {
                Decision::Holds
            } else {
                Decision::Open
            },
        ),
        Err(error) => Err(error),
    }
}

fn hankel_rank(
    matrix: &[Vec<i128>],
    output: &[i128],
    initial: &[i128],
    r: usize,
) -> Result<bool, Error> {
    let mut state = initial.to_vec();
    let mut values = vec![dot(output, &state)?];
    for _ in 1..(2 * r - 1) {
        state = step(matrix, &state)?;
        values.push(dot(output, &state)?);
    }
    let mut rows: Vec<_> = values.windows(r).map(|row| row.to_vec()).collect();
    full_rank(&mut rows, r)
}

// A nonzero determinant modulo a prime certifies a nonzero integer
// determinant. Failure to find a modular witness is inconclusive, so
// the caller reports the claim as open in that case.
fn modular_witness(
    matrix: &[Vec<i128>],
    output: &[i128],
    initial: &[i128],
    r: usize,
    prime: i128,
) -> bool {
    // prime < 2^32. Each dot product sums at most 64 products of residues below
    // 2^32, so the sum is below 2^70, even for i128::MIN inputs.
    let residue = |row: &[i128], state: &[i128]| {
        row.iter()
            .zip(state)
            .map(|(x, y)| x.rem_euclid(prime) * y)
            .sum::<i128>()
            % prime
    };
    let mut state: Vec<_> = initial.iter().map(|x| x.rem_euclid(prime)).collect();
    let mut values = vec![residue(output, &state)];
    for _ in 1..(2 * r - 1) {
        state = matrix.iter().map(|row| residue(row, &state)).collect();
        values.push(residue(output, &state));
    }
    let mut rows: Vec<_> = values.windows(r).map(|row| row.to_vec()).collect();
    for j in 0..r {
        let Some(p) = (j..r).find(|&i| rows[i][j] != 0) else {
            return false;
        };
        rows.swap(j, p);
        let (top, below) = rows.split_at_mut(j + 1);
        for row in below {
            for k in j + 1..r {
                // Both products are below 2^64. Column j is never used again.
                row[k] = (top[j][j] * row[k] - row[j] * top[j][k]).rem_euclid(prime);
            }
        }
    }
    true
}
