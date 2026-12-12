//! Bounded exact linear combinations of logarithms of verified primes.

use core::fmt;

use crate::wide::{Rational128, WideError};

/// Caller limits for a symbolic logarithm operation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PrimeLogLimits {
    /// Largest permitted positive integer index or prime key.
    pub max_index: usize,
    /// Maximum number of nonzero terms per returned linear form.
    pub max_terms: usize,
    /// Maximum number of charged index, key, divisor, event, or update visits.
    pub max_steps: usize,
}

/// Checked symbolic-log resource and arithmetic failures.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PrimeLogError {
    /// Integer index exceeds the caller limit.
    IndexLimit,
    /// Nonzero result length exceeds the caller limit.
    TermLimit,
    /// Charged visits exceed the caller limit.
    WorkLimit,
    /// Invalid input, short workspace, or unrepresentable rational arithmetic.
    Arithmetic(WideError),
}

impl fmt::Display for PrimeLogError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::IndexLimit => out.write_str("prime-log index limit exceeded"),
            Self::TermLimit => out.write_str("prime-log term limit exceeded"),
            Self::WorkLimit => out.write_str("prime-log work limit exceeded"),
            Self::Arithmetic(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for PrimeLogError {}

impl From<WideError> for PrimeLogError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// A coefficient on one symbolic prime logarithm.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PrimeLogTerm {
    /// This term's prime key.
    pub prime: usize,
    /// The signed exact coefficient of the logarithm.
    pub coefficient: Rational128,
}

impl PrimeLogTerm {
    /// Initial storage value for caller workspaces.
    pub const EMPTY_SLOT: Self = Self {
        prime: 0,
        coefficient: Rational128::ZERO,
    };
}

/// Canonical sparse real linear combination of prime logarithms.
///
/// The immutable terms have verified, strictly increasing prime keys
/// and nonzero reduced rational coefficients. Equality compares those
/// canonical forms. Operations are addition and rational scalar action.
///
/// ```compile_fail
/// use riemann_encabulator::prime_log::PrimeLog;
/// fn product(a: PrimeLog<'_>, b: PrimeLog<'_>) {
///     let _ = a * b;
/// }
/// ```
///
/// ```compile_fail
/// use riemann_encabulator::prime_log::PrimeLog;
/// fn compare(a: PrimeLog<'_>, b: PrimeLog<'_>) {
///     let _ = a < b;
/// }
/// ```
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PrimeLog<'a> {
    pub(crate) terms: &'a [PrimeLogTerm],
}

impl<'a> PrimeLog<'a> {
    /// Check canonical order, primality, nonzero coefficients and caller limits.
    pub fn new(terms: &'a [PrimeLogTerm], limits: PrimeLogLimits) -> Result<Self, PrimeLogError> {
        if terms.len() > limits.max_terms {
            return Err(PrimeLogError::TermLimit);
        }
        let mut budget = WorkBudget::new(limits.max_steps);
        let mut previous = 1;
        for term in terms {
            budget.visit()?;
            check_index(term.prime, limits)?;
            if term.prime <= previous
                || term.coefficient == Rational128::ZERO
                || !is_prime(term.prime, &mut budget)?
            {
                return Err(WideError::InvalidDomain.into());
            }
            previous = term.prime;
        }
        Ok(Self { terms })
    }

    /// Return the immutable canonical terms in increasing prime order.
    pub const fn terms(&self) -> &'a [PrimeLogTerm] {
        self.terms
    }

    /// Merge two verified forms, coalescing equal keys and removing zero terms.
    ///
    /// Discard output after an error. Work is linear in both input lengths.
    pub fn add_into<'out>(
        &self,
        other: PrimeLog<'_>,
        limits: PrimeLogLimits,
        out: &'out mut [PrimeLogTerm],
    ) -> Result<PrimeLog<'out>, PrimeLogError> {
        let mut left = self.terms.iter().peekable();
        let mut right = other.terms.iter().peekable();
        let mut budget = WorkBudget::new(limits.max_steps);
        let mut count = 0;
        loop {
            let term = match (left.peek(), right.peek()) {
                (Some(a), Some(b)) if a.prime == b.prime => {
                    let a = left.next().ok_or(WideError::InvalidDomain)?;
                    let b = right.next().ok_or(WideError::InvalidDomain)?;
                    PrimeLogTerm {
                        prime: a.prime,
                        coefficient: a.coefficient.checked_add(b.coefficient)?,
                    }
                }
                (Some(a), Some(b)) if a.prime < b.prime => {
                    *left.next().ok_or(WideError::InvalidDomain)?
                }
                (Some(_), Some(_)) | (None, Some(_)) => {
                    *right.next().ok_or(WideError::InvalidDomain)?
                }
                (Some(_), None) => *left.next().ok_or(WideError::InvalidDomain)?,
                (None, None) => break,
            };
            budget.visit()?;
            check_index(term.prime, limits)?;
            push_term(out, &mut count, term, limits)?;
        }
        Ok(PrimeLog {
            terms: &out[..count],
        })
    }

    /// Multiply every coefficient by an exact rational scalar.
    ///
    /// Discard output after an error. A zero scalar returns the empty form.
    pub fn scale_into<'out>(
        &self,
        scale: Rational128,
        limits: PrimeLogLimits,
        out: &'out mut [PrimeLogTerm],
    ) -> Result<PrimeLog<'out>, PrimeLogError> {
        let mut budget = WorkBudget::new(limits.max_steps);
        let mut count = 0;
        if scale != Rational128::ZERO {
            for term in self.terms {
                budget.visit()?;
                check_index(term.prime, limits)?;
                push_term(
                    out,
                    &mut count,
                    PrimeLogTerm {
                        prime: term.prime,
                        coefficient: term.coefficient.checked_mul(scale)?,
                    },
                    limits,
                )?;
            }
        }
        Ok(PrimeLog {
            terms: &out[..count],
        })
    }
}

/// Factor a positive integer and construct its fresh symbolic logarithm.
///
/// Factorization uses checked quotient bounds and charges trial divisions
/// and factor removals to the caller work cap. Discard output after an error.
pub fn symbolic_log(
    index: usize,
    limits: PrimeLogLimits,
    out: &mut [PrimeLogTerm],
) -> Result<PrimeLog<'_>, PrimeLogError> {
    let mut budget = WorkBudget::new(limits.max_steps);
    check_index(index, limits)?;
    let mut count = 0;
    visit_factors(index, &mut budget, |prime, exponent| {
        push_term(
            out,
            &mut count,
            PrimeLogTerm {
                prime,
                coefficient: integer(exponent)?,
            },
            limits,
        )
    })?;
    Ok(PrimeLog {
        terms: &out[..count],
    })
}

/// Construct the exact symbolic von Mangoldt value at a positive integer.
///
/// A prime power contributes its base prime key with coefficient one.
/// One and integers with several distinct prime factors give an empty form.
pub fn symbolic_mangoldt(
    index: usize,
    limits: PrimeLogLimits,
    out: &mut [PrimeLogTerm],
) -> Result<PrimeLog<'_>, PrimeLogError> {
    let mut budget = WorkBudget::new(limits.max_steps);
    check_index(index, limits)?;
    let mut factors = 0;
    let mut prime = 0;
    visit_factors(index, &mut budget, |p, _| {
        factors += 1;
        prime = p;
        Ok(())
    })?;
    let mut count = 0;
    if factors == 1 {
        push_term(
            out,
            &mut count,
            PrimeLogTerm {
                prime,
                coefficient: Rational128::ONE,
            },
            limits,
        )?;
    }
    Ok(PrimeLog {
        terms: &out[..count],
    })
}

/// One verified complete increasing prime list through a finite horizon.
#[derive(Clone, Copy, Debug)]
pub struct PrimeTable<'a> {
    pub(crate) horizon: usize,
    pub(crate) primes: &'a [usize],
}

impl<'a> PrimeTable<'a> {
    /// Return the verified prime keys through the horizon.
    pub const fn primes(&self) -> &'a [usize] {
        self.primes
    }

    /// Return the inclusive integer horizon.
    pub const fn horizon(&self) -> usize {
        self.horizon
    }

    /// Factor an index with the reusable verified prime list. The table
    /// must cover the integer square root of the index. Trial divisions
    /// and factor removals consume the caller's work limit. Discard output
    /// after a late failure. Use [`symbolic_log`] for indices beyond the
    /// table's coverage.
    pub fn logarithm_into<'out>(
        &self,
        index: usize,
        limits: PrimeLogLimits,
        out: &'out mut [PrimeLogTerm],
    ) -> Result<PrimeLog<'out>, PrimeLogError> {
        check_index(index, limits)?;
        if index.isqrt() > self.horizon {
            return Err(PrimeLogError::IndexLimit);
        }
        let mut remaining = index;
        let mut count = 0;
        let mut budget = WorkBudget::new(limits.max_steps);
        for &prime in self.primes {
            if prime > remaining / prime {
                break;
            }
            budget.visit()?;
            if remaining % prime != 0 {
                continue;
            }
            let mut exponent = 0;
            while remaining % prime == 0 {
                budget.visit()?;
                remaining /= prime;
                exponent += 1;
            }
            push_term(
                out,
                &mut count,
                PrimeLogTerm {
                    prime,
                    coefficient: integer(exponent)?,
                },
                limits,
            )?;
        }
        if remaining > 1 {
            budget.visit()?;
            push_term(
                out,
                &mut count,
                PrimeLogTerm {
                    prime: remaining,
                    coefficient: Rational128::ONE,
                },
                limits,
            )?;
        }
        Ok(PrimeLog {
            terms: &out[..count],
        })
    }
}

/// Sieve all genuine primes through the length of the caller mark workspace.
///
/// One step is charged per index scan and per composite marking. The output
/// has one slot per prime and is subject to the term cap. Discard both
/// buffers after a late failure. A zero horizon is valid.
pub fn prime_table_into<'a>(
    marks: &mut [bool],
    out: &'a mut [usize],
    limits: PrimeLogLimits,
) -> Result<PrimeTable<'a>, PrimeLogError> {
    let horizon = marks.len();
    if horizon > limits.max_index {
        return Err(PrimeLogError::IndexLimit);
    }
    let mut budget = WorkBudget::new(limits.max_steps);
    budget.charge(horizon.saturating_sub(1))?;
    marks.fill(false);
    let mut count = 0;
    for prime in 2..=horizon {
        if marks[prime - 1] {
            continue;
        }
        if count == limits.max_terms {
            return Err(PrimeLogError::TermLimit);
        }
        *out.get_mut(count).ok_or(WideError::DimensionMismatch)? = prime;
        count += 1;
        if prime <= horizon / prime {
            for n in (prime * prime..=horizon).step_by(prime) {
                budget.visit()?;
                marks[n - 1] = true;
            }
        }
    }
    Ok(PrimeTable {
        horizon,
        primes: &out[..count],
    })
}

/// Compute the uncentered finite symbolic ramp at a nonnegative rational point.
///
/// The table must cover the integer part of the point. The inclusive event
/// at a prime power equal to the point contributes an exact zero. Work is
/// charged per prime visit and prime-power event. Discard output after failure.
pub fn symbolic_ramp<'out>(
    point: Rational128,
    primes: PrimeTable<'_>,
    limits: PrimeLogLimits,
    out: &'out mut [PrimeLogTerm],
) -> Result<PrimeLog<'out>, PrimeLogError> {
    let end = ramp_end(point, primes, limits)?;
    let mut budget = WorkBudget::new(limits.max_steps);
    let mut count = 0;
    for &prime in primes.primes.iter().take_while(|&&p| p <= end) {
        budget.visit()?;
        let prefix = extend_prefix(PrimeRampPrefix::EMPTY, prime, end, &mut budget)?;
        push_term(out, &mut count, ramp_term(point, prime, prefix)?, limits)?;
    }
    Ok(PrimeLog {
        terms: &out[..count],
    })
}

/// Caller storage for one prime in an ordered ramp stream.
#[derive(Clone, Copy, Debug)]
pub struct PrimeRampPrefix {
    reciprocal_sum: Rational128,
    count: usize,
    last_power: usize,
}

impl PrimeRampPrefix {
    /// Zero ramp state before a prime has any events.
    pub const EMPTY: Self = Self {
        reciprocal_sum: Rational128::ZERO,
        count: 0,
        last_power: 1,
    };
}

/// Exact per-prime ramp state for nondecreasing queries.
pub struct PrimeRampStream<'a> {
    primes: PrimeTable<'a>,
    prefix: &'a mut [PrimeRampPrefix],
    last: Rational128,
}

impl<'a> PrimeRampStream<'a> {
    /// Initialize one state slot for every verified prime.
    pub fn new(
        primes: PrimeTable<'a>,
        prefix: &'a mut [PrimeRampPrefix],
    ) -> Result<Self, PrimeLogError> {
        if prefix.len() != primes.primes.len() {
            return Err(WideError::DimensionMismatch.into());
        }
        prefix.fill(PrimeRampPrefix::EMPTY);
        Ok(Self {
            primes,
            prefix,
            last: Rational128::ZERO,
        })
    }

    /// Advance to a nondecreasing point and materialize its canonical output.
    ///
    /// One staging slot per prime ensures failure leaves the stream unchanged.
    /// Discard staged state and output after an error. Each visited prime,
    /// new event, and actual nonzero output is subject to the specified caps.
    pub fn query<'out>(
        &mut self,
        point: Rational128,
        limits: PrimeLogLimits,
        staged: &mut [PrimeRampPrefix],
        out: &'out mut [PrimeLogTerm],
    ) -> Result<PrimeLog<'out>, PrimeLogError> {
        if point < self.last {
            return Err(WideError::InvalidDomain.into());
        }
        if staged.len() != self.prefix.len() {
            return Err(WideError::DimensionMismatch.into());
        }
        let end = ramp_end(point, self.primes, limits)?;
        let mut budget = WorkBudget::new(limits.max_steps);
        let mut count = 0;
        let mut visited = 0;
        for (i, &prime) in self
            .primes
            .primes
            .iter()
            .take_while(|&&p| p <= end)
            .enumerate()
        {
            budget.visit()?;
            let prefix = extend_prefix(self.prefix[i], prime, end, &mut budget)?;
            staged[i] = prefix;
            visited += 1;
            push_term(out, &mut count, ramp_term(point, prime, prefix)?, limits)?;
        }
        self.prefix[..visited].copy_from_slice(&staged[..visited]);
        self.last = point;
        Ok(PrimeLog {
            terms: &out[..count],
        })
    }
}

/// Conditional character-weighted prime power term for supplied eligibility.
///
/// With an unknown eligibility premise, return `Ok(None)`. A supplied
/// exclusion returns the empty form. Eligible terms have coefficient
/// `1 - character^exponent` for character values -1, 0, and 1.
/// Character zero denotes a supplied ramified term. The supplied
/// character and progression premises remain conditional.
pub fn conditional_twist_weight(
    prime: usize,
    exponent: usize,
    character: i8,
    eligible: Option<bool>,
    limits: PrimeLogLimits,
    out: &mut [PrimeLogTerm],
) -> Result<Option<PrimeLog<'_>>, PrimeLogError> {
    check_index(prime, limits)?;
    let mut budget = WorkBudget::new(limits.max_steps);
    if exponent == 0 || !matches!(character, -1..=1) || !is_prime(prime, &mut budget)? {
        return Err(WideError::InvalidDomain.into());
    }
    let mut power = 1;
    for _ in 0..exponent {
        budget.visit()?;
        if power > limits.max_index / prime {
            return Err(PrimeLogError::IndexLimit);
        }
        power *= prime;
    }
    let Some(eligible) = eligible else {
        return Ok(None);
    };
    let multiplier = match (eligible, character, exponent % 2) {
        (true, 0, _) => 1,
        (true, -1, 1) => 2,
        _ => 0,
    };
    let mut count = 0;
    push_term(
        out,
        &mut count,
        PrimeLogTerm {
            prime,
            coefficient: Rational128::from_i128(multiplier),
        },
        limits,
    )?;
    Ok(Some(PrimeLog {
        terms: &out[..count],
    }))
}

pub(crate) struct WorkBudget(usize);

impl WorkBudget {
    pub(crate) fn new(steps: usize) -> Self {
        Self(steps)
    }

    pub(crate) fn visit(&mut self) -> Result<(), PrimeLogError> {
        self.charge(1)
    }

    pub(crate) fn charge(&mut self, steps: usize) -> Result<(), PrimeLogError> {
        self.0 = self.0.checked_sub(steps).ok_or(PrimeLogError::WorkLimit)?;
        Ok(())
    }
}

pub(crate) fn check_index(index: usize, limits: PrimeLogLimits) -> Result<(), PrimeLogError> {
    if index == 0 {
        return Err(WideError::InvalidDomain.into());
    }
    if index > limits.max_index {
        return Err(PrimeLogError::IndexLimit);
    }
    Ok(())
}

fn integer(value: usize) -> Result<Rational128, WideError> {
    Ok(Rational128::from_i128(
        i128::try_from(value).map_err(|_| WideError::Overflow)?,
    ))
}

fn is_prime(index: usize, budget: &mut WorkBudget) -> Result<bool, PrimeLogError> {
    if index < 2 {
        return Ok(false);
    }
    let mut divisor = 2;
    while divisor <= index / divisor {
        budget.visit()?;
        if index % divisor == 0 {
            return Ok(false);
        }
        divisor += 1;
    }
    Ok(true)
}

fn visit_factors(
    mut index: usize,
    budget: &mut WorkBudget,
    mut emit: impl FnMut(usize, usize) -> Result<(), PrimeLogError>,
) -> Result<(), PrimeLogError> {
    let mut divisor = 2;
    while divisor <= index / divisor {
        budget.visit()?;
        let mut exponent = 0;
        while index % divisor == 0 {
            budget.visit()?;
            index /= divisor;
            exponent += 1;
        }
        if exponent != 0 {
            emit(divisor, exponent)?;
        }
        divisor += 1;
    }
    if index > 1 {
        budget.visit()?;
        emit(index, 1)?;
    }
    Ok(())
}

pub(crate) fn push_term(
    out: &mut [PrimeLogTerm],
    count: &mut usize,
    term: PrimeLogTerm,
    limits: PrimeLogLimits,
) -> Result<(), PrimeLogError> {
    if term.coefficient == Rational128::ZERO {
        return Ok(());
    }
    if *count == limits.max_terms {
        return Err(PrimeLogError::TermLimit);
    }
    *out.get_mut(*count).ok_or(WideError::DimensionMismatch)? = term;
    *count += 1;
    Ok(())
}

fn ramp_end(
    point: Rational128,
    primes: PrimeTable<'_>,
    limits: PrimeLogLimits,
) -> Result<usize, PrimeLogError> {
    if point < Rational128::ZERO {
        return Err(WideError::InvalidDomain.into());
    }
    let end = usize::try_from(point.numerator() / point.denominator())
        .map_err(|_| PrimeLogError::IndexLimit)?;
    if end > limits.max_index {
        return Err(PrimeLogError::IndexLimit);
    }
    if end > primes.horizon {
        return Err(WideError::DimensionMismatch.into());
    }
    Ok(end)
}

fn extend_prefix(
    mut prefix: PrimeRampPrefix,
    prime: usize,
    end: usize,
    budget: &mut WorkBudget,
) -> Result<PrimeRampPrefix, PrimeLogError> {
    let bound = end / prime;
    while prefix.last_power <= bound {
        budget.visit()?;
        prefix.last_power *= prime;
        prefix.count = prefix.count.checked_add(1).ok_or(WideError::Overflow)?;
        let reciprocal = Rational128::ONE.checked_div(integer(prefix.last_power)?)?;
        prefix.reciprocal_sum = prefix.reciprocal_sum.checked_add(reciprocal)?;
    }
    Ok(prefix)
}

fn ramp_term(
    point: Rational128,
    prime: usize,
    prefix: PrimeRampPrefix,
) -> Result<PrimeLogTerm, WideError> {
    Ok(PrimeLogTerm {
        prime,
        coefficient: point
            .checked_mul(prefix.reciprocal_sum)?
            .checked_sub(integer(prefix.count)?)?,
    })
}

#[test]
fn verified_prime_table_logarithms_match_trial_factorization() {
    let limits = PrimeLogLimits {
        max_index: 256,
        max_terms: 16,
        max_steps: 1_000,
    };
    let mut primes = [0; 16];
    let table = prime_table_into(&mut [false; 16], &mut primes, limits).unwrap();
    let entry = PrimeLogTerm {
        prime: 2,
        coefficient: Rational128::ZERO,
    };
    let mut direct = [entry; 16];
    let mut indexed = [entry; 16];
    for n in 1..=256 {
        let expected = symbolic_log(n, limits, &mut direct).unwrap();
        let actual = table.logarithm_into(n, limits, &mut indexed).unwrap();
        assert_eq!(actual.terms(), expected.terms());
    }
    assert!(matches!(
        table.logarithm_into(
            289,
            PrimeLogLimits {
                max_index: 300,
                ..limits
            },
            &mut indexed
        ),
        Err(PrimeLogError::IndexLimit)
    ));
}
