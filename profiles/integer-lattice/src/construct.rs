use core::fmt;

use crate::{IntegerMatrix, LatticeError};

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
    output.diagonal.fill(0);
    let mut work = WorkingMatrix::new(matrix, scratch, transformation_limit);
    for (pivot, factor) in output.diagonal.iter_mut().enumerate() {
        let next = (pivot..rows).find_map(|row| {
            (pivot..cols)
                .find(|&col| work.entry(row, col) != 0)
                .map(|col| (row, col))
        });
        let Some((row, col)) = next else {
            return Ok(pivot);
        };
        work.apply(Axis::Row, Operation::Swap(pivot, row), &mut output.left)?;
        work.apply(Axis::Column, Operation::Swap(pivot, col), &mut output.right)?;
        *factor = work.smith_pivot(pivot, &mut output.left, &mut output.right)?;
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
            return Ok(None);
        }
        rank += 1;
        next_column = pivot + 1;
    }
    if !left.check_right_inverse(left_inverse)? {
        return Ok(None);
    }
    for row in 0..form.rows {
        for col in 0..form.cols {
            if left.product_entry(matrix, row, col)? != form.entry(row, col) {
                return Ok(None);
            }
        }
    }
    Ok(Some(rank))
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
    let mut work = WorkingMatrix::new(matrix, form, transformation_limit);
    let mut rank = 0;
    for col in 0..matrix.cols {
        if rank == matrix.rows {
            break;
        }
        let Some(row) = (rank..matrix.rows).find(|&row| work.entry(row, col) != 0) else {
            continue;
        };
        work.apply(Axis::Row, Operation::Swap(rank, row), &mut transform)?;
        let pivot = work.hermite_pivot(rank, col, &mut transform)?;
        for above in 0..rank {
            let quotient = work.entry(above, col).div_euclid(pivot);
            work.apply(
                Axis::Row,
                Operation::Subtract {
                    target: above,
                    source: rank,
                    times: quotient,
                },
                &mut transform,
            )?;
        }
        rank += 1;
    }
    Ok(rank)
}

#[derive(Clone, Copy)]
enum Axis {
    Row,
    Column,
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

#[derive(Clone, Copy)]
enum Operation {
    Swap(usize, usize),
    Negate(usize),
    Subtract {
        target: usize,
        source: usize,
        times: i128,
    },
}

impl Operation {
    fn is_identity(self) -> bool {
        match self {
            Self::Swap(first, second) => first == second,
            Self::Negate(_) => false,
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
            Self::Swap(first, second) => {
                for offset in 0..extent {
                    matrix.swap(index(first, offset), index(second, offset));
                }
            }
            Self::Negate(line) => {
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

struct WorkingMatrix<'a> {
    entries: &'a mut [i128],
    rows: usize,
    cols: usize,
    remaining: usize,
}

impl<'a> WorkingMatrix<'a> {
    fn new(matrix: IntegerMatrix<'_>, entries: &'a mut [i128], remaining: usize) -> Self {
        entries.copy_from_slice(matrix.entries);
        Self {
            entries,
            rows: matrix.rows,
            cols: matrix.cols,
            remaining,
        }
    }

    fn entry(&self, row: usize, col: usize) -> i128 {
        self.entries[row * self.cols + col]
    }

    fn apply(
        &mut self,
        axis: Axis,
        operation: Operation,
        transform: &mut TransformOutput<'_>,
    ) -> Result<(), LatticeConstructionError> {
        if operation.is_identity() {
            return Ok(());
        }
        self.remaining = self
            .remaining
            .checked_sub(1)
            .ok_or(LatticeConstructionError::WorkLimit)?;
        let order = match axis {
            Axis::Row => self.rows,
            Axis::Column => self.cols,
        };
        operation.apply(self.entries, self.rows, self.cols, axis, false)?;
        operation.apply(transform.forward, order, order, axis, false)?;
        operation.apply(transform.inverse, order, order, axis.other(), true)?;
        Ok(())
    }

    fn positive_pivot(
        &mut self,
        row: usize,
        col: usize,
        left: &mut TransformOutput<'_>,
    ) -> Result<i128, LatticeConstructionError> {
        if self.entry(row, col) < 0 {
            self.apply(Axis::Row, Operation::Negate(row), left)?;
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
        transform: &mut TransformOutput<'_>,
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
            transform,
        )?;
        if entry(self) == 0 {
            return Ok(false);
        }
        self.apply(axis, Operation::Swap(source, target), transform)?;
        Ok(true)
    }

    fn smith_pivot(
        &mut self,
        pivot: usize,
        left: &mut TransformOutput<'_>,
        right: &mut TransformOutput<'_>,
    ) -> Result<i128, LatticeConstructionError> {
        'reduce: loop {
            let divisor = self.positive_pivot(pivot, pivot, left)?;
            for row in pivot + 1..self.rows {
                if self.reduce(Axis::Row, pivot, row, pivot, divisor, left)? {
                    continue 'reduce;
                }
            }
            for col in pivot + 1..self.cols {
                if self.reduce(Axis::Column, pivot, col, pivot, divisor, right)? {
                    continue 'reduce;
                }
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
                left,
            )?;
        }
    }

    fn hermite_pivot(
        &mut self,
        extreme_row: usize,
        col: usize,
        left: &mut TransformOutput<'_>,
    ) -> Result<i128, LatticeConstructionError> {
        'reduce: loop {
            let divisor = self.positive_pivot(extreme_row, col, left)?;
            for row in extreme_row + 1..self.rows {
                if self.reduce(Axis::Row, extreme_row, row, col, divisor, left)? {
                    continue 'reduce;
                }
            }
            return Ok(divisor);
        }
    }
}
