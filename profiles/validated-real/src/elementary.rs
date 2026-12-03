use crate::{Interval, Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;
const ONE: Rational128 = Rational128::ONE;
const TWO: Rational128 = Rational128::from_i128(2);
const MINUS_ONE: Rational128 = Rational128::from_i128(-1);

impl Interval {
    /// Enclose the principal square root on a nonnegative argument interval.
    ///
    /// A rational square root is recovered exactly. Other endpoint brackets
    /// use at most `steps` bisections. A representability failure is an error.
    pub fn sqrt(self, steps: u16) -> Result<Self, WideError> {
        if self.lower < ZERO {
            return Err(WideError::InvalidDomain);
        }
        enclose_monotone(self, |value| sqrt_point(value, steps))
    }

    /// Enclose the real exponential by exact Taylor sums and a geometric tail.
    ///
    /// `terms` is the number of powers following the constant term. Increasing
    /// it tightens the analytic remainder while increasing arithmetic cost.
    /// Use enough terms that the Taylor-tail ratio is strictly below one.
    pub fn exp(self, terms: u16) -> Result<Self, WideError> {
        enclose_monotone(self, |value| exp_point(value, terms))
    }

    /// Enclose the natural logarithm on a strictly positive argument interval.
    ///
    /// The logarithm is reduced by powers of two to the atanh series on [1, 2].
    /// `terms` is the number of atanh terms, with a separate geometric tail.
    pub fn ln(self, terms: u16) -> Result<Self, WideError> {
        if self.lower <= ZERO {
            return Err(WideError::InvalidDomain);
        }
        enclose_monotone(self, |value| ln_point(value, terms))
    }

    /// Enclose sine on a subinterval of [-1, 1] using alternating Taylor bounds.
    ///
    /// Angles are in radians. `terms` counts correction terms after the first.
    pub fn sin_small(self, terms: u16) -> Result<Self, WideError> {
        if self.lower < MINUS_ONE || self.upper > ONE {
            return Err(WideError::InvalidDomain);
        }
        enclose_monotone(self, |value| {
            if value < ZERO {
                trig_nonnegative(value.checked_neg()?, terms, true)?.checked_scale(MINUS_ONE)
            } else {
                trig_nonnegative(value, terms, true)
            }
        })
    }

    /// Enclose cosine on a subinterval of [-1, 1] using alternating Taylor bounds.
    ///
    /// Angles are in radians. `terms` counts correction terms after the first.
    pub fn cos_small(self, terms: u16) -> Result<Self, WideError> {
        if self.lower < MINUS_ONE || self.upper > ONE {
            return Err(WideError::InvalidDomain);
        }
        let closest = if self.lower >= ZERO {
            self.lower
        } else if self.upper <= ZERO {
            self.upper.checked_neg()?
        } else {
            ZERO
        };
        let farthest = self.max_abs()?;
        let outer = trig_nonnegative(farthest, terms, false)?;
        if closest == farthest {
            return Ok(outer);
        }
        let upper = trig_nonnegative(closest, terms, false)?.upper;
        Self::new(outer.lower, upper)
    }
}

fn enclose_monotone(
    input: Interval,
    point: impl Fn(Rational128) -> Result<Interval, WideError>,
) -> Result<Interval, WideError> {
    let first = point(input.lower)?;
    if input.lower == input.upper {
        return Ok(first);
    }
    Interval::new(first.lower, point(input.upper)?.upper)
}

fn sqrt_point(value: Rational128, steps: u16) -> Result<Interval, WideError> {
    let numerator = value.numerator() as u128;
    let denominator = value.denominator() as u128;
    let n_root = numerator.isqrt();
    let d_root = denominator.isqrt();
    if n_root * n_root == numerator && d_root * d_root == denominator {
        return Ok(Interval::point(Rational128::new(
            n_root as i128,
            d_root as i128,
        )?));
    }

    // Bit lengths bound n / d strictly above by 2^(bitlen(n)-bitlen(d)+1).
    let difference = denominator.leading_zeros() as i32 - numerator.leading_zeros() as i32;
    let exponent = (difference + 2).div_euclid(2);
    let mut lower = ZERO;
    let mut upper = if exponent < 0 {
        Rational128::new(1, 1_i128 << -exponent)?
    } else {
        Rational128::from_i128(1_i128 << exponent)
    };
    for _ in 0..steps {
        let middle = lower.checked_add(upper.checked_sub(lower)?.checked_div(TWO)?)?;
        let square_cmp = match middle.checked_mul(middle) {
            Ok(square) => square.cmp(&value),
            Err(WideError::Overflow) => middle.cmp(&value.checked_div(middle)?),
            Err(error) => return Err(error),
        };
        match square_cmp {
            core::cmp::Ordering::Less => lower = middle,
            core::cmp::Ordering::Equal => return Ok(Interval::point(middle)),
            core::cmp::Ordering::Greater => upper = middle,
        }
    }
    Interval::new(lower, upper)
}

fn exp_point(value: Rational128, terms: u16) -> Result<Interval, WideError> {
    if value == ZERO {
        return Ok(Interval::point(ONE));
    }
    if value <= Rational128::from_i128(-127) {
        // e > 2, so e^(-127) < 2^(-127) < 2^(-126).
        return Interval::new(ZERO, Rational128::new(1, 1_i128 << 126)?);
    }
    let negative = value < ZERO;
    let magnitude = if negative {
        value.checked_neg()?
    } else {
        value
    };
    let degree = i128::from(terms);
    let ratio = magnitude.checked_div(Rational128::from_i128(degree + 2))?;
    if ratio >= ONE {
        return Err(WideError::InvalidDomain);
    }
    let mut term = ONE;
    let mut sum = ONE;
    for index in 1..=degree {
        term = term
            .checked_mul(magnitude)?
            .checked_div(Rational128::from_i128(index))?;
        sum = sum.checked_add(term)?;
    }
    let first_omitted = term
        .checked_mul(magnitude)?
        .checked_div(Rational128::from_i128(degree + 1))?;
    let tail = first_omitted.checked_div(ONE.checked_sub(ratio)?)?;
    let result = Interval::new(sum, sum.checked_add(tail)?)?;
    if negative {
        result.checked_reciprocal()?.ok_or(WideError::InvalidDomain)
    } else {
        Ok(result)
    }
}

fn ln_point(mut value: Rational128, terms: u16) -> Result<Interval, WideError> {
    let mut power = 0_i128;
    while value < ONE {
        value = value.checked_mul(TWO)?;
        power -= 1;
    }
    while value >= TWO {
        value = value.checked_div(TWO)?;
        power += 1;
    }
    let result = ln_reduced(value, terms)?;
    if power == 0 {
        return Ok(result);
    }
    result.checked_add(ln_reduced(TWO, terms)?.checked_scale(Rational128::from_i128(power))?)
}

fn ln_reduced(value: Rational128, terms: u16) -> Result<Interval, WideError> {
    let t = value
        .checked_sub(ONE)?
        .checked_div(value.checked_add(ONE)?)?;
    let ratio = t.checked_mul(t)?;
    let mut power = t;
    let mut sum = ZERO;
    let degree = i128::from(terms);
    for index in 0..degree {
        let denominator = Rational128::from_i128(2 * index + 1);
        sum = sum.checked_add(power.checked_div(denominator)?)?;
        power = power.checked_mul(ratio)?;
    }
    let lower = sum.checked_mul(TWO)?;
    let first_omitted = power.checked_div(Rational128::from_i128(2 * degree + 1))?;
    let tail = first_omitted
        .checked_mul(TWO)?
        .checked_div(ONE.checked_sub(ratio)?)?;
    Interval::new(lower, lower.checked_add(tail)?)
}

fn trig_nonnegative(value: Rational128, terms: u16, sine: bool) -> Result<Interval, WideError> {
    let square = value.checked_mul(value)?;
    let shift = if sine { 1 } else { 0 };
    let first = if sine { value } else { ONE };
    let mut term = first;
    let mut next = first;
    for index in 1..=i128::from(terms) {
        let power = 2 * index + shift;
        term = term
            .checked_neg()?
            .checked_mul(square)?
            .checked_div(Rational128::from_i128(power * (power - 1)))?;
        next = next.checked_add(term)?;
    }
    let power = 2 * (i128::from(terms) + 1) + shift;
    let omitted = term
        .checked_neg()?
        .checked_mul(square)?
        .checked_div(Rational128::from_i128(power * (power - 1)))?;
    let sum = next.checked_add(omitted)?;
    Interval::new(sum.min(next), sum.max(next))
}
