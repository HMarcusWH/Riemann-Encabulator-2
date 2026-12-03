use crate::{
    construct::hermite_rank, smith_rank, IntegerMatrix, LatticeConstructionError, LatticeError,
};

/// Whether one elementary transformation acts on rows or columns.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum TransformAxis {
    Row,
    Column,
}

/// An elementary integral operation. Subtraction replaces the target line
/// by `target - times * source`. All other lines are preserved.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ElementaryTransform {
    Swap {
        first: usize,
        second: usize,
    },
    Negate {
        line: usize,
    },
    Subtract {
        target: usize,
        source: usize,
        times: i128,
    },
}

/// A chronologically ordered step of a unimodular equivalence certificate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransformStep {
    pub axis: TransformAxis,
    pub operation: ElementaryTransform,
}

impl TransformStep {
    /// Initializes a caller-owned log buffer. The verifier rejects this no-op
    /// when it is included in the submitted prefix.
    pub const PADDING: Self = Self {
        axis: TransformAxis::Row,
        operation: ElementaryTransform::Swap {
            first: 0,
            second: 0,
        },
    };
}

/// Number of pivots and number of occupied log slots on successful construction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransformLogSummary {
    pub rank: usize,
    pub steps: usize,
}

fn replay(
    matrix: IntegerMatrix<'_>,
    log: &[TransformStep],
    scratch: &mut [i128],
    transformation_limit: usize,
    rows_only: bool,
) -> Result<bool, LatticeConstructionError> {
    if scratch.len() != matrix.entries.len() {
        return Err(LatticeError::DimensionMismatch.into());
    }
    if log.len() > transformation_limit {
        return Err(LatticeConstructionError::WorkLimit);
    }
    scratch.copy_from_slice(matrix.entries);
    for step in log {
        let (lines, width, stride, spacing) = match step.axis {
            TransformAxis::Row => (matrix.rows, matrix.cols, matrix.cols, 1),
            TransformAxis::Column if rows_only => return Ok(false),
            TransformAxis::Column => (matrix.cols, matrix.rows, 1, matrix.cols),
        };
        // The indices are validated before the loop even for zero-width lines.
        // Valid matrix shape bounds both the base offsets and the final addresses.
        match step.operation {
            ElementaryTransform::Swap { first, second } => {
                if first >= lines || second >= lines || first == second {
                    return Ok(false);
                }
                for i in 0..width {
                    scratch.swap(first * stride + i * spacing, second * stride + i * spacing);
                }
            }
            ElementaryTransform::Negate { line } => {
                if line >= lines {
                    return Ok(false);
                }
                for i in 0..width {
                    let value = &mut scratch[line * stride + i * spacing];
                    *value = value.checked_neg().ok_or(LatticeError::Capacity)?;
                }
            }
            ElementaryTransform::Subtract {
                target,
                source,
                times,
            } => {
                if source >= lines || target >= lines || target == source || times == 0 {
                    return Ok(false);
                }
                for i in 0..width {
                    let term = scratch[source * stride + i * spacing]
                        .checked_mul(times)
                        .ok_or(LatticeError::Capacity)?;
                    let dest = &mut scratch[target * stride + i * spacing];
                    *dest = dest.checked_sub(term).ok_or(LatticeError::Capacity)?;
                }
            }
        }
    }
    Ok(true)
}

/// Check the full rectangular Smith form by replaying the submitted elementary
/// operations on the original integer matrix. The scratch slice has exactly
/// `rows * columns` entries. Rejection or capacity failure can leave scratch
/// modified. A success establishes integral equivalence and the normal form.
pub fn verify_smith_log(
    matrix: IntegerMatrix<'_>,
    diagonal: &[i128],
    log: &[TransformStep],
    scratch: &mut [i128],
    transformation_limit: usize,
) -> Result<Option<usize>, LatticeConstructionError> {
    if diagonal.len() != matrix.rows.min(matrix.cols) {
        return Err(LatticeError::DimensionMismatch.into());
    }
    if !replay(matrix, log, scratch, transformation_limit, false)? {
        return Ok(None);
    }
    let Some(rank) = smith_rank(diagonal) else {
        return Ok(None);
    };
    for (offset, &entry) in scratch.iter().enumerate() {
        let row = offset / matrix.cols;
        let col = offset % matrix.cols;
        let expected = if row == col { diagonal[row] } else { 0 };
        if entry != expected {
            return Ok(None);
        }
    }
    Ok(Some(rank))
}

/// Check row Hermite normalization and replay row operations against the
/// original matrix. Column steps, identity encodings and invalid indices
/// are rejected. The workspace and error contract is the same as Smith replay.
pub fn verify_hermite_log(
    matrix: IntegerMatrix<'_>,
    form: IntegerMatrix<'_>,
    log: &[TransformStep],
    scratch: &mut [i128],
    transformation_limit: usize,
) -> Result<Option<usize>, LatticeConstructionError> {
    if (form.rows, form.cols) != (matrix.rows, matrix.cols) {
        return Err(LatticeError::DimensionMismatch.into());
    }
    if !replay(matrix, log, scratch, transformation_limit, true)? || scratch != form.entries {
        return Ok(None);
    }
    Ok(hermite_rank(form))
}
