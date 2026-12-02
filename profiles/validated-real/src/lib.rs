//! Bounded exact rational interval certificates for real square systems.
#![no_std]
#![forbid(unsafe_code)]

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

    fn add(self, right: Self) -> Result<Self, WideError> {
        Ok(Self {
            lower: self.lower.checked_add(right.lower)?,
            upper: self.upper.checked_add(right.upper)?,
        })
    }

    fn sub(self, right: Self) -> Result<Self, WideError> {
        Ok(Self {
            lower: self.lower.checked_sub(right.upper)?,
            upper: self.upper.checked_sub(right.lower)?,
        })
    }

    fn scale(self, factor: Rational128) -> Result<Self, WideError> {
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
        let mut row_bound = zero;
        for column in 0..order {
            let mut defect = Interval::point(if row == column { one } else { zero });
            for middle in 0..order {
                let entry =
                    matrix[middle * order + column].scale(preconditioner[row * order + middle])?;
                defect = defect.sub(entry)?;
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
            residual = residual.sub(entry.scale(coordinate)?)?;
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
            value = value.add(entry.scale(scalar)?)?;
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
