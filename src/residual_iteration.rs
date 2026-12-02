//! Exact metric-adjoint residual iteration with verified descent.

use core::fmt;

use crate::{
    elimination::RankWorkspace,
    inertia::{inertia_from_certificate, CongruenceCertificate, CongruenceRejection, InertiaError},
    metric::{solve_metric_vector, MetricError, PreparedMetric},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Errors that prevent a checked residual result.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ResidualError {
    Arithmetic(WideError),
    Metric(MetricError),
    Inertia(InertiaError),
    Verification,
}

impl From<WideError> for ResidualError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}
impl From<MetricError> for ResidualError {
    fn from(error: MetricError) -> Self {
        Self::Metric(error)
    }
}
impl From<InertiaError> for ResidualError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl fmt::Display for ResidualError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => error.fmt(out),
            Self::Metric(error) => error.fmt(out),
            Self::Inertia(error) => error.fmt(out),
            Self::Verification => out.write_str("original metric residual identity failed"),
        }
    }
}

impl core::error::Error for ResidualError {}

/// Actual operator and both verified metric spaces.
pub struct ResidualMap<'a> {
    operator: Rational128Matrix<'a>,
    domain: PreparedMetric<'a>,
    codomain: PreparedMetric<'a>,
}

/// Bind the actual map to its verified metrics. The adjoint action solves the
/// defining domain metric equation when needed.
pub fn prepare_metric_adjoint<'a>(
    operator: Rational128Matrix<'a>,
    domain: PreparedMetric<'a>,
    codomain: PreparedMetric<'a>,
) -> Result<ResidualMap<'a>, WideError> {
    if operator.cols() != domain.original().rows() || operator.rows() != codomain.original().rows()
    {
        return Err(WideError::DimensionMismatch);
    }
    Ok(ResidualMap {
        operator,
        domain,
        codomain,
    })
}

fn entry(a: Rational128Matrix<'_>, row: usize, col: usize) -> Q {
    a.get(row, col).expect("checked logical matrix index")
}

fn apply(a: Rational128Matrix<'_>, input: &[Q], out: &mut [Q]) -> Result<(), WideError> {
    for (row, slot) in out.iter_mut().enumerate() {
        *slot = input
            .iter()
            .enumerate()
            .try_fold(Q::ZERO, |sum, (col, &value)| {
                sum.checked_add(entry(a, row, col).checked_mul(value)?)
            })?;
    }
    Ok(())
}

fn dot(left: &[Q], right: &[Q]) -> Result<Q, WideError> {
    left.iter()
        .zip(right)
        .try_fold(Q::ZERO, |sum, (&a, &b)| sum.checked_add(a.checked_mul(b)?))
}

/// A squared norm bound verified against a particular retained actual map.
pub struct StepLimit<'a> {
    map: &'a ResidualMap<'a>,
    squared_norm: Rational128,
}

/// Build the original domain form `C Gx − Aᵀ Gy A` for certification.
/// Requires a square output with one row per domain coordinate and an
/// image workspace of one entry per codomain coordinate.
pub fn step_bound_form_into(
    map: &ResidualMap<'_>,
    squared_norm: Rational128,
    out: &mut [Rational128],
    work: &mut [Rational128],
) -> Result<(), WideError> {
    let n = map.operator.cols();
    let m = map.operator.rows();
    if out.len() != n.checked_mul(n).ok_or(WideError::Overflow)? || work.len() < m {
        return Err(WideError::DimensionMismatch);
    }
    if squared_norm < Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    let gy = map.codomain.original();
    let gx = map.domain.original();
    for col in 0..n {
        for (row, slot) in work[..m].iter_mut().enumerate() {
            *slot = (0..m).try_fold(Q::ZERO, |sum, i| {
                sum.checked_add(entry(gy, row, i).checked_mul(entry(map.operator, i, col))?)
            })?;
        }
        for row in 0..=col {
            let contraction = work[..m]
                .iter()
                .enumerate()
                .try_fold(Q::ZERO, |sum, (i, &v)| {
                    sum.checked_add(v.checked_mul(entry(map.operator, i, row))?)
                })?;
            let component = squared_norm
                .checked_mul(entry(gx, row, col))?
                .checked_sub(contraction)?;
            out[row * n + col] = component;
            out[col * n + row] = component;
        }
    }
    Ok(())
}

/// Verify the actual shift form and positive-semidefinite congruence before
/// accepting a uniform step allowance. The caller supplies both scratch
/// areas required by [`step_bound_form_into`].
pub fn certify_step_bound<'a>(
    map: &'a ResidualMap<'a>,
    squared_norm: Rational128,
    form: &mut [Rational128],
    image: &mut [Rational128],
    certificate: CongruenceCertificate<'_>,
    scratch: RankWorkspace<'_>,
) -> Result<Option<StepLimit<'a>>, ResidualError> {
    let n = map.operator.cols();
    if certificate.permutation.len() != n
        || certificate.pivots.len() != n
        || certificate.lower.len() != n.checked_mul(n).ok_or(WideError::Overflow)?
    {
        return Err(InertiaError::Rejected(CongruenceRejection::Shape).into());
    }
    step_bound_form_into(map, squared_norm, form, image)?;
    let matrix = Rational128Matrix::new(n, n, form)?;
    let inertia = inertia_from_certificate(matrix, certificate, scratch)?;
    Ok((inertia.negative == 0).then_some(StepLimit { map, squared_norm }))
}

/// A fixed requested step or the exact local optimum along the checked direction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum StepSize {
    Fixed(Rational128),
    Adaptive,
}

/// Independently checked finite step record. Stationarity refers to the
/// actual adjoint residual. A stationary residual may be nonzero.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct StepRecord {
    pub step: Rational128,
    pub before: Rational128,
    pub after: Rational128,
    pub descent: Rational128,
    pub stationary: bool,
}

/// Scratch slices sized by the original operator shape m-by-n.
/// Ranges can be larger than required. A failed operation may modify them.
pub struct ResidualWorkspace<'a> {
    pub weighted_residual: &'a mut [Rational128],
    pub transpose_rhs: &'a mut [Rational128],
    pub direction: &'a mut [Rational128],
    pub image: &'a mut [Rational128],
    pub solve: &'a mut [Rational128],
}

/// Check and compute one residual-only step. A fixed step is accepted if the
/// actual directional inequality holds. For an adaptive step use V/W, where
/// V is the squared normal direction norm and W its squared image norm.
/// If the fixed premise fails, return `None` with output untouched. A late
/// arithmetic error invalidates the output.
pub fn residual_step(
    map: &ResidualMap<'_>,
    residual: &[Rational128],
    choice: StepSize,
    out: &mut [Rational128],
    workspace: ResidualWorkspace<'_>,
) -> Result<Option<StepRecord>, ResidualError> {
    let (m, n) = (map.operator.rows(), map.operator.cols());
    if residual.len() != m
        || out.len() != m
        || workspace.weighted_residual.len() < m
        || workspace.image.len() < m
        || workspace.transpose_rhs.len() < n
        || workspace.direction.len() < n
        || workspace.solve.len() < n
    {
        return Err(WideError::DimensionMismatch.into());
    }
    if matches!(choice, StepSize::Fixed(h) if h < Q::ZERO) {
        return Ok(None);
    }
    let weighted = &mut workspace.weighted_residual[..m];
    let rhs = &mut workspace.transpose_rhs[..n];
    let direction = &mut workspace.direction[..n];
    let image = &mut workspace.image[..m];
    apply(map.codomain.original(), residual, weighted)?;
    apply(map.operator.transpose(), weighted, rhs)?;
    if choice == StepSize::Fixed(Q::ZERO) {
        let before = dot(weighted, residual)?;
        out.copy_from_slice(residual);
        return Ok(Some(StepRecord {
            step: Q::ZERO,
            before,
            after: before,
            descent: Q::ZERO,
            stationary: rhs.iter().all(|&value| value == Q::ZERO),
        }));
    }
    if !solve_metric_vector(map.domain, rhs, direction, workspace.solve)? {
        return Err(ResidualError::Verification);
    }
    apply(map.operator, direction, image)?;
    let v = dot(rhs, direction)?;
    let w = map.codomain.original().quadratic(image)?;
    if v < Q::ZERO || w < Q::ZERO || v != dot(weighted, image)? || (v == Q::ZERO) != (w == Q::ZERO)
    {
        return Err(ResidualError::Verification);
    }
    let step = match choice {
        StepSize::Fixed(h) => h,
        StepSize::Adaptive if v == Q::ZERO => Q::ZERO,
        StepSize::Adaptive => v.checked_div(w)?,
    };
    let twice_v = v.checked_add(v)?;
    let applied = step.checked_mul(w)?;
    if applied > twice_v {
        return Ok(None);
    }
    let before = dot(weighted, residual)?;
    let descent = step.checked_mul(twice_v.checked_sub(applied)?)?;
    for ((slot, &current), &term) in out.iter_mut().zip(residual).zip(image.iter()) {
        *slot = current.checked_sub(step.checked_mul(term)?)?;
    }
    let after = map.codomain.original().quadratic(out)?;
    if before.checked_sub(after)? != descent {
        return Err(ResidualError::Verification);
    }
    Ok(Some(StepRecord {
        step,
        before,
        after,
        descent,
        stationary: v == Q::ZERO,
    }))
}

/// A fixed step using a verified uniform original-coordinate norm bound.
pub fn residual_step_with_limit(
    limit: &StepLimit<'_>,
    residual: &[Rational128],
    step: Rational128,
    out: &mut [Rational128],
    workspace: ResidualWorkspace<'_>,
) -> Result<Option<StepRecord>, ResidualError> {
    if step < Q::ZERO || step.checked_mul(limit.squared_norm)? > Q::from_i128(2) {
        return Ok(None);
    }
    residual_step(limit.map, residual, StepSize::Fixed(step), out, workspace)
}

/// Check the actual relation e=b−Ax for a supplied iterate.
/// This alone does not classify solvability or canonicality.
pub fn check_residual_iterate(
    map: &ResidualMap<'_>,
    rhs: &[Rational128],
    iterate: &[Rational128],
    residual: &[Rational128],
) -> Result<bool, WideError> {
    if rhs.len() != map.operator.rows()
        || residual.len() != rhs.len()
        || iterate.len() != map.operator.cols()
    {
        return Err(WideError::DimensionMismatch);
    }
    for (row, (&b, &e)) in rhs.iter().zip(residual).enumerate() {
        let value = iterate
            .iter()
            .enumerate()
            .try_fold(Q::ZERO, |sum, (col, &x)| {
                sum.checked_add(x.checked_mul(entry(map.operator, row, col))?)
            })?;
        if b.checked_sub(value)? != e {
            return Ok(false);
        }
    }
    Ok(true)
}

/// A finite trace loss and final squared residual verified on the actual states.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TraceBound {
    pub accumulated_descent: Rational128,
    pub final_squared_norm: Rational128,
}

/// Replay only the explicitly supplied finite steps and compare every proposed
/// next state. Cap the number of replayed steps before performing arithmetic.
pub fn verify_residual_trace(
    map: &ResidualMap<'_>,
    initial: &[Rational128],
    steps: &[StepSize],
    states: &[&[Rational128]],
    iteration_cap: usize,
    checked_next: &mut [Rational128],
    workspace: ResidualWorkspace<'_>,
) -> Result<Option<TraceBound>, ResidualError> {
    let m = map.operator.rows();
    if steps.len() > iteration_cap || states.len() > iteration_cap {
        return Err(WideError::Overflow.into());
    }
    if steps.len() != states.len()
        || initial.len() != m
        || checked_next.len() != m
        || states.iter().any(|state| state.len() != m)
    {
        return Err(WideError::DimensionMismatch.into());
    }
    let mut current = initial;
    let mut descent = Q::ZERO;
    let mut last = map.codomain.original().quadratic(initial)?;
    for (&step, &proposed) in steps.iter().zip(states) {
        let child = ResidualWorkspace {
            weighted_residual: workspace.weighted_residual,
            transpose_rhs: workspace.transpose_rhs,
            direction: workspace.direction,
            image: workspace.image,
            solve: workspace.solve,
        };
        let Some(record) = residual_step(map, current, step, checked_next, child)? else {
            return Ok(None);
        };
        if checked_next != proposed || record.before != last {
            return Ok(None);
        }
        current = proposed;
        last = record.after;
        descent = descent.checked_add(record.descent)?;
    }
    if map
        .codomain
        .original()
        .quadratic(initial)?
        .checked_sub(last)?
        != descent
    {
        return Err(ResidualError::Verification);
    }
    Ok(Some(TraceBound {
        accumulated_descent: descent,
        final_squared_norm: last,
    }))
}

/// Verify a nonzero metric-adjoint kernel vector and its exact obstruction
/// floor for the initial residual. The retained contraction is invariant in
/// every checked step of this map.
pub fn kernel_residual_floor(
    map: &ResidualMap<'_>,
    initial: &[Rational128],
    kernel_vector: &[Rational128],
    weighted: &mut [Rational128],
    rhs: &mut [Rational128],
) -> Result<Option<Rational128>, WideError> {
    let (m, n) = (map.operator.rows(), map.operator.cols());
    if initial.len() != m || kernel_vector.len() != m || weighted.len() < m || rhs.len() < n {
        return Err(WideError::DimensionMismatch);
    }
    let weighted = &mut weighted[..m];
    let rhs = &mut rhs[..n];
    apply(map.codomain.original(), kernel_vector, weighted)?;
    apply(map.operator.transpose(), weighted, rhs)?;
    let norm = dot(kernel_vector, weighted)?;
    if norm <= Q::ZERO || rhs.iter().any(|&entry| entry != Q::ZERO) {
        return Ok(None);
    }
    let contraction = dot(initial, weighted)?;
    Ok(Some(
        contraction.checked_div(norm)?.checked_mul(contraction)?,
    ))
}

/// One claimed iterate and its original residual.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct IteratedResidual<'a> {
    pub iterate: &'a [Rational128],
    pub residual: &'a [Rational128],
}

/// Check both original equation residuals, the actual metric-adjoint
/// direction, the iterate update, and the proposed residual descent.
/// Scratch requires m weighted-residual and n transpose-RHS entries.
pub fn check_iterate_transition(
    map: &ResidualMap<'_>,
    rhs: &[Rational128],
    old: IteratedResidual<'_>,
    next: IteratedResidual<'_>,
    direction: &[Rational128],
    step: Rational128,
    workspace: ResidualWorkspace<'_>,
) -> Result<bool, WideError> {
    let (m, n) = (map.operator.rows(), map.operator.cols());
    if direction.len() != n
        || workspace.weighted_residual.len() < m
        || workspace.transpose_rhs.len() < n
    {
        return Err(WideError::DimensionMismatch);
    }
    if step < Q::ZERO
        || !check_residual_iterate(map, rhs, old.iterate, old.residual)?
        || !check_residual_iterate(map, rhs, next.iterate, next.residual)?
    {
        return Ok(false);
    }
    let weighted = &mut workspace.weighted_residual[..m];
    let input = &mut workspace.transpose_rhs[..n];
    apply(map.codomain.original(), old.residual, weighted)?;
    apply(map.operator.transpose(), weighted, input)?;
    if !crate::metric::check_metric_vector(map.domain, input, direction)? {
        return Ok(false);
    }
    for ((&previous, &value), &observed) in old.iterate.iter().zip(direction).zip(next.iterate) {
        if previous.checked_add(step.checked_mul(value)?)? != observed {
            return Ok(false);
        }
    }
    Ok(map.codomain.original().quadratic(next.residual)?
        <= map.codomain.original().quadratic(old.residual)?)
}
