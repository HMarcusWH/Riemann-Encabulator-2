//! Minimum-Euclidean-norm exact recovery and squared noise bounds.

use core::fmt;

use crate::solve::{
    check_inconsistency_witness, check_solution, factor, solve_factored, solve_into, LinearSystem,
    SolveError, SolveOutcome,
};
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Errors or unverified premises in a finite recovery calculation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RecoveryError {
    DimensionMismatch,
    InsufficientWorkspace,
    NegativeNoiseRadius,
    EstimatorRejected,
    Arithmetic(WideError),
    Solve(SolveError),
    Invariant,
}

impl From<WideError> for RecoveryError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<SolveError> for RecoveryError {
    fn from(error: SolveError) -> Self {
        Self::Solve(error)
    }
}

impl fmt::Display for RecoveryError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("recovery input dimensions differ"),
            Self::InsufficientWorkspace => out.write_str("short recovery workspace"),
            Self::NegativeNoiseRadius => out.write_str("noise radius must be nonnegative"),
            Self::EstimatorRejected => out.write_str("estimator does not recover the target"),
            Self::Arithmetic(error) => write!(out, "recovery arithmetic failed: {error}"),
            Self::Solve(error) => write!(out, "recovery solve failed: {error}"),
            Self::Invariant => out.write_str("recovery verification invariant failed"),
        }
    }
}

impl core::error::Error for RecoveryError {}

/// Squared Euclidean amplification of a verified minimum-norm estimator.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RecoveryAmplification {
    squared: Rational128,
}

impl RecoveryAmplification {
    /// `rᵀr`, the square of the minimum Euclidean estimator norm.
    pub const fn squared(self) -> Rational128 {
        self.squared
    }

    /// Compute the conditional budget `rᵀr * radius²` for a supplied
    /// nonnegative bound on the Euclidean measurement error.
    pub fn conditional_noise_squared(
        self,
        radius: Rational128,
    ) -> Result<Rational128, RecoveryError> {
        if radius < Rational128::ZERO {
            return Err(RecoveryError::NegativeNoiseRadius);
        }
        Ok(self.squared.checked_mul(radius.checked_mul(radius)?)?)
    }
}

/// Which certificate was obtained for the exact target.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RecoveryOutcome {
    /// The estimator and range coordinates were verified.
    Recovered(RecoveryAmplification),
    /// The obstruction is invisible to measurements and nonzero on the target.
    Unrecoverable,
}

/// Caller-owned recovery outputs, for an `m`-by-`n` measurement map.
pub struct RecoveryOutput<'a> {
    /// `m` measurement coefficients of the minimum-norm estimator `r`.
    pub estimator: &'a mut [Rational128],
    /// `n` coordinates `y` witnessing `r = A y`.
    pub range_coordinates: &'a mut [Rational128],
    /// `n` coordinates of a verified invisible target direction if unrecoverable.
    pub obstruction: &'a mut [Rational128],
}

/// Space for a rank-order Gram factor and one solve vector.
pub struct RecoveryWorkspace<'a> {
    pub rationals: &'a mut [Rational128],
    pub indices: &'a mut [usize],
}

/// State, perturbed readings, and supplied Euclidean noise radius for one check.
#[derive(Clone, Copy, Debug)]
pub struct RecoveryNoise<'a> {
    pub state: &'a [Rational128],
    pub readings: &'a [Rational128],
    pub radius: Rational128,
}

/// Exact checked data of a squared error and its guaranteed bound.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RecoveryNoiseVerdict {
    Verified {
        error_squared: Rational128,
        noise_squared: Rational128,
        budget_squared: Rational128,
    },
    NoiseExceedsRadius {
        noise_squared: Rational128,
    },
}

fn value(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the measurement map")
}

fn dot(left: &[Rational128], right: &[Rational128]) -> Result<Rational128, WideError> {
    let mut sum = Rational128::ZERO;
    for (&a, &b) in left.iter().zip(right) {
        sum = sum.checked_add(a.checked_mul(b)?)?;
    }
    Ok(sum)
}

/// Stack two measurement blocks with equal state dimension into row-major
/// output. The result borrows just the required `(p_rows+c_rows)*n` entries.
pub fn stack_measurements_into<'a>(
    p: Rational128Matrix<'_>,
    c: Rational128Matrix<'_>,
    out: &'a mut [Rational128],
) -> Result<Rational128Matrix<'a>, RecoveryError> {
    let n = p.cols();
    if c.cols() != n {
        return Err(RecoveryError::DimensionMismatch);
    }
    let rows = p.rows().checked_add(c.rows()).ok_or(WideError::Overflow)?;
    let need = rows.checked_mul(n).ok_or(WideError::Overflow)?;
    if out.len() < need {
        return Err(RecoveryError::InsufficientWorkspace);
    }
    let output = &mut out[..need];
    if n != 0 {
        let mut entries = output.chunks_exact_mut(n);
        for block in [p, c] {
            for row in 0..block.rows() {
                for (col, entry) in entries
                    .next()
                    .expect("checked output shape")
                    .iter_mut()
                    .enumerate()
                {
                    *entry = value(block, row, col);
                }
            }
        }
    }
    Ok(Rational128Matrix::new(rows, n, output)?)
}

/// Verify `Aᵀr = target` and `r = A y` in original coordinates. These prove
/// exact recovery and minimum Euclidean norm. `None` rejects the evidence.
pub fn check_minimum_norm_recovery(
    measurements: Rational128Matrix<'_>,
    target: &[Rational128],
    estimator: &[Rational128],
    range_coordinates: &[Rational128],
) -> Result<Option<RecoveryAmplification>, RecoveryError> {
    if target.len() != measurements.cols()
        || range_coordinates.len() != measurements.cols()
        || estimator.len() != measurements.rows()
    {
        return Err(RecoveryError::DimensionMismatch);
    }
    if !check_solution(measurements.transpose(), target, estimator)?
        || !check_solution(measurements, estimator, range_coordinates)?
    {
        return Ok(None);
    }
    Ok(Some(RecoveryAmplification {
        squared: dot(estimator, estimator)?,
    }))
}

/// Verify a supplied exact counterexample to recoverability.
pub fn check_recovery_obstruction(
    measurements: Rational128Matrix<'_>,
    target: &[Rational128],
    obstruction: &[Rational128],
) -> Result<bool, RecoveryError> {
    Ok(check_inconsistency_witness(
        measurements.transpose(),
        target,
        obstruction,
    )?)
}

/// Workspace entries at verified measurement rank `r`, in rational and index units.
pub fn recovery_workspace_size(rank: usize) -> Result<(usize, usize), RecoveryError> {
    Ok((
        rank.checked_mul(rank)
            .and_then(|cells| cells.checked_add(rank))
            .ok_or(WideError::Overflow)?,
        rank,
    ))
}

/// Factored measurement Gram for repeated targets of one checked system.
pub struct PreparedMinimumNormRecovery<'a> {
    measurement_transpose: &'a LinearSystem<'a>,
    gram: &'a [Rational128],
    rows: &'a [usize],
}

/// Prepare the exact Gram of the independent measurement columns once.
/// The returned factor borrows the unchanged linear system, `r*r` rational
/// cells, and `r` pivot indices. Application uses `r` additional rationals.
/// Supply the verified measurement transpose `Aᵀ`, as in
/// [`minimum_norm_recovery_into`].
pub fn prepare_minimum_norm_recovery<'a>(
    measurement_transpose: &'a LinearSystem<'a>,
    gram: &'a mut [Rational128],
    rows: &'a mut [usize],
) -> Result<PreparedMinimumNormRecovery<'a>, RecoveryError> {
    let rank = measurement_transpose.rank();
    let (rationals, indices) = recovery_workspace_size(rank)?;
    let gram = gram
        .get_mut(..rationals - rank)
        .ok_or(RecoveryError::InsufficientWorkspace)?;
    let rows = rows
        .get_mut(..indices)
        .ok_or(RecoveryError::InsufficientWorkspace)?;
    let a = measurement_transpose.matrix().transpose();
    let selected = measurement_transpose.rank_certificate().row_indices;
    // The verified independent rows of Aᵀ are independent columns of A.
    for (i, &column) in selected.iter().enumerate() {
        for (j, &other) in selected.iter().enumerate().skip(i) {
            let mut element = Rational128::ZERO;
            for row in 0..a.rows() {
                element = element
                    .checked_add(value(a, row, column).checked_mul(value(a, row, other))?)?;
            }
            gram[i * rank + j] = element;
            gram[j * rank + i] = element;
        }
    }
    if !factor(gram, rows)? {
        return Err(RecoveryError::Invariant);
    }
    Ok(PreparedMinimumNormRecovery {
        measurement_transpose,
        gram,
        rows,
    })
}

/// Construct the exact minimum-norm estimator, or a checked state direction
/// invisible to the measurements with nonzero target value. The prepared
/// system must represent `Aᵀ`, so that an inconsistent target produces a
/// left-kernel witness in the original state coordinates.
/// Only the outputs associated with the returned outcome are valid.
pub fn minimum_norm_recovery_into(
    measurement_transpose: &LinearSystem<'_>,
    target: &[Rational128],
    output: RecoveryOutput<'_>,
    workspace: RecoveryWorkspace<'_>,
) -> Result<RecoveryOutcome, RecoveryError> {
    check_recovery_shapes(measurement_transpose, target, &output)?;
    let rank = measurement_transpose.rank();
    let (rationals, indices) = recovery_workspace_size(rank)?;
    if workspace.rationals.len() < rationals || workspace.indices.len() < indices {
        return Err(RecoveryError::InsufficientWorkspace);
    }
    let (gram, reduced) = workspace.rationals[..rationals].split_at_mut(rationals - rank);
    prepare_minimum_norm_recovery(measurement_transpose, gram, workspace.indices)?
        .apply_into(target, output, reduced)
}

fn check_recovery_shapes(
    measurement_transpose: &LinearSystem<'_>,
    target: &[Rational128],
    output: &RecoveryOutput<'_>,
) -> Result<(), RecoveryError> {
    let a = measurement_transpose.matrix().transpose();
    let (m, n) = (a.rows(), a.cols());
    if target.len() != n
        || output.estimator.len() != m
        || output.range_coordinates.len() != n
        || output.obstruction.len() != n
    {
        return Err(RecoveryError::DimensionMismatch);
    }
    Ok(())
}

impl PreparedMinimumNormRecovery<'_> {
    /// Solve one target and independently check the original-coordinate
    /// estimator or obstruction. Scratch needs one entry per proved rank.
    /// Only the outputs associated with the returned outcome are valid.
    pub fn apply_into(
        &self,
        target: &[Rational128],
        output: RecoveryOutput<'_>,
        scratch: &mut [Rational128],
    ) -> Result<RecoveryOutcome, RecoveryError> {
        let measurement_transpose = self.measurement_transpose;
        check_recovery_shapes(measurement_transpose, target, &output)?;
        let a = measurement_transpose.matrix().transpose();
        let selected = measurement_transpose.rank_certificate().row_indices;
        let reduced = scratch
            .get_mut(..selected.len())
            .ok_or(RecoveryError::InsufficientWorkspace)?;
        solve_factored(self.gram, self.rows, |i| target[selected[i]], reduced)?;
        output.range_coordinates.fill(Rational128::ZERO);
        for (&column, &coefficient) in selected.iter().zip(reduced.iter()) {
            output.range_coordinates[column] = coefficient;
        }
        for (row, entry) in output.estimator.iter_mut().enumerate() {
            let mut sum = Rational128::ZERO;
            for (&column, &coefficient) in selected.iter().zip(reduced.iter()) {
                sum = sum.checked_add(value(a, row, column).checked_mul(coefficient)?)?;
            }
            *entry = sum;
        }
        if let Some(amplification) =
            check_minimum_norm_recovery(a, target, output.estimator, output.range_coordinates)?
        {
            return Ok(RecoveryOutcome::Recovered(amplification));
        }
        if solve_into(
            measurement_transpose,
            target,
            output.estimator,
            output.obstruction,
            reduced,
        )? != SolveOutcome::Inconsistent
            || !check_recovery_obstruction(a, target, output.obstruction)?
        {
            return Err(RecoveryError::Invariant);
        }
        Ok(RecoveryOutcome::Unrecoverable)
    }
}

/// Verify the actual noise premise and the squared recovery error for one
/// supplied state and readings. The estimate must satisfy `Aᵀr = target`.
/// Any such estimator has a valid bound using its own squared norm.
pub fn check_recovery_noise(
    measurements: Rational128Matrix<'_>,
    target: &[Rational128],
    estimator: &[Rational128],
    noise: RecoveryNoise<'_>,
) -> Result<RecoveryNoiseVerdict, RecoveryError> {
    let (m, n) = (measurements.rows(), measurements.cols());
    if target.len() != n
        || noise.state.len() != n
        || estimator.len() != m
        || noise.readings.len() != m
    {
        return Err(RecoveryError::DimensionMismatch);
    }
    if noise.radius < Rational128::ZERO {
        return Err(RecoveryError::NegativeNoiseRadius);
    }
    if !check_solution(measurements.transpose(), target, estimator)? {
        return Err(RecoveryError::EstimatorRejected);
    }
    let mut noise_squared = Rational128::ZERO;
    for (row, &reading) in noise.readings.iter().enumerate() {
        let mut measured = Rational128::ZERO;
        for (column, &entry) in noise.state.iter().enumerate() {
            measured =
                measured.checked_add(value(measurements, row, column).checked_mul(entry)?)?;
        }
        let error = reading.checked_sub(measured)?;
        noise_squared = noise_squared.checked_add(error.checked_mul(error)?)?;
    }
    let radius_squared = noise.radius.checked_mul(noise.radius)?;
    if noise_squared > radius_squared {
        return Ok(RecoveryNoiseVerdict::NoiseExceedsRadius { noise_squared });
    }
    let error = dot(estimator, noise.readings)?.checked_sub(dot(target, noise.state)?)?;
    let error_squared = error.checked_mul(error)?;
    let budget_squared = dot(estimator, estimator)?.checked_mul(radius_squared)?;
    if error_squared > budget_squared {
        return Err(RecoveryError::Invariant);
    }
    Ok(RecoveryNoiseVerdict::Verified {
        error_squared,
        noise_squared,
        budget_squared,
    })
}
