use crate::{Interval, Rational128, WideError};

const MINUS_ONE: Rational128 = Rational128::from_i128(-1);

/// A Cartesian product of real and imaginary intervals.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ComplexRectangle {
    real: Interval,
    imaginary: Interval,
}

impl ComplexRectangle {
    /// Combine real and imaginary coordinate enclosures.
    pub const fn new(real: Interval, imaginary: Interval) -> Self {
        Self { real, imaginary }
    }

    /// Return the real and imaginary coordinate intervals, respectively.
    pub const fn coordinates(self) -> (Interval, Interval) {
        (self.real, self.imaginary)
    }

    /// Enclose the sum.
    pub fn checked_add(self, right: Self) -> Result<Self, WideError> {
        Ok(Self::new(
            self.real.checked_add(right.real)?,
            self.imaginary.checked_add(right.imaginary)?,
        ))
    }

    /// Enclose the complex product by Cartesian interval arithmetic.
    pub fn checked_mul(self, right: Self) -> Result<Self, WideError> {
        let ac = self.real.checked_mul(right.real)?;
        let bd = self.imaginary.checked_mul(right.imaginary)?;
        let ad = self.real.checked_mul(right.imaginary)?;
        let bc = self.imaginary.checked_mul(right.real)?;
        Ok(Self::new(ac.checked_sub(bd)?, ad.checked_add(bc)?))
    }

    /// Enclose the squared modulus of every point in the rectangle.
    pub fn checked_norm_squared(self) -> Result<Interval, WideError> {
        self.real
            .checked_square()?
            .checked_add(self.imaginary.checked_square()?)
    }

    /// Enclose the reciprocal, or return `None` if zero belongs to the rectangle.
    pub fn checked_reciprocal(self) -> Result<Option<Self>, WideError> {
        let Some(scale) = self.checked_norm_squared()?.checked_reciprocal()? else {
            return Ok(None);
        };
        Ok(Some(Self::new(
            self.real.checked_mul(scale)?,
            self.imaginary
                .checked_scale(MINUS_ONE)?
                .checked_mul(scale)?,
        )))
    }

    /// Enclose the complex exponential for imaginary coordinates in [-1, 1].
    pub fn exp_small_angle(self, terms: u16) -> Result<Self, WideError> {
        let amplitude = self.real.exp(terms)?;
        Ok(Self::new(
            amplitude.checked_mul(self.imaginary.cos_small(terms)?)?,
            amplitude.checked_mul(self.imaginary.sin_small(terms)?)?,
        ))
    }
}

/// Build the real block enclosure `[[Re, -Im], [Im, Re]]` in row-major order.
///
/// The real system places all real coordinates before the imaginary ones.
/// The resulting interval matrix may include extra unstructured matrices.
/// A certificate uniform on that larger box applies to the complex family.
/// If a checked arithmetic operation fails, discard the output buffer.
pub fn realify_rectangle_matrix(
    rows: usize,
    columns: usize,
    matrix: &[ComplexRectangle],
    output: &mut [Interval],
) -> Result<(), WideError> {
    let cells = rows.checked_mul(columns).ok_or(WideError::Overflow)?;
    let real_rows = rows.checked_mul(2).ok_or(WideError::Overflow)?;
    let real_columns = columns.checked_mul(2).ok_or(WideError::Overflow)?;
    let real_cells = real_rows
        .checked_mul(real_columns)
        .ok_or(WideError::Overflow)?;
    if matrix.len() != cells || output.len() != real_cells {
        return Err(WideError::DimensionMismatch);
    }
    for (index, &entry) in matrix.iter().enumerate() {
        let row = index / columns;
        let column = index % columns;
        let first = row * real_columns + column;
        let second = (row + rows) * real_columns + column;
        output[first] = entry.real;
        output[first + columns] = entry.imaginary.checked_scale(MINUS_ONE)?;
        output[second] = entry.imaginary;
        output[second + columns] = entry.real;
    }
    Ok(())
}
