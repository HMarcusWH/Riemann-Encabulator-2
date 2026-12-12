//! Pole-cancelled floor cells and an exact one-sided Abel-tail bound.

use core::fmt;

use crate::wide::{common_denominator_gcd, Rational128, WideError};

/// One signed coefficient at a positive integer modulus.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PeriodicCoefficient {
    /// The positive divisor used by the floor term.
    pub modulus: usize,
    /// The exact signed coefficient of this floor term.
    pub coefficient: Rational128,
}

/// Errors while building a certified period or bounding its energy.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PeriodicError {
    /// The supplied period limit is below the required common multiple.
    PeriodLimit,
    /// The supplied prefix limit is below the requested finite prefix length.
    PrefixLimit,
    /// An exact arithmetic, domain, or dimension failure.
    Arithmetic(WideError),
}

impl fmt::Display for PeriodicError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::PeriodLimit => out.write_str("period limit exceeded"),
            Self::PrefixLimit => out.write_str("prefix limit exceeded"),
            Self::Arithmetic(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for PeriodicError {}

impl From<WideError> for PeriodicError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// A checked full period of signed floor cells beginning at residue class zero.
///
/// The immutable slice can only be obtained from exact pole cancellation and
/// evaluation of all residue classes by [`periodic_cells_into`].
#[derive(Clone, Copy, Debug)]
pub struct PeriodicCells<'a> {
    cells: &'a [Rational128],
}

impl<'a> PeriodicCells<'a> {
    /// Borrow the certified signed values for residue classes `0..period`.
    pub const fn cells(&self) -> &'a [Rational128] {
        self.cells
    }

    /// Evaluate the periodic cell at the given nonnegative integer index.
    ///
    /// Index zero supplies the residue class used at positive multiples
    /// of the period. The energy series itself begins at index one.
    pub fn cell(&self, index: usize) -> Rational128 {
        self.cells[index % self.cells.len()]
    }
}

/// Exact data for the weighted squared-cell energy and its Abel-tail bound.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AbelTailCertificate {
    /// Length of the checked common period.
    pub period: usize,
    /// First index of the infinite tail.
    pub tail_start: usize,
    /// Tail start reduced modulo the period.
    pub phase: usize,
    /// Mean of all squared cells in one period.
    pub mean_square: Rational128,
    /// Largest centered prefix of the rotated squared period, including zero.
    pub centered_prefix_upper: Rational128,
    /// Exact weighted energy from index one up to the tail start, exclusive.
    pub prefix_energy: Rational128,
    /// Upper bound for the tail starting at `tail_start`, inclusive.
    pub tail_upper: Rational128,
    /// Exact prefix energy plus the certified tail upper bound.
    pub total_upper: Rational128,
}

/// Check pole cancellation and return the least common multiple of the moduli.
///
/// Each modulus must be positive, and `sum coefficient/modulus` must be
/// exactly zero. The least common multiple includes every supplied
/// modulus. The empty family has period one. Every partial LCM is
/// checked for integer overflow and against `period_limit`.
/// Work is linear in the coefficient count, up to exact scalar costs.
pub fn periodic_cell_period(
    coefficients: &[PeriodicCoefficient],
    period_limit: usize,
) -> Result<usize, PeriodicError> {
    if period_limit == 0 {
        return Err(PeriodicError::PeriodLimit);
    }
    let mut period = 1;
    let mut pole = Rational128::ZERO;
    for term in coefficients {
        if term.modulus == 0 {
            return Err(WideError::InvalidDomain.into());
        }
        let modulus = integer(term.modulus)?;
        let gcd = common_denominator_gcd(integer(period)?.numerator(), modulus.numerator())?;
        let gcd = usize::try_from(gcd).map_err(|_| WideError::Overflow)?;
        period = (period / gcd)
            .checked_mul(term.modulus)
            .ok_or(WideError::Overflow)?;
        if period > period_limit {
            return Err(PeriodicError::PeriodLimit);
        }
        pole = pole.checked_add(term.coefficient.checked_div(modulus)?)?;
    }
    if pole != Rational128::ZERO {
        return Err(WideError::InvalidDomain.into());
    }
    Ok(period)
}

/// Fill one period with `c(n) = 1 - sum a(j)*floor(n/j)`, starting at zero.
///
/// Pole cancellation and the positive moduli imply periodicity with the
/// checked LCM. The output must have precisely that many entries.
/// Invalid moduli, capacity during preflight, an uncancelled pole, a
/// period limit failure, and a shape error leave the output untouched.
/// A subsequent arithmetic failure invalidates the output.
///
/// The floor uses nonnegative integer positions and positive divisors.
/// With `L` period cells and `M` terms, the event path visits each
/// positive multiple of a supplied modulus once before a length-`L`
/// prefix sum. When a common-scale bound cannot certify both arithmetic
/// orders, the direct path uses O(L(M + 1)) checked operations. Both paths
/// use constant space beyond the caller's output.
pub fn periodic_cells_into<'a>(
    coefficients: &[PeriodicCoefficient],
    period_limit: usize,
    out: &'a mut [Rational128],
) -> Result<PeriodicCells<'a>, PeriodicError> {
    if out.len() != periodic_cell_period(coefficients, period_limit)? {
        return Err(WideError::DimensionMismatch.into());
    }
    if safe_event_order(coefficients, out.len() - 1) {
        out.fill(Rational128::ZERO);
        for term in coefficients {
            if term.coefficient != Rational128::ZERO {
                for position in (term.modulus..out.len()).step_by(term.modulus) {
                    // Copy the first contribution, including after exact cancellation.
                    out[position] = if out[position] == Rational128::ZERO {
                        term.coefficient
                    } else {
                        out[position].checked_add(term.coefficient)?
                    };
                }
            }
        }
        let mut value = Rational128::ONE;
        for event in out.iter_mut() {
            if *event != Rational128::ZERO {
                value = value.checked_sub(*event)?;
            }
            *event = value;
        }
        return Ok(PeriodicCells { cells: out });
    }
    for (n, cell) in out.iter_mut().enumerate() {
        let mut value = Rational128::ONE;
        for term in coefficients {
            let floor = integer(n / term.modulus)?;
            value = value.checked_sub(term.coefficient.checked_mul(floor)?)?;
        }
        *cell = value;
    }
    Ok(PeriodicCells { cells: out })
}

fn safe_event_order(coefficients: &[PeriodicCoefficient], last: usize) -> bool {
    let scale = coefficients.iter().try_fold(1i128, |scale, term| {
        let denominator = term.coefficient.denominator();
        let common = common_denominator_gcd(scale, denominator).ok()?;
        (scale / common).checked_mul(denominator)
    });
    let Some(scale) = scale else {
        return false;
    };
    // Every intermediate denominator divides this common scale. Bounding
    // the sum of absolute scaled contributions, starting at scaled one,
    // covers rational addition in either replay order and multiplication
    // by each direct floor quotient before reduction.
    coefficients
        .iter()
        .try_fold(scale as u128, |bound, term| {
            let maximum = term
                .coefficient
                .numerator()
                .unsigned_abs()
                .checked_mul((scale / term.coefficient.denominator()) as u128)?
                .checked_mul((last / term.modulus) as u128)?;
            bound.checked_add(maximum)
        })
        .is_some_and(|bound| bound <= i128::MAX as u128)
}

/// Bound `sum_{n>=1} c(n)^2/[n(n+1)]` by exact finite Abel data.
///
/// For tail start `N >= 1`, the prefix ends at `N - 1` and uses at most
/// `prefix_limit` terms. Compute the period mean `mu` and the largest
/// centered prefix `B` of the full period rotated to `N` modulo its
/// length. Centered prefixes repeat because the centered period sums
/// to zero. Abel summation with decreasing telescoping weights then
/// bounds the infinite tail by `mu/N + B/[N(N+1)]`.
///
/// Work is O(period + N) checked operations with constant storage. A failed
/// check returns an error. This bounds the arithmetic cell series.
pub fn certify_abel_tail(
    period: PeriodicCells<'_>,
    tail_start: usize,
    prefix_limit: usize,
) -> Result<AbelTailCertificate, PeriodicError> {
    let prefix_len = tail_start.checked_sub(1).ok_or(WideError::InvalidDomain)?;
    if prefix_len > prefix_limit {
        return Err(PeriodicError::PrefixLimit);
    }
    let length = period.cells.len();
    let mut sum = Rational128::ZERO;
    for &cell in period.cells {
        sum = sum.checked_add(square(cell)?)?;
    }
    let mean_square = sum.checked_div(integer(length)?)?;

    let phase = tail_start % length;
    let mut centered = Rational128::ZERO;
    let mut centered_prefix_upper = Rational128::ZERO;
    for &cell in period.cells[phase..].iter().chain(&period.cells[..phase]) {
        centered = centered.checked_add(square(cell)?.checked_sub(mean_square)?)?;
        centered_prefix_upper = centered_prefix_upper.max(centered);
    }
    if centered != Rational128::ZERO {
        return Err(WideError::InvalidDomain.into());
    }

    let mut prefix_energy = Rational128::ZERO;
    for n in 1..tail_start {
        prefix_energy = prefix_energy.checked_add(weighted(square(period.cell(n))?, n)?)?;
    }
    let tail_upper = mean_square
        .checked_div(integer(tail_start)?)?
        .checked_add(weighted(centered_prefix_upper, tail_start)?)?;
    let total_upper = prefix_energy.checked_add(tail_upper)?;
    Ok(AbelTailCertificate {
        period: length,
        tail_start,
        phase,
        mean_square,
        centered_prefix_upper,
        prefix_energy,
        tail_upper,
        total_upper,
    })
}

fn integer(value: usize) -> Result<Rational128, WideError> {
    Ok(Rational128::from_i128(
        i128::try_from(value).map_err(|_| WideError::Overflow)?,
    ))
}

fn square(value: Rational128) -> Result<Rational128, WideError> {
    value.checked_mul(value)
}

fn weighted(value: Rational128, index: usize) -> Result<Rational128, WideError> {
    let index = integer(index)?;
    let next = index.checked_add(Rational128::ONE)?;
    value.checked_div(index)?.checked_div(next)
}

/// The exact right-continuous fractional part, including negative values.
pub fn frac(x: Rational128) -> Result<Rational128, WideError> {
    Rational128::new(x.numerator().rem_euclid(x.denominator()), x.denominator())
}

/// First three Bernoulli polynomials evaluated on the right-continuous
/// fractional coordinate. `b1` jumps at each integer.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Bernoulli {
    pub b1: Rational128,
    pub b2: Rational128,
    pub b3: Rational128,
}

/// Evaluate the periodic first, second, and third Bernoulli polynomials.
pub fn bernoulli(x: Rational128) -> Result<Bernoulli, WideError> {
    let u = frac(x)?;
    let half = Rational128::new(1, 2)?;
    let b1 = u.checked_sub(half)?;
    let seam = u.checked_mul(u.checked_sub(Rational128::ONE)?)?;
    let b2 = seam.checked_add(Rational128::new(1, 6)?)?;
    let b3 = seam.checked_mul(b1)?;
    Ok(Bernoulli { b1, b2, b3 })
}

/// Scaled floor and completion values in the exact rational convention.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ScaledFejer {
    pub integer: i128,
    pub fraction: Rational128,
    pub floor: Rational128,
    pub completion: Rational128,
}

/// Evaluate `u(1-u)` and `floor(x)(1-u)` for `x >= 1`.
/// At an integer the fraction is zero and the completion jumps to `x`.
/// Physical scaling by `x^(-3/2)` is a separate numerical operation.
pub fn scaled_fejer(x: Rational128) -> Result<ScaledFejer, WideError> {
    if x < Rational128::ONE {
        return Err(WideError::InvalidDomain);
    }
    let integer = x.numerator().div_euclid(x.denominator());
    let fraction = frac(x)?;
    let complement = Rational128::ONE.checked_sub(fraction)?;
    let floor = fraction.checked_mul(complement)?;
    let completion = Rational128::from_i128(integer).checked_mul(complement)?;
    Ok(ScaledFejer {
        integer,
        fraction,
        floor,
        completion,
    })
}
