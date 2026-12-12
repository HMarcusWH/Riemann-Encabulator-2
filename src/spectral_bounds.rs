//! Exact eigenvalue comparisons and brackets for symmetric rational pencils.
//!
//! ```
//! use riemann_encabulator::{
//!     elimination::RankWorkspace, inertia::{CongruenceOutput, PivotBlock}, metric::prepare_metric,
//!     spectral_bounds::{bracket_eigenvalue, EigenvalueTie, SpectralPencil, SpectralWorkspace},
//!     wide::{Rational128 as Q, Rational128Matrix as Matrix},
//! };
//!
//! let metric_entries = [Q::from_i128(2)];
//! let form_entries = [Q::from_i128(-6)];
//! let mut metric_permutation = [0];
//! let mut metric_lower = [Q::ZERO];
//! let mut metric_pivots = [PivotBlock::Zero];
//! let metric = prepare_metric(
//!     Matrix::new(1, 1, &metric_entries)?,
//!     CongruenceOutput {
//!         permutation: &mut metric_permutation, lower: &mut metric_lower, pivots: &mut metric_pivots,
//!     },
//!     RankWorkspace { integers: &mut [0], indices: &mut [0; 2], rationals: &mut [Q::ZERO] },
//! )?;
//! let pencil = SpectralPencil::new(Matrix::new(1, 1, &form_entries)?, metric)?;
//! let mut work = SpectralWorkspace {
//!     shifted: &mut [Q::ZERO],
//!     factors: CongruenceOutput {
//!         permutation: &mut [0], lower: &mut [Q::ZERO], pivots: &mut [PivotBlock::Zero],
//!     },
//!     rank: RankWorkspace { integers: &mut [0; 2], indices: &mut [0; 2], rationals: &mut [Q::ZERO] },
//! };
//! let result = bracket_eigenvalue(pencil, 1, Q::from_i128(-4), Q::from_i128(-2), 8, &mut work)?;
//! assert_eq!((result.lower, result.upper), (Q::from_i128(-3), Q::from_i128(-3)));
//! assert_eq!(result.tie, Some(EigenvalueTie { first: 1, last: 1 }));
//! # Ok::<(), Box<dyn core::error::Error>>(())
//! ```

use core::fmt;

use crate::{
    elimination::{
        determinant_workspace_size, rank_with_certificate, EliminationError, RankWorkspace,
    },
    inertia::{
        congruence_workspace_size, inertia_from_certificate, symmetric_congruence_into,
        CongruenceCertificate, CongruenceOutput, CongruenceWorkspaceSize, Inertia, InertiaError,
    },
    metric::PreparedMetric,
    wide::{Rational128, Rational128Matrix, WideError},
};

pub(crate) type Q = Rational128;
pub(crate) type Matrix<'a> = Rational128Matrix<'a>;

/// A checked symmetric form in a supplied positive definite metric.
#[derive(Clone, Copy, Debug)]
pub struct SpectralPencil<'a> {
    form: Matrix<'a>,
    metric: PreparedMetric<'a>,
}

impl<'a> SpectralPencil<'a> {
    /// Bind the actual symmetric form to its independently prepared metric.
    pub fn new(form: Matrix<'a>, metric: PreparedMetric<'a>) -> Result<Self, SpectralBoundError> {
        if form.rows() != metric.original().rows() || form.cols() != form.rows() {
            return Err(SpectralBoundError::DimensionMismatch);
        }
        if !form.is_symmetric() {
            return Err(SpectralBoundError::NotSymmetric);
        }
        Ok(Self { form, metric })
    }

    /// Dimension of the common coordinate space.
    pub const fn order(self) -> usize {
        self.form.rows()
    }

    /// The original-coordinate form.
    pub const fn form(self) -> Matrix<'a> {
        self.form
    }

    /// The original-coordinate positive definite Gram matrix.
    pub const fn metric(self) -> Matrix<'a> {
        self.metric.original()
    }

    pub(crate) fn shift_into(
        self,
        shift: Q,
        out: &mut [Q],
    ) -> Result<Matrix<'_>, SpectralBoundError> {
        let n = self.order();
        let out = out
            .get_mut(..extent(n, n)?)
            .ok_or(SpectralBoundError::DimensionMismatch)?;
        for i in 0..n {
            for j in i..n {
                let value = entry(self.form(), i, j).checked_sub(shift.checked_mul(entry(
                    self.metric(),
                    i,
                    j,
                ))?)?;
                out[i * n + j] = value;
                out[j * n + i] = value;
            }
        }
        Ok(Matrix::new(n, n, out)?)
    }
}

/// A dimension, premise, workspace, or exact arithmetic error.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SpectralBoundError {
    /// Incompatible input sizes or insufficient caller scratch.
    DimensionMismatch,
    /// The supplied form is asymmetric.
    NotSymmetric,
    /// A one-based eigenvalue index is outside the supplied pencil.
    InvalidIndex,
    /// The proposed endpoints do not enclose the selected eigenvalue.
    InvalidBracket,
    /// A metric-normalized determinant ratio has a singular predecessor.
    SingularPredecessor,
    /// Bounded rational arithmetic could not complete.
    Arithmetic(WideError),
    /// A shared exact congruence operation failed.
    Inertia(InertiaError),
    /// A shared exact rank or determinant operation failed.
    Elimination(EliminationError),
}

impl fmt::Display for SpectralBoundError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => {
                out.write_str("spectral dimensions or workspace do not agree")
            }
            Self::NotSymmetric => out.write_str("spectral form must be symmetric"),
            Self::InvalidIndex => out.write_str("eigenvalue index is outside the pencil"),
            Self::InvalidBracket => {
                out.write_str("endpoints do not enclose the selected eigenvalue")
            }
            Self::SingularPredecessor => out.write_str("the predecessor determinant is zero"),
            Self::Arithmetic(error) => error.fmt(out),
            Self::Inertia(error) => error.fmt(out),
            Self::Elimination(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for SpectralBoundError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Arithmetic(error) => Some(error),
            Self::Inertia(error) => Some(error),
            Self::Elimination(error) => Some(error),
            _ => None,
        }
    }
}

impl From<WideError> for SpectralBoundError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<InertiaError> for SpectralBoundError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl From<EliminationError> for SpectralBoundError {
    fn from(error: EliminationError) -> Self {
        Self::Elimination(error)
    }
}

/// Sufficient entry counts for a pencil of the given order.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SpectralWorkspaceSize {
    /// Rationals for the shifted form or restriction products.
    pub shifted: usize,
    /// Shared exact factor outputs and scratch, including determinant row scales.
    pub congruence: CongruenceWorkspaceSize,
}

/// Caller-owned scratch, reusable across shifts and finite restrictions.
/// These arrays may hold intermediate data after any outcome.
pub struct SpectralWorkspace<'a> {
    /// Rational temporary matrix entries.
    pub shifted: &'a mut [Rational128],
    /// Exact congruence factor outputs used as working storage.
    pub factors: CongruenceOutput<'a>,
    /// Exact elimination working storage.
    pub rank: RankWorkspace<'a>,
}

/// Compute the workspace sizes for the largest order in a spectral operation.
pub fn spectral_workspace_size(order: usize) -> Result<SpectralWorkspaceSize, SpectralBoundError> {
    let mut congruence = congruence_workspace_size(order)?;
    congruence.scratch.integers = congruence
        .scratch
        .integers
        .max(determinant_workspace_size(order)?);
    Ok(SpectralWorkspaceSize {
        shifted: extent(order, order)?,
        congruence,
    })
}

pub(crate) fn entry(matrix: Matrix<'_>, row: usize, column: usize) -> Q {
    matrix.get(row, column).expect("checked matrix index")
}

pub(crate) fn extent(rows: usize, columns: usize) -> Result<usize, WideError> {
    rows.checked_mul(columns).ok_or(WideError::Overflow)
}

pub(crate) fn reborrow_rank<'a>(workspace: &'a mut RankWorkspace<'_>) -> RankWorkspace<'a> {
    RankWorkspace {
        integers: workspace.integers,
        indices: workspace.indices,
        rationals: workspace.rationals,
    }
}

pub(crate) fn rank_of(
    matrix: Matrix<'_>,
    work: &mut RankWorkspace<'_>,
) -> Result<usize, SpectralBoundError> {
    Ok(rank_with_certificate(matrix, reborrow_rank(work))?.rank())
}

pub(crate) fn inertia_of(
    matrix: Matrix<'_>,
    factors: &mut CongruenceOutput<'_>,
    rank: &mut RankWorkspace<'_>,
) -> Result<Inertia, SpectralBoundError> {
    Ok(symmetric_congruence_into(
        matrix,
        CongruenceOutput {
            permutation: factors.permutation,
            lower: factors.lower,
            pivots: factors.pivots,
        },
        reborrow_rank(rank),
    )?
    .inertia())
}

/// Indices occupied by an eigenvalue exactly equal to a tested threshold.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct EigenvalueTie {
    /// First one-based index of this eigenvalue.
    pub first: usize,
    /// Last one-based index of this eigenvalue.
    pub last: usize,
}

/// Position of a selected eigenvalue relative to a threshold.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EigenvaluePosition {
    /// The selected eigenvalue is below the threshold.
    Below,
    /// The selected eigenvalue equals the threshold at this index range.
    Equal(EigenvalueTie),
    /// The selected eigenvalue is above the threshold.
    Above,
}

/// Verified inertia of the actual shifted pencil `H − threshold G`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ShiftedInertia {
    threshold: Rational128,
    inertia: Inertia,
}

impl ShiftedInertia {
    /// The rational threshold used in the original-coordinate shift.
    pub const fn threshold(self) -> Rational128 {
        self.threshold
    }

    /// Numbers of eigenvalues above, below, and at the threshold.
    pub const fn inertia(self) -> Inertia {
        self.inertia
    }

    /// Compare a one-based ascending eigenvalue index to the threshold.
    pub fn position(self, index: usize) -> Result<EigenvaluePosition, SpectralBoundError> {
        let Inertia {
            positive,
            negative,
            zero,
        } = self.inertia;
        if index == 0 || index > positive + negative + zero {
            return Err(SpectralBoundError::InvalidIndex);
        }
        if index <= negative {
            Ok(EigenvaluePosition::Below)
        } else if index <= negative + zero {
            Ok(EigenvaluePosition::Equal(EigenvalueTie {
                first: negative + 1,
                last: negative + zero,
            }))
        } else {
            Ok(EigenvaluePosition::Above)
        }
    }
}

/// Compute and verify the inertia of the actual shifted symmetric form.
pub fn shifted_inertia(
    pencil: SpectralPencil<'_>,
    threshold: Rational128,
    work: &mut SpectralWorkspace<'_>,
) -> Result<ShiftedInertia, SpectralBoundError> {
    let shifted = pencil.shift_into(threshold, work.shifted)?;
    let inertia = inertia_of(shifted, &mut work.factors, &mut work.rank)?;
    Ok(ShiftedInertia { threshold, inertia })
}

/// Verify an external congruence certificate against the actual shifted form.
pub fn check_shifted_inertia(
    pencil: SpectralPencil<'_>,
    threshold: Rational128,
    certificate: CongruenceCertificate<'_>,
    shifted: &mut [Rational128],
    rank: RankWorkspace<'_>,
) -> Result<ShiftedInertia, SpectralBoundError> {
    let actual = pencil.shift_into(threshold, shifted)?;
    let inertia = inertia_from_certificate(actual, certificate, rank)?;
    Ok(ShiftedInertia { threshold, inertia })
}

/// A certified closed interval for one ascending generalized eigenvalue.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct EigenvalueBracket {
    /// Checked lower endpoint.
    pub lower: Rational128,
    /// Checked upper endpoint.
    pub upper: Rational128,
    /// Number of exact midpoint trials, excluding the initial endpoints.
    pub iterations: usize,
    /// The exact tied index range when the endpoints have collapsed.
    pub tie: Option<EigenvalueTie>,
}

fn midpoint(lower: Q, upper: Q) -> Result<Q, WideError> {
    let two = Q::from_i128(2);
    match lower.checked_add(upper) {
        Ok(sum) => sum.checked_div(two),
        Err(WideError::Overflow) => lower.checked_div(two)?.checked_add(upper.checked_div(two)?),
        Err(error) => Err(error),
    }
}

fn exact_bracket(level: Q, iterations: usize, tie: EigenvalueTie) -> EigenvalueBracket {
    EigenvalueBracket {
        lower: level,
        upper: level,
        iterations,
        tie: Some(tie),
    }
}

/// Verify an initial enclosure and refine it by at most `budget` exact trials.
///
/// The returned interval is closed, including when the budget is zero.
/// A verified equality collapses the interval and records its full index tie.
/// Arithmetic and workspace errors return no certificate. Scratch is reused
/// for the two endpoints and successive midpoints.
pub fn bracket_eigenvalue(
    pencil: SpectralPencil<'_>,
    index: usize,
    mut lower: Rational128,
    mut upper: Rational128,
    budget: usize,
    work: &mut SpectralWorkspace<'_>,
) -> Result<EigenvalueBracket, SpectralBoundError> {
    if index == 0 || index > pencil.order() {
        return Err(SpectralBoundError::InvalidIndex);
    }
    if lower > upper {
        return Err(SpectralBoundError::InvalidBracket);
    }
    match shifted_inertia(pencil, lower, work)?.position(index)? {
        EigenvaluePosition::Below => return Err(SpectralBoundError::InvalidBracket),
        EigenvaluePosition::Equal(tie) => return Ok(exact_bracket(lower, 0, tie)),
        EigenvaluePosition::Above => {}
    }
    if lower == upper {
        return Err(SpectralBoundError::InvalidBracket);
    }
    match shifted_inertia(pencil, upper, work)?.position(index)? {
        EigenvaluePosition::Below => {}
        EigenvaluePosition::Equal(tie) => return Ok(exact_bracket(upper, 0, tie)),
        EigenvaluePosition::Above => return Err(SpectralBoundError::InvalidBracket),
    }
    for iteration in 0..budget {
        let level = midpoint(lower, upper)?;
        match shifted_inertia(pencil, level, work)?.position(index)? {
            EigenvaluePosition::Below => upper = level,
            EigenvaluePosition::Equal(tie) => return Ok(exact_bracket(level, iteration + 1, tie)),
            EigenvaluePosition::Above => lower = level,
        }
    }
    Ok(EigenvalueBracket {
        lower,
        upper,
        iterations: budget,
        tie: None,
    })
}

/// Verify and refine a common enclosure for sorted, one-based eigenvalue
/// ranks. Duplicates are allowed. Each occupied interval uses one inertia
/// evaluation per refinement round, irrespective of how many ranks it holds.
/// The budget is the maximum number of rounds for each result. Supply one
/// output slot per request, in request order. No additional interval workspace
/// is required. A failure invalidates the output.
pub fn bracket_eigenvalues_into(
    pencil: SpectralPencil<'_>,
    indices: &[usize],
    lower: Rational128,
    upper: Rational128,
    budget: usize,
    out: &mut [EigenvalueBracket],
    work: &mut SpectralWorkspace<'_>,
) -> Result<(), SpectralBoundError> {
    if out.len() != indices.len() {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    if lower > upper {
        return Err(SpectralBoundError::InvalidBracket);
    }
    if indices.first() == Some(&0)
        || indices.last().is_some_and(|&index| index > pencil.order())
        || indices.windows(2).any(|pair| pair[0] > pair[1])
    {
        return Err(SpectralBoundError::InvalidIndex);
    }
    if indices.is_empty() {
        return Ok(());
    }
    let open = EigenvalueBracket {
        lower,
        upper,
        iterations: 0,
        tie: None,
    };
    let start = shifted_inertia(pencil, lower, work)?;
    for (&index, slot) in indices.iter().zip(out.iter_mut()) {
        *slot = match start.position(index)? {
            EigenvaluePosition::Below => return Err(SpectralBoundError::InvalidBracket),
            EigenvaluePosition::Equal(tie) => exact_bracket(lower, 0, tie),
            EigenvaluePosition::Above => open,
        };
    }
    if out.iter().all(|slot| slot.tie.is_some()) {
        return Ok(());
    }
    if lower == upper {
        return Err(SpectralBoundError::InvalidBracket);
    }
    let end = shifted_inertia(pencil, upper, work)?;
    for (&index, slot) in indices
        .iter()
        .zip(out.iter_mut())
        .filter(|(_, slot)| slot.tie.is_none())
    {
        match end.position(index)? {
            EigenvaluePosition::Below => {}
            EigenvaluePosition::Equal(tie) => *slot = exact_bracket(upper, 0, tie),
            EigenvaluePosition::Above => return Err(SpectralBoundError::InvalidBracket),
        }
    }
    for iteration in 0..budget {
        // At a fixed depth, intervals are ordered disjoint interiors. Among
        // unresolved sorted ranks, each occupied interval forms one group.
        let mut interval = None;
        for (&index, slot) in indices
            .iter()
            .zip(out.iter_mut())
            .filter(|(_, slot)| slot.tie.is_none())
        {
            let bounds = (slot.lower, slot.upper);
            let (level, inertia) = match interval {
                Some((previous, level, inertia)) if previous == bounds => (level, inertia),
                _ => {
                    let level = midpoint(bounds.0, bounds.1)?;
                    let inertia = shifted_inertia(pencil, level, work)?;
                    interval = Some((bounds, level, inertia));
                    (level, inertia)
                }
            };
            slot.iterations = iteration + 1;
            match inertia.position(index)? {
                EigenvaluePosition::Below => slot.upper = level,
                EigenvaluePosition::Equal(tie) => *slot = exact_bracket(level, iteration + 1, tie),
                EigenvaluePosition::Above => slot.lower = level,
            }
        }
        if interval.is_none() {
            break;
        }
    }
    Ok(())
}

#[test]
fn shared_inertia_matches_scalar_brackets_with_multiplicities() {
    use crate::{inertia::PivotBlock, metric::prepare_metric};
    let identity = [1, 0, 0, 0, 1, 0, 0, 0, 1].map(Q::from_i128);
    let form = [2, 0, 0, 0, 2, 0, 0, 0, 3].map(Q::from_i128);
    let mut permutation = [0; 3];
    let mut lower = [Q::ZERO; 9];
    let mut pivots = [PivotBlock::Zero; 3];
    let metric = prepare_metric(
        Matrix::new(3, 3, &identity).unwrap(),
        CongruenceOutput {
            permutation: &mut permutation,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        RankWorkspace {
            integers: &mut [0; 32],
            indices: &mut [0; 32],
            rationals: &mut [Q::ZERO; 32],
        },
    )
    .unwrap();
    let pencil = SpectralPencil::new(Matrix::new(3, 3, &form).unwrap(), metric).unwrap();
    let mut work = SpectralWorkspace {
        shifted: &mut [Q::ZERO; 9],
        factors: CongruenceOutput {
            permutation: &mut [0; 3],
            lower: &mut [Q::ZERO; 9],
            pivots: &mut [PivotBlock::Zero; 3],
        },
        rank: RankWorkspace {
            integers: &mut [0; 32],
            indices: &mut [0; 32],
            rationals: &mut [Q::ZERO; 32],
        },
    };
    for (lower, upper) in [(0, 4), (2, 3), (2, 4)] {
        let (lower, upper) = (Q::from_i128(lower), Q::from_i128(upper));
        let ranks = [1, 2, 2, 3];
        let expected = ranks
            .map(|index| bracket_eigenvalue(pencil, index, lower, upper, 8, &mut work).unwrap());
        let mut observed = [expected[0]; 4];
        bracket_eigenvalues_into(pencil, &ranks, lower, upper, 8, &mut observed, &mut work)
            .unwrap();
        assert_eq!(observed, expected);
    }
}
