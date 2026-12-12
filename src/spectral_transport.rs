//! Verified real rank-one spectral transport between physical metric spaces.

use core::fmt;

use crate::elimination::{
    determinant_with_workspace, determinant_workspace_size, is_nonsingular_with_workspace,
    rank_with_certificate, rank_workspace_size, EliminationError, RankWorkspace,
};
use crate::metric::{check_metric_adjoint, PreparedMetric};
use crate::projection::{
    prepare_projection, project_into, projection_workspace_size, ProjectionError,
};
use crate::solve::{factor, solve_factored};
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Which mathematical premise or supplied certificate failed.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum TransportRejection {
    NotSelfAdjoint,
    MapAdjoint,
    SingularMap,
    OrientedDefect { row: usize, column: usize },
    TransportedSource { column: usize },
    DuplicateLevel,
    Eigenspace,
    Orthogonality,
    IncompleteSpectrum,
    StaleSpectrum,
    ResolventResponse,
    NotBelowSpectrum,
}

/// Failure to establish the requested finite spectral statement.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum TransportError {
    DimensionMismatch,
    InsufficientWorkspace,
    AtPole,
    Rejected(TransportRejection),
    Arithmetic(WideError),
    Elimination(EliminationError),
    Projection(ProjectionError),
    Invariant,
}

impl From<WideError> for TransportError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<EliminationError> for TransportError {
    fn from(error: EliminationError) -> Self {
        Self::Elimination(error)
    }
}

impl From<ProjectionError> for TransportError {
    fn from(error: ProjectionError) -> Self {
        Self::Projection(error)
    }
}

impl fmt::Display for TransportError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("spectral transport dimensions differ"),
            Self::InsufficientWorkspace => out.write_str("short spectral transport workspace"),
            Self::AtPole => out.write_str("shift is an operator eigenvalue"),
            Self::Rejected(rejection) => write!(out, "transport evidence rejected: {rejection:?}"),
            Self::Arithmetic(error) => write!(out, "transport arithmetic failed: {error}"),
            Self::Elimination(error) => write!(out, "transport elimination failed: {error}"),
            Self::Projection(error) => write!(out, "transport projection failed: {error}"),
            Self::Invariant => out.write_str("verified spectral transport invariant failed"),
        }
    }
}

impl core::error::Error for TransportError {}

/// An actual linear operator verified self-adjoint in its physical SPD metric.
#[derive(Clone, Copy, Debug)]
pub struct SelfAdjointOperator<'a> {
    operator: Rational128Matrix<'a>,
    metric: PreparedMetric<'a>,
}

impl<'a> SelfAdjointOperator<'a> {
    /// Original matrix of the linear operator, in physical basis coordinates.
    pub const fn operator(self) -> Rational128Matrix<'a> {
        self.operator
    }

    /// Verified physical metric in the same basis coordinates.
    pub const fn metric(self) -> PreparedMetric<'a> {
        self.metric
    }
}

/// Verify `G T = Tᵀ G` using the supplied positive definite physical metric.
pub fn check_self_adjoint_operator<'a>(
    operator: Rational128Matrix<'a>,
    metric: PreparedMetric<'a>,
) -> Result<SelfAdjointOperator<'a>, TransportError> {
    if !check_metric_adjoint(operator, metric, metric, operator)? {
        return Err(TransportError::Rejected(TransportRejection::NotSelfAdjoint));
    }
    Ok(SelfAdjointOperator { operator, metric })
}

/// Supplied transport and its source factors in the original coordinates.
#[derive(Clone, Copy, Debug)]
pub struct RankOneTransportInput<'a> {
    /// `A`, acting on the domain of `D`.
    pub domain: SelfAdjointOperator<'a>,
    /// `B`, acting on the codomain of `D`.
    pub codomain: SelfAdjointOperator<'a>,
    /// Transport `D` from domain to codomain.
    pub map: Rational128Matrix<'a>,
    /// Physical adjoint of `D`, with the reverse orientation.
    pub adjoint: Rational128Matrix<'a>,
    /// Codomain column `g` of the rank-at-most-one defect.
    pub generator: &'a [Rational128],
    /// Domain row `f` of the defect.
    pub source: &'a [Rational128],
    /// Codomain row `h` proposed to equal `f D⁻¹`.
    pub transported_source: &'a [Rational128],
}

/// Exact physical adjoint, inverse, defect, and source identities checked.
#[derive(Clone, Copy, Debug)]
pub struct RankOneTransport<'a> {
    input: RankOneTransportInput<'a>,
}

impl<'a> RankOneTransport<'a> {
    /// Return the original input data whose defining identities were checked.
    pub const fn input(self) -> RankOneTransportInput<'a> {
        self.input
    }

    /// The exact defect rank. It is zero when either source factor vanishes.
    pub fn defect_rank(self) -> usize {
        usize::from(nonzero(self.input.generator) && nonzero(self.input.source))
    }
}

fn value(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the supplied operator")
}

fn nonzero(vector: &[Rational128]) -> bool {
    vector.iter().any(|&entry| entry != Rational128::ZERO)
}

fn dot(left: &[Rational128], right: &[Rational128]) -> Result<Rational128, WideError> {
    let mut total = Rational128::ZERO;
    for (&a, &b) in left.iter().zip(right) {
        total = total.checked_add(a.checked_mul(b)?)?;
    }
    Ok(total)
}

fn product_entry(
    a: Rational128Matrix<'_>,
    b: Rational128Matrix<'_>,
    row: usize,
    col: usize,
) -> Result<Rational128, WideError> {
    let mut total = Rational128::ZERO;
    for k in 0..a.cols() {
        total = total.checked_add(value(a, row, k).checked_mul(value(b, k, col))?)?;
    }
    Ok(total)
}

fn same_matrix(left: Rational128Matrix<'_>, right: Rational128Matrix<'_>) -> bool {
    left.rows() == right.rows()
        && left.cols() == right.cols()
        && (0..left.rows())
            .all(|i| (0..left.cols()).all(|j| value(left, i, j) == value(right, i, j)))
}

/// Verify the oriented identity `B D - D A = g f`, the actual physical adjoint,
/// invertibility of `D`, and `h D = f`. Uses `n*n` integer scratch for the
/// nonsingularity check. It makes no isometry assumption about `D`.
pub fn check_rank_one_transport<'a>(
    input: RankOneTransportInput<'a>,
    integer_scratch: &mut [i128],
) -> Result<RankOneTransport<'a>, TransportError> {
    let a = input.domain.operator();
    let b = input.codomain.operator();
    let n = a.rows();
    if b.rows() != n
        || input.map.rows() != n
        || input.map.cols() != n
        || input.adjoint.rows() != n
        || input.adjoint.cols() != n
        || input.generator.len() != n
        || input.source.len() != n
        || input.transported_source.len() != n
    {
        return Err(TransportError::DimensionMismatch);
    }
    if !check_metric_adjoint(
        input.map,
        input.domain.metric(),
        input.codomain.metric(),
        input.adjoint,
    )? {
        return Err(TransportError::Rejected(TransportRejection::MapAdjoint));
    }
    if !is_nonsingular_with_workspace(input.map, integer_scratch)? {
        return Err(TransportError::Rejected(TransportRejection::SingularMap));
    }
    for i in 0..n {
        for j in 0..n {
            let defect = product_entry(b, input.map, i, j)?
                .checked_sub(product_entry(input.map, a, i, j)?)?;
            if defect != input.generator[i].checked_mul(input.source[j])? {
                return Err(TransportError::Rejected(
                    TransportRejection::OrientedDefect { row: i, column: j },
                ));
            }
        }
    }
    for j in 0..n {
        let mut obtained = Rational128::ZERO;
        for (i, &weight) in input.transported_source.iter().enumerate() {
            obtained = obtained.checked_add(weight.checked_mul(value(input.map, i, j))?)?;
        }
        if obtained != input.source[j] {
            return Err(TransportError::Rejected(
                TransportRejection::TransportedSource { column: j },
            ));
        }
    }
    Ok(RankOneTransport { input })
}

/// Check the exact complementary transport obtained by taking the physical
/// adjoint of the verified oriented defect. In the reverse direction the
/// map is `D†`, the generator is `−G_E⁻¹ fᵀ`, and the source is `gᵀ G_F`.
/// Both separately verified transports remain usable for strict or tie checks.
pub fn check_complementary_transport(
    forward: RankOneTransport<'_>,
    reverse: RankOneTransport<'_>,
) -> Result<bool, TransportError> {
    let forward = forward.input;
    let reverse = reverse.input;
    let ge = forward.domain.metric().original();
    let gf = forward.codomain.metric().original();
    if !same_matrix(forward.domain.operator(), reverse.codomain.operator())
        || !same_matrix(forward.codomain.operator(), reverse.domain.operator())
        || !same_matrix(ge, reverse.codomain.metric().original())
        || !same_matrix(gf, reverse.domain.metric().original())
        || !same_matrix(forward.map, reverse.adjoint)
        || !same_matrix(forward.adjoint, reverse.map)
    {
        return Ok(false);
    }
    for (i, (&f, &dual)) in forward.source.iter().zip(reverse.source).enumerate() {
        let mut generator = Rational128::ZERO;
        let mut source = Rational128::ZERO;
        for (k, (&g, &reverse_g)) in forward.generator.iter().zip(reverse.generator).enumerate() {
            generator = generator.checked_add(value(ge, i, k).checked_mul(reverse_g)?)?;
            source = source.checked_add(g.checked_mul(value(gf, k, i))?)?;
        }
        if generator.checked_add(f)? != Rational128::ZERO || source != dual {
            return Ok(false);
        }
    }
    Ok(true)
}

/// One exact rational level and its proposed whole-eigenspace basis.
#[derive(Clone, Copy, Debug)]
pub struct Eigenspace<'a> {
    pub level: Rational128,
    pub basis: Rational128Matrix<'a>,
}

/// A verified complete rational inventory of an actual physical operator.
#[derive(Clone, Copy, Debug)]
pub struct SpectralInventory<'a> {
    operator: SelfAdjointOperator<'a>,
    levels: &'a [Eigenspace<'a>],
}

impl<'a> SpectralInventory<'a> {
    /// The verified distinct levels, each with a complete original basis.
    pub const fn levels(self) -> &'a [Eigenspace<'a>] {
        self.levels
    }
}

fn check_rank_space(n: usize, rank: &RankWorkspace<'_>) -> Result<(), TransportError> {
    let need = rank_workspace_size(n, n)?;
    if rank.integers.len() < need.integers
        || rank.indices.len() < need.indices
        || rank.rationals.len() < need.rationals
    {
        return Err(TransportError::InsufficientWorkspace);
    }
    Ok(())
}

/// Validate distinct exact levels, original eigenspace equations, independent
/// bases, mutual physical orthogonality, and the total state dimension. The
/// square P20a rank workspace suffices. A complete inventory can only be
/// accepted when the supplied levels and bases span the entire space.
pub fn check_spectral_inventory<'a>(
    operator: SelfAdjointOperator<'a>,
    levels: &'a [Eigenspace<'a>],
    workspace: RankWorkspace<'_>,
) -> Result<SpectralInventory<'a>, TransportError> {
    let original = operator.operator();
    let physical = operator.metric().original();
    let n = original.rows();
    check_rank_space(n, &workspace)?;
    let mut dimension = 0usize;
    for (index, current) in levels.iter().enumerate() {
        let basis = current.basis;
        let k = basis.cols();
        if basis.rows() != n || k == 0 || k > n {
            return Err(TransportError::Rejected(TransportRejection::Eigenspace));
        }
        if levels[..index]
            .iter()
            .any(|earlier| earlier.level == current.level)
        {
            return Err(TransportError::Rejected(TransportRejection::DuplicateLevel));
        }
        dimension = dimension.checked_add(k).ok_or(WideError::Overflow)?;
        if dimension > n {
            return Err(TransportError::Rejected(
                TransportRejection::IncompleteSpectrum,
            ));
        }
        let rank = rank_with_certificate(
            basis,
            RankWorkspace {
                integers: workspace.integers,
                indices: workspace.indices,
                rationals: workspace.rationals,
            },
        )?
        .rank();
        if rank != k {
            return Err(TransportError::Rejected(TransportRejection::Eigenspace));
        }
        let weighted = &mut workspace.rationals[..n * k];
        for i in 0..n {
            for j in 0..k {
                let expected = current.level.checked_mul(value(basis, i, j))?;
                if product_entry(original, basis, i, j)? != expected {
                    return Err(TransportError::Rejected(TransportRejection::Eigenspace));
                }
                weighted[i * k + j] = product_entry(physical, basis, i, j)?;
            }
        }
        let weighted = Rational128Matrix::new(n, k, weighted)?;
        for prior in &levels[..index] {
            let transposed = prior.basis.transpose();
            for i in 0..transposed.rows() {
                for j in 0..k {
                    if product_entry(transposed, weighted, i, j)? != Rational128::ZERO {
                        return Err(TransportError::Rejected(TransportRejection::Orthogonality));
                    }
                }
            }
        }
    }
    if dimension != n {
        return Err(TransportError::Rejected(
            TransportRejection::IncompleteSpectrum,
        ));
    }
    Ok(SpectralInventory { operator, levels })
}

/// Reusable P20a rank and X06 metric projection areas for an eigenspace.
/// Size rank scratch for a basis of shape `n*k`, and use
/// `projection_workspace_size(n,k)` to size the remaining areas.
pub struct SpectralProjectionWorkspace<'a> {
    pub rank: RankWorkspace<'a>,
    pub gram: &'a mut [Rational128],
    pub permutation: &'a mut [usize],
    /// At least the larger of the preparation and application vector budgets.
    pub vectors: &'a mut [Rational128],
}

/// Apply the whole-eigenspace physical projector to supplied coordinates.
/// The result has one rational entry per state coordinate. The verified X06
/// projector checks its range construction and original metric orthogonality.
pub fn project_eigenspace_into(
    spectrum: SpectralInventory<'_>,
    level_index: usize,
    target: &[Rational128],
    output: &mut [Rational128],
    workspace: SpectralProjectionWorkspace<'_>,
) -> Result<(), TransportError> {
    let basis = spectrum
        .levels
        .get(level_index)
        .ok_or(TransportError::DimensionMismatch)?
        .basis;
    let n = basis.rows();
    let k = basis.cols();
    let need = projection_workspace_size(n, k)?;
    if target.len() != n || output.len() != n {
        return Err(TransportError::DimensionMismatch);
    }
    if workspace.gram.len() < need.gram
        || workspace.permutation.len() < need.permutation
        || workspace.vectors.len() < need.apply.max(need.prepare)
    {
        return Err(TransportError::InsufficientWorkspace);
    }
    let projection = prepare_eigenspace_projection(
        spectrum,
        level_index,
        workspace.rank,
        workspace.gram,
        workspace.permutation,
        workspace.vectors,
    )?;
    project_into(&projection, target, output, workspace.vectors)?;
    Ok(())
}

/// Bind a reusable metric projector to one verified spectral level.
/// Use [`crate::projection::project_into`] with the returned factor for each
/// target. The rank, Gram and permutation storage stay borrowed until the
/// factor is dropped. Use [`crate::projection::projection_workspace_size`]
/// for the temporary preparation and application lengths.
pub fn prepare_eigenspace_projection<'a>(
    spectrum: SpectralInventory<'a>,
    level_index: usize,
    rank_workspace: RankWorkspace<'a>,
    gram: &'a mut [Rational128],
    permutation: &'a mut [usize],
    vectors: &mut [Rational128],
) -> Result<crate::projection::PreparedProjection<'a>, TransportError> {
    let basis = spectrum
        .levels
        .get(level_index)
        .ok_or(TransportError::DimensionMismatch)?
        .basis;
    let need = projection_workspace_size(basis.rows(), basis.cols())?;
    if gram.len() < need.gram
        || permutation.len() < need.permutation
        || vectors.len() < need.prepare
    {
        return Err(TransportError::InsufficientWorkspace);
    }
    let rank = rank_with_certificate(basis, rank_workspace)?;
    Ok(prepare_projection(
        basis,
        spectrum.operator.metric(),
        rank,
        gram,
        permutation,
        vectors,
    )?)
}

/// A whole-level signed residue and the actual two channel visibility flags.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GroupedResidue {
    pub level: Rational128,
    pub multiplicity: usize,
    pub value: Rational128,
    pub input_visible: bool,
    pub output_visible: bool,
}

/// Verified residues for every level of an original codomain operator.
#[derive(Clone, Copy, Debug)]
pub struct TransportResidues<'a> {
    groups: &'a [GroupedResidue],
}

impl<'a> TransportResidues<'a> {
    /// All original operator levels, including groups with zero residue.
    pub const fn groups(self) -> &'a [GroupedResidue] {
        self.groups
    }
}

fn check_spectrum_binding(
    transport: RankOneTransport<'_>,
    spectrum: SpectralInventory<'_>,
) -> Result<(), TransportError> {
    let original = transport.input.codomain;
    if !same_matrix(original.operator(), spectrum.operator.operator())
        || !same_matrix(
            original.metric().original(),
            spectrum.operator.metric().original(),
        )
    {
        return Err(TransportError::Rejected(TransportRejection::StaleSpectrum));
    }
    Ok(())
}

/// Construct every grouped residue `h Pβ g`. Each projector is tied to the
/// actual codomain operator and metric. Ample scratch for the largest group
/// suffices. The `projected` vector is reused. Failures can modify scratch and
/// partially write output without certifying the corresponding arrays.
pub fn grouped_transport_residues_into<'a>(
    transport: RankOneTransport<'_>,
    spectrum: SpectralInventory<'_>,
    output: &'a mut [GroupedResidue],
    projected: &mut [Rational128],
    workspace: SpectralProjectionWorkspace<'_>,
) -> Result<TransportResidues<'a>, TransportError> {
    check_spectrum_binding(transport, spectrum)?;
    let n = spectrum.operator.operator().rows();
    if output.len() < spectrum.levels.len() || projected.len() != n {
        return Err(TransportError::DimensionMismatch);
    }
    let largest = spectrum
        .levels
        .iter()
        .map(|space| space.basis.cols())
        .max()
        .unwrap_or(0);
    let need = projection_workspace_size(n, largest)?;
    let need_rank = rank_workspace_size(n, largest)?;
    if workspace.gram.len() < need.gram
        || workspace.permutation.len() < need.permutation
        || workspace.vectors.len() < need.apply.max(need.prepare)
        || workspace.rank.integers.len() < need_rank.integers
        || workspace.rank.indices.len() < need_rank.indices
        || workspace.rank.rationals.len() < need_rank.rationals
    {
        return Err(TransportError::InsufficientWorkspace);
    }
    let h = transport.input.transported_source;
    let g = transport.input.generator;
    for (index, (level, slot)) in spectrum.levels.iter().zip(output.iter_mut()).enumerate() {
        project_eigenspace_into(
            spectrum,
            index,
            g,
            projected,
            SpectralProjectionWorkspace {
                rank: RankWorkspace {
                    integers: workspace.rank.integers,
                    indices: workspace.rank.indices,
                    rationals: workspace.rank.rationals,
                },
                gram: workspace.gram,
                permutation: workspace.permutation,
                vectors: workspace.vectors,
            },
        )?;
        let input_visible = nonzero(projected);
        let multiplicity = level.basis.cols();
        let mut output_visible = false;
        for j in 0..multiplicity {
            let mut coefficient = Rational128::ZERO;
            for (i, &weight) in h.iter().enumerate() {
                coefficient =
                    coefficient.checked_add(weight.checked_mul(value(level.basis, i, j))?)?;
            }
            output_visible |= coefficient != Rational128::ZERO;
        }
        let residue = dot(h, projected)?;
        if (residue != Rational128::ZERO) != (input_visible && output_visible) {
            return Err(TransportError::Invariant);
        }
        *slot = GroupedResidue {
            level: level.level,
            multiplicity,
            value: residue,
            input_visible,
            output_visible,
        };
    }
    Ok(TransportResidues {
        groups: &output[..spectrum.levels.len()],
    })
}

/// Evaluate the full finite grouped response at a regular shift. All actual
/// operator levels remain poles of the strict check, including invisible ones.
pub fn evaluate_transport_residues(
    residues: TransportResidues<'_>,
    shift: Rational128,
) -> Result<Rational128, TransportError> {
    if residues.groups.iter().any(|group| group.level == shift) {
        return Err(TransportError::AtPole);
    }
    let mut total = Rational128::ZERO;
    for group in residues.groups {
        total = total.checked_add(group.value.checked_div(group.level.checked_sub(shift)?)?)?;
    }
    Ok(total)
}

/// Verified determinant and response quantities for one strict resolvent point.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransportResolvent {
    pub source_response: Rational128,
    pub domain_determinant: Rational128,
    pub codomain_determinant: Rational128,
}

fn write_shifted(
    operator: Rational128Matrix<'_>,
    shift: Rational128,
    shifted: &mut [Rational128],
    stride: usize,
) -> Result<(), WideError> {
    let n = operator.rows();
    for i in 0..n {
        for j in 0..n {
            let original = value(operator, i, j);
            shifted[i * stride + j] = if i == j {
                original.checked_sub(shift)?
            } else {
                original
            };
        }
    }
    Ok(())
}

fn shifted_determinant(
    operator: Rational128Matrix<'_>,
    shift: Rational128,
    matrix: &mut [Rational128],
    integers: &mut [i128],
) -> Result<Rational128, TransportError> {
    let n = operator.rows();
    let cells = n.checked_mul(n).ok_or(WideError::Overflow)?;
    let matrix = &mut matrix[..cells];
    write_shifted(operator, shift, matrix, n)?;
    Ok(determinant_with_workspace(
        Rational128Matrix::new(n, n, matrix)?,
        integers,
    )?)
}

fn check_det_workspace(
    order: usize,
    rational_count: usize,
    integer_count: usize,
) -> Result<(), TransportError> {
    let cells = order.checked_mul(order).ok_or(WideError::Overflow)?;
    if rational_count < cells || integer_count < determinant_workspace_size(order)? {
        return Err(TransportError::InsufficientWorkspace);
    }
    Ok(())
}

/// Verify the original strict response equation and exact determinant ratio
/// identity. Scratch needs `n*n` rationals and `n*n+n` integers. A zero
/// codomain determinant rejects the strict resolvent, even for an invisible level.
pub fn check_transport_resolvent(
    transport: RankOneTransport<'_>,
    shift: Rational128,
    response: &[Rational128],
    matrix: &mut [Rational128],
    integers: &mut [i128],
) -> Result<TransportResolvent, TransportError> {
    let input = transport.input;
    let a = input.domain.operator();
    let b = input.codomain.operator();
    let n = b.rows();
    if response.len() != n {
        return Err(TransportError::DimensionMismatch);
    }
    check_det_workspace(n, matrix.len(), integers.len())?;
    let codomain_determinant = shifted_determinant(b, shift, matrix, integers)?;
    if codomain_determinant == Rational128::ZERO {
        return Err(TransportError::AtPole);
    }
    for (i, &expected) in input.generator.iter().enumerate() {
        let mut obtained = Rational128::ZERO;
        for (j, &entry) in response.iter().enumerate() {
            obtained = obtained.checked_add(value(b, i, j).checked_mul(entry)?)?;
        }
        obtained = obtained.checked_sub(shift.checked_mul(response[i])?)?;
        if obtained != expected {
            return Err(TransportError::Rejected(
                TransportRejection::ResolventResponse,
            ));
        }
    }
    let domain_determinant = shifted_determinant(a, shift, matrix, integers)?;
    let source_response = dot(input.transported_source, response)?;
    if Rational128::ONE
        .checked_sub(source_response)?
        .checked_mul(codomain_determinant)?
        != domain_determinant
    {
        return Err(TransportError::Invariant);
    }
    Ok(TransportResolvent {
        source_response,
        domain_determinant,
        codomain_determinant,
    })
}

/// Construct and verify the exact strict response to the original generator.
/// Uses the determinant-check workspace and `n` additional pivot indices.
/// A checked late error can invalidate the output and workspace.
pub fn transport_resolvent_into(
    transport: RankOneTransport<'_>,
    shift: Rational128,
    response: &mut [Rational128],
    matrix: &mut [Rational128],
    integers: &mut [i128],
    rows: &mut [usize],
) -> Result<TransportResolvent, TransportError> {
    let input = transport.input;
    let b = input.codomain.operator();
    let n = b.rows();
    if response.len() != n {
        return Err(TransportError::DimensionMismatch);
    }
    check_det_workspace(n, matrix.len(), integers.len())?;
    if rows.len() < n {
        return Err(TransportError::InsufficientWorkspace);
    }
    let lu = &mut matrix[..n * n];
    let rows = &mut rows[..n];
    write_shifted(b, shift, lu, n)?;
    if !factor(lu, rows)? {
        return Err(TransportError::AtPole);
    }
    solve_factored(lu, rows, |row| input.generator[row], response)?;
    check_transport_resolvent(transport, shift, response, matrix, integers)
}

/// Verify a supplied response strictly below the whole codomain spectrum.
/// A zero-dimensional operator has no lowest level for this query.
pub fn check_below_spectrum_response(
    transport: RankOneTransport<'_>,
    spectrum: SpectralInventory<'_>,
    shift: Rational128,
    response: &[Rational128],
    matrix: &mut [Rational128],
    integers: &mut [i128],
) -> Result<TransportResolvent, TransportError> {
    check_spectrum_binding(transport, spectrum)?;
    if spectrum.levels.is_empty() || spectrum.levels.iter().any(|level| shift >= level.level) {
        return Err(TransportError::Rejected(
            TransportRejection::NotBelowSpectrum,
        ));
    }
    check_transport_resolvent(transport, shift, response, matrix, integers)
}

/// The exact polynomial form of the rank-one determinant identity at one shift.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TransportDeterminants {
    pub domain: Rational128,
    pub codomain: Rational128,
    /// `h adj(B−shift I) g`, including at an operator pole.
    pub adjugate_contraction: Rational128,
}

/// Check the rank-one identity without divisions by the codomain determinant.
/// A bordered `(n+1)`-square determinant verifies the original-coordinate
/// identity even at a tie. Use that order for both workspace lengths.
pub fn check_transport_determinants(
    transport: RankOneTransport<'_>,
    shift: Rational128,
    matrix: &mut [Rational128],
    integers: &mut [i128],
) -> Result<TransportDeterminants, TransportError> {
    let input = transport.input;
    let a = input.domain.operator();
    let b = input.codomain.operator();
    let n = b.rows();
    let order = n.checked_add(1).ok_or(WideError::Overflow)?;
    check_det_workspace(order, matrix.len(), integers.len())?;
    let domain = shifted_determinant(a, shift, matrix, integers)?;
    let codomain = shifted_determinant(b, shift, matrix, integers)?;
    let border = &mut matrix[..order * order];
    write_shifted(b, shift, border, order)?;
    for (i, &entry) in input.generator.iter().enumerate() {
        border[i * order + n] = entry;
    }
    border[n * order..n * order + n].copy_from_slice(input.transported_source);
    border[n * order + n] = Rational128::ONE;
    let bordered =
        determinant_with_workspace(Rational128Matrix::new(order, order, border)?, integers)?;
    if bordered != domain {
        return Err(TransportError::Invariant);
    }
    Ok(TransportDeterminants {
        domain,
        codomain,
        adjugate_contraction: codomain.checked_sub(bordered)?,
    })
}

/// Checked finite coefficients of the supplied predecessor correction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AffineTransferCoefficients {
    pub alpha: Rational128,
    pub gamma: Rational128,
}

/// Check the denominator-free predecessor identity `6a + (2N−1)δ = 0`
/// and construct the coefficients `α = 1−χ(δ)`, `Γ = 1−χ(a)` of the supplied
/// linear correction `χ`. `None` rejects the actual vector identity. A valid
/// result verifies `6Γ + (2N−1)α = 2N+5`. This checks the finite normalized
/// algebra for the supplied data.
pub fn normalized_affine_transfer(
    cutoff: usize,
    delta: &[Rational128],
    correction: &[Rational128],
    functional: &[Rational128],
) -> Result<Option<AffineTransferCoefficients>, TransportError> {
    if delta.len() != correction.len() || delta.len() != functional.len() {
        return Err(TransportError::DimensionMismatch);
    }
    if cutoff == 0 {
        return Err(WideError::InvalidDomain.into());
    }
    let n = i128::try_from(cutoff).map_err(|_| WideError::Overflow)?;
    let weight = n
        .checked_mul(2)
        .and_then(|value| value.checked_sub(1))
        .ok_or(WideError::Overflow)?;
    let rhs = Rational128::from_i128(weight.checked_add(6).ok_or(WideError::Overflow)?);
    let weight = Rational128::from_i128(weight);
    let six = Rational128::from_i128(6);
    for (&a, &d) in correction.iter().zip(delta) {
        if six.checked_mul(a)?.checked_add(weight.checked_mul(d)?)? != Rational128::ZERO {
            return Ok(None);
        }
    }
    let alpha = Rational128::ONE.checked_sub(dot(functional, delta)?)?;
    let gamma = Rational128::ONE.checked_sub(dot(functional, correction)?)?;
    if six
        .checked_mul(gamma)?
        .checked_add(weight.checked_mul(alpha)?)?
        != rhs
    {
        return Err(TransportError::Invariant);
    }
    Ok(Some(AffineTransferCoefficients { alpha, gamma }))
}
