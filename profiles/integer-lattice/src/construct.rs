use core::fmt;

use crate::{
    ElementaryTransform as Operation, IntegerMatrix, LatticeError, TransformAxis as Axis,
    TransformLogSummary, TransformStep,
};

/// A checked construction failure.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LatticeConstructionError {
    /// The domain, dimensions or bounded integer arithmetic failed.
    Lattice(LatticeError),
    /// The caller's elementary transformation limit was reached.
    WorkLimit,
}

impl From<LatticeError> for LatticeConstructionError {
    fn from(error: LatticeError) -> Self {
        Self::Lattice(error)
    }
}

impl fmt::Display for LatticeConstructionError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Lattice(error) => fmt::Display::fmt(error, out),
            Self::WorkLimit => out.write_str("integer lattice transformation limit exceeded"),
        }
    }
}

impl core::error::Error for LatticeConstructionError {}

/// Caller-owned row-major buffers for a square integer transform and its inverse.
pub struct TransformOutput<'a> {
    pub forward: &'a mut [i128],
    pub inverse: &'a mut [i128],
}

impl TransformOutput<'_> {
    fn check(&self, order: usize) -> Result<(), LatticeError> {
        let size = order.checked_mul(order).ok_or(LatticeError::Capacity)?;
        if self.forward.len() != size || self.inverse.len() != size {
            return Err(LatticeError::DimensionMismatch);
        }
        Ok(())
    }

    fn update(
        &mut self,
        order: usize,
        axis: Axis,
        operation: Operation,
    ) -> Result<(), LatticeError> {
        operation.apply(self.forward, order, order, axis, false)?;
        operation.apply(self.inverse, order, order, axis.other(), true)
    }

    fn set_identity(&mut self, order: usize) {
        self.forward.fill(0);
        self.inverse.fill(0);
        for index in 0..order {
            self.forward[index * order + index] = 1;
            self.inverse[index * order + index] = 1;
        }
    }
}

/// Caller-owned buffers for both transformations and the rectangular diagonal.
pub struct SmithOutput<'a> {
    pub left: TransformOutput<'a>,
    pub right: TransformOutput<'a>,
    pub diagonal: &'a mut [i128],
}

impl SmithOutput<'_> {
    pub(crate) fn check_shape(&self, rows: usize, cols: usize) -> Result<(), LatticeError> {
        self.left.check(rows)?;
        self.right.check(cols)?;
        if self.diagonal.len() != rows.min(cols) {
            return Err(LatticeError::DimensionMismatch);
        }
        Ok(())
    }
}

/// Construct a bounded Smith form with both unimodular transforms and inverses.
///
/// For an input of shape rows by columns, the left and right transforms have
/// orders rows and columns. The diagonal has exactly min(rows, columns)
/// entries. Scratch is exactly rows * columns entries. A shape failure
/// leaves the buffers untouched. Discard all outputs on a late failure.
/// The transformation limit counts nontrivial swaps, sign flips and additions.
/// Use the separate Smith verifier to check a successful output against the input.
pub fn construct_smith(
    matrix: IntegerMatrix<'_>,
    mut output: SmithOutput<'_>,
    scratch: &mut [i128],
    transformation_limit: usize,
) -> Result<usize, LatticeConstructionError> {
    let (rows, cols) = (matrix.rows, matrix.cols);
    output.check_shape(rows, cols)?;
    if scratch.len() != matrix.entries.len() {
        return Err(LatticeError::DimensionMismatch.into());
    }
    output.left.set_identity(rows);
    output.right.set_identity(cols);
    let record = |axis, operation: Operation| {
        let (transform, order) = match axis {
            Axis::Row => (&mut output.left, rows),
            Axis::Column => (&mut output.right, cols),
        };
        transform.update(order, axis, operation)
    };
    let mut work = WorkingMatrix::new(matrix, scratch, transformation_limit, record);
    smith_form(&mut work, output.diagonal)
}

/// Construct Smith invariant factors and their chronological elementary row/column log.
/// The diagonal and matrix scratch have the same shapes as for `construct_smith`.
/// Only `log[..summary.steps]` is evidence. Discard partial outputs on late error.
pub fn construct_smith_log(
    matrix: IntegerMatrix<'_>,
    diagonal: &mut [i128],
    scratch: &mut [i128],
    log: &mut [TransformStep],
    transformation_limit: usize,
) -> Result<TransformLogSummary, LatticeConstructionError> {
    if diagonal.len() != matrix.rows.min(matrix.cols) || scratch.len() != matrix.entries.len() {
        return Err(LatticeError::DimensionMismatch.into());
    }
    let mut steps = 0;
    let record = |axis, operation| append_step(log, &mut steps, axis, operation);
    let mut work = WorkingMatrix::new(matrix, scratch, transformation_limit, record);
    let rank = smith_form(&mut work, diagonal)?;
    Ok(TransformLogSummary { rank, steps })
}

fn smith_form(
    work: &mut WorkingMatrix<'_, impl FnMut(Axis, Operation) -> Result<(), LatticeError>>,
    diagonal: &mut [i128],
) -> Result<usize, LatticeConstructionError> {
    let (rows, cols) = (work.rows, work.cols);
    diagonal.fill(0);
    for (pivot, factor) in diagonal.iter_mut().enumerate() {
        let next = (pivot..rows).find_map(|row| {
            (pivot..cols)
                .find(|&col| work.entry(row, col) != 0)
                .map(|col| (row, col))
        });
        let Some((row, col)) = next else {
            return Ok(pivot);
        };
        work.apply(
            Axis::Row,
            Operation::Swap {
                first: pivot,
                second: row,
            },
        )?;
        work.apply(
            Axis::Column,
            Operation::Swap {
                first: pivot,
                second: col,
            },
        )?;
        *factor = work.smith_pivot(pivot)?;
    }
    Ok(rows.min(cols))
}

/// A submitted row Hermite normal form H = U A with the integer inverse of U.
#[derive(Clone, Copy, Debug)]
pub struct HermiteCertificate<'a> {
    pub left: IntegerMatrix<'a>,
    pub left_inverse: IntegerMatrix<'a>,
    pub form: IntegerMatrix<'a>,
}

/// Verify H = U A, unimodularity and row Hermite normalization.
///
/// Nonzero rows come first, their pivot columns increase strictly, pivots are
/// positive, and each entry above a pivot lies in the range [0, pivot).
/// Returns the verified rank, or None for a mathematically false submission.
pub fn verify_hermite(
    matrix: IntegerMatrix<'_>,
    certificate: HermiteCertificate<'_>,
) -> Result<Option<usize>, LatticeError> {
    let HermiteCertificate {
        left,
        left_inverse,
        form,
    } = certificate;
    if !left.is_square_of_order(matrix.rows)
        || !left_inverse.is_square_of_order(matrix.rows)
        || (form.rows, form.cols) != (matrix.rows, matrix.cols)
    {
        return Err(LatticeError::DimensionMismatch);
    }
    let Some(rank) = hermite_rank(form) else {
        return Ok(None);
    };
    if !left.check_right_inverse(left_inverse)? {
        return Ok(None);
    }
    for row in 0..form.rows {
        let entry = left.product_row(matrix, row);
        for col in 0..form.cols {
            if entry(col)? != form.entry(row, col) {
                return Ok(None);
            }
        }
    }
    Ok(Some(rank))
}

pub(crate) fn hermite_rank(form: IntegerMatrix<'_>) -> Option<usize> {
    if form.cols == 0 {
        return Some(0);
    }
    let mut rank = 0;
    let mut next_column = 0;
    for row in 0..form.rows {
        let Some(pivot) = form.row(row).iter().position(|&value| value != 0) else {
            continue;
        };
        let value = form.entry(row, pivot);
        if rank != row
            || pivot < next_column
            || value < 0
            || (0..row).any(|above| !(0..value).contains(&form.entry(above, pivot)))
        {
            return None;
        }
        rank += 1;
        next_column = pivot + 1;
    }
    Some(rank)
}

/// Construct the row Hermite form and its left unimodular transformation.
///
/// The order of the transform is the number of input rows. The form buffer has
/// exactly the input shape. The column-lattice convention is obtained by
/// transposing the input and output and using the transposed transformation.
/// Shape errors leave the buffers untouched. Discard outputs on late failure.
/// The transformation limit counts nontrivial swaps, sign flips and additions.
pub fn construct_hermite(
    matrix: IntegerMatrix<'_>,
    mut transform: TransformOutput<'_>,
    form: &mut [i128],
    transformation_limit: usize,
) -> Result<usize, LatticeConstructionError> {
    transform.check(matrix.rows)?;
    if form.len() != matrix.entries.len() {
        return Err(LatticeError::DimensionMismatch.into());
    }
    transform.set_identity(matrix.rows);
    let record = |axis, operation| transform.update(matrix.rows, axis, operation);
    let mut work = WorkingMatrix::new(matrix, form, transformation_limit, record);
    hermite_form(&mut work)
}

/// Construct a row Hermite form and its chronological elementary row log.
/// The form buffer has the input matrix's exact shape. The log needs one slot
/// per nontrivial operation. Discard partial outputs on late error.
pub fn construct_hermite_log(
    matrix: IntegerMatrix<'_>,
    form: &mut [i128],
    log: &mut [TransformStep],
    transformation_limit: usize,
) -> Result<TransformLogSummary, LatticeConstructionError> {
    if form.len() != matrix.entries.len() {
        return Err(LatticeError::DimensionMismatch.into());
    }
    let mut steps = 0;
    let record = |axis, operation| append_step(log, &mut steps, axis, operation);
    let mut work = WorkingMatrix::new(matrix, form, transformation_limit, record);
    let rank = hermite_form(&mut work)?;
    Ok(TransformLogSummary { rank, steps })
}

fn append_step(
    log: &mut [TransformStep],
    steps: &mut usize,
    axis: Axis,
    operation: Operation,
) -> Result<(), LatticeError> {
    *log.get_mut(*steps).ok_or(LatticeError::Capacity)? = TransformStep { axis, operation };
    *steps += 1;
    Ok(())
}

fn hermite_form(
    work: &mut WorkingMatrix<'_, impl FnMut(Axis, Operation) -> Result<(), LatticeError>>,
) -> Result<usize, LatticeConstructionError> {
    let mut rank = 0;
    for col in 0..work.cols {
        if rank == work.rows {
            break;
        }
        let Some(row) = (rank..work.rows).find(|&row| work.entry(row, col) != 0) else {
            continue;
        };
        work.apply(
            Axis::Row,
            Operation::Swap {
                first: rank,
                second: row,
            },
        )?;
        let pivot = work.hermite_pivot(rank, col)?;
        for above in 0..rank {
            let quotient = work.entry(above, col).div_euclid(pivot);
            work.apply(
                Axis::Row,
                Operation::Subtract {
                    target: above,
                    source: rank,
                    times: quotient,
                },
            )?;
        }
        rank += 1;
    }
    Ok(rank)
}

impl Axis {
    fn other(self) -> Self {
        match self {
            Self::Row => Self::Column,
            Self::Column => Self::Row,
        }
    }

    fn index(self, stride: usize, line: usize, offset: usize) -> usize {
        match self {
            Self::Row => line * stride + offset,
            Self::Column => offset * stride + line,
        }
    }
}

impl Operation {
    fn is_identity(self) -> bool {
        match self {
            Self::Swap { first, second } => first == second,
            Self::Negate { .. } => false,
            Self::Subtract { times, .. } => times == 0,
        }
    }

    fn apply(
        self,
        matrix: &mut [i128],
        rows: usize,
        cols: usize,
        axis: Axis,
        inverse: bool,
    ) -> Result<(), LatticeError> {
        let extent = match axis {
            Axis::Row => cols,
            Axis::Column => rows,
        };
        let index = |line, offset| axis.index(cols, line, offset);
        match self {
            Self::Swap { first, second } => {
                for offset in 0..extent {
                    matrix.swap(index(first, offset), index(second, offset));
                }
            }
            Self::Negate { line } => {
                for offset in 0..extent {
                    let pos = index(line, offset);
                    matrix[pos] = matrix[pos].checked_neg().ok_or(LatticeError::Capacity)?;
                }
            }
            Self::Subtract {
                target,
                source,
                times,
            } => {
                let (target, source) = if inverse {
                    // Reverse the shear in the opposite axis for the inverse.
                    (source, target)
                } else {
                    (target, source)
                };
                for offset in 0..extent {
                    let pos = index(target, offset);
                    let term = times
                        .checked_mul(matrix[index(source, offset)])
                        .ok_or(LatticeError::Capacity)?;
                    matrix[pos] = if inverse {
                        matrix[pos].checked_add(term)
                    } else {
                        matrix[pos].checked_sub(term)
                    }
                    .ok_or(LatticeError::Capacity)?;
                }
            }
        }
        Ok(())
    }
}

struct WorkingMatrix<'a, F> {
    record: F,
    entries: &'a mut [i128],
    rows: usize,
    cols: usize,
    remaining: usize,
}

impl<'a, F: FnMut(Axis, Operation) -> Result<(), LatticeError>> WorkingMatrix<'a, F> {
    fn new(
        matrix: IntegerMatrix<'_>,
        entries: &'a mut [i128],
        remaining: usize,
        record: F,
    ) -> Self {
        entries.copy_from_slice(matrix.entries);
        Self {
            entries,
            rows: matrix.rows,
            cols: matrix.cols,
            remaining,
            record,
        }
    }

    fn entry(&self, row: usize, col: usize) -> i128 {
        self.entries[row * self.cols + col]
    }

    fn apply(&mut self, axis: Axis, operation: Operation) -> Result<(), LatticeConstructionError> {
        if operation.is_identity() {
            return Ok(());
        }
        self.remaining = self
            .remaining
            .checked_sub(1)
            .ok_or(LatticeConstructionError::WorkLimit)?;
        operation.apply(self.entries, self.rows, self.cols, axis, false)?;
        (self.record)(axis, operation)?;
        Ok(())
    }

    fn positive_pivot(&mut self, row: usize, col: usize) -> Result<i128, LatticeConstructionError> {
        if self.entry(row, col) < 0 {
            self.apply(Axis::Row, Operation::Negate { line: row })?;
        }
        Ok(self.entry(row, col))
    }

    fn reduce(
        &mut self,
        axis: Axis,
        source: usize,
        target: usize,
        cross: usize,
        divisor: i128,
    ) -> Result<bool, LatticeConstructionError> {
        let entry = |work: &Self| work.entries[axis.index(work.cols, target, cross)];
        let value = entry(self);
        if value == 0 {
            return Ok(false);
        }
        self.apply(
            axis,
            Operation::Subtract {
                target,
                source,
                times: value / divisor,
            },
        )?;
        if entry(self) == 0 {
            return Ok(false);
        }
        self.apply(
            axis,
            Operation::Swap {
                first: source,
                second: target,
            },
        )?;
        Ok(true)
    }

    fn smith_pivot(&mut self, pivot: usize) -> Result<i128, LatticeConstructionError> {
        'reduce: loop {
            let divisor = self.positive_pivot(pivot, pivot)?;
            for row in pivot + 1..self.rows {
                if self.reduce(Axis::Row, pivot, row, pivot, divisor)? {
                    continue 'reduce;
                }
            }
            for col in pivot + 1..self.cols {
                if self.reduce(Axis::Column, pivot, col, pivot, divisor)? {
                    continue 'reduce;
                }
            }
            if divisor == 1 {
                return Ok(divisor);
            }
            let offending_row = (pivot + 1..self.rows)
                .find(|&row| (pivot + 1..self.cols).any(|col| self.entry(row, col) % divisor != 0));
            let Some(row) = offending_row else {
                return Ok(divisor);
            };
            // Expose an entry in the pivot row that produces a smaller
            // Euclidean remainder. Earlier rows and columns stay finalized.
            self.apply(
                Axis::Row,
                Operation::Subtract {
                    target: pivot,
                    source: row,
                    times: -1,
                },
            )?;
        }
    }

    fn hermite_pivot(
        &mut self,
        extreme_row: usize,
        col: usize,
    ) -> Result<i128, LatticeConstructionError> {
        'reduce: loop {
            let divisor = self.positive_pivot(extreme_row, col)?;
            for row in extreme_row + 1..self.rows {
                if self.reduce(Axis::Row, extreme_row, row, col, divisor)? {
                    continue 'reduce;
                }
            }
            return Ok(divisor);
        }
    }
}
