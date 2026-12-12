//! Bounded exact shift selection and determinant polynomial certificates.

use core::fmt;

use crate::elimination::{
    determinant_with_workspace, determinant_workspace_size, is_nonsingular_with_workspace,
    EliminationError,
};
use crate::hermite::hermite_interpolate_into;
use crate::pencil::GeneralizedPair;
use crate::solve::factor;
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// The exact pair `A, G` in the determinant convention `det(A - t G)`.
#[derive(Clone, Copy, Debug)]
pub enum ShiftedForm<'a> {
    /// A square matrix with identity shift. The input may be nonsymmetric.
    Identity(Rational128Matrix<'a>),
    /// A symmetric matrix with its verified physical positive definite metric.
    PhysicalMetric(GeneralizedPair<'a>),
}

impl<'a> ShiftedForm<'a> {
    fn form(self) -> Rational128Matrix<'a> {
        match self {
            Self::Identity(form) => form,
            Self::PhysicalMetric(pair) => pair.form(),
        }
    }

    fn order(self) -> Result<usize, ShiftError> {
        let form = self.form();
        if form.rows() != form.cols() {
            return Err(ShiftError::NotSquare);
        }
        Ok(form.rows())
    }
}

/// Why a checked shift or characteristic operation could not complete.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ShiftError {
    NotSquare,
    ShiftCount,
    DuplicateShift,
    SizeOverflow,
    InsufficientWorkspace,
    Arithmetic(WideError),
    Elimination(EliminationError),
    Invariant,
}

impl From<WideError> for ShiftError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for ShiftError {
    fn from(error: EliminationError) -> Self {
        Self::Elimination(error)
    }
}

impl fmt::Display for ShiftError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotSquare => out.write_str("shift input must be square"),
            Self::ShiftCount => out.write_str("an order-n pencil requires n+1 sample shifts"),
            Self::DuplicateShift => out.write_str("sample shifts must be distinct"),
            Self::SizeOverflow => out.write_str("shift workspace size overflow"),
            Self::InsufficientWorkspace => out.write_str("short shift workspace or output"),
            Self::Arithmetic(error) => write!(out, "shift arithmetic failed: {error}"),
            Self::Elimination(error) => write!(out, "shift elimination failed: {error}"),
            Self::Invariant => out.write_str("verified shift identity or interpolation failed"),
        }
    }
}

impl core::error::Error for ShiftError {}

/// A verified regular shift chosen from the supplied candidates.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RegularShift {
    pub index: usize,
    pub point: Rational128,
}

/// Sufficient output and scratch sizes for determinant interpolation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CharacteristicWorkspaceSize {
    pub matrix: usize,
    pub integers: usize,
    pub indices: usize,
    pub interpolation: usize,
    pub coefficients: usize,
}

/// Caller-owned scratch for constructing the exact determinant polynomial.
pub struct CharacteristicWorkspace<'a> {
    pub matrix: &'a mut [Rational128],
    pub integers: &'a mut [i128],
    pub indices: &'a mut [usize],
    pub interpolation: &'a mut [Rational128],
}

/// The exact coefficients in ascending powers of `t`, verified for the
/// original supplied form under the declared identity or physical shift.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct VerifiedCharacteristic<'a> {
    coefficients: &'a [Rational128],
}

impl<'a> VerifiedCharacteristic<'a> {
    /// The complete ascending coefficient list, including any interior zeros.
    pub const fn coefficients(self) -> &'a [Rational128] {
        self.coefficients
    }
}

fn cells(order: usize) -> Result<usize, ShiftError> {
    order.checked_mul(order).ok_or(ShiftError::SizeOverflow)
}

fn points_count(order: usize) -> Result<usize, ShiftError> {
    order.checked_add(1).ok_or(ShiftError::SizeOverflow)
}

/// Compute sufficient work sizes for an order-`n` determinant polynomial.
pub fn characteristic_workspace_size(
    order: usize,
) -> Result<CharacteristicWorkspaceSize, ShiftError> {
    let matrix = cells(order)?;
    let coefficients = points_count(order)?;
    Ok(CharacteristicWorkspaceSize {
        matrix,
        integers: determinant_workspace_size(order)?,
        indices: coefficients,
        interpolation: coefficients
            .checked_mul(3)
            .ok_or(ShiftError::SizeOverflow)?,
        coefficients,
    })
}

fn check_points(order: usize, points: &[Rational128]) -> Result<(), ShiftError> {
    if points.len() != points_count(order)? {
        return Err(ShiftError::ShiftCount);
    }
    for (i, point) in points.iter().enumerate() {
        if points[..i].contains(point) {
            return Err(ShiftError::DuplicateShift);
        }
    }
    Ok(())
}

fn value(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the supplied square matrix")
}

fn write_shifted(
    input: ShiftedForm<'_>,
    point: Rational128,
    matrix: &mut [Rational128],
) -> Result<(), WideError> {
    let form = input.form();
    let n = form.rows();
    for i in 0..n {
        for j in 0..n {
            let shift = match input {
                ShiftedForm::Identity(_) if i == j => point,
                ShiftedForm::Identity(_) => Rational128::ZERO,
                ShiftedForm::PhysicalMetric(pair) => {
                    point.checked_mul(value(pair.metric(), i, j))?
                }
            };
            matrix[i * n + j] = value(form, i, j).checked_sub(shift)?;
        }
    }
    Ok(())
}

/// Check a single original-coordinate shift by ordinary exact LU. Scratch is
/// `n*n` rationals and `n` indices. A resource error can leave partial work data.
pub fn check_regular_shift(
    input: ShiftedForm<'_>,
    point: Rational128,
    matrix: &mut [Rational128],
    rows: &mut [usize],
) -> Result<bool, ShiftError> {
    let n = input.order()?;
    let need = cells(n)?;
    if matrix.len() < need || rows.len() < n {
        return Err(ShiftError::InsufficientWorkspace);
    }
    let matrix = &mut matrix[..need];
    write_shifted(input, point, matrix)?;
    Ok(factor(matrix, &mut rows[..n])?)
}

/// Select the first regular shift from exactly `n+1` distinct samples.
/// Scratch is `n*n` rationals, `n*n` integers and `n` indices. Nonsingularity
/// uses P20a and independent LU replay without constructing a determinant.
pub fn select_regular_shift(
    input: ShiftedForm<'_>,
    points: &[Rational128],
    matrix: &mut [Rational128],
    integers: &mut [i128],
    rows: &mut [usize],
) -> Result<RegularShift, ShiftError> {
    let n = input.order()?;
    let need = cells(n)?;
    check_points(n, points)?;
    if matrix.len() < need || integers.len() < need || rows.len() < n {
        return Err(ShiftError::InsufficientWorkspace);
    }
    let matrix = &mut matrix[..need];
    for (index, &point) in points.iter().enumerate() {
        write_shifted(input, point, matrix)?;
        let view = Rational128Matrix::new(n, n, matrix)?;
        if is_nonsingular_with_workspace(view, integers)? {
            if !check_regular_shift(input, point, matrix, rows)? {
                return Err(ShiftError::Invariant);
            }
            return Ok(RegularShift { index, point });
        }
    }
    Err(ShiftError::Invariant)
}

fn ordinary_determinant(
    matrix: &mut [Rational128],
    rows: &mut [usize],
) -> Result<Rational128, WideError> {
    let n = rows.len();
    if !factor(matrix, rows)? {
        return Ok(Rational128::ZERO);
    }
    let mut odd = false;
    for (i, &original) in rows.iter().enumerate() {
        for &earlier in &rows[..i] {
            odd ^= earlier > original;
        }
    }
    let mut result = Rational128::from_i128(if odd { -1 } else { 1 });
    for i in 0..n {
        result = result.checked_mul(matrix[i * n + i])?;
    }
    Ok(result)
}

fn evaluate(coefficients: &[Rational128], point: Rational128) -> Result<Rational128, WideError> {
    let mut result = Rational128::ZERO;
    for &coefficient in coefficients.iter().rev() {
        result = result.checked_mul(point)?.checked_add(coefficient)?;
    }
    Ok(result)
}

/// Independently check the coefficient count, leading coefficient and every
/// sample against ordinary exact LU on the original shifted matrix. Scratch
/// is `n*n` rational cells and `n` indices. An accepted coefficient list has
/// exactly `n+1` entries and represents the full determinant polynomial.
pub fn check_characteristic_polynomial<'a>(
    input: ShiftedForm<'_>,
    points: &[Rational128],
    coefficients: &'a [Rational128],
    matrix: &mut [Rational128],
    rows: &mut [usize],
) -> Result<Option<VerifiedCharacteristic<'a>>, ShiftError> {
    let n = input.order()?;
    check_points(n, points)?;
    if coefficients.len() != points.len() || coefficients[n] == Rational128::ZERO {
        return Ok(None);
    }
    let need = cells(n)?;
    if matrix.len() < need || rows.len() < n {
        return Err(ShiftError::InsufficientWorkspace);
    }
    let matrix = &mut matrix[..need];
    let rows = &mut rows[..n];
    let metric_det = match input {
        ShiftedForm::Identity(_) => Rational128::ONE,
        ShiftedForm::PhysicalMetric(pair) => {
            for i in 0..n {
                for j in 0..n {
                    matrix[i * n + j] = value(pair.metric(), i, j);
                }
            }
            ordinary_determinant(matrix, rows)?
        }
    };
    let leading = if n % 2 == 0 {
        metric_det
    } else {
        metric_det.checked_neg()?
    };
    if coefficients[n] != leading {
        return Ok(None);
    }
    for &point in points {
        write_shifted(input, point, matrix)?;
        let determinant = ordinary_determinant(matrix, rows)?;
        if evaluate(coefficients, point)? != determinant {
            return Ok(None);
        }
    }
    Ok(Some(VerifiedCharacteristic { coefficients }))
}

/// Interpolate `det(A - t G)` at `n+1` distinct rational points with checked
/// P20a and P19c arithmetic. Independently verify the result before returning.
/// The result borrows just the coefficient output. A late error can modify
/// caller outputs and scratch.
pub fn characteristic_polynomial_into<'a>(
    input: ShiftedForm<'_>,
    points: &[Rational128],
    coefficients: &'a mut [Rational128],
    workspace: CharacteristicWorkspace<'_>,
) -> Result<VerifiedCharacteristic<'a>, ShiftError> {
    let n = input.order()?;
    let size = characteristic_workspace_size(n)?;
    check_points(n, points)?;
    if coefficients.len() < size.coefficients
        || workspace.matrix.len() < size.matrix
        || workspace.integers.len() < size.integers
        || workspace.indices.len() < size.indices
        || workspace.interpolation.len() < size.interpolation
    {
        return Err(ShiftError::InsufficientWorkspace);
    }
    let output = &mut coefficients[..size.coefficients];
    let matrix = &mut workspace.matrix[..size.matrix];
    let (values, interpolate) = workspace.interpolation.split_at_mut(size.coefficients);
    for (&point, determinant) in points.iter().zip(values.iter_mut()) {
        write_shifted(input, point, matrix)?;
        let view = Rational128Matrix::new(n, n, matrix)?;
        *determinant = determinant_with_workspace(view, workspace.integers)?;
    }
    let multiplicities = &mut workspace.indices[..size.indices];
    multiplicities.fill(1);
    hermite_interpolate_into(points, multiplicities, values, output, interpolate)?;
    check_characteristic_polynomial(input, points, output, matrix, workspace.indices)?
        .ok_or(ShiftError::Invariant)
}

fn convolution_entry(
    first: &[Rational128],
    second: &[Rational128],
    order: usize,
) -> Result<Rational128, WideError> {
    let mut result = Rational128::ZERO;
    // Only i with 0 <= order - i < second.len() can contribute. Keep
    // their original increasing order for checked rational arithmetic.
    let start = (order + 1).saturating_sub(second.len());
    for (i, &coefficient) in first.iter().take(order + 1).enumerate().skip(start) {
        result = result.checked_add(coefficient.checked_mul(second[order - i])?)?;
    }
    Ok(result)
}

/// Verify `a p + b q = c` coefficientwise for two independently checked
/// determinant polynomials and a supplied nonzero constant `c`. An empty
/// multiplier represents zero. A true result proves the polynomials have no
/// common root, including irrational roots, and needs no scratch.
pub fn check_characteristic_bezout(
    p: VerifiedCharacteristic<'_>,
    q: VerifiedCharacteristic<'_>,
    a: &[Rational128],
    b: &[Rational128],
    constant: Rational128,
) -> Result<bool, ShiftError> {
    if constant == Rational128::ZERO {
        return Ok(false);
    }
    let p = p.coefficients();
    let q = q.coefficients();
    let ap = a
        .len()
        .checked_add(p.len() - 1)
        .ok_or(ShiftError::SizeOverflow)?;
    let bq = b
        .len()
        .checked_add(q.len() - 1)
        .ok_or(ShiftError::SizeOverflow)?;
    for order in 0..ap.max(bq).max(1) {
        let expected = if order == 0 {
            constant
        } else {
            Rational128::ZERO
        };
        let obtained =
            convolution_entry(a, p, order)?.checked_add(convolution_entry(b, q, order)?)?;
        if obtained != expected {
            return Ok(false);
        }
    }
    Ok(true)
}
