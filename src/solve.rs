//! Exact linear systems in original coordinates, with rank and obstruction checks.

use core::fmt;

use crate::{
    elimination::{check_rank_certificate, EliminationError, RankCertificate, RankVerdict},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Failure to complete a linear-system operation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SolveError {
    DimensionMismatch,
    RankCertificateRejected,
    Arithmetic(WideError),
    Elimination(EliminationError),
}

impl fmt::Display for SolveError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => {
                out.write_str("linear-system dimension or workspace mismatch")
            }
            Self::RankCertificateRejected => out.write_str("rank certificate rejected"),
            Self::Arithmetic(error) => error.fmt(out),
            Self::Elimination(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for SolveError {}

impl From<WideError> for SolveError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for SolveError {
    fn from(error: EliminationError) -> Self {
        Self::Elimination(error)
    }
}

/// Verified solution type for the supplied right-hand side.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SolveOutcome {
    /// The output solution satisfies the exact original equations.
    Consistent,
    /// The output obstruction has zero product against A and nonzero product
    /// against the supplied right-hand side.
    Inconsistent,
}

/// A reusable factor of a proved nonsingular original-coordinate rank minor.
/// All backing data are borrowed. Construction checks both rank bounds on A.
pub struct LinearSystem<'a> {
    matrix: Rational128Matrix<'a>,
    rank: RankCertificate<'a>,
    lu: &'a [Rational128],
    row_order: &'a [usize],
}

fn product(left: usize, right: usize) -> Result<usize, WideError> {
    left.checked_mul(right).ok_or(WideError::Overflow)
}

fn entry(matrix: Rational128Matrix<'_>, row: usize, column: usize) -> Q {
    matrix
        .get(row, column)
        .expect("checked logical matrix index")
}

// Row-pivoted LU with permutation. The strict lower triangle stores the
// elementary elimination multipliers and U occupies the upper triangle.
pub(crate) fn factor(lu: &mut [Q], rows: &mut [usize]) -> Result<bool, WideError> {
    let n = rows.len();
    for (row, slot) in rows.iter_mut().enumerate() {
        *slot = row;
    }
    for k in 0..n {
        let Some(pivot) = (k..n).find(|&row| lu[row * n + k] != Q::ZERO) else {
            return Ok(false);
        };
        rows.swap(k, pivot);
        for col in 0..n {
            lu.swap(k * n + col, pivot * n + col);
        }
        let diagonal = lu[k * n + k];
        for i in k + 1..n {
            let at = i * n + k;
            let multiplier = lu[at].checked_div(diagonal)?;
            lu[at] = multiplier;
            if multiplier != Q::ZERO {
                for j in k + 1..n {
                    let at = i * n + j;
                    lu[at] = lu[at].checked_sub(multiplier.checked_mul(lu[k * n + j])?)?;
                }
            }
        }
    }
    Ok(true)
}

/// Check the rank certificate and prepare the original-coordinate minor.
/// Scratch needs `r*r` rationals and `r` indices, where `r` is the claimed
/// rank. A failed operation may modify scratch. The prepared factor can be
/// reused for any number of separate right-hand sides of this exact matrix.
pub fn prepare_linear_system<'a>(
    matrix: Rational128Matrix<'a>,
    rank: RankCertificate<'a>,
    rationals: &'a mut [Rational128],
    indices: &'a mut [usize],
) -> Result<LinearSystem<'a>, SolveError> {
    let n = rank.rank();
    let need = product(n, n)?;
    if rationals.len() < need || indices.len() < n {
        return Err(SolveError::DimensionMismatch);
    }
    let lu = &mut rationals[..need];
    if check_rank_certificate(matrix, rank, lu)? != RankVerdict::Verified {
        return Err(SolveError::RankCertificateRejected);
    }
    for (i, &row) in rank.row_indices.iter().enumerate() {
        for (j, &column) in rank.column_indices.iter().enumerate() {
            lu[i * n + j] = entry(matrix, row, column);
        }
    }
    let row_order = &mut indices[..n];
    if !factor(lu, row_order)? {
        return Err(SolveError::RankCertificateRejected);
    }
    Ok(LinearSystem {
        matrix,
        rank,
        lu,
        row_order,
    })
}

impl LinearSystem<'_> {
    /// The proved rank of the supplied matrix.
    pub const fn rank(&self) -> usize {
        self.rank.rank()
    }

    pub(crate) const fn matrix(&self) -> Rational128Matrix<'_> {
        self.matrix
    }

    pub(crate) const fn rank_certificate(&self) -> RankCertificate<'_> {
        self.rank
    }

    fn forward_solve(&self, rhs: &[Q], x: &mut [Q]) -> Result<(), WideError> {
        solve_factored(
            self.lu,
            self.row_order,
            |row| rhs[self.rank.row_indices[row]],
            x,
        )
    }

    fn transpose_solve(&self, rhs_row: usize, y: &mut [Q]) -> Result<(), WideError> {
        let n = self.rank();
        for (i, &column) in self.rank.column_indices.iter().enumerate() {
            let mut value = entry(self.matrix, rhs_row, column);
            for (j, &known) in y[..i].iter().enumerate() {
                value = value.checked_sub(self.lu[j * n + i].checked_mul(known)?)?;
            }
            y[i] = value.checked_div(self.lu[i * n + i])?;
        }
        for i in (0..n).rev() {
            let mut value = y[i];
            for (j, &known) in y.iter().enumerate().skip(i + 1) {
                value = value.checked_sub(self.lu[j * n + i].checked_mul(known)?)?;
            }
            y[i] = value;
        }
        Ok(())
    }
}

pub(crate) fn solve_factored(
    lu: &[Q],
    pivots: &[usize],
    rhs: impl Fn(usize) -> Q,
    x: &mut [Q],
) -> Result<(), WideError> {
    let n = pivots.len();
    for (row, &pivot) in pivots.iter().enumerate() {
        let mut value = rhs(pivot);
        for (col, &known) in x[..row].iter().enumerate() {
            value = value.checked_sub(lu[row * n + col].checked_mul(known)?)?;
        }
        x[row] = value;
    }
    for row in (0..n).rev() {
        let mut value = x[row];
        for (col, &known) in x.iter().enumerate().skip(row + 1) {
            value = value.checked_sub(lu[row * n + col].checked_mul(known)?)?;
        }
        x[row] = value.checked_div(lu[row * n + row])?;
    }
    Ok(())
}

fn dot<I>(values: I) -> Result<Q, WideError>
where
    I: IntoIterator<Item = (Q, Q)>,
{
    values
        .into_iter()
        .try_fold(Q::ZERO, |sum, (a, b)| sum.checked_add(a.checked_mul(b)?))
}

/// Solve one right-hand side with the prepared rank profile. A consistent
/// result has all free coordinates zero. An inconsistent result writes a
/// checked left-kernel obstruction. The unused output stays untouched.
/// Scratch needs `r` rationals. A late error invalidates both outputs.
/// Call repeatedly with the same factor for a per-column result.
pub fn solve_into(
    system: &LinearSystem<'_>,
    rhs: &[Rational128],
    solution: &mut [Rational128],
    obstruction: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<SolveOutcome, SolveError> {
    let a = system.matrix;
    let rank = system.rank();
    if rhs.len() != a.rows()
        || solution.len() != a.cols()
        || obstruction.len() != a.rows()
        || scratch.len() < rank
    {
        return Err(SolveError::DimensionMismatch);
    }
    let pivot_solution = &mut scratch[..rank];
    system.forward_solve(rhs, pivot_solution)?;
    for (row, &expected) in rhs.iter().enumerate() {
        let values = system.rank.column_indices.iter().zip(pivot_solution.iter());
        let obtained = dot(values.map(|(&column, &value)| (entry(a, row, column), value)))?;
        if obtained != expected {
            system.transpose_solve(row, pivot_solution)?;
            obstruction.fill(Q::ZERO);
            obstruction[row] = Q::ONE;
            for (&permuted, &value) in system.row_order.iter().zip(pivot_solution.iter()) {
                let index = system.rank.row_indices[permuted];
                obstruction[index] = obstruction[index].checked_sub(value)?;
            }
            if !check_inconsistency_witness(a, rhs, obstruction)? {
                return Err(SolveError::RankCertificateRejected);
            }
            return Ok(SolveOutcome::Inconsistent);
        }
    }
    solution.fill(Q::ZERO);
    for (&column, &value) in system.rank.column_indices.iter().zip(pivot_solution.iter()) {
        solution[column] = value;
    }
    Ok(SolveOutcome::Consistent)
}

/// Verify the original system `Ax=b` for any compatible solution.
pub fn check_solution(
    a: Rational128Matrix<'_>,
    rhs: &[Rational128],
    solution: &[Rational128],
) -> Result<bool, SolveError> {
    if rhs.len() != a.rows() || solution.len() != a.cols() {
        return Err(SolveError::DimensionMismatch);
    }
    for (row, &expected) in rhs.iter().enumerate() {
        if dot(solution
            .iter()
            .enumerate()
            .map(|(column, &x)| (entry(a, row, column), x)))?
            != expected
        {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Verify a strict inconsistency certificate in original coordinates.
pub fn check_inconsistency_witness(
    a: Rational128Matrix<'_>,
    rhs: &[Rational128],
    witness: &[Rational128],
) -> Result<bool, SolveError> {
    if rhs.len() != a.rows() || witness.len() != a.rows() {
        return Err(SolveError::DimensionMismatch);
    }
    if a.rows() == 0 {
        return Ok(false);
    }
    for column in 0..a.cols() {
        if dot(witness
            .iter()
            .enumerate()
            .map(|(row, &v)| (v, entry(a, row, column))))?
            != Q::ZERO
        {
            return Ok(false);
        }
    }
    Ok(dot(witness.iter().copied().zip(rhs.iter().copied()))? != Q::ZERO)
}

/// Construct the complete kernel basis in row-major `n*(n-r)` slots. Each
/// free-coordinate row is a standard unit row in ascending free-column order.
/// A late capacity failure invalidates the output.
pub fn nullspace_basis_into(
    system: &LinearSystem<'_>,
    out: &mut [Rational128],
) -> Result<(), SolveError> {
    nullspace_from_rank_into(system.matrix.cols(), system.rank, out)
}

// The caller must pass the complete rank certificate verified for these columns.
pub(crate) fn nullspace_from_rank_into(
    n: usize,
    rank: RankCertificate<'_>,
    out: &mut [Rational128],
) -> Result<(), SolveError> {
    let free = n - rank.rank();
    if out.len() != product(n, free)? {
        return Err(SolveError::DimensionMismatch);
    }
    if free == 0 {
        return Ok(());
    }
    out.fill(Q::ZERO);
    let pivot = rank.column_indices;
    for (position, column) in (0..n).filter(|col| !pivot.contains(col)).enumerate() {
        out[column * free + position] = Q::ONE;
        for (i, &dependent) in pivot.iter().enumerate() {
            out[dependent * free + position] =
                rank.coefficients[i * free + position].checked_neg()?;
        }
    }
    Ok(())
}

/// Verify a supplied complete nullspace basis. It accepts arbitrary basis
/// coordinates. The free-coordinate restriction must be invertible and all
/// actual products with A must vanish. With nullity `d`, scratch needs
/// `d*d` rationals and `d` indices.
pub fn check_kernel_basis(
    system: &LinearSystem<'_>,
    basis: Rational128Matrix<'_>,
    rationals: &mut [Rational128],
    indices: &mut [usize],
) -> Result<bool, SolveError> {
    let a = system.matrix;
    let n = a.cols();
    let free = n - system.rank();
    let need = product(free, free)?;
    if basis.rows() != n || basis.cols() != free {
        return Ok(false);
    }
    if rationals.len() < need || indices.len() < free {
        return Err(SolveError::DimensionMismatch);
    }
    if free == 0 {
        return Ok(true);
    }
    let pivot = system.rank.column_indices;
    let lu = &mut rationals[..need];
    for (i, row) in (0..n).filter(|col| !pivot.contains(col)).enumerate() {
        for j in 0..free {
            lu[i * free + j] = entry(basis, row, j);
        }
    }
    if !factor(lu, &mut indices[..free])? {
        return Ok(false);
    }
    for row in 0..a.rows() {
        for column in 0..free {
            if dot((0..n).map(|k| (entry(a, row, k), entry(basis, k, column))))? != Q::ZERO {
                return Ok(false);
            }
        }
    }
    Ok(true)
}
