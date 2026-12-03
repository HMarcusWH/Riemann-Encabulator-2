//! Finite divisor defects, inversion checks, and squarefree omission bounds.

use crate::{
    dirichlet::visit_pairs,
    mobius::{add_signed, mobius_sieve_into},
    wide::{Rational128, WideError},
};

/// Fill the defect array with `d(k) = delta(k, 1) - sum_{j|k} x(j)`.
///
/// The two slices must share length `N` and represent positive indices
/// `1..=N` at slots `n - 1`. Explicitly include zero coefficients for every
/// omitted index up to the desired horizon. A shape error leaves `out`
/// untouched. Discard `out` after an arithmetic error.
///
/// Work is O(N log(N + 1)) checked operations with constant extra space.
pub fn divisor_defects_into(
    coefficients: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let limit = coefficients.len();
    if out.len() != limit {
        return Err(WideError::DimensionMismatch);
    }
    out.fill(Rational128::ZERO);
    if let Some(first) = out.first_mut() {
        *first = Rational128::ONE;
    }
    visit_pairs(limit, |i, _, index| {
        out[index] = out[index].checked_sub(coefficients[i])?;
        Ok(())
    })
}

/// Check the exact identity `mu*d = mu - x` at every supported index.
///
/// All four arrays have length `N` and use positive indexing with slot
/// `n - 1`. The internally generated genuine Möbius table is a caller
/// workspace. The second workspace holds the convolution while checking
/// the claimed defect. Shape errors leave both workspaces untouched.
/// A checked arithmetic error invalidates the convolution workspace.
/// The empty identity succeeds. Success with `false` reports a mismatch.
///
/// Work is O(N log(N + 1)) checked operations and no extra allocation.
/// Since `mu(1) = 1`, inversion determines the claimed defect uniquely.
pub fn check_divisor_defects(
    coefficients: &[Rational128],
    defect: &[Rational128],
    mobius: &mut [i8],
    scratch: &mut [Rational128],
) -> Result<bool, WideError> {
    let limit = coefficients.len();
    if defect.len() != limit || mobius.len() != limit || scratch.len() != limit {
        return Err(WideError::DimensionMismatch);
    }
    mobius_sieve_into(mobius);
    scratch.fill(Rational128::ZERO);
    visit_pairs(limit, |i, j, index| {
        scratch[index] = add_signed(scratch[index], defect[j], mobius[i])?;
        Ok(())
    })?;
    for ((&value, &coefficient), &mu) in scratch.iter().zip(coefficients).zip(mobius.iter()) {
        let expected = Rational128::from_i128(i128::from(mu)).checked_sub(coefficient)?;
        if value != expected {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Sum the supplied `d(k)^2/k` over a set of unique positive indices.
///
/// The mark workspace has one entry per supported defect slot. Indices can
/// arrive in any order, with arithmetic in the supplied order. Repeated,
/// zero, or out-of-range indices are domain errors. Shape errors leave
/// the mark workspace untouched. After shape validation it is scratch
/// on every outcome. Empty selection gives zero.
///
/// Work is O(N) mark initialization and O(M) checked operations for M
/// selected indices, with constant extra space.
pub fn divisor_defect_energy(
    defect: &[Rational128],
    indices: &[usize],
    selected: &mut [bool],
) -> Result<Rational128, WideError> {
    if defect.len() != selected.len() {
        return Err(WideError::DimensionMismatch);
    }
    mark_indices(indices, selected)?;
    energy(defect, indices)
}

/// Exact energy data for a verified omission at a squarefree index.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct OmissionCertificate {
    /// Omitted positive index.
    pub index: usize,
    /// Sum of all positive divisors of the omitted index.
    pub divisor_sum: i128,
    /// Defect energy over the supplied checked index set.
    pub energy: Rational128,
    /// Arithmetic lower bound `1 / divisor_sum`.
    pub lower_bound: Rational128,
}

/// Verify an omitted squarefree coefficient and its arithmetic energy bound.
///
/// The omitted index must be within `1..=N` with an explicitly zero
/// coefficient. The index set must contain all its positive divisors,
/// once each. Other unique positive indices in the support may also be
/// selected. Defects and the genuine Möbius table are computed from the
/// given coefficients and horizon, using three caller workspaces of
/// length `N`. Shape errors leave every workspace untouched. Omissions
/// with a missing premise return `WideError::InvalidDomain`. Discard the
/// three workspaces after a later error.
///
/// The certificate proves the finite rational defect energy at least
/// `1 / sum_{d|index} d`. Work consists of the sieve, the divisor
/// transform, O(M) visits to the selection, and O(sqrt(index)) divisor
/// checks. Storage beyond the three caller workspaces is constant.
pub fn squarefree_omission_certificate(
    coefficients: &[Rational128],
    index: usize,
    indices: &[usize],
    defect: &mut [Rational128],
    mobius: &mut [i8],
    selected: &mut [bool],
) -> Result<OmissionCertificate, WideError> {
    let limit = coefficients.len();
    if defect.len() != limit || mobius.len() != limit || selected.len() != limit {
        return Err(WideError::DimensionMismatch);
    }
    if index == 0 || index > limit || coefficients[index - 1] != Rational128::ZERO {
        return Err(WideError::InvalidDomain);
    }
    mark_indices(indices, selected)?;
    let divisor_sum = selected_divisor_sum(index, selected)?;
    mobius_sieve_into(mobius);
    if mobius[index - 1] == 0 {
        return Err(WideError::InvalidDomain);
    }

    divisor_defects_into(coefficients, defect)?;
    Ok(OmissionCertificate {
        index,
        divisor_sum,
        energy: energy(defect, indices)?,
        lower_bound: Rational128::new(1, divisor_sum)?,
    })
}

/// Multiply nonnegative defect energy by an assumed nonnegative pulse scale.
///
/// The result is a conditional squared lower bound for the raw residual.
/// It requires an independently established pulse scale, pairing and
/// orthogonality for the same coefficients, selected indices and raw norm.
pub fn conditional_raw_residual_lower_bound(
    defect_energy: Rational128,
    assumed_pulse_scale: Rational128,
) -> Result<Rational128, WideError> {
    if defect_energy < Rational128::ZERO || assumed_pulse_scale < Rational128::ZERO {
        return Err(WideError::InvalidDomain);
    }
    defect_energy.checked_mul(assumed_pulse_scale)
}

fn mark_indices(indices: &[usize], selected: &mut [bool]) -> Result<(), WideError> {
    selected.fill(false);
    for &index in indices {
        let slot = index.checked_sub(1).ok_or(WideError::InvalidDomain)?;
        let mark = selected.get_mut(slot).ok_or(WideError::InvalidDomain)?;
        if *mark {
            return Err(WideError::InvalidDomain);
        }
        *mark = true;
    }
    Ok(())
}

fn energy(defect: &[Rational128], indices: &[usize]) -> Result<Rational128, WideError> {
    let mut total = Rational128::ZERO;
    for &index in indices {
        let value = defect[index - 1];
        let denominator = i128::try_from(index).map_err(|_| WideError::Overflow)?;
        let term = value
            .checked_div(Rational128::from_i128(denominator))?
            .checked_mul(value)?;
        total = total.checked_add(term)?;
    }
    Ok(total)
}

fn selected_divisor_sum(index: usize, selected: &[bool]) -> Result<i128, WideError> {
    let mut sum = 0_i128;
    for divisor in 1..=index.isqrt() {
        if index % divisor != 0 {
            continue;
        }
        let complement = index / divisor;
        if !selected[divisor - 1] || !selected[complement - 1] {
            return Err(WideError::InvalidDomain);
        }
        let term = i128::try_from(divisor).map_err(|_| WideError::Overflow)?;
        sum = sum.checked_add(term).ok_or(WideError::Overflow)?;
        if complement != divisor {
            let term = i128::try_from(complement).map_err(|_| WideError::Overflow)?;
            sum = sum.checked_add(term).ok_or(WideError::Overflow)?;
        }
    }
    Ok(sum)
}
