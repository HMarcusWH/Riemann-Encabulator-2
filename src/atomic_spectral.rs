//! Real finite sampled Stieltjes transforms and signed Pick forms.

use core::fmt;

use crate::{
    elimination::RankWorkspace,
    inertia::{inertia_from_certificate, CongruenceCertificate, Inertia, InertiaError},
    signed_spectral::{response, response_derivative, SpectralAtom, SpectralError},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Errors from exact real atomic sample operations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AtomicError {
    UnorderedOrRepeatedPoles,
    NegativeStieltjesWeight,
    Spectral(SpectralError),
    Arithmetic(WideError),
    Inertia(InertiaError),
}

impl From<WideError> for AtomicError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<SpectralError> for AtomicError {
    fn from(error: SpectralError) -> Self {
        Self::Spectral(error)
    }
}

impl From<InertiaError> for AtomicError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl fmt::Display for AtomicError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::UnorderedOrRepeatedPoles => {
                out.write_str("group atoms in strictly increasing pole order")
            }
            Self::NegativeStieltjesWeight => out.write_str("Stieltjes weights must be nonnegative"),
            Self::Spectral(e) => e.fmt(out),
            Self::Arithmetic(e) => e.fmt(out),
            Self::Inertia(e) => e.fmt(out),
        }
    }
}

impl core::error::Error for AtomicError {}

/// A real supplied finite pole inventory with distinct, increasing poles.
/// A zero residue preserves a pole for the strict sampling policy.
pub struct RealPoleTable<'a> {
    atoms: &'a [SpectralAtom],
}

impl<'a> RealPoleTable<'a> {
    /// Check the group order and borrow the exact input inventory.
    pub fn new(atoms: &'a [SpectralAtom]) -> Result<Self, AtomicError> {
        if atoms.windows(2).any(|pair| pair[0].pole >= pair[1].pole) {
            return Err(AtomicError::UnorderedOrRepeatedPoles);
        }
        Ok(Self { atoms })
    }

    /// Return the supplied grouped atoms, including any exact zero groups.
    pub const fn atoms(&self) -> &'a [SpectralAtom] {
        self.atoms
    }
}

fn check_samples(table: &RealPoleTable<'_>, samples: &[Q]) -> Result<(), AtomicError> {
    for &sample in samples {
        if let Ok(index) = table.atoms.binary_search_by_key(&sample, |atom| atom.pole) {
            return Err(SpectralError::ShiftAtPole { index }.into());
        }
    }
    Ok(())
}

fn size(rows: usize, cols: usize) -> Result<usize, AtomicError> {
    rows.checked_mul(cols)
        .ok_or_else(|| WideError::Overflow.into())
}

/// Evaluate a real finite Stieltjes transform for nonnegative weights.
/// The supplied point must be outside the complete retained pole inventory.
pub fn stieltjes_response(
    table: &RealPoleTable<'_>,
    point: Rational128,
) -> Result<Rational128, AtomicError> {
    if table.atoms.iter().any(|atom| atom.residue < Q::ZERO) {
        return Err(AtomicError::NegativeStieltjesWeight);
    }
    Ok(response(table.atoms, point)?)
}

/// A real divided difference of the signed atomic response. Repeated samples
/// use the exact derivative. A supplied pole is rejected in either slot.
/// If the separate responses or their difference overflow, cancel the sample
/// spacing algebraically before evaluating the individual pole contributions.
pub fn signed_divided_difference(
    table: &RealPoleTable<'_>,
    left: Rational128,
    right: Rational128,
) -> Result<Rational128, AtomicError> {
    if left == right {
        return Ok(response_derivative(table.atoms, left)?);
    }
    let quotient = || -> Result<Q, AtomicError> {
        let a = response(table.atoms, left)?;
        let b = response(table.atoms, right)?;
        Ok(b.checked_sub(a)?.checked_div(right.checked_sub(left)?)?)
    };
    match quotient() {
        Err(AtomicError::Arithmetic(WideError::Overflow))
        | Err(AtomicError::Spectral(SpectralError::Arithmetic(WideError::Overflow))) => {
            // A response can overflow before the other sample was inspected.
            check_samples(table, &[left, right])?;
            let mut sum = Q::ZERO;
            for atom in table.atoms.iter().filter(|atom| atom.residue != Q::ZERO) {
                let a = atom.pole.checked_sub(left)?;
                let b = atom.pole.checked_sub(right)?;
                // (F(right) - F(left)) / (right - left) contributes r / (a b).
                // Either order can cancel factors before the second division.
                let term = match atom.residue.checked_div(a) {
                    Err(WideError::Overflow) => atom.residue.checked_div(b)?.checked_div(a)?,
                    first => first?.checked_div(b)?,
                };
                sum = sum.checked_add(term)?;
            }
            Ok(sum)
        }
        result => result,
    }
}

/// Write the real Cauchy evaluation matrix `1 / (pole − sample)` in
/// row-major order with one row per retained pole. Late failures invalidate
/// the output.
pub fn cauchy_samples_into(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), AtomicError> {
    if out.len() != size(table.atoms.len(), samples.len())? {
        return Err(WideError::DimensionMismatch.into());
    }
    check_samples(table, samples)?;
    if samples.is_empty() {
        return Ok(());
    }
    for (row, atom) in out.chunks_exact_mut(samples.len()).zip(table.atoms) {
        for (slot, &sample) in row.iter_mut().zip(samples) {
            *slot = Q::ONE.checked_div(atom.pole.checked_sub(sample)?)?;
        }
    }
    Ok(())
}

/// Form the actual signed Gram matrix Cᵀ diag(residues) C. Both buffers
/// are caller-owned. C needs poles times samples entries and the square
/// output is row-major. A late arithmetic failure invalidates both buffers.
pub fn signed_pick_gram_into(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    out: &mut [Rational128],
    cauchy: &mut [Rational128],
) -> Result<(), AtomicError> {
    let order = samples.len();
    if out.len() != size(order, order)? {
        return Err(WideError::DimensionMismatch.into());
    }
    cauchy_samples_into(table, samples, cauchy)?;
    for i in 0..order {
        for j in i..order {
            let mut sum = Q::ZERO;
            for (row, atom) in cauchy.chunks_exact(order).zip(table.atoms) {
                let term = atom.residue.checked_mul(row[i])?.checked_mul(row[j])?;
                sum = sum.checked_add(term)?;
            }
            out[i * order + j] = sum;
            out[j * order + i] = sum;
        }
    }
    Ok(())
}

/// Independently check all matrix entries by the signed divided-difference
/// identity. Checks symmetry and all samples, including repeated samples.
pub fn check_signed_pick_gram(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    matrix: Rational128Matrix<'_>,
) -> Result<bool, AtomicError> {
    if matrix.rows() != samples.len() || matrix.cols() != samples.len() || !matrix.is_symmetric() {
        return Ok(false);
    }
    check_samples(table, samples)?;
    for (i, &left) in samples.iter().enumerate() {
        for (j, &right) in samples.iter().enumerate().skip(i) {
            if matrix.get(i, j) != Some(signed_divided_difference(table, left, right)?) {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Independently checked inertia and the residue-sign bounds for a supplied
/// sampled Pick form.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PickInertia {
    pub inertia: Inertia,
    pub positive_residues: usize,
    pub negative_residues: usize,
    pub evaluation_surjective: bool,
}

/// Verify the supplied Gram and congruence, then check the signed index
/// bounds and their equality when there are enough distinct samples.
/// Invalid Gram or analytical bounds reject the proposed result.
pub fn check_pick_inertia(
    table: &RealPoleTable<'_>,
    samples: &[Rational128],
    matrix: Rational128Matrix<'_>,
    congruence: CongruenceCertificate<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<Option<PickInertia>, AtomicError> {
    if !check_signed_pick_gram(table, samples, matrix)? {
        return Ok(None);
    }
    let inertia = inertia_from_certificate(matrix, congruence, workspace)?;
    let positive_residues = table
        .atoms
        .iter()
        .filter(|atom| atom.residue > Q::ZERO)
        .count();
    let negative_residues = table
        .atoms
        .iter()
        .filter(|atom| atom.residue < Q::ZERO)
        .count();
    // Distinct real poles spanning r rows need r distinct columns. Any such
    // Cauchy minor is invertible: its kernel rational function would have
    // numerator degree < r with r distinct zeros away from all its poles.
    let distinct = samples
        .iter()
        .enumerate()
        .filter(|&(i, point)| !samples[..i].contains(point))
        .take(table.atoms.len())
        .count();
    let evaluation_surjective = distinct == table.atoms.len();
    if inertia.positive > positive_residues
        || inertia.negative > negative_residues
        || (evaluation_surjective
            && (inertia.positive != positive_residues || inertia.negative != negative_residues))
    {
        return Ok(None);
    }
    Ok(Some(PickInertia {
        inertia,
        positive_residues,
        negative_residues,
        evaluation_surjective,
    }))
}

/// Failure to compute a finite higher-pole result or supplied-list disk.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PoleError {
    /// There is less workspace than the supplied term count.
    DimensionMismatch,
    /// A pole order must be positive.
    ZeroOrder { index: usize },
    /// The Taylor center is a pole with at least one surviving order.
    ShiftAtSurvivingPole { pole: Rational128 },
    /// The center ordinate requires a nonempty open interval.
    InvalidInterval,
    /// A supplied radius cap must be positive.
    NonpositiveCap,
    /// All supplied points must lie strictly to the left of the center line.
    PoleNotLeft { index: usize },
    /// The supplied point inventory contains duplicate coordinates.
    DuplicatePoint { index: usize },
    /// The supplied isolation disk failed its checks.
    InvalidDisk,
    /// Exact arithmetic exceeded the supported profile.
    Arithmetic(WideError),
}

impl From<WideError> for PoleError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl fmt::Display for PoleError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("higher pole workspace is too short"),
            Self::ZeroOrder { index } => write!(out, "pole term {index} has zero order"),
            Self::ShiftAtSurvivingPole { pole } => {
                write!(out, "Taylor center is a surviving pole at {pole}")
            }
            Self::InvalidInterval => {
                out.write_str("the center interval must be strictly increasing")
            }
            Self::NonpositiveCap => out.write_str("the radius cap must be positive"),
            Self::PoleNotLeft { index } => {
                write!(out, "pole point {index} is not left of the center line")
            }
            Self::DuplicatePoint { index } => {
                write!(out, "pole point {index} duplicates an earlier point")
            }
            Self::InvalidDisk => out.write_str("the supplied disk failed isolation checks"),
            Self::Arithmetic(error) => error.fmt(out),
        }
    }
}

impl core::error::Error for PoleError {}

/// One supplied real term `coefficient/(pole-z)^order`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PoleTerm {
    pub pole: Rational128,
    pub order: u64,
    pub coefficient: Rational128,
}

/// Original terms and their checked sums by exact pole and order.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GroupedPoleTerms<'a> {
    original: &'a [PoleTerm],
    groups: &'a [PoleTerm],
}

impl<'a> GroupedPoleTerms<'a> {
    /// Every supplied term, including all canceled and zero entries.
    pub const fn original(self) -> &'a [PoleTerm] {
        self.original
    }

    /// One row per pole and order, including exactly canceled groups.
    pub const fn groups(self) -> &'a [PoleTerm] {
        self.groups
    }
}

/// Coalesce terms by exact pole and order using caller-owned staging space.
///
/// The workspace needs one entry per input term. Capacity and order checks
/// precede writes. An arithmetic failure during grouping invalidates the
/// written workspace. Zero groups are retained in the returned inventory.
pub fn group_pole_terms_into<'a>(
    terms: &'a [PoleTerm],
    workspace: &'a mut [PoleTerm],
) -> Result<GroupedPoleTerms<'a>, PoleError> {
    if workspace.len() < terms.len() {
        return Err(PoleError::DimensionMismatch);
    }
    if let Some(index) = terms.iter().position(|term| term.order == 0) {
        return Err(PoleError::ZeroOrder { index });
    }
    let rows = &mut workspace[..terms.len()];
    rows.copy_from_slice(terms);
    rows.sort_unstable_by_key(|term| (term.pole, term.order, term.coefficient));
    let mut groups = 0;
    for read in 0..rows.len() {
        let term = rows[read];
        if groups > 0 && (rows[groups - 1].pole, rows[groups - 1].order) == (term.pole, term.order)
        {
            rows[groups - 1].coefficient =
                rows[groups - 1].coefficient.checked_add(term.coefficient)?;
        } else {
            rows[groups] = term;
            groups += 1;
        }
    }
    Ok(GroupedPoleTerms {
        original: terms,
        groups: &rows[..groups],
    })
}

fn divide_by_power(mut value: Q, mut divisor: Q, mut order: u64) -> Result<Q, PoleError> {
    while order != 0 {
        if order % 2 == 1 {
            value = value.checked_div(divisor)?;
        }
        order /= 2;
        if order != 0 {
            divisor = divisor.checked_mul(divisor)?;
        }
    }
    Ok(value)
}

/// Write normalized real Taylor coefficients at `center`, starting at
/// order zero. Groups whose exact sum is zero make no contribution.
///
/// The check for a surviving pole at the center precedes writes. A late
/// arithmetic failure invalidates the output.
pub fn rational_pole_jets(
    terms: GroupedPoleTerms<'_>,
    center: Rational128,
    out: &mut [Rational128],
) -> Result<(), PoleError> {
    if terms
        .groups
        .iter()
        .any(|term| term.pole == center && term.coefficient != Q::ZERO)
    {
        return Err(PoleError::ShiftAtSurvivingPole { pole: center });
    }
    let Some(last) = out.len().checked_sub(1) else {
        return Ok(());
    };
    out.fill(Q::ZERO);
    for term in terms
        .groups
        .iter()
        .filter(|term| term.coefficient != Q::ZERO)
    {
        let divisor = term.pole.checked_sub(center)?;
        let mut coefficient = divide_by_power(term.coefficient, divisor, term.order)?;
        for (j, slot) in out.iter_mut().enumerate() {
            *slot = slot.checked_add(coefficient)?;
            if j < last {
                let ratio = Q::new(i128::from(term.order) + j as i128, j as i128 + 1)?;
                coefficient = coefficient.checked_mul(ratio)?.checked_div(divisor)?;
            }
        }
    }
    Ok(())
}

/// Convert an order-`j` normalized Taylor coefficient into the ordinary
/// derivative value by multiplying by `j!`.
pub fn ordinary_pole_derivative(
    normalized: Rational128,
    order: usize,
) -> Result<Rational128, PoleError> {
    if normalized == Q::ZERO {
        return Ok(normalized);
    }
    (2..=order).try_fold(normalized, |value, factor| {
        Ok(value.checked_mul(Q::from_i128(factor as i128))?)
    })
}

/// Convert the ordinary Taylor sign convention to the signed Laplace
/// coefficient `(-1)^j Phi^(j)/j!`.
pub fn signed_laplace_coefficient(
    normalized: Rational128,
    order: usize,
) -> Result<Rational128, PoleError> {
    if order % 2 == 0 {
        Ok(normalized)
    } else {
        Ok(normalized.checked_neg()?)
    }
}

/// A point with two supplied rational coordinates for finite disk geometry.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PolePoint {
    pub real: Rational128,
    pub imaginary: Rational128,
}

/// Vertical line, open center interval, and optional upper radius bound.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct IsolationRequest {
    pub sigma: Rational128,
    pub lower: Rational128,
    pub upper: Rational128,
    pub radius_cap: Option<Rational128>,
}

/// Squared-radius witness for one point of the actual supplied inventory.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct IsolationDisk {
    /// Index in the original supplied list.
    pub pole_index: usize,
    /// Center ordinate on the supplied line.
    pub center_imaginary: Rational128,
    /// Actual squared radius, in squared coordinate units.
    pub squared_radius: Rational128,
}

/// Exact result relative to the supplied rational point inventory.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Isolation {
    Empty,
    NoDiskWithinCap,
    Isolated(IsolationDisk),
}

const TWO: Q = Q::from_i128(2);

fn square(value: Q) -> Result<Q, PoleError> {
    Ok(value.checked_mul(value)?)
}

fn distance(point: PolePoint, sigma: Q, center: Q) -> Result<Q, PoleError> {
    Ok(square(sigma.checked_sub(point.real)?)?
        .checked_add(square(center.checked_sub(point.imaginary)?)?)?)
}

fn validate_request(points: &[PolePoint], request: IsolationRequest) -> Result<(), PoleError> {
    if request.lower >= request.upper {
        return Err(PoleError::InvalidInterval);
    }
    if request.radius_cap.is_some_and(|cap| cap <= Q::ZERO) {
        return Err(PoleError::NonpositiveCap);
    }
    if let Some(index) = points.iter().position(|point| point.real >= request.sigma) {
        return Err(PoleError::PoleNotLeft { index });
    }
    // Canonically ordered coordinates take a single pass. Any other distinct
    // order is accepted, with the original indices, by a no-storage scan.
    if !points
        .windows(2)
        .all(|pair| (pair[0].real, pair[0].imaginary) < (pair[1].real, pair[1].imaginary))
    {
        if let Some(index) = points
            .iter()
            .enumerate()
            .find_map(|(i, point)| points[..i].contains(point).then_some(i))
        {
            return Err(PoleError::DuplicatePoint { index });
        }
    }
    Ok(())
}

fn cap_squared(request: IsolationRequest) -> Result<Option<Q>, PoleError> {
    request.radius_cap.map(square).transpose()
}

fn clamped_center(point: PolePoint, request: IsolationRequest) -> Q {
    point.imaginary.clamp(request.lower, request.upper)
}

fn capped_start(
    points: &[PolePoint],
    request: IsolationRequest,
    cap_squared: Q,
) -> Result<Option<Q>, PoleError> {
    for &point in points {
        let center = clamped_center(point, request);
        let closest = distance(point, request.sigma, center)?;
        if closest >= cap_squared {
            continue;
        }
        if request.lower < center && center < request.upper {
            return Ok(Some(center));
        }
        let slack = cap_squared.checked_sub(closest)?;
        let step = request
            .upper
            .checked_sub(request.lower)?
            .checked_div(TWO)?
            .min(Q::ONE)
            .min(slack.checked_div(TWO.checked_mul(distance_growth(center, point.imaginary)?)?)?);
        let center = if center == request.lower {
            center.checked_add(step)?
        } else {
            center.checked_sub(step)?
        };
        return Ok(Some(center));
    }
    Ok(None)
}

fn distance_growth(center: Q, ordinate: Q) -> Result<Q, PoleError> {
    let displacement = if center >= ordinate {
        center.checked_sub(ordinate)?
    } else {
        ordinate.checked_sub(center)?
    };
    Ok(TWO.checked_mul(displacement)?.checked_add(Q::ONE)?)
}

fn nearest(points: &[PolePoint], sigma: Q, center: Q) -> Result<(usize, Q), PoleError> {
    let (mut index, mut smallest) = (0, distance(points[0], sigma, center)?);
    for (i, &point) in points.iter().enumerate().skip(1) {
        let square = distance(point, sigma, center)?;
        if square < smallest || (square == smallest && point.imaginary > points[index].imaginary) {
            index = i;
            smallest = square;
        }
    }
    Ok((index, smallest))
}

fn distinct_center(
    points: &[PolePoint],
    request: IsolationRequest,
    center: Q,
    star: usize,
    near: Q,
    cap_squared: Option<Q>,
) -> Result<Q, PoleError> {
    let ordinate = points[star].imaginary;
    let mut step = request.upper.checked_sub(center)?.min(Q::ONE);
    if let Some(cap) = cap_squared {
        step = step.min(
            cap.checked_sub(near)?
                .checked_div(distance_growth(center, ordinate)?)?,
        );
    }
    for &other in points.iter().filter(|point| point.imaginary > ordinate) {
        let gap = distance(other, request.sigma, center)?.checked_sub(near)?;
        let slope = TWO.checked_mul(other.imaginary.checked_sub(ordinate)?)?;
        step = step.min(gap.checked_div(slope)?);
    }
    Ok(center.checked_add(step.checked_div(TWO)?)?)
}

fn competitors(
    points: &[PolePoint],
    sigma: Q,
    center: Q,
    star: usize,
) -> Result<Option<Q>, PoleError> {
    let mut nearest = None;
    for (_, &point) in points.iter().enumerate().filter(|&(i, _)| i != star) {
        let square = distance(point, sigma, center)?;
        nearest = Some(nearest.map_or(square, |current: Q| current.min(square)));
    }
    Ok(nearest)
}

fn check_disk(
    points: &[PolePoint],
    request: IsolationRequest,
    cap_squared: Option<Q>,
    disk: IsolationDisk,
) -> Result<bool, PoleError> {
    if disk.pole_index >= points.len()
        || disk.center_imaginary <= request.lower
        || disk.center_imaginary >= request.upper
        || disk.squared_radius <= Q::ZERO
        || cap_squared.is_some_and(|cap| disk.squared_radius > cap)
    {
        return Ok(false);
    }
    for (i, &point) in points.iter().enumerate() {
        let square = distance(point, request.sigma, disk.center_imaginary)?;
        if i == disk.pole_index {
            if square >= disk.squared_radius {
                return Ok(false);
            }
        } else if square <= disk.squared_radius {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Construct a strict isolating disk on the requested vertical line.
///
/// When the cap makes isolation impossible, the result records the exact
/// supplied-list obstruction. Arithmetic capacity errors remain distinct.
/// The squared radius uses rational operations without computing a root.
pub fn isolated_pole(
    points: &[PolePoint],
    request: IsolationRequest,
) -> Result<Isolation, PoleError> {
    validate_request(points, request)?;
    if points.is_empty() {
        return Ok(Isolation::Empty);
    }
    let cap_squared = cap_squared(request)?;
    let center = if let Some(cap) = cap_squared {
        let Some(center) = capped_start(points, request, cap)? else {
            return Ok(Isolation::NoDiskWithinCap);
        };
        center
    } else {
        request.lower.checked_add(request.upper)?.checked_div(TWO)?
    };
    let (star, near) = nearest(points, request.sigma, center)?;
    let center = distinct_center(points, request, center, star, near, cap_squared)?;
    let near = distance(points[star], request.sigma, center)?;
    let other = competitors(points, request.sigma, center, star)?;
    let upper = match (other, cap_squared) {
        (Some(a), Some(b)) => Some(a.min(b)),
        (a, b) => a.or(b),
    };
    let squared_radius = if let Some(upper) = upper {
        near.checked_add(upper.checked_sub(near)?.checked_div(TWO)?)?
    } else {
        near.checked_add(Q::ONE)?
    };
    let disk = IsolationDisk {
        pole_index: star,
        center_imaginary: center,
        squared_radius,
    };
    if !check_disk(points, request, cap_squared, disk)? {
        return Err(PoleError::InvalidDisk);
    }
    Ok(Isolation::Isolated(disk))
}

/// Verify an outcome using the actual supplied points and radius cap.
///
/// The disk check requires the selected point strictly inside and every
/// other point strictly outside. The cap-obstruction check compares all
/// closure distance infima against the squared cap.
pub fn verify_isolation(
    points: &[PolePoint],
    request: IsolationRequest,
    outcome: Isolation,
) -> Result<bool, PoleError> {
    validate_request(points, request)?;
    match outcome {
        Isolation::Empty => Ok(points.is_empty()),
        Isolation::NoDiskWithinCap => {
            if points.is_empty() {
                return Ok(false);
            }
            let Some(cap) = cap_squared(request)? else {
                return Ok(false);
            };
            for &point in points {
                if distance(point, request.sigma, clamped_center(point, request))? < cap {
                    return Ok(false);
                }
            }
            Ok(true)
        }
        Isolation::Isolated(_) if points.is_empty() => Ok(false),
        Isolation::Isolated(disk) => check_disk(points, request, cap_squared(request)?, disk),
    }
}

/// Verify a supplied rational radius by checking its actual square.
pub fn verify_isolation_radius(
    points: &[PolePoint],
    request: IsolationRequest,
    pole_index: usize,
    center_imaginary: Rational128,
    radius: Rational128,
) -> Result<bool, PoleError> {
    validate_request(points, request)?;
    if radius <= Q::ZERO
        || request.radius_cap.is_some_and(|cap| radius > cap)
        || pole_index >= points.len()
        || center_imaginary <= request.lower
        || center_imaginary >= request.upper
    {
        return Ok(false);
    }
    check_disk(
        points,
        request,
        None,
        IsolationDisk {
            pole_index,
            center_imaginary,
            squared_radius: square(radius)?,
        },
    )
}

/// Find a rational radius for a checked disk using at most `steps`
/// bisections. `None` reports that the requested work did not find one.
pub fn rational_isolation_radius(
    points: &[PolePoint],
    request: IsolationRequest,
    disk: IsolationDisk,
    steps: usize,
) -> Result<Option<Rational128>, PoleError> {
    validate_request(points, request)?;
    if points.is_empty() || !check_disk(points, request, cap_squared(request)?, disk)? {
        return Err(PoleError::InvalidDisk);
    }
    let near = distance(
        points[disk.pole_index],
        request.sigma,
        disk.center_imaginary,
    )?;
    let other = competitors(
        points,
        request.sigma,
        disk.center_imaginary,
        disk.pole_index,
    )?;
    let mut lower = Q::ZERO;
    let mut upper = request
        .radius_cap
        .unwrap_or(disk.squared_radius.max(Q::ONE));
    for _ in 0..steps {
        let radius = lower.checked_add(upper.checked_sub(lower)?.checked_div(TWO)?)?;
        let squared = square(radius)?;
        if near < squared && other.is_none_or(|bound| squared < bound) {
            return Ok(Some(radius));
        }
        if squared <= near {
            lower = radius;
        } else {
            upper = radius;
        }
    }
    Ok(None)
}
