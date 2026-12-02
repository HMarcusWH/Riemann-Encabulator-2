//! Exact finite source inequalities on supplied pencils and actual pairings.

use crate::spectral_bounds::{
    entry, inertia_of, shifted_inertia, Matrix, SpectralBoundError, SpectralPencil,
    SpectralWorkspace, Q,
};
use crate::{
    filtered_half::centered_index_poincare,
    ground::{column_pair, product_entry, product_into, row_dot, CertifiedGround},
    moments::{centered_moment, check_boundary_flat},
    schur_construct::dot,
    wide::{Rational128, Rational128Matrix},
};

/// Exact one-level evidence and its checked source inequality.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct OneNegativeLevel {
    /// The common strictly negative level.
    pub level: Rational128,
    /// Its full spectral multiplicity.
    pub multiplicity: usize,
    /// Original metric pairing of the shifted source with its input.
    pub source_pairing: Rational128,
    /// The checked lower bound on the source energy.
    pub lower_bound: Rational128,
    /// Original form energy of the source.
    pub source_energy: Rational128,
}

/// Verify that the supplied ground occupies the entire negative spectrum,
/// then check the source relation and one-level inequality.
///
/// The actual form and Gram come from the verified ground. In those
/// coordinates the source relation is `Gg = (H − alpha G)y`.
/// `alpha <= level < 0` is required. A failed claim returns `Ok(None)`.
pub fn one_negative_level(
    ground: CertifiedGround<'_>,
    alpha: Rational128,
    input: &[Rational128],
    source: &[Rational128],
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<OneNegativeLevel>, SpectralBoundError> {
    let pencil = ground.pencil();
    let n = pencil.order();
    if input.len() != n || source.len() != n {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    let level = ground.evidence().level;
    if level >= Q::ZERO || alpha > level {
        return Ok(None);
    }
    let mut source_pairing = Q::ZERO;
    for (i, &weight) in input.iter().enumerate() {
        let dual_source = row_dot(pencil.metric(), i, source)?;
        let expected = row_dot(pencil.form(), i, input)?
            .checked_sub(alpha.checked_mul(row_dot(pencil.metric(), i, input)?)?)?;
        if dual_source != expected {
            return Ok(None);
        }
        source_pairing = source_pairing.checked_add(weight.checked_mul(dual_source)?)?;
    }
    let multiplicity = ground.multiplicity();
    if shifted_inertia(pencil, Q::ZERO, work)?.inertia().negative != multiplicity {
        return Ok(None);
    }
    let lower_bound = if alpha == level {
        Q::ZERO
    } else {
        level
            .checked_mul(level.checked_sub(alpha)?)?
            .checked_mul(source_pairing)?
    };
    let source_energy = pencil.form().quadratic(source)?;
    if lower_bound > source_energy {
        return Ok(None);
    }
    Ok(Some(OneNegativeLevel {
        level,
        multiplicity,
        source_pairing,
        lower_bound,
        source_energy,
    }))
}

/// Actual coordinate maps and linear functionals for a rank-one parity defect.
#[derive(Clone, Copy, Debug)]
pub struct ParityTransport<'a> {
    /// Transport `D` from the selected coordinates to the other sector.
    pub map: Rational128Matrix<'a>,
    /// Selected-sector operator `T_s` with `G_s T_s = H_s`.
    pub selected_operator: Rational128Matrix<'a>,
    /// Opposite-sector generator `g`.
    pub generator: &'a [Rational128],
    /// Selected-sector source row `S`.
    pub source: &'a [Rational128],
    /// Selected-sector moment row given by `gᵀ G_o D`.
    pub fourth_moment: &'a [Rational128],
}

/// Checked source coercivity with a certified whole-sector lower floor.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ParityGap {
    /// Strict or nonnegative gap from the selected level to the certified floor.
    pub gap: Rational128,
    /// Actual opposite-metric squared norm of the transported ground.
    pub transported_squared: Rational128,
    /// Ground source functional.
    pub source: Rational128,
    /// Ground fourth-moment functional.
    pub fourth_moment: Rational128,
    /// The certified lower bound on the oriented source pairing.
    pub lower_bound: Rational128,
    /// Actual oriented source pairing.
    pub source_pairing: Rational128,
}

fn transport_shapes(
    selected: SpectralPencil<'_>,
    opposite: SpectralPencil<'_>,
    transport: ParityTransport<'_>,
) -> Result<(), SpectralBoundError> {
    let (n, m) = (selected.order(), opposite.order());
    if transport.map.rows() != m
        || transport.map.cols() != n
        || transport.selected_operator.rows() != n
        || transport.selected_operator.cols() != n
        || transport.generator.len() != m
        || transport.source.len() != n
        || transport.fourth_moment.len() != n
    {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    Ok(())
}

fn check_transport(
    selected: SpectralPencil<'_>,
    opposite: SpectralPencil<'_>,
    transport: ParityTransport<'_>,
    scratch: &mut [Q],
) -> Result<bool, SpectralBoundError> {
    for i in 0..selected.order() {
        for j in 0..selected.order() {
            if product_entry(selected.metric(), transport.selected_operator, i, j)?
                != entry(selected.form(), i, j)
            {
                return Ok(false);
            }
        }
    }
    let dual_map = product_into(opposite.metric(), transport.map, scratch)?;
    for i in 0..opposite.order() {
        let generator = row_dot(opposite.metric(), i, transport.generator)?;
        for (j, &source) in transport.source.iter().enumerate() {
            let actual = product_entry(opposite.form(), transport.map, i, j)?
                .checked_sub(product_entry(dual_map, transport.selected_operator, i, j)?)?;
            if actual != generator.checked_mul(source)? {
                return Ok(false);
            }
        }
    }
    for (j, &expected) in transport.fourth_moment.iter().enumerate() {
        let mut moment = Q::ZERO;
        for (i, &generator) in transport.generator.iter().enumerate() {
            moment = moment.checked_add(generator.checked_mul(entry(dual_map, i, j))?)?;
        }
        if moment != expected {
            return Ok(false);
        }
    }
    Ok(true)
}

fn parity_gap(
    selected: CertifiedGround<'_>,
    opposite: SpectralPencil<'_>,
    floor: Q,
    transport: ParityTransport<'_>,
    strict: bool,
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<ParityGap>, SpectralBoundError> {
    let ground = selected.evidence();
    transport_shapes(selected.pencil(), opposite, transport)?;
    if floor < ground.level
        || (strict && floor == ground.level)
        || shifted_inertia(opposite, floor, work)?.inertia().negative != 0
        || !check_transport(selected.pencil(), opposite, transport, work.shifted)?
    {
        return Ok(None);
    }
    let mapped = work
        .shifted
        .get_mut(..opposite.order())
        .ok_or(SpectralBoundError::DimensionMismatch)?;
    for (i, value) in mapped.iter_mut().enumerate() {
        *value = row_dot(transport.map, i, ground.vector)?;
    }
    if mapped.iter().all(|&value| value == Q::ZERO) {
        return Ok(None);
    }
    let transported_squared = opposite.metric().quadratic(mapped)?;
    let source = dot(transport.source, ground.vector)?;
    let fourth_moment = dot(transport.fourth_moment, ground.vector)?;
    let source_pairing = source.checked_mul(fourth_moment)?;
    let energy = opposite.form().quadratic(mapped)?;
    let gap = floor.checked_sub(ground.level)?;
    let lower_bound = gap.checked_mul(transported_squared)?;
    if transported_squared <= Q::ZERO
        || (strict && lower_bound <= Q::ZERO)
        || energy
            != ground
                .level
                .checked_mul(transported_squared)?
                .checked_add(source_pairing)?
        || lower_bound > source_pairing
    {
        return Ok(None);
    }
    Ok(Some(ParityGap {
        gap,
        transported_squared,
        source,
        fourth_moment,
        lower_bound,
        source_pairing,
    }))
}

/// Check whole-sector floor, actual transport, and oriented source coercivity.
///
/// The full coordinate identity is checked in dual form
/// `H_o D − G_o D T_s = (G_o g) S`. The bound requires a strict gap and
/// an actual nonzero transported ground vector.
pub fn parity_gap_source(
    selected: CertifiedGround<'_>,
    opposite: SpectralPencil<'_>,
    floor: Rational128,
    transport: ParityTransport<'_>,
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<ParityGap>, SpectralBoundError> {
    parity_gap(selected, opposite, floor, transport, true, work)
}

/// Complete physical coefficient frames for the centered even and odd carriers.
#[derive(Clone, Copy, Debug)]
pub struct CenteredParityMaps<'a> {
    /// Physical even frame, in centered coefficient order.
    pub even: Rational128Matrix<'a>,
    /// Physical odd frame, on the same centered grid.
    pub odd: Rational128Matrix<'a>,
}

/// The verified centered-index parity gap and squared comparison.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CenteredParityGap {
    /// Witnessed source and fourth-moment coupling.
    pub parity: ParityGap,
    /// Squared norm of the original physical even vector.
    pub norm_squared: Rational128,
    /// Square of the nonnegative gap multiplied by the squared norm.
    pub bound_squared: Rational128,
    /// Square of four times the magnitude of the source-moment product.
    pub source_squared: Rational128,
}

fn check_centered_frame(
    frame: Matrix<'_>,
    metric: Matrix<'_>,
    moment: Option<&[Q]>,
    scratch: &mut [Q],
) -> Result<bool, SpectralBoundError> {
    for j in 0..frame.cols() {
        for (i, slot) in scratch.iter_mut().enumerate() {
            let value = entry(frame, i, j);
            let reflected = entry(frame, frame.rows() - 1 - i, j);
            if moment.is_some() {
                if value != reflected {
                    return Ok(false);
                }
            } else if value != reflected.checked_neg()? {
                return Ok(false);
            }
            *slot = value;
        }
        if !check_boundary_flat(scratch)? {
            return Ok(false);
        }
        if let Some(moment) = moment {
            if centered_moment(scratch, 4)? != moment[j] {
                return Ok(false);
            }
        }
        for i in 0..=j {
            if column_pair(frame, i, frame, j)? != entry(metric, i, j) {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Verify the centered-index source bound on complete actual even/odd frames.
///
/// Both frames must cover the boundary-flat parity spaces on one odd grid
/// of radius at least two. This checks every physical Gram entry, the
/// centered-index transport, and the actual fourth moment. A certified
/// nonnegative gap is allowed. The centered scratch needs one rational per
/// coefficient for the X14 zero-sum norm check.
pub fn centered_parity_gap_source(
    selected: CertifiedGround<'_>,
    opposite: SpectralPencil<'_>,
    floor: Rational128,
    transport: ParityTransport<'_>,
    maps: CenteredParityMaps<'_>,
    centered: &mut [Rational128],
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<CenteredParityGap>, SpectralBoundError> {
    transport_shapes(selected.pencil(), opposite, transport)?;
    let size = maps.even.rows();
    if size < 5
        || size % 2 == 0
        || maps.odd.rows() != size
        || maps.even.cols() != selected.pencil().order()
        || maps.odd.cols() != opposite.order()
    {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    let cutoff = size / 2;
    if maps.even.cols() != cutoff - 1 || maps.odd.cols() != cutoff - 1 {
        return Ok(None);
    }
    let centered = centered
        .get_mut(..size)
        .ok_or(SpectralBoundError::DimensionMismatch)?;
    if !check_centered_frame(
        maps.even,
        selected.pencil().metric(),
        Some(transport.fourth_moment),
        centered,
    )? || !check_centered_frame(maps.odd, opposite.metric(), None, centered)?
    {
        return Ok(None);
    }
    for i in 0..size {
        let index = Q::from_i128(i as i128 - cutoff as i128);
        for j in 0..maps.even.cols() {
            if product_entry(maps.odd, transport.map, i, j)?
                != index.checked_mul(entry(maps.even, i, j))?
            {
                return Ok(None);
            }
        }
    }
    let Some(parity) = parity_gap(selected, opposite, floor, transport, false, work)? else {
        return Ok(None);
    };
    let ground = selected.evidence();
    for (i, slot) in centered.iter_mut().enumerate() {
        *slot = row_dot(maps.even, i, ground.vector)?;
    }
    let norm = centered_index_poincare(centered)?;
    if !norm.within_bound
        || norm.index_norm_squared != parity.transported_squared
        || norm.norm_squared != selected.pencil().metric().quadratic(ground.vector)?
    {
        return Ok(None);
    }
    let bound = parity.gap.checked_mul(norm.norm_squared)?;
    let source = Q::from_i128(4).checked_mul(parity.source_pairing)?;
    let bound_squared = bound.checked_mul(bound)?;
    let source_squared = source.checked_mul(source)?;
    if bound_squared > source_squared {
        return Ok(None);
    }
    Ok(Some(CenteredParityGap {
        parity,
        norm_squared: norm.norm_squared,
        bound_squared,
        source_squared,
    }))
}

/// A proposed shifted response and sharp radius on the actual full Gram form.
#[derive(Clone, Copy, Debug)]
pub struct ShiftedGramClaim<'a> {
    /// The original-coordinate predecessor form and prepared metric.
    pub predecessor: SpectralPencil<'a>,
    /// Strictly negative shift used in the response equation.
    pub shift: Rational128,
    /// Actual dual forcing `b`.
    pub force: &'a [Rational128],
    /// Proposed vector `x` solving `(A − shift G)x = b`.
    pub response: &'a [Rational128],
    /// The supplied full symmetric form with predecessor and shell blocks.
    pub full: Rational128Matrix<'a>,
    /// Center of the retained source disk.
    pub center: Rational128,
    /// Actual retained point, to be checked against the shell coupling.
    pub point: Rational128,
    /// Optional claim for the exact squared sharp radius.
    pub claimed_squared_radius: Option<Rational128>,
}

/// Checked sharp shifted Gram radius and its exact original contractions.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ShiftedGramRadius {
    /// The checked dual contraction `xᵀb`.
    pub response_pairing: Rational128,
    /// The physical squared norm `xᵀGx`.
    pub response_metric_squared: Rational128,
    /// The verified predecessor energy.
    pub predecessor_energy: Rational128,
    /// The actual shell energy.
    pub shell_energy: Rational128,
    /// The verified signed difference `center − point`.
    pub coupling: Rational128,
    /// The sharp squared radius with its negative-shift correction.
    pub sharp_squared: Rational128,
    /// The weaker squared radius after dropping the shift correction.
    pub loose_squared: Rational128,
}

/// Verify full Gram positivity, the actual shifted equation and shell pairing.
///
/// The verified full Gram supplies the PSD predecessor restriction. The
/// negative shift then gives an invertible shifted predecessor. Squared radii
/// and the original signed shell pairing are checked exactly. The empty
/// predecessor allows the zero response and radius with a nonnegative shell.
pub fn shifted_gram_radius(
    claim: ShiftedGramClaim<'_>,
    work: &mut SpectralWorkspace<'_>,
) -> Result<Option<ShiftedGramRadius>, SpectralBoundError> {
    let ShiftedGramClaim {
        predecessor,
        shift,
        force,
        response,
        full,
        center,
        point,
        claimed_squared_radius,
    } = claim;
    let n = predecessor.order();
    if n.checked_add(1) != Some(full.rows())
        || full.cols() != full.rows()
        || force.len() != n
        || response.len() != n
    {
        return Err(SpectralBoundError::DimensionMismatch);
    }
    if shift >= Q::ZERO
        || claimed_squared_radius.is_some_and(|radius| radius < Q::ZERO)
        || !full.is_symmetric()
    {
        return Ok(None);
    }
    for i in 0..n {
        for j in i..n {
            if entry(full, i, j) != entry(predecessor.form(), i, j) {
                return Ok(None);
            }
        }
    }
    let shell_energy = entry(full, n, n);
    if shell_energy < Q::ZERO {
        return Ok(None);
    }
    for (i, &force) in force.iter().enumerate() {
        let shifted = row_dot(predecessor.form(), i, response)?
            .checked_sub(shift.checked_mul(row_dot(predecessor.metric(), i, response)?)?)?;
        if shifted != force {
            return Ok(None);
        }
    }
    let coupling = row_dot(full, n, response)?;
    if coupling != center.checked_sub(point)?
        || inertia_of(full, &mut work.factors, &mut work.rank)?.negative != 0
    {
        return Ok(None);
    }
    let response_pairing = dot(response, force)?;
    let response_metric_squared = predecessor.metric().quadratic(response)?;
    let predecessor_energy = predecessor.form().quadratic(response)?;
    if predecessor_energy
        != response_pairing.checked_add(shift.checked_mul(response_metric_squared)?)?
        || predecessor_energy < Q::ZERO
    {
        return Ok(None);
    }
    let sharp_squared = shell_energy.checked_mul(predecessor_energy)?;
    let loose_squared = shell_energy.checked_mul(response_pairing)?;
    if claimed_squared_radius.is_some_and(|radius| radius != sharp_squared)
        || coupling.checked_mul(coupling)? > sharp_squared
        || sharp_squared > loose_squared
    {
        return Ok(None);
    }
    Ok(Some(ShiftedGramRadius {
        response_pairing,
        response_metric_squared,
        predecessor_energy,
        shell_energy,
        coupling,
        sharp_squared,
        loose_squared,
    }))
}
