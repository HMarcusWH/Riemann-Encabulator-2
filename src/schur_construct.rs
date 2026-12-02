//! Exact regular and resonant negative witnesses in the supplied one-shell target.

use crate::{
    canonical_response::check_canonical_response,
    solve::{check_inconsistency_witness, LinearSystem, SolveError},
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

pub(crate) fn dot(left: &[Q], right: &[Q]) -> Result<Q, WideError> {
    left.iter()
        .zip(right)
        .try_fold(Q::ZERO, |sum, (&a, &b)| sum.checked_add(a.checked_mul(b)?))
}

pub(crate) fn check_target(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Q],
) -> Result<Q, SolveError> {
    let predecessor = system.matrix();
    let n = predecessor.cols();
    let order = n.checked_add(1).ok_or(WideError::Overflow)?;
    if coupling.len() != n || full.rows() != order || full.cols() != order {
        return Err(SolveError::DimensionMismatch);
    }
    if !predecessor.is_symmetric() {
        return Err(WideError::InvalidDomain.into());
    }
    for (i, &value) in coupling.iter().enumerate() {
        if full.get(i, n) != Some(value)
            || full.get(n, i) != Some(value)
            || (0..n).any(|j| full.get(i, j) != predecessor.get(i, j))
        {
            return Err(WideError::InvalidDomain.into());
        }
    }
    full.get(n, n).ok_or(SolveError::DimensionMismatch)
}

/// The Schur scalar of a supplied symmetric one-shell target, checked
/// against a canonical response for its actual predecessor and coupling.
/// A wrong response or target is a domain error.
pub fn schur_scalar(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Rational128],
    response: &[Rational128],
    range_coordinates: &[Rational128],
) -> Result<Rational128, SolveError> {
    let terminal = check_target(system, full, coupling)?;
    if !check_canonical_response(system, coupling, response, range_coordinates)? {
        return Err(WideError::InvalidDomain.into());
    }
    Ok(terminal.checked_sub(dot(coupling, response)?)?)
}

/// Construct the regular witness `(-response, 1)` when the checked Schur
/// scalar is strictly negative. Check its actual original quadratic value.
/// If the scalar is nonnegative, return `None` with output untouched.
/// A late arithmetic failure invalidates the output.
pub fn regular_witness_into(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Rational128],
    response: &[Rational128],
    range_coordinates: &[Rational128],
    out: &mut [Rational128],
) -> Result<Option<Rational128>, SolveError> {
    if out.len() != full.rows() {
        return Err(SolveError::DimensionMismatch);
    }
    let scalar = schur_scalar(system, full, coupling, response, range_coordinates)?;
    if scalar >= Q::ZERO {
        return Ok(None);
    }
    for (slot, &entry) in out.iter_mut().zip(response) {
        *slot = entry.checked_neg()?;
    }
    out[response.len()] = Q::ONE;
    let verified = full.quadratic(out)?;
    if verified != scalar {
        return Err(SolveError::RankCertificateRejected);
    }
    Ok(Some(verified))
}

/// Construct a scaled resonant witness from a verified left-kernel
/// obstruction. For `d = bᵀ z`, it is `((-1-c) z, 2d)`. Its strict
/// negative value is checked on the actual full matrix. A late arithmetic
/// failure invalidates the output.
pub fn resonant_witness_into(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Rational128],
    obstruction: &[Rational128],
    out: &mut [Rational128],
) -> Result<Rational128, SolveError> {
    let terminal = check_target(system, full, coupling)?;
    if out.len() != full.rows() {
        return Err(SolveError::DimensionMismatch);
    }
    if !check_inconsistency_witness(system.matrix(), coupling, obstruction)? {
        return Err(WideError::InvalidDomain.into());
    }
    let last = dot(coupling, obstruction)?.checked_mul(Q::from_i128(2))?;
    let scale = Q::from_i128(-1).checked_sub(terminal)?;
    for (slot, &entry) in out.iter_mut().zip(obstruction) {
        *slot = entry.checked_mul(scale)?;
    }
    out[coupling.len()] = last;
    let obtained = full.quadratic(out)?;
    if obtained != last.checked_mul(last)?.checked_neg()? || obtained >= Q::ZERO {
        return Err(SolveError::RankCertificateRejected);
    }
    Ok(obtained)
}

/// Check a strict negative witness on the supplied symmetric target.
pub fn check_negative_witness(
    full: Rational128Matrix<'_>,
    witness: &[Rational128],
) -> Result<bool, SolveError> {
    if !full.is_symmetric() {
        return Err(WideError::InvalidDomain.into());
    }
    Ok(full.quadratic(witness)? < Q::ZERO)
}

/// Evaluate `D - BᵀX` on a supplied symmetric block matrix. Couplings and
/// responses are column-major, with `n` entries per column. Each checked
/// range witness has `r` entries per column. The complement is row-major;
/// its output length determines the required square only through the actual
/// target shape. The caller must discard output after arithmetic failure.
pub fn schur_complement_into(
    system: &LinearSystem<'_>,
    full: Rational128Matrix<'_>,
    coupling: &[Rational128],
    response: &[Rational128],
    range_coordinates: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), SolveError> {
    let a = system.matrix();
    let n = a.cols();
    let rank = system.rank();
    let shell = full
        .rows()
        .checked_sub(n)
        .ok_or(SolveError::DimensionMismatch)?;
    let rectangle = n.checked_mul(shell).ok_or(WideError::Overflow)?;
    let weights = rank.checked_mul(shell).ok_or(WideError::Overflow)?;
    let size = shell.checked_mul(shell).ok_or(WideError::Overflow)?;
    if full.rows() != full.cols()
        || coupling.len() != rectangle
        || response.len() != rectangle
        || range_coordinates.len() != weights
        || out.len() != size
    {
        return Err(SolveError::DimensionMismatch);
    }
    if !a.is_symmetric() || !full.is_symmetric() {
        return Err(WideError::InvalidDomain.into());
    }
    for i in 0..n {
        if (0..n).any(|j| full.get(i, j) != a.get(i, j)) {
            return Err(WideError::InvalidDomain.into());
        }
    }
    for k in 0..shell {
        let b = &coupling[k * n..(k + 1) * n];
        let x = &response[k * n..(k + 1) * n];
        let alpha = &range_coordinates[k * rank..(k + 1) * rank];
        if b.iter()
            .enumerate()
            .any(|(i, &v)| full.get(i, n + k) != Some(v))
            || !check_canonical_response(system, b, x, alpha)?
        {
            return Err(WideError::InvalidDomain.into());
        }
    }
    for i in 0..shell {
        let b = &coupling[i * n..(i + 1) * n];
        for j in i..shell {
            let x = &response[j * n..(j + 1) * n];
            let diagonal = full
                .get(n + i, n + j)
                .ok_or(SolveError::DimensionMismatch)?;
            let value = diagonal.checked_sub(dot(b, x)?)?;
            out[i * shell + j] = value;
            out[j * shell + i] = value;
        }
    }
    Ok(())
}
