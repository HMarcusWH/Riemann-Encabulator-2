//! Bounded exact Laurent prefixes, affine differences and conditional error budgets.

use core::fmt;

use crate::wide::{Rational128, WideError};

/// Failure to compute a requested Laurent result.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LaurentError {
    /// A signed exponent or dimension cannot be represented.
    ExponentOverflow,
    /// The caller output cannot hold the requested coefficients.
    DimensionMismatch,
    /// The request includes an unknown coefficient.
    InsufficientPrecision,
    /// The prefix has no certified invertible leading coefficient.
    LeadingCoefficientUnknown,
    /// The exact zero series has no inverse.
    ZeroSeries,
    /// A positive radius, nonnegative budget or nonzero unit premise failed.
    InvalidDomain,
    /// Bounded rational arithmetic failed.
    Arithmetic(WideError),
}

impl fmt::Display for LaurentError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::ExponentOverflow => out.write_str("Laurent exponent or dimension overflow"),
            Self::DimensionMismatch => out.write_str("Laurent output length mismatch"),
            Self::InsufficientPrecision => {
                out.write_str("requested Laurent coefficient is unknown")
            }
            Self::LeadingCoefficientUnknown => {
                out.write_str("Laurent leading coefficient is unknown")
            }
            Self::ZeroSeries => out.write_str("the zero Laurent series is not invertible"),
            Self::InvalidDomain => out.write_str("invalid Laurent mathematical domain"),
            Self::Arithmetic(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for LaurentError {}

impl From<WideError> for LaurentError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// The first possible nonzero exponent of a Laurent input.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Valuation {
    /// Exact first nonzero coefficient at this exponent.
    Exact(i64),
    /// The available coefficients are zero. The first possible exponent is here.
    AtLeast(i64),
    /// Every coefficient of this exact finite series is zero.
    Zero,
}

/// A checked coefficient slice starting at a signed exponent.
///
/// Every coefficient below the stored lower exponent is zero. Above the
/// stored slice, coefficients are zero for an exact finite Laurent polynomial
/// and unknown for a truncated series.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Laurent<'a> {
    lower: i64,
    end: i64,
    exact: bool,
    coefficients: &'a [Rational128],
}

fn exponent(value: i128) -> Result<i64, LaurentError> {
    i64::try_from(value).map_err(|_| LaurentError::ExponentOverflow)
}

impl<'a> Laurent<'a> {
    fn from_slice(
        lower: i64,
        coefficients: &'a [Rational128],
        exact: bool,
    ) -> Result<Self, LaurentError> {
        let end = exponent(i128::from(lower) + coefficients.len() as i128)?;
        Ok(Self {
            lower,
            end,
            exact,
            coefficients,
        })
    }

    /// A finite Laurent polynomial with zero coefficients outside this slice.
    pub fn exact(lower: i64, coefficients: &'a [Rational128]) -> Result<Self, LaurentError> {
        Self::from_slice(lower, coefficients, true)
    }

    /// A Laurent prefix with unknown tail starting at `lower + coefficients.len()`.
    pub fn truncated(lower: i64, coefficients: &'a [Rational128]) -> Result<Self, LaurentError> {
        Self::from_slice(lower, coefficients, false)
    }

    /// Lower exponent of the explicitly stored slice.
    pub const fn lower(self) -> i64 {
        self.lower
    }

    /// Exclusive upper limit of known coefficients, or `None` for an exact polynomial.
    pub const fn known_below(self) -> Option<i64> {
        if self.exact {
            None
        } else {
            Some(self.end)
        }
    }

    /// The explicitly stored coefficient slice, in ascending exponent order.
    pub const fn coefficients(self) -> &'a [Rational128] {
        self.coefficients
    }

    /// Recover a known coefficient, including certified zeros outside the slice.
    pub fn coefficient(self, index: i64) -> Result<Rational128, LaurentError> {
        if !self.exact && index >= self.end {
            return Err(LaurentError::InsufficientPrecision);
        }
        Ok(self.stored_coefficient(index))
    }

    fn stored_coefficient(self, index: i64) -> Rational128 {
        if index < self.lower || index >= self.end {
            Rational128::ZERO
        } else {
            self.coefficients[(i128::from(index) - i128::from(self.lower)) as usize]
        }
    }

    /// Distinguish a known leader, an unknown all-zero prefix and exact zero.
    pub fn valuation(self) -> Valuation {
        if let Some(first) = self
            .coefficients
            .iter()
            .position(|&a| a != Rational128::ZERO)
        {
            Valuation::Exact((i128::from(self.lower) + first as i128) as i64)
        } else if self.exact {
            Valuation::Zero
        } else {
            Valuation::AtLeast(self.end)
        }
    }

    /// Multiply by `t^shift` by shifting both bounds, without copying coefficients.
    pub fn shifted(self, shift: i64) -> Result<Self, LaurentError> {
        let lower = exponent(i128::from(self.lower) + i128::from(shift))?;
        Self::from_slice(lower, self.coefficients, self.exact)
    }

    fn extent(self) -> Extent {
        match self.valuation() {
            Valuation::Zero => Extent::ZERO,
            Valuation::AtLeast(lower) => Extent {
                lower: Some(i128::from(lower)),
                cutoff: Some(i128::from(self.end)),
                last: None,
            },
            Valuation::Exact(lower) => Extent {
                lower: Some(i128::from(lower)),
                cutoff: self.known_below().map(i128::from),
                last: if self.exact {
                    self.coefficients
                        .iter()
                        .rposition(|&a| a != Rational128::ZERO)
                        .map(|last| i128::from(self.lower) + last as i128)
                } else {
                    None
                },
            },
        }
    }
}

#[derive(Clone, Copy)]
struct Extent {
    lower: Option<i128>,
    cutoff: Option<i128>,
    last: Option<i128>,
}

impl Extent {
    const ZERO: Self = Self {
        lower: None,
        cutoff: None,
        last: None,
    };

    fn sum(self, other: Self) -> Self {
        let Some(left) = self.lower else { return other };
        let Some(right) = other.lower else {
            return self;
        };
        Self {
            lower: Some(left.min(right)),
            cutoff: min_cutoff(self.cutoff, other.cutoff),
            last: self.last.zip(other.last).map(|(a, b)| a.max(b)),
        }
    }

    fn product(self, other: Self) -> Self {
        let Some((left, right)) = self.lower.zip(other.lower) else {
            return Self::ZERO;
        };
        Self {
            lower: Some(left + right),
            cutoff: min_cutoff(
                self.cutoff.map(|n| n + right),
                other.cutoff.map(|n| n + left),
            ),
            last: self.last.zip(other.last).map(|(a, b)| a + b),
        }
    }
}

fn min_cutoff(left: Option<i128>, right: Option<i128>) -> Option<i128> {
    match (left, right) {
        (Some(a), Some(b)) => Some(a.min(b)),
        (a, b) => a.or(b),
    }
}

#[derive(Clone, Copy)]
struct Output {
    lower: i64,
    cutoff: i64,
    length: usize,
    exact: bool,
}

impl Output {
    fn plan(extent: Extent, cutoff: i64, capacity: usize) -> Result<Self, LaurentError> {
        if extent
            .cutoff
            .is_some_and(|known| i128::from(cutoff) > known)
        {
            return Err(LaurentError::InsufficientPrecision);
        }
        let lower = extent.lower.map(exponent).transpose()?.unwrap_or(cutoff);
        let lower = lower.min(cutoff);
        let length = usize::try_from(i128::from(cutoff) - i128::from(lower))
            .map_err(|_| LaurentError::ExponentOverflow)?;
        if length > capacity {
            return Err(LaurentError::DimensionMismatch);
        }
        let exact =
            extent.lower.is_none() || extent.last.is_some_and(|last| last < i128::from(cutoff));
        Ok(Self {
            lower,
            cutoff,
            length,
            exact,
        })
    }

    fn index(self, slot: usize) -> i64 {
        (i128::from(self.lower) + slot as i128) as i64
    }

    fn finish(self, out: &[Rational128]) -> Laurent<'_> {
        Laurent {
            lower: self.lower,
            end: self.cutoff,
            exact: self.exact,
            coefficients: &out[..self.length],
        }
    }
}

fn combine_into<'a>(
    left: Laurent<'_>,
    right: Laurent<'_>,
    cutoff: i64,
    out: &'a mut [Rational128],
    operation: fn(Rational128, Rational128) -> Result<Rational128, WideError>,
) -> Result<Laurent<'a>, LaurentError> {
    let plan = Output::plan(left.extent().sum(right.extent()), cutoff, out.len())?;
    for (slot, value) in out[..plan.length].iter_mut().enumerate() {
        let index = plan.index(slot);
        *value = operation(
            left.stored_coefficient(index),
            right.stored_coefficient(index),
        )?;
    }
    Ok(plan.finish(out))
}

/// Add known Laurent coefficients below the requested exclusive cutoff.
///
/// Capacity and precision checks precede writes. An arithmetic error
/// invalidates the written result prefix.
pub fn add_into<'a>(
    left: Laurent<'_>,
    right: Laurent<'_>,
    cutoff: i64,
    out: &'a mut [Rational128],
) -> Result<Laurent<'a>, LaurentError> {
    combine_into(left, right, cutoff, out, Rational128::checked_add)
}

/// Subtract known Laurent coefficients below the requested exclusive cutoff.
///
/// Capacity and precision checks precede writes. An arithmetic error
/// invalidates the written result prefix.
pub fn subtract_into<'a>(
    left: Laurent<'_>,
    right: Laurent<'_>,
    cutoff: i64,
    out: &'a mut [Rational128],
) -> Result<Laurent<'a>, LaurentError> {
    combine_into(left, right, cutoff, out, Rational128::checked_sub)
}

fn accumulate_product(
    left: Laurent<'_>,
    right: Laurent<'_>,
    plan: Output,
    out: &mut [Rational128],
) -> Result<(), LaurentError> {
    if plan.length == 0 {
        return Ok(());
    }
    let start = i128::from(plan.lower);
    let end = i128::from(plan.cutoff);
    let initial = i128::from(left.lower) + i128::from(right.lower);
    let right_len = right.coefficients.len() as i128;
    for (i, &a) in left.coefficients.iter().enumerate() {
        if a == Rational128::ZERO {
            continue;
        }
        let base = initial + i as i128;
        let first = (start - base).clamp(0, right_len) as usize;
        let last = (end - base).clamp(0, right_len) as usize;
        for (j, &b) in right.coefficients.iter().enumerate().take(last).skip(first) {
            if b != Rational128::ZERO {
                let slot = (base + j as i128 - start) as usize;
                out[slot] = out[slot].checked_add(a.checked_mul(b)?)?;
            }
        }
    }
    Ok(())
}

/// Form the Cauchy product below a supported exclusive cutoff.
///
/// Inputs with unknown cutoffs N and M and certified lower exponents v and w
/// determine the product below `min(N+w, M+v)`. A finite factor supplies no
/// unknown-tail restriction of its own. An arithmetic error invalidates the
/// written result prefix.
pub fn multiply_into<'a>(
    left: Laurent<'_>,
    right: Laurent<'_>,
    cutoff: i64,
    out: &'a mut [Rational128],
) -> Result<Laurent<'a>, LaurentError> {
    let plan = Output::plan(left.extent().product(right.extent()), cutoff, out.len())?;
    out[..plan.length].fill(Rational128::ZERO);
    accumulate_product(left, right, plan, out)?;
    Ok(plan.finish(out))
}

/// Invert a series with a certified nonzero leading Laurent coefficient.
///
/// For valuation v and unknown input cutoff N, coefficients of the inverse
/// are known below `N-2v`. An exactly supported monomial has an exact inverse.
/// An arithmetic error invalidates the written result prefix.
pub fn invert_into<'a>(
    input: Laurent<'_>,
    cutoff: i64,
    out: &'a mut [Rational128],
) -> Result<Laurent<'a>, LaurentError> {
    let valuation = match input.valuation() {
        Valuation::Exact(value) => value,
        Valuation::AtLeast(_) => return Err(LaurentError::LeadingCoefficientUnknown),
        Valuation::Zero => return Err(LaurentError::ZeroSeries),
    };
    let v = i128::from(valuation);
    let input_extent = input.extent();
    let extent = Extent {
        lower: Some(-v),
        cutoff: input_extent.cutoff.map(|n| n - 2 * v),
        last: input_extent.last.filter(|&last| last == v).map(|_| -v),
    };
    let plan = Output::plan(extent, cutoff, out.len())?;
    if plan.length == 0 {
        return Ok(plan.finish(out));
    }
    let first = (v - i128::from(input.lower)) as usize;
    let a0 = input.coefficients[first];
    let rest = &input.coefficients[first + 1..];
    out[0] = Rational128::ONE.checked_div(a0)?;
    for k in 1..plan.length {
        let sum = rest
            .iter()
            .take(k)
            .zip(out[..k].iter().rev())
            .try_fold(Rational128::ZERO, |sum, (&a, &b)| {
                sum.checked_add(a.checked_mul(b)?)
            })?;
        out[k] = sum.checked_div(a0)?.checked_neg()?;
    }
    Ok(plan.finish(out))
}

/// A raw Laurent value and its correction at the same transform step.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AffineLedger<'a> {
    raw: Laurent<'a>,
    correction: Laurent<'a>,
}

impl<'a> AffineLedger<'a> {
    /// Associate the supplied raw and correction series as the starting pair.
    pub const fn new(raw: Laurent<'a>, correction: Laurent<'a>) -> Self {
        Self { raw, correction }
    }

    /// Raw value at this step.
    pub const fn raw(self) -> Laurent<'a> {
        self.raw
    }

    /// Correction carried through the same transform word.
    pub const fn correction(self) -> Laurent<'a> {
        self.correction
    }

    /// Compare the actual carried raw and correction coefficients.
    pub fn corrected_into(
        self,
        cutoff: i64,
        out: &mut [Rational128],
    ) -> Result<Laurent<'_>, LaurentError> {
        subtract_into(self.raw, self.correction, cutoff, out)
    }
}

/// Apply the same affine generator `x -> multiplier*x + translation` to
/// both raw and correction. The corrected value therefore evolves linearly.
///
/// Both layouts are checked before either output is written. On a late
/// arithmetic failure, discard both written prefixes.
pub fn affine_step_into<'a>(
    ledger: AffineLedger<'_>,
    multiplier: Laurent<'_>,
    translation: Laurent<'_>,
    cutoff: i64,
    raw_out: &'a mut [Rational128],
    correction_out: &'a mut [Rational128],
) -> Result<AffineLedger<'a>, LaurentError> {
    let factor = multiplier.extent();
    let added = translation.extent();
    let raw = Output::plan(
        ledger.raw.extent().product(factor).sum(added),
        cutoff,
        raw_out.len(),
    )?;
    let correction = Output::plan(
        ledger.correction.extent().product(factor).sum(added),
        cutoff,
        correction_out.len(),
    )?;
    for (input, plan, out) in [
        (ledger.raw, raw, &mut *raw_out),
        (ledger.correction, correction, &mut *correction_out),
    ] {
        for (slot, value) in out[..plan.length].iter_mut().enumerate() {
            *value = translation.stored_coefficient(plan.index(slot));
        }
        accumulate_product(input, multiplier, plan, out)?;
    }
    Ok(AffineLedger::new(
        raw.finish(raw_out),
        correction.finish(correction_out),
    ))
}

fn multiply_power(
    mut value: Rational128,
    mut base: Rational128,
    mut power: u64,
) -> Result<Rational128, LaurentError> {
    if value == Rational128::ZERO {
        return Ok(value);
    }
    while power != 0 {
        if power % 2 == 1 {
            value = value.checked_mul(base)?;
        }
        power /= 2;
        if power != 0 {
            base = base.checked_mul(base)?;
        }
    }
    Ok(value)
}

/// Certified formal order and coefficient for the supplied word-factor model.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct WordLeading {
    order: i64,
    coefficient: Rational128,
}

impl WordLeading {
    /// Exponent `p*m-1` under the supplied unit and multiplicity premises.
    pub const fn order(self) -> i64 {
        self.order
    }

    /// Leading Laurent coefficient, in normalized jet convention.
    pub const fn coefficient(self) -> Rational128 {
        self.coefficient
    }

    /// For order -1 return the formal residue. Otherwise return the ordinary
    /// derivative at that order, using the factorial conversion.
    pub fn residue_or_ordinary_derivative(self) -> Result<Rational128, LaurentError> {
        (2..=self.order).try_fold(self.coefficient, |value, factor| {
            Ok(value.checked_mul(Rational128::from_i128(i128::from(factor)))?)
        })
    }
}

/// Propagate the leading data of the supplied model
/// `t^-1*u * (t^m*v)^p * U`, where the three constants are authenticated as
/// nonzero and `m > 0` is the supplied exact multiplicity.
pub fn word_leading(
    multiplicity: u64,
    completions: u64,
    origin_unit: Rational128,
    completion_unit: Rational128,
    word_unit: Rational128,
) -> Result<WordLeading, LaurentError> {
    if multiplicity == 0 || [origin_unit, completion_unit, word_unit].contains(&Rational128::ZERO) {
        return Err(LaurentError::InvalidDomain);
    }
    let count = u128::from(multiplicity) * u128::from(completions);
    let order = if count == 0 {
        -1
    } else {
        i64::try_from(count - 1).map_err(|_| LaurentError::ExponentOverflow)?
    };
    let coefficient = multiply_power(
        origin_unit.checked_mul(word_unit)?,
        completion_unit,
        completions,
    )?;
    Ok(WordLeading { order, coefficient })
}

/// Independent circle-error contributions for the corrected difference.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CircleErrors {
    /// Upper raw-function error on the common circle.
    pub raw: Rational128,
    /// Upper correction-function error on the common circle.
    pub correction: Rational128,
    /// Upper recovery error on the common circle.
    pub recovery: Rational128,
}

/// Calculate the coefficient-error bound `(raw+correction+recovery)*radius^(-index)`.
///
/// For a local Laurent coefficient both functions must be meromorphic at
/// the same center `c` and holomorphic on a neighborhood of the entire
/// punctured region `0 < |z - c| <= radius`. A further pole inside the
/// circle invalidates the contour argument, even with a uniform circle bound.
///
/// The caller proves this domain condition and the error bounds on the
/// whole circle. This function checks only the radius and scalar budgets.
/// The contour estimate works for any signed index. The cited A21 result
/// covers indices at least -1.
pub fn cauchy_coefficient_bound(
    index: i64,
    radius: Rational128,
    errors: CircleErrors,
) -> Result<Rational128, LaurentError> {
    if radius <= Rational128::ZERO
        || [errors.raw, errors.correction, errors.recovery]
            .iter()
            .any(|&bound| bound < Rational128::ZERO)
    {
        return Err(LaurentError::InvalidDomain);
    }
    let total = errors
        .raw
        .checked_add(errors.correction)?
        .checked_add(errors.recovery)?;
    if total == Rational128::ZERO {
        return Ok(total);
    }
    let base = if index > 0 {
        Rational128::ONE.checked_div(radius)?
    } else {
        radius
    };
    multiply_power(total, base, index.unsigned_abs())
}

/// Test strict coefficient survival given an authenticated lower reference
/// modulus and an upper coefficient-error bound for the same index, center
/// and normalization. This strict scalar comparison relies on the caller's
/// evidence, including the domain hypotheses of [`cauchy_coefficient_bound`]
/// when using that estimate.
pub fn coefficient_survives(
    reference_modulus_lower: Rational128,
    coefficient_error_upper: Rational128,
) -> Result<bool, LaurentError> {
    if reference_modulus_lower < Rational128::ZERO || coefficient_error_upper < Rational128::ZERO {
        return Err(LaurentError::InvalidDomain);
    }
    Ok(reference_modulus_lower > coefficient_error_upper)
}
