//! Finite ground, first-crossing, complement and nesting certificates.

use crate::{
    elimination::determinant_with_workspace,
    spectral_bounds::{
        entry, extent, inertia_of, rank_of, Matrix, SpectralBoundError, SpectralPencil,
        SpectralWorkspace, Q,
    },
    wide::{Rational128, Rational128Matrix, WideError},
};

/// A proposed rational ground level, eigenvector and full kernel basis.
#[derive(Clone, Copy, Debug)]
pub struct GroundClaim<'a> {
    /// The proposed lowest generalized eigenvalue.
    pub level: Rational128,
    /// An actual nonzero generalized eigenvector in the original coordinates.
    pub vector: &'a [Rational128],
    /// Columns spanning the entire kernel of `H − level G`.
    pub kernel: Rational128Matrix<'a>,
}

/// A verified lowest eigenvalue and its complete shifted kernel.
#[derive(Clone, Copy, Debug)]
pub struct CertifiedGround<'a> {
    pencil: SpectralPencil<'a>,
    claim: GroundClaim<'a>,
}

impl<'a> CertifiedGround<'a> {
    /// The actual original-coordinate pencil.
    pub const fn pencil(self) -> SpectralPencil<'a> {
        self.pencil
    }

    /// The checked level, vector and complete kernel columns.
    pub const fn evidence(self) -> GroundClaim<'a> {
        self.claim
    }

    /// The exact ground eigenvalue multiplicity.
    pub const fn multiplicity(self) -> usize {
        self.claim.kernel.cols()
    }
}

pub(crate) fn row_dot(matrix: Matrix<'_>, row: usize, vector: &[Q]) -> Result<Q, WideError> {
    vector
        .iter()
        .enumerate()
        .try_fold(Q::ZERO, |sum, (j, &value)| {
            sum.checked_add(entry(matrix, row, j).checked_mul(value)?)
        })
}

pub(crate) fn product_entry(
    left: Matrix<'_>,
    right: Matrix<'_>,
    i: usize,
    j: usize,
) -> Result<Q, WideError> {
    (0..left.cols()).try_fold(Q::ZERO, |sum, k| {
        sum.checked_add(entry(left, i, k).checked_mul(entry(right, k, j))?)
    })
}

pub(crate) fn product_into<'a>(
    left: Matrix<'_>,
    right: Matrix<'_>,
    scratch: &'a mut [Q],
) -> Result<Matrix<'a>, SpectralBoundError> {
    let rows = left.rows();
    let cols = right.cols();
    let out = scratch
        .get_mut(..extent(rows, cols)?)
        .ok_or(SpectralBoundError::DimensionMismatch)?;
    for i in 0..rows {
        for j in 0..cols {
            out[i * cols + j] = product_entry(left, right, i, j)?;
        }
    }
    Ok(Matrix::new(rows, cols, out)?)
}

pub(crate) fn column_pair(
    left: Matrix<'_>,
    i: usize,
    right: Matrix<'_>,
    j: usize,
) -> Result<Q, WideError> {
    (0..left.rows()).try_fold(Q::ZERO, |sum, k| {
        sum.checked_add(entry(left, k, i).checked_mul(entry(right, k, j))?)
    })
}

fn zero_product(left: Matrix<'_>, right: Matrix<'_>) -> Result<bool, WideError> {
    let transposed = left.transpose();
    for i in 0..left.rows() {
        for j in 0..right.cols() {
            if column_pair(transposed, i, right, j)? != Q::ZERO {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

fn check_kernel(
    matrix: Matrix<'_>,
    basis: Matrix<'_>,
    nullity: usize,
    work: &mut crate::elimination::RankWorkspace<'_>,
) -> Result<bool, SpectralBoundError> {
    Ok(basis.rows() == matrix.cols()
        && basis.cols() == nullity
        && zero_product(matrix, basis)?
        && rank_of(basis, work)? == nullity)
}

/// Verify the nonzero eigenvector, positive semidefinite shift and complete
/// shifted kernel. A false claim returns `Ok(None)`.
pub fn check_ground<'a>(
    pencil: SpectralPencil<'a>,
    claim: GroundClaim<'a>,
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<CertifiedGround<'a>>, SpectralBoundError> {
    let n = pencil.order();
    if claim.vector.len() != n
        || claim.kernel.rows() != n
        || claim.vector.iter().all(|&value| value == Q::ZERO)
    {
        return Ok(None);
    }
    let shifted = pencil.shift_into(claim.level, work.shifted)?;
    for i in 0..n {
        if row_dot(shifted, i, claim.vector)? != Q::ZERO {
            return Ok(None);
        }
    }
    let inertia = inertia_of(shifted, &mut work.factors, &mut work.rank)?;
    if inertia.negative != 0 || !check_kernel(shifted, claim.kernel, inertia.zero, &mut work.rank)?
    {
        return Ok(None);
    }
    Ok(Some(CertifiedGround { pencil, claim }))
}

fn check_restriction(
    parent: Matrix<'_>,
    child: Matrix<'_>,
    embedding: Matrix<'_>,
    scratch: &mut [Q],
) -> Result<bool, SpectralBoundError> {
    let product = product_into(parent, embedding, scratch)?;
    for i in 0..child.rows() {
        for j in i..child.cols() {
            if column_pair(embedding, i, product, j)? != entry(child, i, j) {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

fn check_nesting(
    predecessor: SpectralPencil<'_>,
    successor: SpectralPencil<'_>,
    embedding: Matrix<'_>,
    scratch: &mut [Q],
) -> Result<bool, SpectralBoundError> {
    if predecessor.order().checked_add(1) != Some(successor.order())
        || embedding.rows() != successor.order()
        || embedding.cols() != predecessor.order()
    {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    Ok(
        check_restriction(successor.metric(), predecessor.metric(), embedding, scratch)?
            && check_restriction(successor.form(), predecessor.form(), embedding, scratch)?,
    )
}

/// Verified first negative step for the supplied nested pair.
#[derive(Clone, Copy, Debug)]
pub struct FirstBirth<'a> {
    successor: SpectralPencil<'a>,
    witness: &'a [Rational128],
    witness_energy: Rational128,
}

impl<'a> FirstBirth<'a> {
    /// The actual successor pencil.
    pub const fn successor(self) -> SpectralPencil<'a> {
        self.successor
    }

    /// The verified strict negative witness.
    pub const fn witness(self) -> &'a [Rational128] {
        self.witness
    }

    /// The witness's exact successor energy.
    pub const fn witness_energy(self) -> Rational128 {
        self.witness_energy
    }

    /// Exactly one negative dimension follows from the verified nesting.
    pub const fn negative_index(self) -> usize {
        1
    }
}

/// Check a codimension-one metric and form restriction, predecessor PSD,
/// and strict negative energy on the successor.
///
/// The independently positive predecessor metric proves the embedding is
/// injective once its full metric restriction has been checked.
pub fn check_first_birth<'a>(
    predecessor: SpectralPencil<'_>,
    successor: SpectralPencil<'a>,
    embedding: Rational128Matrix<'_>,
    witness: &'a [Rational128],
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<FirstBirth<'a>>, SpectralBoundError> {
    if witness.len() != successor.order() {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    if !check_nesting(predecessor, successor, embedding, work.shifted)? {
        return Ok(None);
    }
    let witness_energy = successor.form().quadratic(witness)?;
    if witness_energy >= Q::ZERO
        || inertia_of(predecessor.form(), &mut work.factors, &mut work.rank)?.negative != 0
    {
        return Ok(None);
    }
    Ok(Some(FirstBirth {
        successor,
        witness,
        witness_energy,
    }))
}

/// The direction and orthogonality used to certify a whole complement.
#[derive(Clone, Copy, Debug)]
pub enum ComplementLine<'a> {
    /// A negative generalized eigenline with physical metric orthogonality.
    MetricEigenline {
        vector: &'a [Rational128],
        level: Rational128,
    },
    /// A strict negative direction with orthogonality in the form itself.
    FormOrthogonal { vector: &'a [Rational128] },
}

fn restriction_into<'a>(
    basis: Matrix<'_>,
    product: Matrix<'_>,
    out: &'a mut [Q],
) -> Result<Matrix<'a>, SpectralBoundError> {
    let n = basis.cols();
    let out = out
        .get_mut(..extent(n, n)?)
        .ok_or(SpectralBoundError::DimensionMismatch)?;
    for i in 0..n {
        for j in i..n {
            let value = column_pair(basis, i, product, j)?;
            out[i * n + j] = value;
            out[j * n + i] = value;
        }
    }
    Ok(Matrix::new(n, n, out)?)
}

/// Verify a complete orthogonal complement basis and its actual PSD form.
///
/// The metric case checks a strictly negative eigenvalue and its original
/// generalized eigenvector equation. The form case checks strict negative
/// energy and orthogonality in the original form. The full complement basis
/// must have rank `n−1` in either case. A false claim returns `Ok(false)`.
pub fn check_negative_complement(
    pencil: SpectralPencil<'_>,
    line: ComplementLine<'_>,
    basis: Rational128Matrix<'_>,
    work: &mut SpectralWorkspace<'_>,
) -> Result<bool, SpectralBoundError> {
    let n = pencil.order();
    if n.checked_sub(1) != Some(basis.cols()) || basis.rows() != n {
        return Ok(false);
    }
    let (vector, level) = match line {
        ComplementLine::MetricEigenline { vector, level } if level < Q::ZERO => {
            (vector, Some(level))
        }
        ComplementLine::MetricEigenline { .. } => return Ok(false),
        ComplementLine::FormOrthogonal { vector } => (vector, None),
    };
    if vector.len() != n || pencil.form().quadratic(vector)? >= Q::ZERO {
        return Ok(false);
    }
    let normal = work
        .shifted
        .get_mut(..n)
        .ok_or(SpectralBoundError::DimensionMismatch)?;
    for (i, slot) in normal.iter_mut().enumerate() {
        let value = row_dot(pencil.form(), i, vector)?;
        *slot = if let Some(level) = level {
            let metric = row_dot(pencil.metric(), i, vector)?;
            if value != level.checked_mul(metric)? {
                return Ok(false);
            }
            metric
        } else {
            value
        };
    }
    let normal = Matrix::new(n, 1, normal)?;
    for j in 0..basis.cols() {
        if column_pair(normal, 0, basis, j)? != Q::ZERO {
            return Ok(false);
        }
    }
    if rank_of(basis, &mut work.rank)? != basis.cols() {
        return Ok(false);
    }
    let product = product_into(pencil.form(), basis, work.rank.rationals)?;
    let restricted = restriction_into(basis, product, work.shifted)?;
    Ok(inertia_of(restricted, &mut work.factors, &mut work.rank)?.negative == 0)
}

/// Exact nullities and inherited kernel dimension at a verified PSD step.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct KernelStep {
    /// The dimension of the inherited predecessor kernel.
    pub inherited: usize,
    /// The dimension of the entire successor kernel.
    pub successor_nullity: usize,
}

/// Check an actual nested PSD step and the propagation of its full kernel.
///
/// The supplied predecessor basis is checked for its full nullity and range.
/// The mapped columns satisfy the successor's actual homogeneous equations.
pub fn check_kernel_step(
    predecessor: SpectralPencil<'_>,
    successor: SpectralPencil<'_>,
    embedding: Rational128Matrix<'_>,
    predecessor_kernel: Rational128Matrix<'_>,
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<KernelStep>, SpectralBoundError> {
    if !check_nesting(predecessor, successor, embedding, work.shifted)? {
        return Ok(None);
    }
    let old = inertia_of(predecessor.form(), &mut work.factors, &mut work.rank)?;
    if old.negative != 0
        || !check_kernel(
            predecessor.form(),
            predecessor_kernel,
            old.zero,
            &mut work.rank,
        )?
    {
        return Ok(None);
    }
    let new = inertia_of(successor.form(), &mut work.factors, &mut work.rank)?;
    if new.negative != 0 {
        return Ok(None);
    }
    let product = product_into(successor.form(), embedding, work.shifted)?;
    if !zero_product(product, predecessor_kernel)? {
        return Ok(None);
    }
    Ok(Some(KernelStep {
        inherited: old.zero,
        successor_nullity: new.zero,
    }))
}

#[derive(Clone, Copy)]
struct SymmetricPair {
    aa: Q,
    ab: Q,
    bb: Q,
}

impl SymmetricPair {
    fn new(
        form: Matrix<'_>,
        basis: Matrix<'_>,
        scratch: &mut [Q],
    ) -> Result<Self, SpectralBoundError> {
        let product = product_into(form, basis, scratch)?;
        Ok(Self {
            aa: column_pair(basis, 0, product, 0)?,
            ab: column_pair(basis, 0, product, 1)?,
            bb: column_pair(basis, 1, product, 1)?,
        })
    }

    fn determinant(self) -> Result<Q, WideError> {
        self.aa
            .checked_mul(self.bb)?
            .checked_sub(self.ab.checked_mul(self.ab)?)
    }
}

/// Verified depth on an exact two-dimensional subspace.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct NegativePlane {
    /// The strict positive lower bound on negative depth in the metric.
    pub margin: Rational128,
    /// Cross pairing in the actual positive definite metric.
    pub metric_cross: Rational128,
    /// Cross pairing in the actual form.
    pub form_cross: Rational128,
}

/// Verify a negative two-plane with depth `margin > 0` in the actual metric.
///
/// The original form and metric are both restricted to the supplied columns.
/// The full Gram must be positive definite and the margin inequality must
/// hold on the entire plane. Both cross pairings are retained for verifying
/// any orthogonality claims. A valid plane gives negative index at least two.
pub fn check_negative_two_plane(
    pencil: SpectralPencil<'_>,
    basis: Rational128Matrix<'_>,
    margin: Rational128,
    scratch: &mut [Rational128],
) -> Result<Option<NegativePlane>, SpectralBoundError> {
    if basis.rows() != pencil.order() || basis.cols() != 2 {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    if margin <= Q::ZERO || pencil.order() < 2 {
        return Ok(None);
    }
    let gram = SymmetricPair::new(pencil.metric(), basis, scratch)?;
    if gram.aa <= Q::ZERO || gram.determinant()? <= Q::ZERO {
        return Ok(None);
    }
    let form = SymmetricPair::new(pencil.form(), basis, scratch)?;
    let shifted_entry = |form: Q, metric| form.checked_add(margin.checked_mul(metric)?);
    let shifted = SymmetricPair {
        aa: shifted_entry(form.aa, gram.aa)?,
        ab: shifted_entry(form.ab, gram.ab)?,
        bb: shifted_entry(form.bb, gram.bb)?,
    };
    if shifted.aa > Q::ZERO || shifted.bb > Q::ZERO || shifted.determinant()? < Q::ZERO {
        return Ok(None);
    }
    Ok(Some(NegativePlane {
        margin,
        metric_cross: gram.ab,
        form_cross: form.ab,
    }))
}

/// Verify nesting and compute the Gram-corrected one-shell determinant ratio.
///
/// For form determinants `Δ` and metric determinants `ω`, the result is
/// `(Δ_new / Δ_old) * (ω_old / ω_new)`. The predecessor must be regular.
/// A false nesting claim returns `Ok(None)`.
pub fn metric_normalized_shell_scalar(
    predecessor: SpectralPencil<'_>,
    successor: SpectralPencil<'_>,
    embedding: Rational128Matrix<'_>,
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<Rational128>, SpectralBoundError> {
    if !check_nesting(predecessor, successor, embedding, work.shifted)? {
        return Ok(None);
    }
    let old_form = determinant_with_workspace(predecessor.form(), work.rank.integers)?;
    if old_form == Q::ZERO {
        return Err(SpectralBoundError::SingularPredecessor);
    }
    let new_form = determinant_with_workspace(successor.form(), work.rank.integers)?;
    if new_form == Q::ZERO {
        return Ok(Some(Q::ZERO));
    }
    let old_metric = determinant_with_workspace(predecessor.metric(), work.rank.integers)?;
    let new_metric = determinant_with_workspace(successor.metric(), work.rank.integers)?;
    Ok(Some(
        new_form
            .checked_div(old_form)?
            .checked_mul(old_metric.checked_div(new_metric)?)?,
    ))
}
