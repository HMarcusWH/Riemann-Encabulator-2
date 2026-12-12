//! Bounded exact determinants and independently checked rank certificates.

use core::fmt;

use crate::integer2048::{Integer2048, KernelError};
use crate::wide::{common_denominator_gcd, Rational128, Rational128Matrix};

/// The arithmetic stage at which a checked capacity failure occurred.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Stage {
    RowScale,
    ClearedEntry,
    EliminationProduct,
    EliminationDifference,
    EliminationQuotient,
    DeterminantRecovery,
    RankDependency,
    MinorVerification,
    SpanVerification,
}

/// Caller-owned scratch is measured in entries of the selected type.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Scratch {
    Integer,
    Index,
    Rational,
}

/// Computational failures for the exact elimination entry points.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EliminationError {
    NotSquare,
    SizeOverflow,
    InsufficientWorkspace {
        scratch: Scratch,
        required: usize,
        available: usize,
    },
    Capacity(Stage),
    Invariant,
}

impl fmt::Display for EliminationError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotSquare => out.write_str("matrix must be square"),
            Self::SizeOverflow => out.write_str("workspace size overflow"),
            Self::InsufficientWorkspace {
                scratch,
                required,
                available,
            } => write!(
                out,
                "{scratch:?} scratch requires {required} entries, got {available}"
            ),
            Self::Capacity(stage) => {
                write!(out, "exact arithmetic capacity exceeded during {stage:?}")
            }
            Self::Invariant => out.write_str("exact elimination invariant failed"),
        }
    }
}

impl core::error::Error for EliminationError {}

impl KernelError {
    fn during(self, stage: Stage) -> EliminationError {
        match self {
            Self::Capacity => EliminationError::Capacity(stage),
            Self::InexactDivision => EliminationError::Invariant,
        }
    }
}

// The closed internal kernel keeps the recurrence common to native and
// 2,048-bit integers. The public calls choose capacity through scratch type.
trait KernelInteger: Clone {
    const ZERO: Self;
    const ONE: Self;

    fn from_i128(value: i128) -> Self;
    fn is_zero(&self) -> bool;
    fn checked_mul(&self, other: &Self) -> Result<Self, KernelError>;
    fn checked_sub(&self, other: &Self) -> Result<Self, KernelError>;
    fn exact_div(&self, other: &Self) -> Result<Self, KernelError>;
    fn gcd(&self, other: &Self) -> Result<Self, KernelError>;
    fn checked_neg(&self) -> Result<Self, KernelError>;
}

impl KernelInteger for i128 {
    const ZERO: Self = 0;
    const ONE: Self = 1;

    fn from_i128(value: i128) -> Self {
        value
    }

    fn is_zero(&self) -> bool {
        *self == 0
    }

    fn checked_mul(&self, other: &Self) -> Result<Self, KernelError> {
        i128::checked_mul(*self, *other).ok_or(KernelError::Capacity)
    }

    fn checked_sub(&self, other: &Self) -> Result<Self, KernelError> {
        i128::checked_sub(*self, *other).ok_or(KernelError::Capacity)
    }

    fn exact_div(&self, other: &Self) -> Result<Self, KernelError> {
        if *other == 0 {
            return Err(KernelError::InexactDivision);
        }
        let quotient = self.checked_div(*other).ok_or(KernelError::Capacity)?;
        if self % other != 0 {
            return Err(KernelError::InexactDivision);
        }
        Ok(quotient)
    }

    fn gcd(&self, other: &Self) -> Result<Self, KernelError> {
        common_denominator_gcd(*self, *other).map_err(|_| KernelError::Capacity)
    }

    fn checked_neg(&self) -> Result<Self, KernelError> {
        i128::checked_neg(*self).ok_or(KernelError::Capacity)
    }
}

impl KernelInteger for Integer2048 {
    const ZERO: Self = Self::ZERO;
    const ONE: Self = Self::ONE;

    fn from_i128(value: i128) -> Self {
        Self::from_i128(value)
    }

    fn is_zero(&self) -> bool {
        self.is_zero()
    }

    fn checked_mul(&self, other: &Self) -> Result<Self, KernelError> {
        self.mul(other)
    }

    fn checked_sub(&self, other: &Self) -> Result<Self, KernelError> {
        self.sub(other)
    }

    fn exact_div(&self, other: &Self) -> Result<Self, KernelError> {
        self.div_exact(other)
    }

    fn gcd(&self, other: &Self) -> Result<Self, KernelError> {
        self.gcd(other)
    }

    fn checked_neg(&self) -> Result<Self, KernelError> {
        Ok(self.neg())
    }
}

fn require_space(kind: Scratch, need: usize, available: usize) -> Result<(), EliminationError> {
    if need > available {
        return Err(EliminationError::InsufficientWorkspace {
            scratch: kind,
            required: need,
            available,
        });
    }
    Ok(())
}

fn matrix_entries(rows: usize, cols: usize) -> Result<usize, EliminationError> {
    rows.checked_mul(cols).ok_or(EliminationError::SizeOverflow)
}

fn logical_entry(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    // All callers derive at most rows() and cols() indices from a checked view.
    matrix
        .get(row, col)
        .expect("index inside the logical matrix")
}

fn clear_rows<I: KernelInteger>(
    matrix: Rational128Matrix<'_>,
    cells: &mut [I],
    mut scales: Option<&mut [I]>,
) -> Result<(), EliminationError> {
    let width = matrix.cols();
    if width == 0 {
        return Ok(());
    }
    for (row, entries) in cells.chunks_exact_mut(width).enumerate() {
        let mut scale = I::ONE;
        for column in 0..width {
            let denom = I::from_i128(logical_entry(matrix, row, column).denominator());
            scale = scale
                .gcd(&denom)
                .and_then(|common| scale.exact_div(&common))
                .and_then(|reduced| reduced.checked_mul(&denom))
                .map_err(|failure| failure.during(Stage::RowScale))?;
        }
        for (column, entry) in entries.iter_mut().enumerate() {
            let value = logical_entry(matrix, row, column);
            let denom = I::from_i128(value.denominator());
            let numer = I::from_i128(value.numerator());
            *entry = scale
                .exact_div(&denom)
                .and_then(|factor| factor.checked_mul(&numer))
                .map_err(|failure| failure.during(Stage::ClearedEntry))?;
        }
        if let Some(scales) = scales.as_deref_mut() {
            scales[row] = scale;
        }
    }
    Ok(())
}

struct PivotIndices<'a> {
    rows: &'a mut [usize],
    cols: &'a mut [usize],
}

struct PivotResult<I> {
    rank: usize,
    odd_swaps: bool,
    last: I,
}

fn bareiss<I: KernelInteger>(
    cells: &mut [I],
    rows: usize,
    width: usize,
    mut indices: Option<PivotIndices<'_>>,
) -> Result<PivotResult<I>, EliminationError> {
    let mut previous = I::ONE;
    let mut rank = 0;
    let mut odd_swaps = false;
    for column in 0..width {
        if rank == rows {
            break;
        }
        let Some(pivot_row) = (rank..rows).find(|row| !cells[row * width + column].is_zero())
        else {
            continue;
        };
        if pivot_row != rank {
            for entry in 0..width {
                cells.swap(pivot_row * width + entry, rank * width + entry);
            }
            odd_swaps = !odd_swaps;
        }
        if let Some(indices) = &mut indices {
            indices.rows.swap(rank, pivot_row);
            indices.cols[rank] = column;
        }
        let pivot = cells[rank * width + column].clone();
        for row in rank + 1..rows {
            let start = row * width;
            let factor = cells[start + column].clone();
            // Zero factors still require the pivot / previous scale. The
            // ordered bordered-minor invariant gives exact divisibility.
            for entry in column + 1..width {
                let left = pivot
                    .checked_mul(&cells[start + entry])
                    .map_err(|failure| failure.during(Stage::EliminationProduct))?;
                let right = factor
                    .checked_mul(&cells[rank * width + entry])
                    .map_err(|failure| failure.during(Stage::EliminationProduct))?;
                let difference = left
                    .checked_sub(&right)
                    .map_err(|failure| failure.during(Stage::EliminationDifference))?;
                cells[start + entry] = difference
                    .exact_div(&previous)
                    .map_err(|failure| failure.during(Stage::EliminationQuotient))?;
            }
            cells[start + column] = I::ZERO;
        }
        previous = pivot;
        rank += 1;
    }
    Ok(PivotResult {
        rank,
        odd_swaps,
        last: previous,
    })
}

/// Required integer entries for determinant evaluation at the supplied order.
/// The square cells and positive row scales occupy distinct regions.
pub fn determinant_workspace_size(order: usize) -> Result<usize, EliminationError> {
    matrix_entries(order, order)?
        .checked_add(order)
        .ok_or(EliminationError::SizeOverflow)
}

fn determinant_components<I: KernelInteger>(
    matrix: Rational128Matrix<'_>,
    scratch: &mut [I],
) -> Result<(I, I), EliminationError> {
    let order = matrix.rows();
    if order != matrix.cols() {
        return Err(EliminationError::NotSquare);
    }
    let required = determinant_workspace_size(order)?;
    require_space(Scratch::Integer, required, scratch.len())?;
    let (cells, scales) = scratch[..required].split_at_mut(required - order);
    clear_rows(matrix, cells, Some(scales))?;
    let result = bareiss(cells, order, order, None)?;
    if result.rank < order {
        return Ok((I::ZERO, I::ONE));
    }
    let mut numerator = result.last;
    let mut denominator = I::ONE;
    // Cancel against each positive row scale before multiplying the
    // denominator. Reducing the numerator preserves previous coprimality.
    for scale in scales {
        let factor = numerator
            .gcd(scale)
            .map_err(|failure| failure.during(Stage::DeterminantRecovery))?;
        numerator = numerator
            .exact_div(&factor)
            .map_err(|failure| failure.during(Stage::DeterminantRecovery))?;
        denominator = scale
            .exact_div(&factor)
            .and_then(|reduced| denominator.checked_mul(&reduced))
            .map_err(|failure| failure.during(Stage::DeterminantRecovery))?;
    }
    if result.odd_swaps {
        numerator = numerator
            .checked_neg()
            .map_err(|failure| failure.during(Stage::DeterminantRecovery))?;
    }
    Ok((numerator, denominator))
}

/// Evaluate the exact determinant with signed i128 integer scratch.
/// The empty determinant is one and singular square input returns zero.
/// A valid problem can exhaust a checked intermediate or its result capacity.
/// Workspace is checked before writes. An arithmetic error may change scratch.
pub fn determinant_with_workspace(
    matrix: Rational128Matrix<'_>,
    scratch: &mut [i128],
) -> Result<Rational128, EliminationError> {
    let (numerator, denominator) = determinant_components(matrix, scratch)?;
    Rational128::new(numerator, denominator).map_err(|_| EliminationError::Invariant)
}

/// A canonical determinant with a signed numerator and positive denominator.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Determinant2048 {
    numerator: Integer2048,
    denominator: Integer2048,
}

impl Determinant2048 {
    /// Borrow the reduced numerator.
    pub const fn numerator(&self) -> &Integer2048 {
        &self.numerator
    }

    /// Borrow the reduced positive denominator.
    pub const fn denominator(&self) -> &Integer2048 {
        &self.denominator
    }
}

impl fmt::Display for Determinant2048 {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        if self.denominator == Integer2048::ONE {
            return write!(out, "{}", self.numerator);
        }
        write!(out, "{}/{}", self.numerator, self.denominator)
    }
}

/// Evaluate the same exact determinant with explicitly selected 2,048-bit scratch.
/// Use `determinant_workspace_size` in units of `Integer2048` entries. The
/// active-length limb arithmetic also uses fixed-size stack temporaries.
pub fn determinant_2048_with_workspace(
    matrix: Rational128Matrix<'_>,
    scratch: &mut [Integer2048],
) -> Result<Determinant2048, EliminationError> {
    let (numerator, denominator) = determinant_components(matrix, scratch)?;
    Ok(Determinant2048 {
        numerator,
        denominator,
    })
}

/// Check exact square nonsingularity without constructing a rational determinant.
/// The caller supplies `rows * cols` signed i128 workspace entries. The empty
/// square matrix is nonsingular under the empty-determinant convention.
pub fn is_nonsingular_with_workspace(
    matrix: Rational128Matrix<'_>,
    scratch: &mut [i128],
) -> Result<bool, EliminationError> {
    if matrix.rows() != matrix.cols() {
        return Err(EliminationError::NotSquare);
    }
    let need = matrix_entries(matrix.rows(), matrix.cols())?;
    require_space(Scratch::Integer, need, scratch.len())?;
    let cells = &mut scratch[..need];
    clear_rows(matrix, cells, None)?;
    Ok(bareiss(cells, matrix.rows(), matrix.cols(), None)?.rank == matrix.rows())
}

/// Scratch entry counts for rank construction and independent verification.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RankWorkspaceSize {
    pub integers: usize,
    pub indices: usize,
    pub rationals: usize,
}

/// Workspace for rank construction. Returned certificate slices borrow this
/// storage. A failed operation may modify scratch after workspace preflight.
pub struct RankWorkspace<'a> {
    pub integers: &'a mut [i128],
    pub indices: &'a mut [usize],
    pub rationals: &'a mut [Rational128],
}

/// Compute sufficient workspace before the rank is known. If `p = min(m,n)`,
/// the bounds are `m*n` signed integers, `m+p` indices, and `p*n` rationals
/// for the result coefficients and independent minor scratch together.
/// Matrices with an empty axis have rank zero and require no scratch.
pub fn rank_workspace_size(
    rows: usize,
    cols: usize,
) -> Result<RankWorkspaceSize, EliminationError> {
    let pivots = rows.min(cols);
    if pivots == 0 {
        return Ok(RankWorkspaceSize {
            integers: 0,
            indices: 0,
            rationals: 0,
        });
    }
    Ok(RankWorkspaceSize {
        integers: matrix_entries(rows, cols)?,
        indices: rows
            .checked_add(pivots)
            .ok_or(EliminationError::SizeOverflow)?,
        rationals: matrix_entries(pivots, cols)?,
    })
}

/// Claimed original row and column indices for an invertible rank minor and
/// exact dependencies expressing every free column through the selected ones.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RankCertificate<'a> {
    pub row_indices: &'a [usize],
    pub column_indices: &'a [usize],
    /// Row-major rank-by-free-column coefficients. Free columns are ordered
    /// by their original positions in the supplied matrix.
    pub coefficients: &'a [Rational128],
}

impl RankCertificate<'_> {
    /// The claimed rank, established by checking the complete certificate.
    pub const fn rank(self) -> usize {
        self.row_indices.len()
    }
}

/// Why a mathematical rank certificate was rejected.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RankRejection {
    Rank,
    Indices,
    CoefficientShape,
    SingularMinor,
    ColumnSpan { row: usize, column: usize },
}

/// A completed independent certificate check.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RankVerdict {
    Verified,
    Rejected(RankRejection),
}

fn valid_indices(indices: &[usize], bound: usize) -> bool {
    indices
        .iter()
        .enumerate()
        .all(|(index, &value)| value < bound && !indices[..index].contains(&value))
}

fn invertible_minor(minor: &mut [Rational128], rank: usize) -> Result<bool, EliminationError> {
    let capacity = EliminationError::Capacity(Stage::MinorVerification);
    for column in 0..rank {
        let Some(pivot) = (column..rank).find(|&row| minor[row * rank + column].numerator() != 0)
        else {
            return Ok(false);
        };
        for entry in column..rank {
            minor.swap(pivot * rank + entry, column * rank + entry);
        }
        // Ordinary rational elimination in the original minor independently
        // verifies the lower bound. It does not consume any Bareiss state.
        for row in column + 1..rank {
            let left = row * rank + column;
            if minor[left].numerator() == 0 {
                continue;
            }
            let multiplier = minor[left]
                .checked_div(minor[column * rank + column])
                .map_err(|_| capacity)?;
            for entry in column + 1..rank {
                let product = multiplier
                    .checked_mul(minor[column * rank + entry])
                    .map_err(|_| capacity)?;
                let position = row * rank + entry;
                minor[position] = minor[position].checked_sub(product).map_err(|_| capacity)?;
            }
            minor[left] = Rational128::ZERO;
        }
    }
    Ok(true)
}

/// Verify both rank bounds on the supplied rational matrix. `minor_scratch`
/// requires `rank * rank` entries after the certificate shape is validated.
/// A capacity failure is distinct from a rejected certificate.
pub fn check_rank_certificate(
    matrix: Rational128Matrix<'_>,
    certificate: RankCertificate<'_>,
    minor_scratch: &mut [Rational128],
) -> Result<RankVerdict, EliminationError> {
    check_rank_with_minor(matrix, certificate, minor_scratch, invertible_minor)
}

// Share the original-coordinate extraction and both rank checks. The solver
// can retain an LU factor while the independent checker still eliminates
// directly, without relying on the solver or its permutation.
pub(crate) fn check_rank_with_minor(
    matrix: Rational128Matrix<'_>,
    certificate: RankCertificate<'_>,
    minor_scratch: &mut [Rational128],
    nonsingular: impl FnOnce(&mut [Rational128], usize) -> Result<bool, EliminationError>,
) -> Result<RankVerdict, EliminationError> {
    let rank = certificate.rank();
    if rank > matrix.rows().min(matrix.cols()) || rank != certificate.column_indices.len() {
        return Ok(RankVerdict::Rejected(RankRejection::Rank));
    }
    if !valid_indices(certificate.row_indices, matrix.rows())
        || !valid_indices(certificate.column_indices, matrix.cols())
    {
        return Ok(RankVerdict::Rejected(RankRejection::Indices));
    }
    let free = matrix.cols() - rank;
    if certificate.coefficients.len() != matrix_entries(rank, free)? {
        return Ok(RankVerdict::Rejected(RankRejection::CoefficientShape));
    }
    let need = matrix_entries(rank, rank)?;
    require_space(Scratch::Rational, need, minor_scratch.len())?;
    if matrix.rows() == 0 || matrix.cols() == 0 {
        return Ok(RankVerdict::Verified);
    }
    let minor = &mut minor_scratch[..need];
    for (i, &row) in certificate.row_indices.iter().enumerate() {
        for (j, &column) in certificate.column_indices.iter().enumerate() {
            minor[i * rank + j] = logical_entry(matrix, row, column);
        }
    }
    if !nonsingular(minor, rank)? {
        return Ok(RankVerdict::Rejected(RankRejection::SingularMinor));
    }
    let capacity = EliminationError::Capacity(Stage::SpanVerification);
    let free_columns =
        (0..matrix.cols()).filter(|column| !certificate.column_indices.contains(column));
    for (position, column) in free_columns.enumerate() {
        for row in 0..matrix.rows() {
            let mut obtained = Rational128::ZERO;
            for (i, &selected) in certificate.column_indices.iter().enumerate() {
                let coefficient = certificate.coefficients[i * free + position];
                let term = logical_entry(matrix, row, selected)
                    .checked_mul(coefficient)
                    .map_err(|_| capacity)?;
                obtained = obtained.checked_add(term).map_err(|_| capacity)?;
            }
            if obtained != logical_entry(matrix, row, column) {
                return Ok(RankVerdict::Rejected(RankRejection::ColumnSpan {
                    row,
                    column,
                }));
            }
        }
    }
    Ok(RankVerdict::Verified)
}

fn construct_dependencies(
    cells: &[i128],
    width: usize,
    columns: &[usize],
    coefficients: &mut [Rational128],
) -> Result<(), EliminationError> {
    let rank = columns.len();
    let free = width - rank;
    if rank == 0 || free == 0 {
        return Ok(());
    }
    let capacity = EliminationError::Capacity(Stage::RankDependency);
    let free_columns = (0..width).filter(|column| !columns.contains(column));
    for (position, free_column) in free_columns.enumerate() {
        // Back substitute the actual transformed pivot rows. The already
        // computed dependency coefficients serve as triangular scratch.
        for row in (0..rank).rev() {
            let start = row * width;
            let mut numerator = Rational128::from_i128(cells[start + free_column]);
            for (known_row, &column) in columns.iter().enumerate().skip(row + 1) {
                let term = Rational128::from_i128(cells[start + column])
                    .checked_mul(coefficients[known_row * free + position])
                    .map_err(|_| capacity)?;
                numerator = numerator.checked_sub(term).map_err(|_| capacity)?;
            }
            coefficients[row * free + position] = numerator
                .checked_div(Rational128::from_i128(cells[start + columns[row]]))
                .map_err(|_| capacity)?;
        }
    }
    Ok(())
}

/// Construct and independently verify an exact rank certificate using caller workspace.
/// All three scratch slices are checked before writes. A later computational
/// failure may change scratch but returns no certificate. Rectangular,
/// singular, and empty matrices are valid inputs.
pub fn rank_with_certificate<'a>(
    matrix: Rational128Matrix<'_>,
    workspace: RankWorkspace<'a>,
) -> Result<RankCertificate<'a>, EliminationError> {
    let need = rank_workspace_size(matrix.rows(), matrix.cols())?;
    require_space(Scratch::Integer, need.integers, workspace.integers.len())?;
    require_space(Scratch::Index, need.indices, workspace.indices.len())?;
    require_space(Scratch::Rational, need.rationals, workspace.rationals.len())?;
    if need.integers == 0 {
        return Ok(RankCertificate {
            row_indices: &[],
            column_indices: &[],
            coefficients: &[],
        });
    }
    let cells = &mut workspace.integers[..need.integers];
    let (rows, columns) = workspace.indices[..need.indices].split_at_mut(matrix.rows());
    for (index, row) in rows.iter_mut().enumerate() {
        *row = index;
    }
    clear_rows(matrix, cells, None)?;
    let pivot = bareiss(
        cells,
        matrix.rows(),
        matrix.cols(),
        Some(PivotIndices {
            rows,
            cols: columns,
        }),
    )?;
    let rank = pivot.rank;
    let columns = &columns[..rank];
    let count = matrix_entries(rank, matrix.cols() - rank)?;
    let (coefficients, minor) = workspace.rationals[..need.rationals].split_at_mut(count);
    construct_dependencies(cells, matrix.cols(), columns, coefficients)?;
    let certificate = RankCertificate {
        row_indices: &rows[..rank],
        column_indices: columns,
        coefficients,
    };
    if check_rank_certificate(matrix, certificate, minor)? != RankVerdict::Verified {
        return Err(EliminationError::Invariant);
    }
    Ok(certificate)
}
