//! Finite observation Grams and complete blind-kernel certificates.

use core::fmt;

use crate::elimination::{
    check_rank_certificate, rank_with_certificate, EliminationError, RankCertificate, RankVerdict,
    RankWorkspace,
};
use crate::solve::{nullspace_from_rank_into, SolveError};
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Errors or exhausted bounded resources for a finite observation check.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ObservationError {
    DimensionMismatch,
    InsufficientWorkspace,
    Arithmetic(WideError),
    Elimination(EliminationError),
    Solve(SolveError),
    Invariant,
}

impl From<WideError> for ObservationError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for ObservationError {
    fn from(error: EliminationError) -> Self {
        Self::Elimination(error)
    }
}

impl From<SolveError> for ObservationError {
    fn from(error: SolveError) -> Self {
        Self::Solve(error)
    }
}

impl fmt::Display for ObservationError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("observation input dimensions differ"),
            Self::InsufficientWorkspace => out.write_str("short observation workspace"),
            Self::Arithmetic(error) => write!(out, "observation arithmetic failed: {error}"),
            Self::Elimination(error) => write!(out, "observation rank failed: {error}"),
            Self::Solve(error) => write!(out, "observation kernel construction failed: {error}"),
            Self::Invariant => out.write_str("observation verification invariant failed"),
        }
    }
}

impl core::error::Error for ObservationError {}

/// Rational entry counts for an observation Gram and its two working rows.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ObservationWorkspaceSize {
    pub gram: usize,
    pub rows: usize,
}

/// Exact Gram `sum_j (O T^j)ᵀ (O T^j)` for `0 <= j < horizon`.
#[derive(Clone, Copy, Debug)]
pub struct ObservationGram<'a> {
    matrix: Rational128Matrix<'a>,
    horizon: usize,
}

impl<'a> ObservationGram<'a> {
    /// Original state-coordinate Gram.
    pub const fn matrix(self) -> Rational128Matrix<'a> {
        self.matrix
    }

    /// The number of powers included, starting with power zero.
    pub const fn horizon(self) -> usize {
        self.horizon
    }

    /// Whether the horizon reaches the state dimension. Cayley–Hamilton
    /// then proves that observing further powers cannot shrink the kernel.
    /// A shorter horizon is inconclusive, even if the kernel is already stable.
    pub const fn covers_all_powers(self) -> bool {
        self.horizon >= self.matrix.rows()
    }
}

/// Verified complete basis of the blind subspace over the recorded horizon.
#[derive(Clone, Copy, Debug)]
pub struct BlindKernel<'a> {
    basis: Rational128Matrix<'a>,
    horizon: usize,
}

impl<'a> BlindKernel<'a> {
    /// Original state-coordinate columns of the complete kernel basis.
    pub const fn basis(self) -> Rational128Matrix<'a> {
        self.basis
    }

    /// The number of powers whose simultaneous kernel is represented.
    pub const fn horizon(self) -> usize {
        self.horizon
    }

    /// Whether the state-dimension bound certifies this basis for all powers.
    ///
    /// A false result leaves persistence undecided. For an exact test, compare
    /// the nullities at this horizon and the next for the same transition and
    /// sensors. The kernels are nested, and equality implies persistence.
    pub const fn covers_all_powers(self) -> bool {
        self.horizon >= self.basis.rows()
    }
}

fn square(order: usize) -> Result<usize, ObservationError> {
    Ok(order.checked_mul(order).ok_or(WideError::Overflow)?)
}

/// Workspace entries for `sensors` rows, state order `order`, and `horizon`
/// observation steps. When there are no observations, no row scratch is needed.
pub fn observation_workspace_size(
    order: usize,
    sensors: usize,
    horizon: usize,
) -> Result<ObservationWorkspaceSize, ObservationError> {
    Ok(ObservationWorkspaceSize {
        gram: square(order)?,
        rows: if sensors == 0 || horizon == 0 {
            0
        } else {
            order.checked_mul(2).ok_or(WideError::Overflow)?
        },
    })
}

fn value(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the supplied observation matrix")
}

/// Construct an exact finite-horizon observation Gram for a fixed rational
/// transition. Only two state-width rows are required. The result borrows
/// just the written `n*n` output and carries its precise horizon. Output or
/// scratch can be partially written after a checked arithmetic error.
pub fn observation_gram_into<'a>(
    transition: Rational128Matrix<'_>,
    sensors: Rational128Matrix<'_>,
    horizon: usize,
    output: &'a mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<ObservationGram<'a>, ObservationError> {
    let n = transition.rows();
    if transition.cols() != n || sensors.cols() != n {
        return Err(ObservationError::DimensionMismatch);
    }
    let need = observation_workspace_size(n, sensors.rows(), horizon)?;
    if output.len() < need.gram || scratch.len() < need.rows {
        return Err(ObservationError::InsufficientWorkspace);
    }
    let output = &mut output[..need.gram];
    output.fill(Rational128::ZERO);
    if need.rows != 0 {
        let (mut current, mut next) = scratch[..need.rows].split_at_mut(n);
        for sensor in 0..sensors.rows() {
            for (col, entry) in current.iter_mut().enumerate() {
                *entry = value(sensors, sensor, col);
            }
            for step in 0..horizon {
                // Every later power of this sensor is also exactly zero.
                if current.iter().all(|entry| *entry == Rational128::ZERO) {
                    break;
                }
                for (i, &left) in current.iter().enumerate() {
                    for (j, &right) in current.iter().enumerate().skip(i) {
                        let entry = output[i * n + j].checked_add(left.checked_mul(right)?)?;
                        output[i * n + j] = entry;
                        output[j * n + i] = entry;
                    }
                }
                if step + 1 < horizon {
                    for (j, slot) in next.iter_mut().enumerate() {
                        let mut sum = Rational128::ZERO;
                        for (i, &entry) in current.iter().enumerate() {
                            sum = sum.checked_add(entry.checked_mul(value(transition, i, j))?)?;
                        }
                        *slot = sum;
                    }
                    core::mem::swap(&mut current, &mut next);
                }
            }
        }
    }
    Ok(ObservationGram {
        matrix: Rational128Matrix::new(n, n, output)?,
        horizon,
    })
}

fn annihilates(
    gram: Rational128Matrix<'_>,
    basis: Rational128Matrix<'_>,
) -> Result<bool, WideError> {
    for i in 0..gram.rows() {
        for j in 0..basis.cols() {
            let mut product = Rational128::ZERO;
            for k in 0..gram.cols() {
                product =
                    product.checked_add(value(gram, i, k).checked_mul(value(basis, k, j))?)?;
            }
            if product != Rational128::ZERO {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Construct the complete blind kernel using an independently verified rank
/// of the observation Gram. The output must provide `n*n` rationals before
/// the nullity is known. The returned shape is `n*(n-rank)`. This checks the
/// free-coordinate independence witness and the original Gram products.
pub fn blind_kernel_basis_into<'a>(
    observations: ObservationGram<'_>,
    output: &'a mut [Rational128],
    workspace: RankWorkspace<'_>,
) -> Result<BlindKernel<'a>, ObservationError> {
    let gram = observations.matrix();
    let n = gram.rows();
    if output.len() < square(n)? {
        return Err(ObservationError::InsufficientWorkspace);
    }
    let rank = rank_with_certificate(gram, workspace)?;
    let nullity = n - rank.rank();
    let output = &mut output[..n * nullity];
    nullspace_from_rank_into(n, rank, output)?;
    let basis = Rational128Matrix::new(n, nullity, output)?;
    for (i, coordinate) in (0..n)
        .filter(|col| !rank.column_indices.contains(col))
        .enumerate()
    {
        for j in 0..nullity {
            let expected = if i == j {
                Rational128::ONE
            } else {
                Rational128::ZERO
            };
            if value(basis, coordinate, j) != expected {
                return Err(ObservationError::Invariant);
            }
        }
    }
    if !annihilates(gram, basis)? {
        return Err(ObservationError::Invariant);
    }
    Ok(BlindKernel {
        basis,
        horizon: observations.horizon(),
    })
}

/// Independently check an arbitrary supplied complete basis. Verify the Gram
/// rank, the proposed dimension, the basis rank, and the original Gram product.
/// Square P20a rank workspace suffices and is reused for the two rank tests.
pub fn check_blind_kernel_basis(
    observations: ObservationGram<'_>,
    basis: Rational128Matrix<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<bool, ObservationError> {
    let gram = observations.matrix();
    let n = gram.rows();
    if basis.rows() != n || basis.cols() > n {
        return Ok(false);
    }
    let rank = rank_with_certificate(
        gram,
        RankWorkspace {
            integers: workspace.integers,
            indices: workspace.indices,
            rationals: workspace.rationals,
        },
    )?
    .rank();
    if basis.cols() != n - rank || !annihilates(gram, basis)? {
        return Ok(false);
    }
    Ok(rank_with_certificate(basis, workspace)?.rank() == basis.cols())
}

/// First vector in an exact consecutive Krylov sequence.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum KrylovStart {
    /// Begin at the supplied vector `e`, with power zero.
    Vector,
    /// Begin at `K e`, with power one.
    Image,
}

/// Claimed complete Krylov prefix, its Euclidean Gram, and a closing relation.
#[derive(Clone, Copy, Debug)]
pub struct KrylovCertificate<'a> {
    /// Actual consecutive independent vectors as columns, in power order.
    pub basis: Rational128Matrix<'a>,
    /// Euclidean Gram of those columns, in their original order.
    pub gram: Rational128Matrix<'a>,
    /// Coordinates of the image of the last column in the claimed basis.
    pub relation: &'a [Rational128],
    /// Original state-coordinate indices of a nonsingular row minor.
    pub pivot_rows: &'a [usize],
}

/// A checked exact span for all iterates of the declared initial vector.
#[derive(Clone, Copy, Debug)]
pub struct KrylovSpan<'a> {
    certificate: KrylovCertificate<'a>,
    start: KrylovStart,
}

impl<'a> KrylovSpan<'a> {
    /// Exact checked basis, Gram and terminal dependence.
    pub const fn certificate(self) -> KrylovCertificate<'a> {
        self.certificate
    }

    /// Which first power was verified.
    pub const fn start(self) -> KrylovStart {
        self.start
    }

    /// Dimension of the complete generated invariant span.
    pub const fn rank(self) -> usize {
        self.certificate.basis.cols()
    }

    /// Whether this start generates the whole state space, including order zero.
    pub const fn is_cyclic(self) -> bool {
        self.rank() == self.certificate.basis.rows()
    }
}

/// Output and scratch element counts for a state space of the given order.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct KrylovWorkspaceSize {
    /// Capacity for each of the basis-column and Gram output slices.
    pub square: usize,
    /// Capacity for each relation, pivot-row and scratch-index slice.
    pub vector: usize,
    /// Rational scratch capacity for the constructor.
    pub rational_scratch: usize,
}

/// Caller-owned basis, Gram and closing-relation storage.
pub struct KrylovOutput<'a> {
    /// Column-major basis entries, using the original state row order.
    pub basis_columns: &'a mut [Rational128],
    /// Row-major Gram entries.
    pub gram: &'a mut [Rational128],
    pub relation: &'a mut [Rational128],
    pub pivot_rows: &'a mut [usize],
}

/// Temporary rational and index storage for Krylov operations.
pub struct KrylovWorkspace<'a> {
    pub rationals: &'a mut [Rational128],
    pub indices: &'a mut [usize],
}

/// Query constructor requirements before allocating output or scratch.
pub fn krylov_workspace_size(order: usize) -> Result<KrylovWorkspaceSize, ObservationError> {
    let size = capped_krylov_workspace_size(order, order)?;
    Ok(KrylovWorkspaceSize {
        square: size.gram,
        vector: size.vector,
        rational_scratch: size.rational_scratch,
    })
}

/// Output and scratch element counts for a capped Krylov construction.
struct CappedKrylovWorkspaceSize {
    /// Capacity for the basis-column output.
    basis_columns: usize,
    /// Capacity for the Gram output.
    gram: usize,
    /// Capacity for each relation, pivot-row and scratch-index slice.
    vector: usize,
    /// Capacity for the echelon, triangular and next-vector scratch.
    rational_scratch: usize,
}

/// Query the requirements for a state space of order `n` and rank cap `k`.
/// The constructor needs `2*n*k + 2*k*k + n + k` rational entries in total.
fn capped_krylov_workspace_size(
    order: usize,
    rank_cap: usize,
) -> Result<CappedKrylovWorkspaceSize, ObservationError> {
    if rank_cap > order {
        return Err(ObservationError::DimensionMismatch);
    }
    let basis_columns = order.checked_mul(rank_cap).ok_or(WideError::Overflow)?;
    let gram = square(rank_cap)?;
    let rational_scratch = basis_columns
        .checked_add(gram)
        .and_then(|count| count.checked_add(order))
        .ok_or(WideError::Overflow)?;
    Ok(CappedKrylovWorkspaceSize {
        basis_columns,
        gram,
        vector: rank_cap,
        rational_scratch,
    })
}

fn krylov_order(
    transition: Rational128Matrix<'_>,
    initial: &[Rational128],
) -> Result<usize, ObservationError> {
    let order = transition.rows();
    if transition.cols() != order || initial.len() != order {
        return Err(ObservationError::DimensionMismatch);
    }
    Ok(order)
}

fn krylov_row(
    matrix: Rational128Matrix<'_>,
    row: usize,
    coordinate: impl Fn(usize) -> Rational128,
) -> Result<Rational128, WideError> {
    (0..matrix.cols()).try_fold(Rational128::ZERO, |sum, col| {
        sum.checked_add(value(matrix, row, col).checked_mul(coordinate(col))?)
    })
}

fn krylov_start(
    transition: Rational128Matrix<'_>,
    initial: &[Rational128],
    start: KrylovStart,
    row: usize,
) -> Result<Rational128, WideError> {
    match start {
        KrylovStart::Vector => Ok(initial[row]),
        KrylovStart::Image => krylov_row(transition, row, |col| initial[col]),
    }
}

fn krylov_gram_value(
    basis: Rational128Matrix<'_>,
    left: usize,
    right: usize,
) -> Result<Rational128, WideError> {
    (0..basis.rows()).try_fold(Rational128::ZERO, |sum, row| {
        sum.checked_add(value(basis, row, left).checked_mul(value(basis, row, right))?)
    })
}

/// Verify actual start, consecutive iterates, exact Gram, independent
/// columns, and the closing relation which proves the span is complete.
///
/// Scratch requires `r*r` rationals and `r` indices for a claimed
/// `r`-column basis. `None` rejects the mathematical evidence.
pub fn check_krylov_span<'a>(
    transition: Rational128Matrix<'_>,
    initial: &[Rational128],
    start: KrylovStart,
    certificate: KrylovCertificate<'a>,
    workspace: KrylovWorkspace<'_>,
) -> Result<Option<KrylovSpan<'a>>, ObservationError> {
    let order = krylov_order(transition, initial)?;
    let basis = certificate.basis;
    let gram = certificate.gram;
    let rank = basis.cols();
    if basis.rows() != order
        || rank > order
        || gram.rows() != rank
        || gram.cols() != rank
        || certificate.pivot_rows.len() != rank
        || certificate.relation.len() != rank
    {
        return Ok(None);
    }
    if workspace.rationals.len() < square(rank)? || workspace.indices.len() < rank {
        return Err(ObservationError::InsufficientWorkspace);
    }
    for row in 0..order {
        let expected = krylov_start(transition, initial, start, row)?;
        if expected != basis.get(row, 0).unwrap_or(Rational128::ZERO) {
            return Ok(None);
        }
        for column in 0..rank {
            let image = krylov_row(transition, row, |k| value(basis, k, column))?;
            let expected = if column + 1 == rank {
                krylov_row(basis, row, |k| certificate.relation[k])?
            } else {
                value(basis, row, column + 1)
            };
            if image != expected {
                return Ok(None);
            }
        }
    }
    for i in 0..rank {
        for j in i..rank {
            let expected = krylov_gram_value(basis, i, j)?;
            if value(gram, i, j) != expected || value(gram, j, i) != expected {
                return Ok(None);
            }
        }
    }
    for (column, slot) in workspace.indices[..rank].iter_mut().enumerate() {
        *slot = column;
    }
    let minor = RankCertificate {
        row_indices: certificate.pivot_rows,
        column_indices: &workspace.indices[..rank],
        coefficients: &[],
    };
    if check_rank_certificate(basis, minor, workspace.rationals)? != RankVerdict::Verified {
        return Ok(None);
    }
    Ok(Some(KrylovSpan { certificate, start }))
}

fn close_krylov_relation(
    triangular: &[Rational128],
    stride: usize,
    coefficients: &mut [Rational128],
) -> Result<(), WideError> {
    for row in (0..coefficients.len()).rev() {
        for column in row + 1..coefficients.len() {
            coefficients[row] = coefficients[row].checked_sub(
                triangular[column * stride + row].checked_mul(coefficients[column])?,
            )?;
        }
    }
    Ok(())
}

/// Construct the exact generated invariant span by stopping at the first
/// dependent iterate. The constructor independently rechecks the resulting
/// certificate. To opt into a rank cap `k < n`, supply exactly `n*k` basis,
/// `k*k` Gram, `n*k+k*k+n` rational scratch, and `k` relation and pivot
/// entries with at least `k` scratch indices. Another independent iterate
/// past this cap returns `InsufficientWorkspace`. Shape failures precede
/// writes. Discard mutable buffers on incomplete or failed construction.
pub fn krylov_span_into<'a>(
    transition: Rational128Matrix<'_>,
    initial: &[Rational128],
    start: KrylovStart,
    output: KrylovOutput<'a>,
    workspace: KrylovWorkspace<'_>,
) -> Result<KrylovSpan<'a>, ObservationError> {
    let order = krylov_order(transition, initial)?;
    let mut rank_cap = order;
    let candidate = output.relation.len();
    if candidate < order && output.pivot_rows.len() == candidate {
        let need = capped_krylov_workspace_size(order, candidate)?;
        if output.basis_columns.len() == need.basis_columns
            && output.gram.len() == need.gram
            && workspace.rationals.len() == need.rational_scratch
        {
            rank_cap = candidate;
        }
    }
    let exhaustion = if rank_cap == order {
        ObservationError::Invariant
    } else {
        ObservationError::InsufficientWorkspace
    };
    capped_krylov_span_into(transition, initial, start, rank_cap, output, workspace)?
        .ok_or(exhaustion)
}

/// Construct and independently check the complete Krylov span with a caller
/// rank cap. Returns `None` if the next independent iterate exceeds the cap.
/// A cap of zero admits only a zero start. Shape and capacity errors precede
/// writes. Discard mutable buffers on incomplete or failed construction.
fn capped_krylov_span_into<'a>(
    transition: Rational128Matrix<'_>,
    initial: &[Rational128],
    start: KrylovStart,
    rank_cap: usize,
    output: KrylovOutput<'a>,
    workspace: KrylovWorkspace<'_>,
) -> Result<Option<KrylovSpan<'a>>, ObservationError> {
    let order = krylov_order(transition, initial)?;
    let need = capped_krylov_workspace_size(order, rank_cap)?;
    if output.basis_columns.len() < need.basis_columns
        || output.gram.len() < need.gram
        || output.relation.len() < need.vector
        || output.pivot_rows.len() < need.vector
        || workspace.rationals.len() < need.rational_scratch
        || workspace.indices.len() < need.vector
    {
        return Err(ObservationError::InsufficientWorkspace);
    }
    let (echelon, rest) =
        workspace.rationals[..need.rational_scratch].split_at_mut(need.basis_columns);
    let (triangular, next) = rest.split_at_mut(need.gram);
    for (row, slot) in next.iter_mut().enumerate() {
        *slot = krylov_start(transition, initial, start, row)?;
    }

    let mut rank = 0;
    loop {
        if rank < rank_cap {
            output.basis_columns[rank * order..(rank + 1) * order].copy_from_slice(next);
        }
        for i in 0..rank {
            let column = &echelon[i * order..(i + 1) * order];
            let pivot = output.pivot_rows[i];
            if next[pivot] == Rational128::ZERO {
                output.relation[i] = Rational128::ZERO;
                continue;
            }
            let scale = next[pivot].checked_div(column[pivot])?;
            output.relation[i] = scale;
            for (entry, &term) in next.iter_mut().zip(column) {
                *entry = entry.checked_sub(scale.checked_mul(term)?)?;
            }
        }
        let Some(pivot) = next.iter().position(|&entry| entry != Rational128::ZERO) else {
            close_krylov_relation(triangular, rank_cap, &mut output.relation[..rank])?;
            break;
        };
        if rank == rank_cap {
            return Ok(None);
        }
        output.pivot_rows[rank] = pivot;
        echelon[rank * order..(rank + 1) * order].copy_from_slice(next);
        triangular[rank * rank_cap..rank * rank_cap + rank]
            .copy_from_slice(&output.relation[..rank]);
        let last = &output.basis_columns[rank * order..(rank + 1) * order];
        for (row, slot) in next.iter_mut().enumerate() {
            *slot = krylov_row(transition, row, |col| last[col])?;
        }
        rank += 1;
    }

    let basis =
        Rational128Matrix::new(rank, order, &output.basis_columns[..rank * order])?.transpose();
    for i in 0..rank {
        for j in i..rank {
            let entry = krylov_gram_value(basis, i, j)?;
            output.gram[i * rank + j] = entry;
            output.gram[j * rank + i] = entry;
        }
    }
    let certificate = KrylovCertificate {
        basis,
        gram: Rational128Matrix::new(rank, rank, &output.gram[..rank * rank])?,
        relation: &output.relation[..rank],
        pivot_rows: &output.pivot_rows[..rank],
    };
    let checked = check_krylov_span(transition, initial, start, certificate, workspace)?
        .ok_or(ObservationError::Invariant)?;
    Ok(Some(checked))
}
