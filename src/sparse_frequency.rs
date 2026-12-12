//! Canonical sparse prime exponent keys for exact multiplicative frequencies.

use core::{cmp::Ordering, fmt};

/// One base and nonzero signed exponent in a sparse frequency.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PrimeExponent {
    pub prime: u64,
    pub exponent: i64,
}

/// An exact product of distinct primes raised to signed powers. The empty
/// key denotes one. Equality compares canonical prime factorizations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SparseFrequency<'a> {
    terms: &'a [PrimeExponent],
}

impl<'a> SparseFrequency<'a> {
    /// Terms in ascending prime order, with absent zero exponents.
    pub const fn terms(self) -> &'a [PrimeExponent] {
        self.terms
    }
}

/// Invalid frequency evidence or exhausted checked resources.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FrequencyError {
    TermLimit { required: usize, maximum: usize },
    ZeroExponent { index: usize },
    UnorderedPrime { index: usize },
    NonPrime { index: usize },
    TrialBudget,
    ComparisonBudget,
    InsufficientWorkspace { required: usize, available: usize },
    ExponentOverflow { prime: u64 },
    SizeOverflow,
}

impl fmt::Display for FrequencyError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::TermLimit { required, maximum } => {
                write!(out, "frequency needs {required} terms, limit is {maximum}")
            }
            Self::ZeroExponent { index } => {
                write!(out, "zero exponent at frequency position {index}")
            }
            Self::UnorderedPrime { index } => write!(
                out,
                "prime bases are not strictly ascending at position {index}"
            ),
            Self::NonPrime { index } => write!(out, "invalid prime at frequency position {index}"),
            Self::TrialBudget => out.write_str("prime validation trial budget exhausted"),
            Self::ComparisonBudget => out.write_str("frequency comparison budget exhausted"),
            Self::InsufficientWorkspace {
                required,
                available,
            } => write!(
                out,
                "frequency output needs {required} entries, got {available}"
            ),
            Self::ExponentOverflow { prime } => write!(out, "exponent overflow for prime {prime}"),
            Self::SizeOverflow => out.write_str("frequency size overflow"),
        }
    }
}

impl core::error::Error for FrequencyError {}

fn prime(base: u64, remaining_trials: &mut usize) -> Result<bool, FrequencyError> {
    if base == 2 {
        return Ok(true);
    }
    if base < 2 || base % 2 == 0 {
        return Ok(false);
    }
    let mut divisor = 3;
    while divisor <= base / divisor {
        *remaining_trials = remaining_trials
            .checked_sub(1)
            .ok_or(FrequencyError::TrialBudget)?;
        if base % divisor == 0 {
            return Ok(false);
        }
        divisor += 2;
    }
    Ok(true)
}

/// Validate canonical exponents and prove primality by exact trial division.
/// Each attempted odd divisor consumes one unit of the caller's remaining
/// budget. Budget exhaustion makes no claim about the supplied base.
pub fn check_sparse_frequency<'a>(
    terms: &'a [PrimeExponent],
    max_terms: usize,
    remaining_trials: &mut usize,
) -> Result<SparseFrequency<'a>, FrequencyError> {
    if terms.len() > max_terms {
        return Err(FrequencyError::TermLimit {
            required: terms.len(),
            maximum: max_terms,
        });
    }
    for (index, &term) in terms.iter().enumerate() {
        if term.exponent == 0 {
            return Err(FrequencyError::ZeroExponent { index });
        }
        if index != 0 && terms[index - 1].prime >= term.prime {
            return Err(FrequencyError::UnorderedPrime { index });
        }
        if !prime(term.prime, remaining_trials)? {
            return Err(FrequencyError::NonPrime { index });
        }
    }
    Ok(SparseFrequency { terms })
}

fn merge_terms(
    mut a: &[PrimeExponent],
    mut b: &[PrimeExponent],
    mut emit: impl FnMut(PrimeExponent),
) -> Result<(), FrequencyError> {
    while let (Some((&left, after_left)), Some((&right, after_right))) =
        (a.split_first(), b.split_first())
    {
        match left.prime.cmp(&right.prime) {
            Ordering::Less => {
                emit(left);
                a = after_left;
            }
            Ordering::Greater => {
                emit(right);
                b = after_right;
            }
            Ordering::Equal => {
                let exponent = left
                    .exponent
                    .checked_add(right.exponent)
                    .ok_or(FrequencyError::ExponentOverflow { prime: left.prime })?;
                if exponent != 0 {
                    emit(PrimeExponent {
                        prime: left.prime,
                        exponent,
                    });
                }
                a = after_left;
                b = after_right;
            }
        }
    }
    for &term in a.iter().chain(b) {
        emit(term);
    }
    Ok(())
}

/// Multiply two verified frequency keys and write their canonical product.
/// The result borrows just the written prefix. Limits and all exponent sums
/// are checked before the caller's output is written.
pub fn multiply_frequencies_into<'a>(
    a: SparseFrequency<'_>,
    b: SparseFrequency<'_>,
    max_terms: usize,
    output: &'a mut [PrimeExponent],
) -> Result<SparseFrequency<'a>, FrequencyError> {
    a.terms
        .len()
        .checked_add(b.terms.len())
        .ok_or(FrequencyError::SizeOverflow)?;
    let mut required = 0;
    merge_terms(a.terms, b.terms, |_| required += 1)?;
    if required > max_terms {
        return Err(FrequencyError::TermLimit {
            required,
            maximum: max_terms,
        });
    }
    if required > output.len() {
        return Err(FrequencyError::InsufficientWorkspace {
            required,
            available: output.len(),
        });
    }
    let mut index = 0;
    merge_terms(a.terms, b.terms, |term| {
        output[index] = term;
        index += 1;
    })?;
    Ok(SparseFrequency {
        terms: &output[..required],
    })
}

/// Find the first duplicate pair in ascending second-index order. Pair
/// comparisons operate on exact keys and use the caller's logical pair
/// budget. Bounded-size tables can sort indices to skip physical scans.
/// An exhausted check makes no assertion of distinctness.
pub fn find_duplicate_frequency(
    frequencies: &[SparseFrequency<'_>],
    max_comparisons: usize,
) -> Result<Option<(usize, usize)>, FrequencyError> {
    let n = frequencies.len();
    if (64..=256).contains(&n) && max_comparisons >= n * (n.ilog2() as usize) {
        return find_duplicate_frequency_indexed(frequencies, max_comparisons);
    }
    find_duplicate_frequency_direct(frequencies, max_comparisons)
}

fn find_duplicate_frequency_direct(
    frequencies: &[SparseFrequency<'_>],
    max_comparisons: usize,
) -> Result<Option<(usize, usize)>, FrequencyError> {
    let mut remaining = max_comparisons;
    for (second, frequency) in frequencies.iter().enumerate() {
        for (first, earlier) in frequencies[..second].iter().enumerate() {
            remaining = remaining
                .checked_sub(1)
                .ok_or(FrequencyError::ComparisonBudget)?;
            if frequency == earlier {
                return Ok(Some((first, second)));
            }
        }
    }
    Ok(None)
}

#[inline(never)]
fn find_duplicate_frequency_indexed(
    frequencies: &[SparseFrequency<'_>],
    max_comparisons: usize,
) -> Result<Option<(usize, usize)>, FrequencyError> {
    let n = frequencies.len();
    if let Some(pair) = find_duplicate_frequency_direct(&frequencies[..16], max_comparisons)? {
        return Ok(Some(pair));
    }
    let mut workspace = [0; 256];
    let indices = &mut workspace[..n];
    for (index, slot) in indices.iter_mut().enumerate() {
        *slot = index;
    }
    indices.sort_unstable_by(|&left, &right| {
        let key = |i: usize| {
            frequencies[i]
                .terms
                .iter()
                .map(|term| (term.prime, term.exponent))
        };
        key(left).cmp(key(right)).then_with(|| left.cmp(&right))
    });
    let first = indices
        .windows(2)
        .filter_map(|pair| {
            (frequencies[pair[0]] == frequencies[pair[1]]).then_some((pair[1], pair[0]))
        })
        .min();
    let pairs_before = |second: usize| (second as u128) * (second.saturating_sub(1) as u128) / 2;
    let needed = first.map_or_else(
        || pairs_before(n),
        |(second, first)| pairs_before(second) + (first as u128) + 1,
    );
    if needed > max_comparisons as u128 {
        return Err(FrequencyError::ComparisonBudget);
    }
    Ok(first.map(|(second, first)| (first, second)))
}
