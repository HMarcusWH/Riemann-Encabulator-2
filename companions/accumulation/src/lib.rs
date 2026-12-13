//! Source-checked memory and reusable methods for monic recurrences.
//!
//! For samples `x` and taps `p` in ascending powers, the filtered sequence is
//! `y[k] = sum_i p[i] * x[k+i]`. If `q` annihilates `y`, then the product
//! `p*q` annihilates `x`. Always check the product against the target model.
//! Fitting a finite prefix alone does not establish a law for all future terms.
//!
//! The caller supplies independent evidence for each source at admission and
//! after loading. Here the source model is the constant sequence 1, whose
//! annihilators are exactly the polynomials vanishing at 1.
//!
//! ```
//! use riemann_encabulator_accumulation::{convolve, filter, support, Memory};
//!
//! let verify = |id: &str, p: &[i128]| {
//!     id == "constant" && p.iter().copied().try_fold(0i128, i128::checked_add) == Some(0)
//! };
//! let mut memory = Memory::new();
//! memory.admit("constant", &[-1, 1], verify)?;
//! let saved = memory.to_bytes();
//! let restored = Memory::from_bytes(&saved, verify)?;
//! let p = restored.get("constant").unwrap();
//!
//! // Target x[k] = 1 + 2^k. Differencing removes the constant term.
//! let x = [2, 3, 5, 9, 17];
//! assert_eq!(filter(&x, p)?, [1, 2, 4, 8]);
//! let product = convolve(p, &[-2, 1])?;
//! assert_eq!(product, [2, -3, 1]);
//! assert_eq!(support(&product)?, [0, 1, 2]);
//! assert_eq!(filter(&x, &product)?, [0, 0, 0]);
//! # Ok::<(), riemann_encabulator_accumulation::Error>(())
//! ```
#![forbid(unsafe_code)]
#![deny(missing_docs)]

use std::fmt;

mod memory;
pub use memory::{Memory, MAX_ENTRIES, MAX_SNAPSHOT_BYTES, MAX_SOURCE_BYTES};

/// Maximum positive order of one recurrence, including a product.
pub const MAX_ORDER: usize = 64;
/// Maximum input sequence length for a filter.
pub const MAX_SAMPLES: usize = 4096;

/// Refusal reasons for bounded arithmetic and memory operations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    /// Expected positive degree up to [`MAX_ORDER`] and leading coefficient 1.
    InvalidTaps,
    /// Filtering needs a full window and at most [`MAX_SAMPLES`] terms.
    InvalidSamples,
    /// The product would exceed [`MAX_ORDER`].
    OrderLimit,
    /// An exact intermediate sum or product exceeded the signed 128-bit range.
    Overflow,
    /// Source identifier outside the format accepted by [`Memory::admit`].
    InvalidSource,
    /// A different law is already stored for the source.
    Conflict,
    /// A new source would exceed [`MAX_ENTRIES`].
    Capacity,
    /// The caller could not establish the recurrence for its declared source.
    Rejected,
    /// The snapshot is malformed, noncanonical, too large or of another version.
    InvalidSnapshot,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::InvalidTaps => "expected a monic polynomial of supported positive order",
            Self::InvalidSamples => "invalid number of filter samples",
            Self::OrderLimit => "product order exceeds limit",
            Self::Overflow => "recurrence arithmetic overflow",
            Self::InvalidSource => "invalid source identifier",
            Self::Conflict => "conflicting recurrence for source",
            Self::Capacity => "source capacity exhausted",
            Self::Rejected => "source recurrence failed verification",
            Self::InvalidSnapshot => "invalid recurrence snapshot",
        })
    }
}

impl std::error::Error for Error {}

fn check_taps(taps: &[i128]) -> Result<(), Error> {
    if !(2..=MAX_ORDER + 1).contains(&taps.len()) || taps.last() != Some(&1) {
        return Err(Error::InvalidTaps);
    }
    Ok(())
}

fn add_product(acc: i128, a: i128, b: i128) -> Result<i128, Error> {
    a.checked_mul(b)
        .and_then(|term| acc.checked_add(term))
        .ok_or(Error::Overflow)
}

/// Apply monic taps to every complete window, from oldest to newest.
/// With order `r`, the result contains `samples.len() - r` terms.
pub fn filter(samples: &[i128], taps: &[i128]) -> Result<Vec<i128>, Error> {
    check_taps(taps)?;
    if !(taps.len()..=MAX_SAMPLES).contains(&samples.len()) {
        return Err(Error::InvalidSamples);
    }
    samples
        .windows(taps.len())
        .map(|window| {
            window
                .iter()
                .zip(taps)
                .try_fold(0, |sum, (&a, &b)| add_product(sum, a, b))
        })
        .collect()
}

/// Compose filters by polynomial multiplication in ascending powers.
/// A product of monic laws is already monic. No normalization is required.
pub fn convolve(left: &[i128], right: &[i128]) -> Result<Vec<i128>, Error> {
    check_taps(left)?;
    check_taps(right)?;
    let order = left.len() + right.len() - 2;
    if order > MAX_ORDER {
        return Err(Error::OrderLimit);
    }
    let mut result = vec![0; order + 1];
    for (i, &a) in left.iter().enumerate() {
        for (j, &b) in right.iter().enumerate() {
            result[i + j] = add_product(result[i + j], a, b)?;
        }
    }
    Ok(result)
}

/// Return the strictly increasing powers with nonzero coefficients, including
/// the leading power. Refit coefficients on the target before using that law.
pub fn support(taps: &[i128]) -> Result<Vec<usize>, Error> {
    check_taps(taps)?;
    Ok(taps
        .iter()
        .enumerate()
        .filter_map(|(i, &c)| (c != 0).then_some(i))
        .collect())
}
