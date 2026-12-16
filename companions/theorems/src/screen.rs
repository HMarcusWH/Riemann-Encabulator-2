//! Revalidate stored integer laws before searching a longer Hankel prefix.

use crate::{full_rank, matches_law, search, validate_samples, Error, MAX_ORDER};

/// Maximum number of input laws examined in one call.
pub const MAX_SAVED_LAWS: usize = 1024;

/// How a screened candidate was obtained.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Route {
    /// Zero-based index in the caller's iterator, including skipped entries.
    Stored(usize),
    /// Found by the initial bounded Hankel search.
    Bounded,
    /// Found by extending the search after a mathematical miss.
    Fallback,
}

/// A candidate on the supplied data. Use [`crate::verify_minimal`] for a model proof.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ScreenedLaw {
    /// Monic coefficients in ascending order.
    pub taps: Vec<i128>,
    /// Which stage supplied the fit.
    pub route: Route,
}

/// Try saved laws, then search through `bounded_order`, then through `max_order`.
///
/// A saved law must be monic, meet the order bound, have at least twice its
/// degree in samples, fit every window and have a full-rank leading Hankel
/// block. Malformed, stale and nonminimal entries are skipped. A zero prefix
/// has the same degree-zero result as [`crate::conjecture`]. Arithmetic or
/// resource failures propagate immediately. At most [`MAX_SAVED_LAWS`] laws
/// are screened. Order limits must satisfy `bounded_order <= max_order <= 64`.
///
/// Pass `memory.iter().map(|(_, taps)| taps)` to use the accumulation library.
/// Equal limits disable fallback. `Ok(None)` means the prefix did not yield a
/// uniquely identified fit within the limits. A fit alone cannot prove future terms.
///
/// ```
/// use riemann_encabulator_theorems::{screened_conjecture, Route};
/// let laws: &[&[i128]] = &[&[2, -3, 1], &[-2, 1]];
/// let result = screened_conjecture(&[1, 2, 4, 8], laws.iter().copied(), 1, 2)
///     .unwrap().unwrap();
/// assert_eq!(result.route, Route::Stored(1));
/// ```
pub fn screened_conjecture<'a>(
    samples: &[i128],
    saved: impl IntoIterator<Item = &'a [i128]>,
    bounded_order: usize,
    max_order: usize,
) -> Result<Option<ScreenedLaw>, Error> {
    validate_samples(samples, max_order)?;
    if bounded_order > max_order {
        return Err(Error::InvalidShape);
    }
    let limit = max_order.min(samples.len() / 2);
    // Singularity is a property of the prefix and degree, independent of
    // taps. A matching multiple must not hide a shorter stored law.
    let mut singular = [false; MAX_ORDER + 1];
    for (index, taps) in saved.into_iter().enumerate() {
        if index == MAX_SAVED_LAWS {
            return Err(Error::LimitExceeded);
        }
        if taps.len() > limit + 1 || taps.last() != Some(&1) {
            continue;
        }
        let r = taps.len() - 1;
        if singular[r] || !matches_law(samples, taps)? {
            continue;
        }
        if r > 0 {
            let mut rows: Vec<_> = samples[..2 * r - 1]
                .windows(r)
                .map(<[i128]>::to_vec)
                .collect();
            if !full_rank(&mut rows, r)? {
                singular[r] = true;
                continue;
            }
        }
        return Ok(Some(ScreenedLaw {
            taps: taps.to_vec(),
            route: Route::Stored(index),
        }));
    }
    Ok(search(samples, limit, &singular)?.map(|taps| {
        let route = if taps.len() - 1 <= bounded_order {
            Route::Bounded
        } else {
            Route::Fallback
        };
        ScreenedLaw { taps, route }
    }))
}
