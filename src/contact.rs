//! Verified finite stationary response and inherited first-jet compression.

use core::fmt;

use crate::elimination::RankWorkspace;
use crate::inertia::{check_congruence, CongruenceCertificate, CongruenceVerdict, InertiaError};
use crate::solve::{check_kernel_basis, solve_into, LinearSystem, SolveError, SolveOutcome};
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Supplied ordinary first and second derivative forms in a fixed Euclidean frame.
#[derive(Clone, Copy, Debug)]
pub struct StationaryJet<'a> {
    pub first: Rational128Matrix<'a>,
    /// Ordinary second derivative, equal to twice a factorial-normalized second jet.
    pub second: Rational128Matrix<'a>,
    /// A possibly nonunit generator of the simple zero eigenspace.
    pub mode: &'a [Rational128],
}

/// Verified algebraic quantities of a stationary finite jet.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct StationaryCurvature {
    pub mode_squared: Rational128,
    pub fixed_second: Rational128,
    /// The nonnegative response cost `wᵀ A₀ w` before the factor of two.
    pub response_cost: Rational128,
    pub numerator: Rational128,
    /// `numerator / mode_squared` in the same fixed Euclidean frame.
    pub normalized: Rational128,
}

/// Why a mathematical contact premise or supplied response failed.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ContactRejection {
    BaseCertificate,
    NotPositiveSemidefinite,
    NonSimpleKernel,
    ZeroMode,
    NotKernelMode,
    Nonstationary,
    IncompatibleResponse,
    NonperpendicularResponse,
}

/// Shape, resource, validation or arithmetic failure for finite contact.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ContactError {
    DimensionMismatch,
    NonsymmetricForm,
    InsufficientWorkspace,
    Arithmetic(WideError),
    Inertia(InertiaError),
    Solve(SolveError),
    Rejected(ContactRejection),
    Invariant,
}

impl From<WideError> for ContactError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<InertiaError> for ContactError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl From<SolveError> for ContactError {
    fn from(error: SolveError) -> Self {
        Self::Solve(error)
    }
}

impl fmt::Display for ContactError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("contact input dimensions differ"),
            Self::NonsymmetricForm => out.write_str("contact requires symmetric forms"),
            Self::InsufficientWorkspace => out.write_str("short stationary contact scratch"),
            Self::Arithmetic(error) => write!(out, "contact arithmetic failed: {error}"),
            Self::Inertia(error) => write!(out, "contact inertia failed: {error}"),
            Self::Solve(error) => write!(out, "contact solve failed: {error}"),
            Self::Rejected(rejection) => write!(out, "contact certificate rejected: {rejection:?}"),
            Self::Invariant => out.write_str("stationary contact invariant failed"),
        }
    }
}

impl core::error::Error for ContactError {}

fn value(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the supplied form")
}

fn dot(left: &[Rational128], right: &[Rational128]) -> Result<Rational128, WideError> {
    let mut sum = Rational128::ZERO;
    for (&a, &b) in left.iter().zip(right) {
        sum = sum.checked_add(a.checked_mul(b)?)?;
    }
    Ok(sum)
}

fn apply_row(
    matrix: Rational128Matrix<'_>,
    row: usize,
    vector: &[Rational128],
) -> Result<Rational128, WideError> {
    let mut sum = Rational128::ZERO;
    for (col, &entry) in vector.iter().enumerate() {
        sum = sum.checked_add(value(matrix, row, col).checked_mul(entry)?)?;
    }
    Ok(sum)
}

fn mixed(
    matrix: Rational128Matrix<'_>,
    left: &[Rational128],
    right: &[Rational128],
) -> Result<Rational128, WideError> {
    let mut sum = Rational128::ZERO;
    for (row, &entry) in left.iter().enumerate() {
        sum = sum.checked_add(entry.checked_mul(apply_row(matrix, row, right)?)?)?;
    }
    Ok(sum)
}

fn validate_contact(
    base: Rational128Matrix<'_>,
    jet: StationaryJet<'_>,
    certificate: CongruenceCertificate<'_>,
    rank_workspace: RankWorkspace<'_>,
) -> Result<Rational128, ContactError> {
    let n = base.rows();
    if base.cols() != n
        || jet.first.rows() != n
        || jet.first.cols() != n
        || jet.second.rows() != n
        || jet.second.cols() != n
        || jet.mode.len() != n
    {
        return Err(ContactError::DimensionMismatch);
    }
    if !base.is_symmetric() || !jet.first.is_symmetric() || !jet.second.is_symmetric() {
        return Err(ContactError::NonsymmetricForm);
    }
    let CongruenceVerdict::Verified(inertia) = check_congruence(base, certificate, rank_workspace)?
    else {
        return Err(ContactError::Rejected(ContactRejection::BaseCertificate));
    };
    if inertia.negative != 0 {
        return Err(ContactError::Rejected(
            ContactRejection::NotPositiveSemidefinite,
        ));
    }
    if inertia.zero != 1 {
        return Err(ContactError::Rejected(ContactRejection::NonSimpleKernel));
    }
    if jet.mode.iter().all(|&entry| entry == Rational128::ZERO) {
        return Err(ContactError::Rejected(ContactRejection::ZeroMode));
    }
    for row in 0..n {
        if apply_row(base, row, jet.mode)? != Rational128::ZERO {
            return Err(ContactError::Rejected(ContactRejection::NotKernelMode));
        }
    }
    if mixed(jet.first, jet.mode, jet.mode)? != Rational128::ZERO {
        return Err(ContactError::Rejected(ContactRejection::Nonstationary));
    }
    Ok(dot(jet.mode, jet.mode)?)
}

fn curvature(
    base: Rational128Matrix<'_>,
    jet: StationaryJet<'_>,
    response: &[Rational128],
    mode_squared: Rational128,
) -> Result<StationaryCurvature, ContactError> {
    for row in 0..base.rows() {
        let residual =
            apply_row(base, row, response)?.checked_add(apply_row(jet.first, row, jet.mode)?)?;
        if residual != Rational128::ZERO {
            return Err(ContactError::Rejected(
                ContactRejection::IncompatibleResponse,
            ));
        }
    }
    if dot(jet.mode, response)? != Rational128::ZERO {
        return Err(ContactError::Rejected(
            ContactRejection::NonperpendicularResponse,
        ));
    }
    let fixed_second = mixed(jet.second, jet.mode, jet.mode)?;
    let response_cost = mixed(base, response, response)?;
    let two = Rational128::from_i128(2);
    let numerator = fixed_second.checked_sub(two.checked_mul(response_cost)?)?;
    let mixed_numerator =
        fixed_second.checked_add(two.checked_mul(mixed(jet.first, jet.mode, response)?)?)?;
    if response_cost < Rational128::ZERO || numerator != mixed_numerator {
        return Err(ContactError::Invariant);
    }
    Ok(StationaryCurvature {
        mode_squared,
        fixed_second,
        response_cost,
        numerator,
        normalized: numerator.checked_div(mode_squared)?,
    })
}

/// Compute sufficient rational scratch for the response right-hand side,
/// obstruction area, and the triangular solve. This excludes the separate
/// rank workspace of the base congruence checker.
pub fn stationary_curvature_workspace_size(order: usize) -> Result<usize, ContactError> {
    Ok(order.checked_mul(3).ok_or(WideError::Overflow)?)
}

/// Construct the exact stationary perpendicular response of a supplied simple
/// nullspace and return its verified algebraic curvature. `system` holds the
/// prepared original form. The supplied congruence certificate is rechecked
/// against that form. A late failure can invalidate response and scratch.
pub fn stationary_curvature_into(
    system: &LinearSystem<'_>,
    jet: StationaryJet<'_>,
    certificate: CongruenceCertificate<'_>,
    response: &mut [Rational128],
    scratch: &mut [Rational128],
    rank_workspace: RankWorkspace<'_>,
) -> Result<StationaryCurvature, ContactError> {
    let base = system.matrix();
    let n = base.rows();
    if response.len() != n {
        return Err(ContactError::DimensionMismatch);
    }
    let required = stationary_curvature_workspace_size(n)?;
    if scratch.len() < required {
        return Err(ContactError::InsufficientWorkspace);
    }
    let mode_squared = validate_contact(base, jet, certificate, rank_workspace)?;
    let (rhs, remaining) = scratch[..required].split_at_mut(n);
    let (obstruction, solve_scratch) = remaining.split_at_mut(n);
    for (row, entry) in rhs.iter_mut().enumerate() {
        *entry = apply_row(jet.first, row, jet.mode)?.checked_neg()?;
    }
    if solve_into(system, rhs, response, obstruction, solve_scratch)? != SolveOutcome::Consistent {
        return Err(ContactError::Invariant);
    }
    // The full kernel has dimension one. Subtracting its scalar projection
    // is the canonical response construction in this case.
    let projection = dot(jet.mode, response)?.checked_div(mode_squared)?;
    for (entry, &mode) in response.iter_mut().zip(jet.mode) {
        *entry = entry.checked_sub(projection.checked_mul(mode)?)?;
    }
    curvature(base, jet, response, mode_squared)
}

/// Check a supplied stationary response against the original input and report
/// the verified finite curvature. The base rank and inertia are independently
/// checked, as are the original response equation, orthogonality and cost.
pub fn check_stationary_response(
    base: Rational128Matrix<'_>,
    jet: StationaryJet<'_>,
    certificate: CongruenceCertificate<'_>,
    response: &[Rational128],
    rank_workspace: RankWorkspace<'_>,
) -> Result<StationaryCurvature, ContactError> {
    if response.len() != base.rows() {
        return Err(ContactError::DimensionMismatch);
    }
    let mode_squared = validate_contact(base, jet, certificate, rank_workspace)?;
    curvature(base, jet, response, mode_squared)
}

/// Check the first derivative form on the entire actual kernel of the base.
/// The supplied basis must pass the complete P20b nullspace check. With base
/// order `n` and nullity `d`, use `n*d` rationals and `d` indices. A
/// zero-dimensional kernel has vacuous zero compression.
pub fn check_inherited_first_jet(
    system: &LinearSystem<'_>,
    first: Rational128Matrix<'_>,
    basis: Rational128Matrix<'_>,
    scratch: &mut [Rational128],
    indices: &mut [usize],
) -> Result<bool, ContactError> {
    let base = system.matrix();
    let n = base.rows();
    if base.cols() != n || first.rows() != n || first.cols() != n {
        return Err(ContactError::DimensionMismatch);
    }
    if !base.is_symmetric() || !first.is_symmetric() {
        return Err(ContactError::NonsymmetricForm);
    }
    let nullity = n - system.rank();
    let needed = n.checked_mul(nullity).ok_or(WideError::Overflow)?;
    if scratch.len() < needed || indices.len() < nullity {
        return Err(ContactError::InsufficientWorkspace);
    }
    if !check_kernel_basis(system, basis, scratch, indices)? {
        return Ok(false);
    }
    if nullity == 0 {
        return Ok(true);
    }
    let product = &mut scratch[..needed];
    for (row, entries) in product.chunks_exact_mut(nullity).enumerate() {
        for (col, entry) in entries.iter_mut().enumerate() {
            let mut sum = Rational128::ZERO;
            for k in 0..n {
                sum = sum.checked_add(value(first, row, k).checked_mul(value(basis, k, col))?)?;
            }
            *entry = sum;
        }
    }
    for i in 0..nullity {
        for j in i..nullity {
            let mut sum = Rational128::ZERO;
            for k in 0..n {
                sum = sum.checked_add(value(basis, k, i).checked_mul(product[k * nullity + j])?)?;
            }
            if sum != Rational128::ZERO {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Verify a supplied mixed pairing using direct contraction and the real
/// polarization identity `q(u+v) - q(u-v) = 4 uᵀ A v`. Scratch has one entry
/// per vector coordinate.
pub fn check_mixed_polarization(
    form: Rational128Matrix<'_>,
    u: &[Rational128],
    v: &[Rational128],
    supplied: Rational128,
    scratch: &mut [Rational128],
) -> Result<bool, ContactError> {
    let n = form.rows();
    if form.cols() != n || u.len() != n || v.len() != n {
        return Err(ContactError::DimensionMismatch);
    }
    if !form.is_symmetric() {
        return Err(ContactError::NonsymmetricForm);
    }
    if scratch.len() < n {
        return Err(ContactError::InsufficientWorkspace);
    }
    if mixed(form, u, v)? != supplied {
        return Ok(false);
    }
    let vector = &mut scratch[..n];
    for ((entry, &a), &b) in vector.iter_mut().zip(u).zip(v) {
        *entry = a.checked_add(b)?;
    }
    let plus = form.quadratic(vector)?;
    for ((entry, &a), &b) in vector.iter_mut().zip(u).zip(v) {
        *entry = a.checked_sub(b)?;
    }
    let minus = form.quadratic(vector)?;
    Ok(plus.checked_sub(minus)? == Rational128::from_i128(4).checked_mul(supplied)?)
}
