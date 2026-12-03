use crate::{Interval, Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;
const ONE: Rational128 = Rational128::ONE;

/// Bound the integral of a real, integrable function over an exact partition.
///
/// The callback must enclose the entire function range on each closed cell.
/// The returned enclosure is conditional on that premise and integrability.
/// A singleton partition represents an integral over a point.
pub fn integrate_range(
    knots: &[Rational128],
    mut enclose: impl FnMut(Interval) -> Result<Interval, WideError>,
) -> Result<Interval, WideError> {
    if knots.is_empty() || knots.windows(2).any(|cell| cell[0] >= cell[1]) {
        return Err(WideError::InvalidDomain);
    }
    let mut total = Interval::point(ZERO);
    for cell in knots.windows(2) {
        let width = cell[1].checked_sub(cell[0])?;
        let range = enclose(Interval::new(cell[0], cell[1])?)?;
        total = total.checked_add(range.checked_scale(width)?)?;
    }
    Ok(total)
}

/// Exact mass of `u^degree exp(-a u) / degree!` over the nonnegative ray.
pub fn factorial_kernel_mass(a: Rational128, degree: u16) -> Result<Rational128, WideError> {
    if a <= ZERO {
        return Err(WideError::InvalidDomain);
    }
    let mut base = ONE.checked_div(a)?;
    let mut exponent = u32::from(degree) + 1;
    let mut mass = ONE;
    while exponent > 0 {
        if exponent % 2 == 1 {
            mass = mass.checked_mul(base)?;
        }
        exponent /= 2;
        if exponent > 0 {
            base = base.checked_mul(base)?;
        }
    }
    Ok(mass)
}

/// Enclose the integral of the normalized factorial kernel over `[start, ∞)`.
///
/// Integration by parts gives `a^(-degree-1) exp(-a start)` times the sum
/// of `(a start)^j / j!` up to `degree`. Only the exponential is enclosed.
pub fn factorial_kernel_tail(
    a: Rational128,
    degree: u16,
    start: Rational128,
    terms: u16,
) -> Result<Interval, WideError> {
    if start < ZERO {
        return Err(WideError::InvalidDomain);
    }
    let mass = factorial_kernel_mass(a, degree)?;
    if start == ZERO {
        return Ok(Interval::point(mass));
    }
    let scaled = a.checked_mul(start)?;
    let mut term = ONE;
    let mut sum = ONE;
    for index in 1..=degree {
        term = term
            .checked_mul(scaled)?
            .checked_div(Rational128::from_i128(i128::from(index)))?;
        sum = sum.checked_add(term)?;
    }
    let exponential = Interval::point(scaled.checked_neg()?).exp(terms)?;
    let bound = exponential.checked_scale(mass.checked_mul(sum)?)?;
    Interval::new(bound.lower.max(ZERO), bound.upper.min(mass))
}

/// Enclose the integral of the normalized factorial kernel on a finite window.
pub fn factorial_kernel_window(
    a: Rational128,
    degree: u16,
    window: Interval,
    terms: u16,
) -> Result<Interval, WideError> {
    if a <= ZERO || window.lower < ZERO {
        return Err(WideError::InvalidDomain);
    }
    if window.lower == window.upper {
        return Ok(Interval::point(ZERO));
    }
    let first = factorial_kernel_tail(a, degree, window.lower, terms)?;
    let last = factorial_kernel_tail(a, degree, window.upper, terms)?;
    let difference = first.checked_sub(last)?;
    Interval::new(difference.lower.max(ZERO), difference.upper)
}

/// Exact reference values obtained from a source admission record.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SourceBinding {
    /// Digest of the source and pinned version.
    pub source_digest: [u8; 32],
    /// Digest of the declaration, coordinate and support conventions.
    pub convention_digest: [u8; 32],
    /// Digest of the independently authenticated evidence manifest.
    pub evidence_digest: [u8; 32],
}

/// Supplied range enclosures, correction terms and tails for one pinned source.
#[derive(Clone, Copy, Debug)]
pub struct IntegralEvidence<'a> {
    pub binding: SourceBinding,
    pub window: Interval,
    pub knots: &'a [Rational128],
    pub ranges: &'a [Interval],
    pub corrections: Interval,
    pub left_tail: Interval,
    pub right_tail: Interval,
}

/// Arithmetic enclosure conditional on the supplied source evidence.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BoundIntegralEnclosure {
    binding: SourceBinding,
    window: Interval,
    range: Interval,
}

impl BoundIntegralEnclosure {
    pub const fn binding(self) -> SourceBinding {
        self.binding
    }

    pub const fn window(self) -> Interval {
        self.window
    }

    pub const fn range(self) -> Interval {
        self.range
    }
}

/// Match an expected source binding and replay the integral budget arithmetic.
///
/// Source authentication, convention completeness and validation of cell
/// ranges, corrections and tails are premises of the caller. Authenticate the
/// actual evidence bytes against the admission record before calling. The
/// function checks exact identifiers and partition coverage and sums all
/// supplied terms. A mismatched binding returns `Ok(None)`.
pub fn bind_integral(
    expected: SourceBinding,
    evidence: IntegralEvidence<'_>,
) -> Result<Option<BoundIntegralEnclosure>, WideError> {
    if evidence.binding != expected {
        return Ok(None);
    }
    if evidence.knots.first() != Some(&evidence.window.lower)
        || evidence.knots.last() != Some(&evidence.window.upper)
        || evidence.knots.len().checked_sub(1) != Some(evidence.ranges.len())
    {
        return Err(WideError::InvalidDomain);
    }
    let mut ranges = evidence.ranges.iter().copied();
    let range = integrate_range(evidence.knots, |_| {
        ranges.next().ok_or(WideError::DimensionMismatch)
    })?
    .checked_add(evidence.corrections)?
    .checked_add(evidence.left_tail)?
    .checked_add(evidence.right_tail)?;
    Ok(Some(BoundIntegralEnclosure {
        binding: expected,
        window: evidence.window,
        range,
    }))
}
