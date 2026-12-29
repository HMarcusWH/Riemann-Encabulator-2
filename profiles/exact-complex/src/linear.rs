//! Complex exact solves and Krylov verification backed by real core elimination.

use riemann_encabulator::{
    elimination::{
        check_rank_certificate, is_nonsingular_with_workspace, rank_with_certificate,
        rank_workspace_size, EliminationError, RankCertificate, RankVerdict, RankWorkspace,
    },
    solve::{prepare_linear_system, solve_into as solve_real, LinearSystem, SolveError},
};

pub use riemann_encabulator::{observations::KrylovStart, solve::SolveOutcome};

use crate::{
    matrix::{product, ComplexMatrix},
    GaussianRational as G, Rational128 as Q, WideError,
};

/// An arithmetic, shape, or inherited real-kernel error.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ComplexLinearError {
    /// An exact scalar or dimension operation failed.
    Arithmetic(WideError),
    /// Elimination of the realified system did not complete.
    Elimination(EliminationError),
    /// Solving the verified real system did not complete.
    Solve(SolveError),
}

impl From<WideError> for ComplexLinearError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for ComplexLinearError {
    fn from(error: EliminationError) -> Self {
        Self::Elimination(error)
    }
}

impl From<SolveError> for ComplexLinearError {
    fn from(error: SolveError) -> Self {
        Self::Solve(error)
    }
}

impl core::fmt::Display for ComplexLinearError {
    fn fmt(&self, out: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Self::Arithmetic(error) => core::fmt::Display::fmt(error, out),
            Self::Elimination(error) => core::fmt::Display::fmt(error, out),
            Self::Solve(error) => core::fmt::Display::fmt(error, out),
        }
    }
}

impl core::error::Error for ComplexLinearError {}

fn sum_lengths(lengths: &[usize]) -> Result<usize, WideError> {
    lengths.iter().try_fold(0usize, |total, length| {
        total.checked_add(*length).ok_or(WideError::Overflow)
    })
}

/// Caller-owned solve workspace bounds, measured in entries.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SolveWorkspaceSize {
    pub rationals: usize,
    pub integers: usize,
    pub indices: usize,
}

/// Compute sufficient workspace for a complex matrix with `rows` equations
/// and `cols` unknowns, before its rank is known.
pub fn solve_workspace_size(
    rows: usize,
    cols: usize,
) -> Result<SolveWorkspaceSize, ComplexLinearError> {
    let (rows, cols) = (product(2, rows)?, product(2, cols)?);
    let rank = rows.min(cols);
    let elimination = rank_workspace_size(rows, cols)?;
    Ok(SolveWorkspaceSize {
        rationals: sum_lengths(&[
            product(rows, cols)?,
            elimination.rationals,
            product(rank, rank)?,
            rows,
            cols,
            rows,
            rank,
        ])?,
        integers: elimination.integers,
        indices: sum_lengths(&[elimination.indices, rank])?,
    })
}

/// Solve a rectangular complex system exactly, using the core real solver
/// on the block realification. A consistent result writes a particular
/// solution. An inconsistent result writes a left witness `y` with
/// `y* A = 0` and `y* b != 0`. The unused output stays untouched.
pub fn solve_into(
    matrix: ComplexMatrix<'_>,
    rhs: &[G],
    solution: &mut [G],
    obstruction: &mut [G],
    workspace: RankWorkspace<'_>,
) -> Result<SolveOutcome, ComplexLinearError> {
    if rhs.len() != matrix.rows()
        || solution.len() != matrix.cols()
        || obstruction.len() != matrix.rows()
    {
        return Err(WideError::DimensionMismatch.into());
    }
    prepare_solve(matrix, workspace)?.solve_into(rhs, solution, obstruction)
}

/// Realification, checked factorization and reusable per-target scratch.
/// All storage is borrowed from the supplied workspace. Subsequent changes
/// to the original input matrix cannot change this prepared system.
pub struct PreparedSolve<'a> {
    system: LinearSystem<'a>,
    rhs: &'a mut [Q],
    solution: &'a mut [Q],
    obstruction: &'a mut [Q],
    substitution: &'a mut [Q],
}

/// Prepare the matrix once for any number of separate right-hand sides.
/// Use [`solve_workspace_size`] for the same scratch bounds as [`solve_into`].
pub fn prepare_solve<'a>(
    matrix: ComplexMatrix<'_>,
    workspace: RankWorkspace<'a>,
) -> Result<PreparedSolve<'a>, ComplexLinearError> {
    let needed = solve_workspace_size(matrix.rows(), matrix.cols())?;
    if workspace.rationals.len() < needed.rationals
        || workspace.integers.len() < needed.integers
        || workspace.indices.len() < needed.indices
    {
        return Err(WideError::DimensionMismatch.into());
    }
    let (rows, cols, cells) = matrix.realification_size()?;
    let rank = rows.min(cols);
    let elimination = rank_workspace_size(rows, cols)?;
    let (entries, rest) = workspace.rationals.split_at_mut(cells);
    let (rank_rationals, rest) = rest.split_at_mut(elimination.rationals);
    let (factor, rest) = rest.split_at_mut(product(rank, rank)?);
    let (real_rhs, rest) = rest.split_at_mut(rows);
    let (real_solution, rest) = rest.split_at_mut(cols);
    let (real_obstruction, substitution) = rest.split_at_mut(rows);
    let (rank_indices, factor_indices) = workspace.indices.split_at_mut(elimination.indices);
    let real_matrix = matrix.realification_into(entries)?;
    let certificate = rank_with_certificate(
        real_matrix,
        RankWorkspace {
            rationals: rank_rationals,
            integers: workspace.integers,
            indices: rank_indices,
        },
    )?;
    let system = prepare_linear_system(real_matrix, certificate, factor, factor_indices)?;
    Ok(PreparedSolve {
        system,
        rhs: real_rhs,
        solution: real_solution,
        obstruction: real_obstruction,
        substitution,
    })
}

impl PreparedSolve<'_> {
    /// Solve one target in the original coordinates. Only the output
    /// belonging to the returned outcome is written.
    pub fn solve_into(
        &mut self,
        rhs: &[G],
        solution: &mut [G],
        obstruction: &mut [G],
    ) -> Result<SolveOutcome, ComplexLinearError> {
        let rows = self.rhs.len() / 2;
        if rhs.len() != rows
            || solution.len() != self.solution.len() / 2
            || obstruction.len() != rows
        {
            return Err(WideError::DimensionMismatch.into());
        }
        for (row, &value) in rhs.iter().enumerate() {
            self.rhs[row] = value.real();
            self.rhs[row + rows] = value.imaginary();
        }
        let outcome = solve_real(
            &self.system,
            self.rhs,
            self.solution,
            self.obstruction,
            self.substitution,
        )?;
        let (encoded, output) = match outcome {
            SolveOutcome::Consistent => (&*self.solution, solution),
            SolveOutcome::Inconsistent => (&*self.obstruction, obstruction),
        };
        let (real, imaginary) = encoded.split_at(output.len());
        for ((slot, &a), &b) in output.iter_mut().zip(real).zip(imaginary) {
            *slot = G::new(a, b);
        }
        Ok(outcome)
    }
}

/// Recompute all original equations `A x = b` for a supplied solution.
pub fn check_solution(
    matrix: ComplexMatrix<'_>,
    rhs: &[G],
    solution: &[G],
) -> Result<bool, WideError> {
    if rhs.len() != matrix.rows() || solution.len() != matrix.cols() {
        return Err(WideError::DimensionMismatch);
    }
    for (row, &expected) in rhs.iter().enumerate() {
        if matrix.row_dot(row, solution)? != expected {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Recompute `y* A = 0` and `y* b != 0` for a supplied obstruction.
pub fn check_inconsistency(
    matrix: ComplexMatrix<'_>,
    rhs: &[G],
    witness: &[G],
) -> Result<bool, WideError> {
    if rhs.len() != matrix.rows() || witness.len() != matrix.rows() {
        return Err(WideError::DimensionMismatch);
    }
    let rhs_value = witness
        .iter()
        .zip(rhs)
        .try_fold(G::ZERO, |sum, (&w, &value)| {
            sum.checked_add(w.checked_conj()?.checked_mul(value)?)
        })?;
    if rhs_value == G::ZERO {
        return Ok(false);
    }
    for column in 0..matrix.cols() {
        let value = witness
            .iter()
            .enumerate()
            .try_fold(G::ZERO, |sum, (row, &w)| {
                sum.checked_add(w.checked_conj()?.checked_mul(matrix.entry(row, column))?)
            })?;
        if value != G::ZERO {
            return Ok(false);
        }
    }
    Ok(true)
}

fn krylov_order(operator: ComplexMatrix<'_>, seed: &[G]) -> Result<usize, WideError> {
    if operator.rows() != operator.cols() || seed.len() != operator.cols() {
        return Err(WideError::DimensionMismatch);
    }
    Ok(operator.rows())
}

fn start_into(
    operator: ComplexMatrix<'_>,
    seed: &[G],
    start: KrylovStart,
    current: &mut [G],
) -> Result<(), WideError> {
    match start {
        KrylovStart::Vector => current.copy_from_slice(seed),
        KrylovStart::Image => operator.apply_into(seed, current)?,
    }
    Ok(())
}

/// Write the first `columns` consecutive powers starting at `e` or `K e`.
/// Scratch needs twice the operator order. Discard output on arithmetic error.
pub fn krylov_columns_into<'a>(
    operator: ComplexMatrix<'_>,
    seed: &[G],
    start: KrylovStart,
    columns: usize,
    out: &'a mut [G],
    scratch: &mut [G],
) -> Result<ComplexMatrix<'a>, WideError> {
    let order = krylov_order(operator, seed)?;
    if out.len() != product(order, columns)? || scratch.len() < product(2, order)? {
        return Err(WideError::DimensionMismatch);
    }
    if columns == 0 || order == 0 {
        return ComplexMatrix::new(order, columns, out);
    }
    let (mut current, mut next) = scratch[..2 * order].split_at_mut(order);
    start_into(operator, seed, start, current)?;
    for column in 0..columns {
        for (row, &value) in current.iter().enumerate() {
            out[row * columns + column] = value;
        }
        if column + 1 < columns {
            operator.apply_into(current, next)?;
            core::mem::swap(&mut current, &mut next);
        }
    }
    ComplexMatrix::new(order, columns, out)
}

/// Decide cyclicity from exactly one square matrix of consecutive powers.
/// The scratch holds the doubled realification and its integer elimination
/// storage. A capacity failure leaves cyclicity undecided.
pub fn is_cyclic_with_workspace(
    operator: ComplexMatrix<'_>,
    seed: &[G],
    start: KrylovStart,
    columns: &mut [G],
    complex_scratch: &mut [G],
    real_scratch: &mut [Q],
    integer_scratch: &mut [i128],
) -> Result<bool, ComplexLinearError> {
    let order = krylov_order(operator, seed)?;
    let real_order = product(2, order)?;
    let real_cells = product(real_order, real_order)?;
    if real_scratch.len() < real_cells || integer_scratch.len() < real_cells {
        return Err(WideError::DimensionMismatch.into());
    }
    let powers = krylov_columns_into(operator, seed, start, order, columns, complex_scratch)?;
    let real = powers.realification_into(&mut real_scratch[..real_cells])?;
    Ok(is_nonsingular_with_workspace(real, integer_scratch)?)
}

/// A proposed basis of the complete complex Krylov span, recorded as the
/// actual independent prefix, its final closing relation, and a realified
/// full-column-rank certificate for that same prefix.
#[derive(Clone, Copy, Debug)]
pub struct KrylovCertificate<'a> {
    pub basis: ComplexMatrix<'a>,
    pub closing_relation: &'a [G],
    pub realified_rank: RankCertificate<'a>,
}

/// Verify all power recurrences, the final closing relation, and the rank
/// of the realification of the actual basis. An empty basis requires a zero
/// starting vector. Scratch needs two complex vectors of the operator order,
/// the realified basis, and a rational minor area of `(2*basis.cols())^2`.
pub fn check_krylov_span(
    operator: ComplexMatrix<'_>,
    seed: &[G],
    start: KrylovStart,
    certificate: KrylovCertificate<'_>,
    complex_scratch: &mut [G],
    real_scratch: &mut [Q],
    minor_scratch: &mut [Q],
) -> Result<bool, ComplexLinearError> {
    let order = krylov_order(operator, seed)?;
    let basis = certificate.basis;
    let rank = basis.cols();
    if basis.rows() != order || rank > order || rank != certificate.closing_relation.len() {
        return Ok(false);
    }
    let (_, real_rank, cells) = basis.realification_size()?;
    if certificate.realified_rank.rank() != real_rank {
        return Ok(false);
    }
    if complex_scratch.len() < product(2, order)?
        || real_scratch.len() < cells
        || minor_scratch.len() < product(real_rank, real_rank)?
    {
        return Err(WideError::DimensionMismatch.into());
    }
    let (mut current, mut next) = complex_scratch[..2 * order].split_at_mut(order);
    start_into(operator, seed, start, current)?;
    if rank == 0 && current.iter().any(|&value| value != G::ZERO) {
        return Ok(false);
    }
    for column in 0..rank {
        if current
            .iter()
            .enumerate()
            .any(|(row, &v)| basis.entry(row, column) != v)
        {
            return Ok(false);
        }
        operator.apply_into(current, next)?;
        core::mem::swap(&mut current, &mut next);
    }
    if rank > 0 {
        basis.apply_into(certificate.closing_relation, next)?;
        if current != next {
            return Ok(false);
        }
    }
    let real = basis.realification_into(&mut real_scratch[..cells])?;
    Ok(matches!(
        check_rank_certificate(real, certificate.realified_rank, minor_scratch)?,
        RankVerdict::Verified
    ))
}
