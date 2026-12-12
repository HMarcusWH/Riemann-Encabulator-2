//! Exact Sylvester separation for verified finite generalized eigenvalue pairs.

use core::{fmt, mem};

use crate::charpoly::{
    characteristic_polynomial_into, characteristic_workspace_size, check_characteristic_bezout,
    check_characteristic_polynomial, CharacteristicWorkspace, CharacteristicWorkspaceSize,
    ShiftError, ShiftedForm,
};
use crate::elimination::{
    check_rank_certificate, rank_with_certificate, rank_workspace_size, EliminationError,
    RankCertificate, RankVerdict, RankWorkspace, RankWorkspaceSize,
};
use crate::pencil::GeneralizedPair;
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Caller-owned exact rational or index storage measured in entries.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SylvesterScratch {
    Output,
    Application,
    DenseOperator,
    KernelWitness,
    RankIntegers,
    RankIndices,
    RankRationals,
}

/// A shape, bounded resource, arithmetic, or construction failure.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SylvesterError {
    DimensionMismatch,
    SizeOverflow,
    DenseOrderLimit {
        requested: usize,
        maximum: usize,
    },
    InsufficientWorkspace {
        scratch: SylvesterScratch,
        required: usize,
        available: usize,
    },
    Arithmetic(WideError),
    Rank(EliminationError),
    Invariant,
}

impl From<WideError> for SylvesterError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for SylvesterError {
    fn from(error: EliminationError) -> Self {
        Self::Rank(error)
    }
}

impl fmt::Display for SylvesterError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("Sylvester argument has the wrong shape"),
            Self::SizeOverflow => out.write_str("Sylvester coordinate size overflow"),
            Self::DenseOrderLimit { requested, maximum } => {
                write!(
                    out,
                    "dense order {requested} exceeds the caller limit {maximum}"
                )
            }
            Self::InsufficientWorkspace {
                scratch,
                required,
                available,
            } => {
                write!(
                    out,
                    "{scratch:?} requires {required} entries, got {available}"
                )
            }
            Self::Arithmetic(error) => write!(out, "Sylvester arithmetic failed: {error}"),
            Self::Rank(error) => write!(out, "Sylvester rank failed: {error}"),
            Self::Invariant => out.write_str("Sylvester certificate construction invariant failed"),
        }
    }
}

impl core::error::Error for SylvesterError {}

/// Workspace counts for a dense separation decision and its certificate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SeparationWorkspaceSize {
    /// Product of domain and codomain dimensions, the order of the dense operator.
    pub order: usize,
    pub dense: usize,
    pub kernel: usize,
    pub rank: RankWorkspaceSize,
}

/// Caller-owned areas for the dense separation decision. The returned rank
/// or kernel certificate borrows its corresponding area from this workspace.
pub struct SeparationWorkspace<'a> {
    pub dense: &'a mut [Rational128],
    pub rank: RankWorkspace<'a>,
    pub kernel: &'a mut [Rational128],
}

/// A finite certificate in original physical coordinates.
#[derive(Clone, Copy, Debug)]
pub enum SeparationCertificate<'a> {
    /// Exact full rank of the row-major dense linear operator.
    Separated(RankCertificate<'a>),
    /// A nonzero rectangular matrix annihilated by the Sylvester operator.
    Collision(Rational128Matrix<'a>),
}

/// Outcome of an independent original-coordinate kernel witness check.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum KernelVerdict {
    Verified,
    ZeroWitness,
    NonzeroResidual { row: usize, column: usize },
}

/// Exact samples and ascending determinant coefficients for one pencil.
pub struct PencilPolynomial<'a> {
    /// Distinct sample shifts used for independent determinant checks.
    pub points: &'a [Rational128],
    /// Coefficients in ascending powers for the convention `det(H - tG)`.
    pub coefficients: &'a [Rational128],
}

/// A claim of disjoint spectra using both det(H - tG) polynomials and a
/// nonzero constant Bézout identity in that same shift convention.
pub struct PolynomialSeparation<'a> {
    /// Proposed determinant polynomial of the domain pencil.
    pub domain: PencilPolynomial<'a>,
    /// Proposed determinant polynomial of the codomain pencil.
    pub codomain: PencilPolynomial<'a>,
    /// Ascending coefficients of the multiplier on the domain determinant.
    pub domain_multiplier: &'a [Rational128],
    /// Ascending coefficients of the multiplier on the codomain determinant.
    pub codomain_multiplier: &'a [Rational128],
    /// The nonzero constant claimed by the Bézout identity.
    pub constant: Rational128,
}

/// A Sylvester operator proved invertible by disjoint generalized spectra.
pub struct SeparatedPencils<'a> {
    domain: GeneralizedPair<'a>,
    codomain: GeneralizedPair<'a>,
}

/// Independently check both characteristic polynomials against their
/// supplied physical pencils. The largest pencil dimension determines
/// scratch, with its square in rationals and its order in row indices.
/// A valid Bézout identity proves that the difference of the two transformed
/// operators has no zero eigenvalue. The dense certificate route is
/// available when these polynomial witnesses are absent or exceed capacity.
pub fn check_polynomial_separation<'a>(
    domain: GeneralizedPair<'a>,
    codomain: GeneralizedPair<'a>,
    claim: &PolynomialSeparation<'_>,
    matrix: &mut [Rational128],
    rows: &mut [usize],
) -> Result<Option<SeparatedPencils<'a>>, ShiftError> {
    let Some(p) = check_characteristic_polynomial(
        ShiftedForm::PhysicalMetric(domain),
        claim.domain.points,
        claim.domain.coefficients,
        matrix,
        rows,
    )?
    else {
        return Ok(None);
    };
    let Some(q) = check_characteristic_polynomial(
        ShiftedForm::PhysicalMetric(codomain),
        claim.codomain.points,
        claim.codomain.coefficients,
        matrix,
        rows,
    )?
    else {
        return Ok(None);
    };
    let disjoint = check_characteristic_bezout(
        p,
        q,
        claim.domain_multiplier,
        claim.codomain_multiplier,
        claim.constant,
    )?;
    Ok(disjoint.then_some(SeparatedPencils { domain, codomain }))
}

impl SeparatedPencils<'_> {
    /// Certify that the proposed solution is the unique solution to the
    /// original rectangular Sylvester equation. Each scratch slice needs
    /// one rational entry per cell of the original rectangular matrices.
    pub fn check_solution(
        &self,
        solution: Rational128Matrix<'_>,
        right_hand_side: Rational128Matrix<'_>,
        output: &mut [Rational128],
        scratch: &mut [Rational128],
    ) -> Result<bool, SylvesterError> {
        check_value_shape(right_hand_side, self.domain, self.codomain)?;
        sylvester_apply_into(self.domain, self.codomain, solution, output, scratch)?;
        let width = right_hand_side.cols();
        let cells = extent(right_hand_side.rows(), width)?;
        Ok(output[..cells]
            .iter()
            .enumerate()
            .all(|(index, &entry)| entry == value(right_hand_side, index / width, index % width)))
    }
}

/// Return certificate storage, Bézout work storage, and the reusable
/// characteristic workspace sizes for the two pencil orders. The shared
/// sample grid needs `characteristic.coefficients` entries.
pub fn polynomial_separation_workspace_size(
    domain: usize,
    codomain: usize,
) -> Result<(usize, usize, CharacteristicWorkspaceSize), ShiftError> {
    let characteristic = characteristic_workspace_size(domain.max(codomain))?;
    let coefficient_pair = domain
        .checked_add(codomain)
        .and_then(|total| total.checked_add(2))
        .ok_or(ShiftError::SizeOverflow)?;
    let storage = coefficient_pair
        .checked_mul(2)
        .ok_or(ShiftError::SizeOverflow)?;
    let bezout = coefficient_pair
        .checked_add(characteristic.coefficients)
        .and_then(|row| row.checked_mul(2))
        .ok_or(ShiftError::SizeOverflow)?;
    Ok((storage, bezout, characteristic))
}

/// Construct and check a compact separation certificate without forming
/// the product-dimension operator. A shared grid of distinct shifts has
/// length one plus the larger pencil order, and each determinant uses its
/// required prefix. The resulting evidence borrows the grid and output.
///
/// `Ok(None)` means the determinant polynomials have a common factor. Use
/// [`separation_certificate`] for an original-coordinate collision witness,
/// or to retry when this route exceeds fixed-width arithmetic capacity.
/// Discard partial work data after errors.
pub fn polynomial_separation_into<'a>(
    domain: GeneralizedPair<'_>,
    codomain: GeneralizedPair<'_>,
    points: &'a [Rational128],
    output: &'a mut [Rational128],
    characteristic: CharacteristicWorkspace<'_>,
    bezout: &mut [Rational128],
) -> Result<Option<PolynomialSeparation<'a>>, ShiftError> {
    let (storage, work, size) =
        polynomial_separation_workspace_size(domain.dimension(), codomain.dimension())?;
    if points.len() != size.coefficients {
        return Err(ShiftError::ShiftCount);
    }
    if output.len() < storage
        || bezout.len() < work
        || characteristic.matrix.len() < size.matrix
        || characteristic.integers.len() < size.integers
        || characteristic.indices.len() < size.indices
        || characteristic.interpolation.len() < size.interpolation
    {
        return Err(ShiftError::InsufficientWorkspace);
    }
    let domain_points = &points[..=domain.dimension()];
    let codomain_points = &points[..=codomain.dimension()];
    let (domain_coefficients, remainder) = output[..storage].split_at_mut(domain_points.len());
    let (codomain_coefficients, remainder) = remainder.split_at_mut(codomain_points.len());
    let (domain_multiplier, codomain_multiplier) = remainder.split_at_mut(codomain_points.len());
    let p = characteristic_polynomial_into(
        ShiftedForm::PhysicalMetric(domain),
        domain_points,
        domain_coefficients,
        CharacteristicWorkspace {
            matrix: &mut *characteristic.matrix,
            integers: &mut *characteristic.integers,
            indices: &mut *characteristic.indices,
            interpolation: &mut *characteristic.interpolation,
        },
    )?;
    let q = characteristic_polynomial_into(
        ShiftedForm::PhysicalMetric(codomain),
        codomain_points,
        codomain_coefficients,
        characteristic,
    )?;
    let (first, second) = bezout[..work].split_at_mut(work / 2);
    let mut previous = BezoutRow::new(first, size.coefficients, codomain_points.len());
    let mut current = BezoutRow::new(second, size.coefficients, codomain_points.len());
    previous.remainder[..p.coefficients().len()].copy_from_slice(p.coefficients());
    previous.domain[0] = Rational128::ONE;
    current.remainder[..q.coefficients().len()].copy_from_slice(q.coefficients());
    current.codomain[0] = Rational128::ONE;
    while let Some(degree) = polynomial_degree(current.remainder) {
        if degree == 0 {
            let constant = current.remainder[0];
            domain_multiplier.copy_from_slice(current.domain);
            codomain_multiplier.copy_from_slice(current.codomain);
            let domain_multiplier = polynomial_prefix(domain_multiplier);
            let codomain_multiplier = polynomial_prefix(codomain_multiplier);
            if !check_characteristic_bezout(p, q, domain_multiplier, codomain_multiplier, constant)?
            {
                return Err(ShiftError::Invariant);
            }
            return Ok(Some(PolynomialSeparation {
                domain: PencilPolynomial {
                    points: domain_points,
                    coefficients: p.coefficients(),
                },
                codomain: PencilPolynomial {
                    points: codomain_points,
                    coefficients: q.coefficients(),
                },
                domain_multiplier,
                codomain_multiplier,
                constant,
            }));
        }
        while let Some(leading) = polynomial_degree(previous.remainder).filter(|&n| n >= degree) {
            let scale = previous.remainder[leading].checked_div(current.remainder[degree])?;
            previous.subtract_multiple(&current, leading - degree, scale)?;
        }
        mem::swap(&mut previous, &mut current);
    }
    Ok(None)
}

fn polynomial_degree(coefficients: &[Rational128]) -> Option<usize> {
    coefficients
        .iter()
        .rposition(|&value| value != Rational128::ZERO)
}

fn polynomial_prefix(coefficients: &[Rational128]) -> &[Rational128] {
    &coefficients[..polynomial_degree(coefficients).map_or(0, |degree| degree + 1)]
}

struct BezoutRow<'a> {
    remainder: &'a mut [Rational128],
    domain: &'a mut [Rational128],
    codomain: &'a mut [Rational128],
}

impl<'a> BezoutRow<'a> {
    fn new(storage: &'a mut [Rational128], remainder: usize, domain: usize) -> Self {
        storage.fill(Rational128::ZERO);
        let (remainder, multipliers) = storage.split_at_mut(remainder);
        let (domain, codomain) = multipliers.split_at_mut(domain);
        Self {
            remainder,
            domain,
            codomain,
        }
    }

    fn subtract_multiple(
        &mut self,
        other: &Self,
        shift: usize,
        scale: Rational128,
    ) -> Result<(), ShiftError> {
        for (target, coefficients) in [
            (&mut *self.remainder, &*other.remainder),
            (&mut *self.domain, &*other.domain),
            (&mut *self.codomain, &*other.codomain),
        ] {
            let coefficients = polynomial_prefix(coefficients);
            if coefficients.is_empty() {
                continue;
            }
            let target = target
                .get_mut(shift..)
                .and_then(|target| target.get_mut(..coefficients.len()))
                .ok_or(ShiftError::Invariant)?;
            for (dst, &src) in target.iter_mut().zip(coefficients) {
                *dst = dst.checked_sub(scale.checked_mul(src)?)?;
            }
        }
        Ok(())
    }
}

fn extent(rows: usize, columns: usize) -> Result<usize, SylvesterError> {
    rows.checked_mul(columns)
        .ok_or(SylvesterError::SizeOverflow)
}

fn dense_order(domain: usize, codomain: usize, maximum: usize) -> Result<usize, SylvesterError> {
    let order = extent(domain, codomain)?;
    if order > maximum {
        return Err(SylvesterError::DenseOrderLimit {
            requested: order,
            maximum,
        });
    }
    Ok(order)
}

fn require_space(
    kind: SylvesterScratch,
    need: usize,
    available: usize,
) -> Result<(), SylvesterError> {
    if available < need {
        return Err(SylvesterError::InsufficientWorkspace {
            scratch: kind,
            required: need,
            available,
        });
    }
    Ok(())
}

/// Compute sufficient scratch before allocating caller-owned dense areas. The
/// explicit maximum bounds the coordinate order of all dense entry points.
pub fn separation_workspace_size(
    domain: usize,
    codomain: usize,
    max_dense_order: usize,
) -> Result<SeparationWorkspaceSize, SylvesterError> {
    let order = dense_order(domain, codomain, max_dense_order)?;
    Ok(SeparationWorkspaceSize {
        order,
        dense: extent(order, order)?,
        kernel: order,
        rank: rank_workspace_size(order, order)?,
    })
}

fn value(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the logical matrix")
}

fn check_value_shape(
    matrix: Rational128Matrix<'_>,
    domain: GeneralizedPair<'_>,
    codomain: GeneralizedPair<'_>,
) -> Result<(), SylvesterError> {
    if matrix.rows() != codomain.dimension() || matrix.cols() != domain.dimension() {
        return Err(SylvesterError::DimensionMismatch);
    }
    Ok(())
}

fn left_multiply(
    left: Rational128Matrix<'_>,
    x: Rational128Matrix<'_>,
    work: &mut [Rational128],
) -> Result<(), WideError> {
    let width = x.cols();
    for (row, entries) in work.chunks_exact_mut(width).enumerate() {
        for (column, entry) in entries.iter_mut().enumerate() {
            let mut sum = Rational128::ZERO;
            for k in 0..x.rows() {
                sum = sum.checked_add(value(left, row, k).checked_mul(value(x, k, column))?)?;
            }
            *entry = sum;
        }
    }
    Ok(())
}

fn right_product_entry(
    work_row: &[Rational128],
    right: Rational128Matrix<'_>,
    column: usize,
) -> Result<Rational128, WideError> {
    let mut sum = Rational128::ZERO;
    for (k, &entry) in work_row.iter().enumerate() {
        sum = sum.checked_add(entry.checked_mul(value(right, k, column))?)?;
    }
    Ok(sum)
}

/// Apply `H_codomain V G_domain - G_codomain V H_domain` without forming the
/// dense coordinate operator. `V`, output, and scratch all have `n_o*n_e`
/// elements, with rows in codomain and columns in domain coordinates. Output
/// is row-major. The outputs may be partially written after arithmetic error.
pub fn sylvester_apply_into(
    domain: GeneralizedPair<'_>,
    codomain: GeneralizedPair<'_>,
    v: Rational128Matrix<'_>,
    output: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<(), SylvesterError> {
    check_value_shape(v, domain, codomain)?;
    let width = v.cols();
    let needed = extent(v.rows(), width)?;
    require_space(SylvesterScratch::Output, needed, output.len())?;
    require_space(SylvesterScratch::Application, needed, scratch.len())?;
    if needed == 0 {
        return Ok(());
    }
    let output = &mut output[..needed];
    let scratch = &mut scratch[..needed];
    left_multiply(codomain.form(), v, scratch)?;
    for (entries, work) in output
        .chunks_exact_mut(width)
        .zip(scratch.chunks_exact(width))
    {
        for (column, cell) in entries.iter_mut().enumerate() {
            *cell = right_product_entry(work, domain.metric(), column)?;
        }
    }
    left_multiply(codomain.metric(), v, scratch)?;
    for (entries, work) in output
        .chunks_exact_mut(width)
        .zip(scratch.chunks_exact(width))
    {
        for (column, cell) in entries.iter_mut().enumerate() {
            *cell = cell.checked_sub(right_product_entry(work, domain.form(), column)?)?;
        }
    }
    Ok(())
}

/// Materialize the exact operator with the flattening `(i,j) -> i*n_e+j`.
/// Both its input and its output are expressed in the supplied coordinates.
/// The caller controls the maximum dense coordinate order independently of
/// the supplied output buffer. Checked errors can leave a partial output.
pub fn sylvester_matrix_into<'a>(
    domain: GeneralizedPair<'_>,
    codomain: GeneralizedPair<'_>,
    max_dense_order: usize,
    output: &'a mut [Rational128],
) -> Result<Rational128Matrix<'a>, SylvesterError> {
    let width = domain.dimension();
    let order = dense_order(width, codomain.dimension(), max_dense_order)?;
    let need = extent(order, order)?;
    require_space(SylvesterScratch::DenseOperator, need, output.len())?;
    let output = &mut output[..need];
    if order == 0 {
        return Ok(Rational128Matrix::new(0, 0, output)?);
    }
    for (r, entries) in output.chunks_exact_mut(order).enumerate() {
        let (i, j) = (r / width, r % width);
        for (c, entry) in entries.iter_mut().enumerate() {
            let (k, l) = (c / width, c % width);
            let first = value(codomain.form(), i, k).checked_mul(value(domain.metric(), l, j))?;
            let second = value(codomain.metric(), i, k).checked_mul(value(domain.form(), l, j))?;
            *entry = first.checked_sub(second)?;
        }
    }
    Ok(Rational128Matrix::new(order, order, output)?)
}

/// Check a nonzero annihilated matrix directly in original physical
/// coordinates. Direct contraction uses no scratch or dense operator.
pub fn check_sylvester_kernel_witness(
    domain: GeneralizedPair<'_>,
    codomain: GeneralizedPair<'_>,
    witness: Rational128Matrix<'_>,
) -> Result<KernelVerdict, SylvesterError> {
    check_value_shape(witness, domain, codomain)?;
    if witness.cols() == 0 {
        return Ok(KernelVerdict::ZeroWitness);
    }
    // Find a band containing every nonzero. A diagonal witness then needs
    // only one term per row, with the original contraction order intact.
    let (mut below, mut above) = (0, 0);
    let mut nonzero = false;
    for k in 0..witness.rows() {
        for l in 0..witness.cols() {
            if value(witness, k, l) != Rational128::ZERO {
                nonzero = true;
                below = below.max(k.saturating_sub(l));
                above = above.max(l.saturating_sub(k));
            }
        }
    }
    if !nonzero {
        return Ok(KernelVerdict::ZeroWitness);
    }
    for i in 0..witness.rows() {
        for j in 0..witness.cols() {
            let mut residual = Rational128::ZERO;
            for k in 0..witness.rows() {
                let end = k.saturating_add(above).min(witness.cols() - 1);
                for l in k.saturating_sub(below)..=end {
                    let entry = value(witness, k, l);
                    if entry == Rational128::ZERO {
                        continue;
                    }
                    let first = value(codomain.form(), i, k)
                        .checked_mul(entry)?
                        .checked_mul(value(domain.metric(), l, j))?;
                    let second = value(codomain.metric(), i, k)
                        .checked_mul(entry)?
                        .checked_mul(value(domain.form(), l, j))?;
                    residual = residual.checked_add(first.checked_sub(second)?)?;
                }
            }
            if residual != Rational128::ZERO {
                return Ok(KernelVerdict::NonzeroResidual { row: i, column: j });
            }
        }
    }
    Ok(KernelVerdict::Verified)
}

/// Independently re-create the original operator, verify full rank and check
/// its supplied original-coordinate rank certificate. Scratch for checking the
/// selected minor requires `d*d` rationals for a claimed full rank of order `d`.
pub fn check_separation_certificate(
    domain: GeneralizedPair<'_>,
    codomain: GeneralizedPair<'_>,
    max_dense_order: usize,
    certificate: RankCertificate<'_>,
    dense: &mut [Rational128],
    checker_scratch: &mut [Rational128],
) -> Result<bool, SylvesterError> {
    let order = dense_order(domain.dimension(), codomain.dimension(), max_dense_order)?;
    if certificate.rank() != order
        || certificate.column_indices.len() != order
        || !certificate.coefficients.is_empty()
    {
        return Ok(false);
    }
    require_space(
        SylvesterScratch::RankRationals,
        extent(order, order)?,
        checker_scratch.len(),
    )?;
    let operator = sylvester_matrix_into(domain, codomain, max_dense_order, dense)?;
    Ok(check_rank_certificate(operator, certificate, checker_scratch)? == RankVerdict::Verified)
}

/// Decide generalized spectral separation under the checked symmetric form and
/// positive metric premises. An empty side implies vacuous separation. A
/// collision result carries an original-coordinate kernel witness and checks
/// that witness by direct contraction independently of the dense solve.
pub fn separation_certificate<'a>(
    domain: GeneralizedPair<'_>,
    codomain: GeneralizedPair<'_>,
    max_dense_order: usize,
    workspace: SeparationWorkspace<'a>,
) -> Result<SeparationCertificate<'a>, SylvesterError> {
    let size =
        separation_workspace_size(domain.dimension(), codomain.dimension(), max_dense_order)?;
    require_space(
        SylvesterScratch::DenseOperator,
        size.dense,
        workspace.dense.len(),
    )?;
    require_space(
        SylvesterScratch::KernelWitness,
        size.kernel,
        workspace.kernel.len(),
    )?;
    require_space(
        SylvesterScratch::RankIntegers,
        size.rank.integers,
        workspace.rank.integers.len(),
    )?;
    require_space(
        SylvesterScratch::RankIndices,
        size.rank.indices,
        workspace.rank.indices.len(),
    )?;
    require_space(
        SylvesterScratch::RankRationals,
        size.rank.rationals,
        workspace.rank.rationals.len(),
    )?;
    let operator = sylvester_matrix_into(domain, codomain, max_dense_order, workspace.dense)?;
    let rank = rank_with_certificate(operator, workspace.rank)?;
    if rank.rank() == size.order {
        return Ok(SeparationCertificate::Separated(rank));
    }
    let free_count = size.order - rank.rank();
    let first_free = (0..size.order)
        .find(|i| !rank.column_indices.contains(i))
        .ok_or(SylvesterError::Invariant)?;
    let kernel = &mut workspace.kernel[..size.kernel];
    kernel.fill(Rational128::ZERO);
    // Choosing -1 in the free coordinate avoids negating a possible i128::MIN.
    kernel[first_free] = Rational128::from_i128(-1);
    for (i, &column) in rank.column_indices.iter().enumerate() {
        kernel[column] = rank.coefficients[i * free_count];
    }
    let witness = Rational128Matrix::new(codomain.dimension(), domain.dimension(), kernel)?;
    if check_sylvester_kernel_witness(domain, codomain, witness)? != KernelVerdict::Verified {
        return Err(SylvesterError::Invariant);
    }
    Ok(SeparationCertificate::Collision(witness))
}

#[test]
fn separated_characteristic_polynomials_bind_physical_coordinate_residuals() {
    use crate::{
        inertia::{CongruenceOutput, PivotBlock},
        pencil::check_generalized_pair,
    };
    type Q = Rational128;
    fn check_pair<'a>(form: &'a [Q], metric: &'a [Q]) -> GeneralizedPair<'a> {
        check_generalized_pair(
            Rational128Matrix::new(1, 1, form).unwrap(),
            Rational128Matrix::new(1, 1, metric).unwrap(),
            CongruenceOutput {
                permutation: &mut [0],
                lower: &mut [Q::ZERO],
                pivots: &mut [PivotBlock::Zero],
            },
            RankWorkspace {
                integers: &mut [0; 8],
                indices: &mut [0; 8],
                rationals: &mut [Q::ZERO; 8],
            },
        )
        .unwrap()
    }
    let domain_form = [Q::from_i128(4)];
    let domain_metric = [Q::from_i128(2)];
    let codomain_form = [Q::from_i128(9)];
    let codomain_metric = [Q::from_i128(3)];
    let p = check_pair(&domain_form, &domain_metric);
    let q = check_pair(&codomain_form, &codomain_metric);
    let points = [Q::ZERO, Q::ONE];
    let p_coefficients = [4, -2].map(Q::from_i128);
    let q_coefficients = [9, -3].map(Q::from_i128);
    let mut claim = PolynomialSeparation {
        domain: PencilPolynomial {
            points: &points,
            coefficients: &p_coefficients,
        },
        codomain: PencilPolynomial {
            points: &points,
            coefficients: &q_coefficients,
        },
        domain_multiplier: &[Q::from_i128(-3)],
        codomain_multiplier: &[Q::from_i128(2)],
        constant: Q::from_i128(6),
    };
    let separated = check_polynomial_separation(p, q, &claim, &mut [Q::ZERO], &mut [0])
        .unwrap()
        .unwrap();
    for (rhs, expected) in [(30, true), (31, false)] {
        let solution = [Q::from_i128(5)];
        let value = [Q::from_i128(rhs)];
        assert_eq!(
            separated.check_solution(
                Rational128Matrix::new(1, 1, &solution).unwrap(),
                Rational128Matrix::new(1, 1, &value).unwrap(),
                &mut [Q::ZERO],
                &mut [Q::ZERO],
            ),
            Ok(expected)
        );
    }
    claim = PolynomialSeparation {
        codomain: PencilPolynomial {
            points: &points,
            coefficients: &p_coefficients,
        },
        ..claim
    };
    assert!(
        check_polynomial_separation(p, q, &claim, &mut [Q::ZERO], &mut [0])
            .unwrap()
            .is_none()
    );
}
