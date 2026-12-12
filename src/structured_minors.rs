//! Checked signed Cauchy–Binet and triangular Jacobi decompositions.

use core::fmt;

use crate::elimination::{
    determinant_with_workspace, determinant_workspace_size, EliminationError, RankWorkspace,
};
use crate::inertia::{
    symmetric_congruence_into, CongruenceOutput, Inertia, InertiaError, PivotBlock,
};
use crate::wide::{Rational128, Rational128Matrix, WideError};

type Q = Rational128;

/// Errors from finite structured-minor checks.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum StructuredError {
    /// A shape, domain or checked arithmetic step failed.
    Arithmetic(WideError),
    /// A determinant could not be evaluated in the selected exact profile.
    Determinant(EliminationError),
    /// Symmetric factorization or its certificate was rejected.
    Inertia(InertiaError),
    /// The number of subsets exceeds the caller's declared enumeration limit.
    SubsetLimit,
    /// An actual leading principal minor is zero.
    SingularLeadingMinor,
    /// An original-coordinate formula or checked inertia failed verification.
    Verification,
}

impl From<WideError> for StructuredError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}
impl From<EliminationError> for StructuredError {
    fn from(error: EliminationError) -> Self {
        Self::Determinant(error)
    }
}
impl From<InertiaError> for StructuredError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}
impl fmt::Display for StructuredError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => error.fmt(out),
            Self::Determinant(error) => error.fmt(out),
            Self::Inertia(error) => error.fmt(out),
            Self::SubsetLimit => out.write_str("the subset count exceeds the enumeration limit"),
            Self::SingularLeadingMinor => out.write_str("a leading principal minor is zero"),
            Self::Verification => {
                out.write_str("the structured identity failed exact verification")
            }
        }
    }
}
impl core::error::Error for StructuredError {}

fn extent(n: usize) -> Result<usize, WideError> {
    n.checked_mul(n).ok_or(WideError::Overflow)
}

fn entry(matrix: Rational128Matrix<'_>, row: usize, column: usize) -> Q {
    matrix.get(row, column).expect("validated matrix index")
}

fn bounded_subsets(n: usize, r: usize, limit: usize) -> Result<usize, StructuredError> {
    if r > n {
        return Ok(0);
    }
    if limit == 0 {
        return Err(StructuredError::SubsetLimit);
    }
    let short = r.min(n - r);
    let mut count = 1_u128;
    for i in 1..=short {
        // Both factors fit usize, so their product fits u128 on supported targets.
        count = count * (n - short + i) as u128 / i as u128;
        if count > limit as u128 {
            return Err(StructuredError::SubsetLimit);
        }
    }
    Ok(count as usize)
}

fn active_rows(weights: &[Q]) -> impl DoubleEndedIterator<Item = usize> + '_ {
    weights
        .iter()
        .enumerate()
        .filter_map(|(row, &weight)| (weight != Q::ZERO).then_some(row))
}

fn next_active_subset(indices: &mut [usize], weights: &[Q]) -> bool {
    for (i, last) in (0..indices.len()).rev().zip(active_rows(weights).rev()) {
        if indices[i] < last {
            let start = indices[i] + 1;
            for (slot, row) in indices[i..].iter_mut().zip(active_rows(&weights[start..])) {
                *slot = start + row;
            }
            return true;
        }
    }
    false
}

/// Caller-owned scratch for a Cauchy–Binet evaluation on `r` columns.
pub struct CauchyBinetWorkspace<'a> {
    /// `r²` entries reused for the direct Gram and each selected minor.
    pub matrix: &'a mut [Rational128],
    /// `elimination::determinant_workspace_size(r)` signed integer entries.
    pub determinant: &'a mut [i128],
    /// `r` entries for the row subset.
    pub rows: &'a mut [usize],
}

/// Exact values from both sides of the finite signed Cauchy–Binet identity.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CauchyBinet {
    /// The direct determinant of the weighted Gram.
    pub gram_determinant: Rational128,
    /// The sum of squared selected determinants with signed weight products.
    pub minor_sum: Rational128,
    /// The number of row subsets, including those with zero weight.
    pub subset_count: usize,
    /// Exact equality of the two independently computed sides.
    pub identity_holds: bool,
}

/// Check `det(C^T diag(w) C) = Σ det(C_I)^2 ∏_(i in I) w_i`.
/// Signed weights are allowed. The empty minor contributes one. If there are
/// fewer rows than columns the subset sum is empty. Scratch sizes and the
/// subset limit are checked before writes. Discard scratch on a late error.
pub fn diagonal_cauchy_binet(
    columns: Rational128Matrix<'_>,
    weights: &[Rational128],
    max_subsets: usize,
    workspace: CauchyBinetWorkspace<'_>,
) -> Result<CauchyBinet, StructuredError> {
    let (n, r) = (columns.rows(), columns.cols());
    let cells = extent(r)?;
    if weights.len() != n
        || workspace.matrix.len() < cells
        || workspace.determinant.len() < determinant_workspace_size(r)?
        || workspace.rows.len() < r
    {
        return Err(WideError::DimensionMismatch.into());
    }
    let count = bounded_subsets(n, r, max_subsets)?;
    let matrix = &mut workspace.matrix[..cells];
    for i in 0..r {
        for j in i..r {
            let mut gram = Q::ZERO;
            for (row, &weight) in weights
                .iter()
                .enumerate()
                .filter(|(_, weight)| **weight != Q::ZERO)
            {
                gram = gram.checked_add(
                    weight
                        .checked_mul(entry(columns, row, i))?
                        .checked_mul(entry(columns, row, j))?,
                )?;
            }
            matrix[i * r + j] = gram;
            matrix[j * r + i] = gram;
        }
    }
    let direct =
        determinant_with_workspace(Rational128Matrix::new(r, r, matrix)?, workspace.determinant)?;
    let subset = &mut workspace.rows[..r];
    let mut sum = Q::ZERO;
    if active_rows(weights).count() >= r {
        for (slot, row) in subset.iter_mut().zip(active_rows(weights)) {
            *slot = row;
        }
        loop {
            let mut weight = Q::ONE;
            for (i, &row) in subset.iter().enumerate() {
                weight = weight.checked_mul(weights[row])?;
                for j in 0..r {
                    matrix[i * r + j] = entry(columns, row, j);
                }
            }
            let det = determinant_with_workspace(
                Rational128Matrix::new(r, r, matrix)?,
                workspace.determinant,
            )?;
            sum = sum.checked_add(weight.checked_mul(det)?.checked_mul(det)?)?;
            if !next_active_subset(subset, weights) {
                break;
            }
        }
    }
    Ok(CauchyBinet {
        gram_determinant: direct,
        minor_sum: sum,
        subset_count: count,
        identity_holds: direct == sum,
    })
}

/// Caller-owned result arrays for triangular Jacobi decomposition.
pub struct JacobiOutput<'a> {
    /// Row-major square of orthogonal columns.
    pub vectors: &'a mut [Rational128],
    /// All `d+1` leading determinants including `D_0 = 1`.
    pub leading_minors: &'a mut [Rational128],
    /// The `d` quadratic values of the columns.
    pub energies: &'a mut [Rational128],
}

/// Checked Jacobi outputs, including the actual leading-minor sign predicate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Jacobi {
    /// Inertia of the original symmetric form.
    pub inertia: Inertia,
    /// Every signed leading minor `(-1)^(r(r-1)/2) D_r` is strictly positive.
    pub alternating_leading_minors: bool,
}

/// Check and construct the triangular last-adjugate-column Jacobi splitting.
/// Every nonempty leading principal determinant must be nonzero. The result
/// columns are in the original coordinates and energy `k` is `D_k D_(k+1)`.
/// Output extents are exact. Use `inertia::congruence_workspace_size` for the
/// factor and rank buffers. Discard mutable buffers on a late error.
pub fn jacobi_split_into(
    form: Rational128Matrix<'_>,
    out: JacobiOutput<'_>,
    factors: CongruenceOutput<'_>,
    scratch: RankWorkspace<'_>,
) -> Result<Jacobi, StructuredError> {
    let d = form.rows();
    if form.cols() != d
        || out.vectors.len() != extent(d)?
        || out.leading_minors.len() != d.checked_add(1).ok_or(WideError::Overflow)?
        || out.energies.len() != d
    {
        return Err(WideError::DimensionMismatch.into());
    }
    let certified = symmetric_congruence_into(form, factors, scratch)?;
    let factor = certified.certificate();
    if factor.permutation.iter().copied().ne(0..d)
        || factor
            .pivots
            .iter()
            .any(|kind| !matches!(kind, PivotBlock::Scalar(_)))
    {
        return Err(StructuredError::SingularLeadingMinor);
    }
    out.leading_minors[0] = Q::ONE;
    out.vectors.fill(Q::ZERO);
    let mut alternating = true;
    for (k, pivot) in factor.pivots.iter().enumerate() {
        let PivotBlock::Scalar(pivot) = *pivot else {
            return Err(StructuredError::SingularLeadingMinor);
        };
        let previous = out.leading_minors[k];
        let current = previous.checked_mul(pivot)?;
        out.leading_minors[k + 1] = current;
        alternating &= if (k + 1) % 4 <= 1 {
            current > Q::ZERO
        } else {
            current < Q::ZERO
        };
        out.vectors[k * d + k] = previous;
        out.energies[k] = previous.checked_mul(current)?;
        for i in (0..k).rev() {
            let mut value = Q::ZERO;
            for j in i + 1..=k {
                value = value
                    .checked_sub(factor.lower[j * d + i].checked_mul(out.vectors[j * d + k])?)?;
            }
            out.vectors[i * d + k] = value;
        }
        // The adjugate column is uniquely determined by the verified original
        // leading block equation. It is orthogonal to all earlier columns.
        for i in 0..=k {
            let mut value = Q::ZERO;
            for j in 0..=k {
                value =
                    value.checked_add(entry(form, i, j).checked_mul(out.vectors[j * d + k])?)?;
            }
            if value != if i == k { current } else { Q::ZERO } {
                return Err(StructuredError::Verification);
            }
        }
    }
    Ok(Jacobi {
        inertia: certified.inertia(),
        alternating_leading_minors: alternating,
    })
}
