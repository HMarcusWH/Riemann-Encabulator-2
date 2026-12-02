//! General centered moment kernels, coordinate embeddings and cubic shell geometry.

use core::fmt;

use crate::elimination::{
    rank_with_certificate, rank_workspace_size, EliminationError, RankCertificate, RankWorkspace,
    RankWorkspaceSize,
};
use crate::moment_space::{centered_len, Parity, Q};
use crate::moments::check_boundary_flat;
use crate::solve::{nullspace_from_rank_into, SolveError};
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Which moment rows are imposed on the carrier.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MomentRows<'a> {
    /// Orders `0, …, count-1`, with `count <= 2K+1`.
    Consecutive(usize),
    /// Arbitrary supplied orders. Repeated and opposite-parity rows are allowed.
    Orders(&'a [usize]),
}

impl MomentRows<'_> {
    fn count(self) -> usize {
        match self {
            Self::Consecutive(count) => count,
            Self::Orders(orders) => orders.len(),
        }
    }

    fn order(self, row: usize) -> usize {
        match self {
            Self::Consecutive(_) => row,
            Self::Orders(orders) => orders[row],
        }
    }
}

/// Caller workspace bounds for the moment filtration.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FiltrationWorkspaceSize {
    /// Rational entries needed to construct the reduced constraint matrix.
    pub constraints: usize,
    /// Sufficient output capacity before the rank is known.
    pub basis_capacity: usize,
    /// Scratch for exact rank and verification.
    pub rank: RankWorkspaceSize,
}

/// Workspace for the reduced constraints and the shared rank certificate.
pub struct FiltrationWorkspace<'a> {
    /// Rational buffer for the reduced centered moment rows.
    pub constraints: &'a mut [Rational128],
    /// Exact rank scratch.
    pub rank: RankWorkspace<'a>,
}

/// Complete rank and full centered basis for the selected constraints.
#[derive(Clone, Copy, Debug)]
pub struct MomentFiltration<'a> {
    /// Rank of the moment rows on the selected carrier.
    pub rank: usize,
    /// The complete kernel in centered order. Columns are basis vectors.
    pub basis: Rational128Matrix<'a>,
}

/// Errors from the checked moment filtration and its shared finite solver.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FiltrationError {
    /// A shape, domain or scalar arithmetic error.
    Arithmetic(WideError),
    /// Exact rank construction or verification failed.
    Rank(EliminationError),
    /// Checked nullspace construction failed.
    Kernel(SolveError),
    /// The computed basis failed a rank, free-block or moment identity.
    Verification,
}

impl From<WideError> for FiltrationError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}
impl From<EliminationError> for FiltrationError {
    fn from(error: EliminationError) -> Self {
        Self::Rank(error)
    }
}
impl From<SolveError> for FiltrationError {
    fn from(error: SolveError) -> Self {
        Self::Kernel(error)
    }
}
impl fmt::Display for FiltrationError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => error.fmt(out),
            Self::Rank(error) => error.fmt(out),
            Self::Kernel(error) => error.fmt(out),
            Self::Verification => out.write_str("the moment kernel failed exact verification"),
        }
    }
}
impl core::error::Error for FiltrationError {}

fn extent(rows: usize, columns: usize) -> Result<usize, WideError> {
    rows.checked_mul(columns).ok_or(WideError::Overflow)
}

fn carrier_sizes(
    cutoff: usize,
    parity: Option<Parity>,
    rows: MomentRows<'_>,
) -> Result<(usize, usize), WideError> {
    let ambient = centered_len(cutoff)?;
    if let MomentRows::Consecutive(count) = rows {
        if count > ambient {
            return Err(WideError::InvalidDomain);
        }
    }
    let reduced = match parity {
        None => ambient,
        Some(Parity::Even) => cutoff + 1,
        Some(Parity::Odd) => cutoff,
    };
    Ok((ambient, reduced))
}

/// Return shape-checked scratch extents. `None` selects the full centered carrier.
/// The basis capacity is a safe upper bound. Construction accepts any output
/// that can hold the verified rank-dependent basis.
pub fn filtration_workspace_size(
    cutoff: usize,
    parity: Option<Parity>,
    rows: MomentRows<'_>,
) -> Result<FiltrationWorkspaceSize, FiltrationError> {
    let (ambient, reduced) = carrier_sizes(cutoff, parity, rows)?;
    let rank = rank_workspace_size(rows.count(), reduced)?;
    let capacity_dimension = match (rows, parity) {
        (MomentRows::Consecutive(count), None) => ambient - count,
        (MomentRows::Consecutive(count), Some(Parity::Even)) => {
            reduced.saturating_sub(count / 2 + count % 2)
        }
        (MomentRows::Consecutive(count), Some(Parity::Odd)) => reduced.saturating_sub(count / 2),
        (MomentRows::Orders(_), _) => reduced,
    };
    Ok(FiltrationWorkspaceSize {
        constraints: extent(rows.count(), reduced)?,
        basis_capacity: extent(ambient, capacity_dimension)?,
        rank,
    })
}

fn node_power(n: i128, order: usize) -> Result<i128, WideError> {
    match (n, order) {
        (_, 0) | (1, _) => Ok(1),
        (0, _) => Ok(0),
        (-1, order) => Ok(if order % 2 == 0 { 1 } else { -1 }),
        _ => n
            .checked_pow(u32::try_from(order).map_err(|_| WideError::Overflow)?)
            .ok_or(WideError::Overflow),
    }
}

pub(crate) fn row_entry(
    cutoff: usize,
    parity: Option<Parity>,
    order: usize,
    column: usize,
) -> Result<Q, WideError> {
    let value = match parity {
        None => node_power(column as i128 - cutoff as i128, order)?,
        Some(Parity::Even) if column == 0 => i128::from(order == 0),
        Some(Parity::Even) if order % 2 == 0 => node_power(column as i128, order)?
            .checked_mul(2)
            .ok_or(WideError::Overflow)?,
        Some(Parity::Odd) if order % 2 != 0 => node_power(column as i128 + 1, order)?
            .checked_mul(2)
            .ok_or(WideError::Overflow)?,
        Some(_) => 0,
    };
    Ok(Q::from_i128(value))
}

fn check_reduced_kernel(
    constraints: &[Q],
    reduced: usize,
    certificate: RankCertificate<'_>,
    basis: &[Q],
    free: usize,
) -> Result<bool, WideError> {
    if free == 0 {
        return Ok(true);
    }
    for (i, row) in (0..reduced)
        .filter(|column| !certificate.column_indices.contains(column))
        .enumerate()
    {
        for (column, &value) in basis[row * free..(row + 1) * free].iter().enumerate() {
            if value != Q::from_i128(i128::from(i == column)) {
                return Ok(false);
            }
        }
    }
    for row in constraints.chunks_exact(reduced) {
        for column in 0..free {
            let mut value = Q::ZERO;
            for (i, &entry) in row.iter().enumerate() {
                value = value.checked_add(entry.checked_mul(basis[i * free + column])?)?;
            }
            if value != Q::ZERO {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

fn lift_basis(
    cutoff: usize,
    parity: Parity,
    reduced: usize,
    free: usize,
    basis: &mut [Q],
) -> Result<(), WideError> {
    let bottom = cutoff + usize::from(parity == Parity::Odd);
    basis.copy_within(..reduced * free, bottom * free);
    if parity == Parity::Odd {
        basis[cutoff * free..bottom * free].fill(Q::ZERO);
    }
    for i in 0..cutoff {
        for j in 0..free {
            let reflected = basis[(2 * cutoff - i) * free + j];
            basis[i * free + j] = if parity == Parity::Even {
                reflected
            } else {
                reflected.checked_neg()?
            };
        }
    }
    Ok(())
}

/// Construct and verify the complete moment kernel, with shape `(2K+1) × nullity`.
/// In full consecutive mode the verified rank equals the row count. Arbitrary
/// rows use their actual exact rank. Basis columns are lifted into all centered
/// entries, including the requested parity signs. Only the returned prefix of
/// `out` is used. A late error invalidates scratch and any partially written basis.
pub fn moment_filtration_into<'a>(
    cutoff: usize,
    parity: Option<Parity>,
    rows: MomentRows<'_>,
    out: &'a mut [Rational128],
    workspace: FiltrationWorkspace<'_>,
) -> Result<MomentFiltration<'a>, FiltrationError> {
    let (ambient, reduced) = carrier_sizes(cutoff, parity, rows)?;
    let need = filtration_workspace_size(cutoff, parity, rows)?;
    if workspace.constraints.len() < need.constraints
        || workspace.rank.integers.len() < need.rank.integers
        || workspace.rank.indices.len() < need.rank.indices
        || workspace.rank.rationals.len() < need.rank.rationals
    {
        return Err(WideError::DimensionMismatch.into());
    }
    let constraints = &mut workspace.constraints[..need.constraints];
    if reduced != 0 {
        for (i, storage) in constraints.chunks_exact_mut(reduced).enumerate() {
            for (column, slot) in storage.iter_mut().enumerate() {
                *slot = row_entry(cutoff, parity, rows.order(i), column)?;
            }
        }
    }
    let matrix = Rational128Matrix::new(rows.count(), reduced, constraints)?;
    let certificate = rank_with_certificate(matrix, workspace.rank)?;
    let rank = certificate.rank();
    if matches!((rows, parity), (MomentRows::Consecutive(count), None) if count != rank) {
        return Err(FiltrationError::Verification);
    }
    let free = reduced - rank;
    let written = extent(ambient, free)?;
    if out.len() < written {
        return Err(WideError::DimensionMismatch.into());
    }
    let basis = &mut out[..written];
    if free != 0 {
        let reduced_basis = &mut basis[..extent(reduced, free)?];
        nullspace_from_rank_into(reduced, certificate, reduced_basis)?;
        if !check_reduced_kernel(constraints, reduced, certificate, reduced_basis, free)? {
            return Err(FiltrationError::Verification);
        }
        if let Some(parity) = parity {
            lift_basis(cutoff, parity, reduced, free, basis)?;
        }
    }
    Ok(MomentFiltration {
        rank,
        basis: Rational128Matrix::new(ambient, free, basis)?,
    })
}

fn embedding_offset(small: usize, large: usize) -> Result<usize, WideError> {
    if small % 2 == 0 || large % 2 == 0 || small > large {
        return Err(WideError::DimensionMismatch);
    }
    Ok((large - small) / 2)
}

/// Embed an odd-length centered window into a no-shorter centered window.
/// The coefficient order is unchanged, and padding is exactly zero.
pub fn centered_zero_extend(
    input: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let offset = embedding_offset(input.len(), out.len())?;
    out.fill(Q::ZERO);
    out[offset..offset + input.len()].copy_from_slice(input);
    Ok(())
}

/// Check `Eᵀ large E = small` for the centered zero-extension map `E`.
/// Apply this separately to form and metric for physical energy preservation.
pub fn check_centered_principal_block(
    small: Rational128Matrix<'_>,
    large: Rational128Matrix<'_>,
) -> Result<bool, WideError> {
    if small.rows() != small.cols() || large.rows() != large.cols() {
        return Err(WideError::DimensionMismatch);
    }
    let offset = embedding_offset(small.rows(), large.rows())?;
    Ok((0..small.rows())
        .all(|i| (0..small.cols()).all(|j| small.get(i, j) == large.get(i + offset, j + offset))))
}

/// Check the exact centered principal blocks for an energy form and, if
/// supplied, an independently specified physical metric. The metric tuple is
/// `(small, large)` and must use the identical centered windows as the form.
pub fn check_centered_energy_embedding(
    small: Rational128Matrix<'_>,
    large: Rational128Matrix<'_>,
    metrics: Option<(Rational128Matrix<'_>, Rational128Matrix<'_>)>,
) -> Result<bool, WideError> {
    let form_matches = check_centered_principal_block(small, large)?;
    let metric_matches = if let Some((small_metric, large_metric)) = metrics {
        if small_metric.rows() != small.rows() || large_metric.rows() != large.rows() {
            return Err(WideError::DimensionMismatch);
        }
        check_centered_principal_block(small_metric, large_metric)?
    } else {
        true
    };
    Ok(form_matches && metric_matches)
}

fn cubic_slope(cutoff: usize) -> Result<Q, WideError> {
    centered_len(cutoff)?;
    if cutoff == 0 {
        return Err(WideError::InvalidDomain);
    }
    let k = cutoff as i128;
    let numerator = k
        .checked_mul(k + 1)
        .and_then(|value| value.checked_mul(3))
        .and_then(|value| value.checked_sub(1))
        .ok_or(WideError::Overflow)?;
    Q::new(numerator, 5)
}

fn cubic_value(n: i128, slope: Q) -> Result<Q, WideError> {
    Q::from_i128(n * n)
        .checked_sub(slope)?
        .checked_mul(Q::from_i128(n))
}

/// Write the centered Euclidean projection of `n³` off the index vector `n`.
/// Returns the exact removed coefficient `(3K²+3K-1)/5`. For `K=1` the
/// chart is zero. `K=0` is outside the projected-slope domain.
/// Discard `out` on a late arithmetic error.
pub fn cubic_chart_into(cutoff: usize, out: &mut [Rational128]) -> Result<Rational128, WideError> {
    if out.len() != centered_len(cutoff)? {
        return Err(WideError::DimensionMismatch);
    }
    let slope = cubic_slope(cutoff)?;
    for (i, value) in out.iter_mut().enumerate() {
        *value = cubic_value(i as i128 - cutoff as i128, slope)?;
    }
    Ok(slope)
}

/// Check every coordinate of the orthogonal centered cubic and its first
/// three vanishing moments. For `K>=2` the cubic is nonzero.
pub fn check_cubic_chart(cutoff: usize, supplied: &[Rational128]) -> Result<bool, WideError> {
    if supplied.len() != centered_len(cutoff)? {
        return Err(WideError::DimensionMismatch);
    }
    let slope = cubic_slope(cutoff)?;
    for (i, &value) in supplied.iter().enumerate() {
        if value != cubic_value(i as i128 - cutoff as i128, slope)? {
            return Ok(false);
        }
    }
    check_boundary_flat(supplied)
}

/// Four centered successor buffers for the one-step cubic quotient.
pub struct CubicShellOutput<'a> {
    /// Even boundary-flat orthogonal shell with quotient normalization.
    pub even_shell: &'a mut [Rational128],
    /// Odd boundary-flat orthogonal shell with the cubic's exterior values.
    pub odd_shell: &'a mut [Rational128],
    /// Cubic minus odd shell, supported on the predecessor window.
    pub cubic_correction: &'a mut [Rational128],
    /// Index times even shell minus odd shell, supported on the predecessor.
    pub transport_correction: &'a mut [Rational128],
}

/// Build the canonical one-step shells at successor `N+1` and verify
/// `cubic_correction = -((2N-1)/6) * transport_correction` coordinate by coordinate.
/// The even shell has the cubic's outer coordinate after multiplying by the
/// index, matching the odd shell. Restrictions are the appropriate predecessor
/// normal polynomials. Returns the positive ratio `(2N-1)/6`.
/// Every buffer has exact length `2(N+1)+1`. `N>=1`. A late error invalidates buffers.
pub fn cubic_shell_corrections_into(
    predecessor: usize,
    out: CubicShellOutput<'_>,
) -> Result<Rational128, WideError> {
    if predecessor == 0 {
        return Err(WideError::InvalidDomain);
    }
    let cutoff = predecessor.checked_add(1).ok_or(WideError::Overflow)?;
    let length = centered_len(cutoff)?;
    if [
        out.even_shell.len(),
        out.odd_shell.len(),
        out.cubic_correction.len(),
        out.transport_correction.len(),
    ] != [length; 4]
    {
        return Err(WideError::DimensionMismatch);
    }
    let n = predecessor as i128;
    let k = cutoff as i128;
    let ratio = Q::new(2 * n - 1, 6)?;
    let slope = cubic_slope(cutoff)?;
    let outer_even = Q::from_i128(k * k).checked_sub(slope)?;
    let even_quadratic = Q::from_i128(-6).checked_div(Q::from_i128(2 * n - 1))?;
    let centered_count = Q::from_i128(2 * n + 1);
    let second_moment = Q::new(n * (n + 1), 3)?.checked_mul(centered_count)?;
    let even_constant = even_quadratic
        .checked_mul(second_moment)?
        .checked_add(Q::from_i128(2).checked_mul(outer_even)?)?
        .checked_div(centered_count)?
        .checked_neg()?;
    let odd_linear = Q::from_i128(-2 * k * k)
        .checked_mul(outer_even)?
        .checked_div(second_moment)?;
    let negative_ratio = ratio.checked_neg()?;
    for i in 0..length {
        let index = i as i128 - k;
        let index_scalar = Q::from_i128(index);
        let (even, odd) = if index.abs() == k {
            (outer_even, index_scalar.checked_mul(outer_even)?)
        } else {
            (
                even_constant
                    .checked_add(even_quadratic.checked_mul(Q::from_i128(index * index))?)?,
                odd_linear.checked_mul(index_scalar)?,
            )
        };
        let cubic_correction = cubic_value(index, slope)?.checked_sub(odd)?;
        let transport_correction = index_scalar.checked_mul(even)?.checked_sub(odd)?;
        if cubic_correction != negative_ratio.checked_mul(transport_correction)? {
            return Err(WideError::InvalidDomain);
        }
        out.even_shell[i] = even;
        out.odd_shell[i] = odd;
        out.cubic_correction[i] = cubic_correction;
        out.transport_correction[i] = transport_correction;
    }
    for values in [
        &*out.even_shell,
        &*out.odd_shell,
        &*out.cubic_correction,
        &*out.transport_correction,
    ] {
        if !check_boundary_flat(values)? {
            return Err(WideError::InvalidDomain);
        }
    }
    // The odd shell has the same exterior values as the cubic by construction.
    for position in [0, length - 1] {
        if out.cubic_correction[position] != Q::ZERO
            || out.transport_correction[position] != Q::ZERO
        {
            return Err(WideError::InvalidDomain);
        }
    }
    Ok(ratio)
}
