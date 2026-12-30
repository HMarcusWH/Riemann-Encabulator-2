//! Directed rational intervals and uniform certificates for real systems.
#![no_std]
#![forbid(unsafe_code)]

mod complex_rectangle;
mod complex_sqrt;
mod dynamics;
mod elementary;
mod euler_maclaurin;
mod integration;
mod literal_ramp;
mod positive_definite;
pub mod scale;

pub use complex_rectangle::{realify_rectangle_matrix, ComplexRectangle};
pub use dynamics::{
    certify_polynomial_contraction, check_polynomial_invariant, check_polynomial_trajectory,
    enclose_polynomial_map, DynamicsError, PolynomialContraction, PolynomialMap, PolynomialTerm,
};
pub use euler_maclaurin::{
    replay_euler_maclaurin, EulerMaclaurinError, PowerSumEnclosure, EULER_MACLAURIN_PREFIX,
};
pub use integration::{
    bind_integral, factorial_kernel_mass, factorial_kernel_tail, factorial_kernel_window,
    integrate_range, BoundIntegralEnclosure, IntegralEvidence, SourceBinding,
};
pub use literal_ramp::{
    replay_literal_ramp, replay_literal_ramp_batch, LiteralRampEnclosure, LiteralRampError,
    LITERAL_RAMP_PREFIX,
};
pub use positive_definite::certify_positive_definite;
pub use riemann_encabulator::wide::{Rational128, WideError};

/// A nonempty closed interval with exact rational endpoints.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Interval {
    lower: Rational128,
    upper: Rational128,
}

impl Interval {
    pub fn new(lower: Rational128, upper: Rational128) -> Result<Self, WideError> {
        if lower > upper {
            return Err(WideError::InvalidDomain);
        }
        Ok(Self { lower, upper })
    }

    pub const fn point(value: Rational128) -> Self {
        Self {
            lower: value,
            upper: value,
        }
    }

    pub const fn endpoints(self) -> (Rational128, Rational128) {
        (self.lower, self.upper)
    }

    /// Enclose the sum of all pairs of values from the two intervals.
    pub fn checked_add(self, right: Self) -> Result<Self, WideError> {
        Ok(Self {
            lower: self.lower.checked_add(right.lower)?,
            upper: self.upper.checked_add(right.upper)?,
        })
    }

    /// Enclose the difference of all pairs of values from the two intervals.
    pub fn checked_sub(self, right: Self) -> Result<Self, WideError> {
        Ok(Self {
            lower: self.lower.checked_sub(right.upper)?,
            upper: self.upper.checked_sub(right.lower)?,
        })
    }

    /// Multiply every value in the interval by an exact scalar.
    pub fn checked_scale(self, factor: Rational128) -> Result<Self, WideError> {
        let lower = self.lower.checked_mul(factor)?;
        let upper = self.upper.checked_mul(factor)?;
        Ok(if factor.numerator() < 0 {
            Self {
                lower: upper,
                upper: lower,
            }
        } else {
            Self { lower, upper }
        })
    }

    /// Enclose the product of all pairs of values from the two intervals.
    pub fn checked_mul(self, right: Self) -> Result<Self, WideError> {
        let ll = self.lower.checked_mul(right.lower)?;
        let lu = self.lower.checked_mul(right.upper)?;
        let ul = self.upper.checked_mul(right.lower)?;
        let uu = self.upper.checked_mul(right.upper)?;
        Self::new(ll.min(lu).min(ul).min(uu), ll.max(lu).max(ul).max(uu))
    }

    /// Enclose squares using the common input value, including any interior zero.
    pub fn checked_square(self) -> Result<Self, WideError> {
        let lower_square = self.lower.checked_mul(self.lower)?;
        let upper_square = self.upper.checked_mul(self.upper)?;
        let lower = if self.lower <= Rational128::ZERO && self.upper >= Rational128::ZERO {
            Rational128::ZERO
        } else {
            lower_square.min(upper_square)
        };
        Self::new(lower, lower_square.max(upper_square))
    }

    /// Enclose the reciprocal, or return `None` when the interval contains zero.
    pub fn checked_reciprocal(self) -> Result<Option<Self>, WideError> {
        if self.lower <= Rational128::ZERO && self.upper >= Rational128::ZERO {
            return Ok(None);
        }
        let one = Rational128::ONE;
        Ok(Some(Self::new(
            one.checked_div(self.upper)?,
            one.checked_div(self.lower)?,
        )?))
    }

    fn max_abs(self) -> Result<Rational128, WideError> {
        if self.lower.numerator() >= 0 {
            return Ok(self.upper);
        }
        let negative_lower = self.lower.checked_neg()?;
        Ok(negative_lower.max(self.upper))
    }
}

/// Uniform enclosure around the supplied trial solution for the entire input box.
#[derive(Clone, Copy, Debug)]
pub struct SolutionEnclosure<'a> {
    trial: &'a [Rational128],
    weights: Option<&'a [Rational128]>,
    contraction: Rational128,
    residual: Rational128,
    radius: Rational128,
}

impl SolutionEnclosure<'_> {
    /// Upper bound for the induced weighted infinity norm of `I - R A`.
    pub const fn contraction(&self) -> Rational128 {
        self.contraction
    }

    /// Upper bound for the weighted infinity norm of `R (b - A x0)`.
    pub const fn residual(&self) -> Rational128 {
        self.residual
    }

    /// Upper bound for the weighted infinity norm of `x - x0`.
    pub const fn radius(&self) -> Rational128 {
        self.radius
    }

    /// Return the exact interval bound for one coordinate, if representable.
    pub fn coordinate(&self, index: usize) -> Result<Interval, WideError> {
        let center = *self.trial.get(index).ok_or(WideError::InvalidDomain)?;
        let extent = self.radius.checked_mul(weight(self.weights, index))?;
        Ok(Interval {
            lower: center.checked_sub(extent)?,
            upper: center.checked_add(extent)?,
        })
    }
}

fn weight(weights: Option<&[Rational128]>, index: usize) -> Rational128 {
    weights.map_or(Rational128::ONE, |values| values[index])
}

/// Verify that every point system in the given interval box has a unique
/// solution and enclose it around `trial`. The trial length determines the
/// order. `matrix` and `preconditioner` are row-major square tables. A supplied
/// weight vector must be strictly positive. Omitted weights all equal one.
///
/// Returns `Ok(None)` when the computed contraction bound is at least one.
/// Capacity and malformed-input failures return checked errors. The caller
/// supplies one scratch interval per row. The scratch prefix
/// may change during evaluation, including on failure. Work is cubic in the
/// order, with no allocation. The empty system has a unique empty solution.
pub fn enclose_preconditioned<'a>(
    matrix: &[Interval],
    right: &[Interval],
    preconditioner: &[Rational128],
    trial: &'a [Rational128],
    weights: Option<&'a [Rational128]>,
    workspace: &mut [Interval],
) -> Result<Option<SolutionEnclosure<'a>>, WideError> {
    let order = trial.len();
    let cells = order.checked_mul(order).ok_or(WideError::Overflow)?;
    if matrix.len() != cells || preconditioner.len() != cells || right.len() != order {
        return Err(WideError::DimensionMismatch);
    }
    if weights
        .is_some_and(|values| values.len() != order || values.iter().any(|w| w.numerator() <= 0))
    {
        return Err(WideError::InvalidDomain);
    }
    let scratch = workspace
        .get_mut(..order)
        .ok_or(WideError::DimensionMismatch)?;
    let zero = Rational128::ZERO;
    let one = Rational128::ONE;
    let mut contraction = zero;
    for row in 0..order {
        // Trim once for all columns. Keep the original accumulation order
        // and evaluate the diagonal defect even when the row is empty.
        let factors = &preconditioner[row * order..(row + 1) * order];
        let first = factors.iter().position(|&x| x != zero).unwrap_or(order);
        let end = factors
            .iter()
            .rposition(|&x| x != zero)
            .map_or(order, |i| i + 1);
        let mut row_bound = zero;
        for column in 0..order {
            let mut defect = Interval::point(if row == column { one } else { zero });
            for middle in first..end {
                let factor = factors[middle];
                if factor != zero {
                    let entry = matrix[middle * order + column].checked_scale(factor)?;
                    defect = defect.checked_sub(entry)?;
                }
            }
            let weighted = defect.max_abs()?.checked_mul(weight(weights, column))?;
            row_bound = row_bound.checked_add(weighted)?;
        }
        let normalized = row_bound.checked_div(weight(weights, row))?;
        contraction = contraction.max(normalized);
    }
    if contraction >= one {
        return Ok(None);
    }

    for (row, value) in scratch.iter_mut().enumerate() {
        let mut residual = right[row];
        for (entry, &coordinate) in matrix[row * order..(row + 1) * order].iter().zip(trial) {
            if coordinate != zero {
                residual = residual.checked_sub(entry.checked_scale(coordinate)?)?;
            }
        }
        *value = residual;
    }
    let mut residual = zero;
    for row in 0..order {
        let mut value = Interval::point(zero);
        for (&scalar, &entry) in preconditioner[row * order..(row + 1) * order]
            .iter()
            .zip(scratch.iter())
        {
            if scalar != zero {
                value = value.checked_add(entry.checked_scale(scalar)?)?;
            }
        }
        let component = value.max_abs()?.checked_div(weight(weights, row))?;
        residual = residual.max(component);
    }
    let radius = residual.checked_div(one.checked_sub(contraction)?)?;
    Ok(Some(SolutionEnclosure {
        trial,
        weights,
        contraction,
        residual,
        radius,
    }))
}
