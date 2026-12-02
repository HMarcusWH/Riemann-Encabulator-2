//! Scaled moment jets and exact finite Riesz and seam ledgers.
//!
//! ```
//! use riemann_encabulator::{
//!     moment_jets::scaled_ordinary_moment_jet, wide::Rational128,
//! };
//!
//! let weights = [1, -4, 6, -4, 1].map(Rational128::from_i128);
//! let mut moments = [Rational128::ZERO; 5];
//! let jet = scaled_ordinary_moment_jet(&weights, 4, &mut moments).unwrap();
//! assert_eq!(jet.order(), 9);
//! assert_eq!(jet.ordinary(), Rational128::from_i128(1152));
//! assert_eq!(jet.taylor().unwrap(), Rational128::new(1, 315).unwrap());
//! ```

use crate::{
    jets::ordinary_derivative_to_jet,
    moments::moments_into,
    wide::{Rational128, WideError},
};

/// Checked scaled ordinary derivative at the moment-selected order.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ScaledMomentJet {
    order: usize,
    ordinary: Rational128,
}

impl ScaledMomentJet {
    /// Return the ordinary derivative order `2*r + 1`.
    pub const fn order(self) -> usize {
        self.order
    }

    /// Return the ordinary value after factoring out `(2π)^(2*r)`.
    pub const fn ordinary(self) -> Rational128 {
        self.ordinary
    }

    /// Divide the scaled ordinary value by the order factorial.
    pub fn taylor(self) -> Result<Rational128, WideError> {
        ordinary_derivative_to_jet(self.ordinary, self.order)
    }
}

/// Verify the real centered lower moments and compute `2*(-1)^r*M_r^2`.
///
/// The result is the scaled ordinary order `2*r + 1`, before any factorial
/// normalization. `weights` uses the nonempty odd P19 window `-K..=K`.
/// Supply at least `r + 1` rational scratch entries. A nonzero lower moment
/// returns `InvalidDomain`; the selected moment itself may vanish. Arithmetic
/// failure may change scratch. No physical factor involving π is evaluated.
pub fn scaled_ordinary_moment_jet(
    weights: &[Rational128],
    moment_order: usize,
    scratch: &mut [Rational128],
) -> Result<ScaledMomentJet, WideError> {
    let order = moment_order
        .checked_mul(2)
        .and_then(|value| value.checked_add(1))
        .ok_or(WideError::Overflow)?;
    let moments = scratch
        .get_mut(..=moment_order)
        .ok_or(WideError::DimensionMismatch)?;
    moments_into(weights, moments)?;
    let (selected, lower) = moments.split_last().ok_or(WideError::DimensionMismatch)?;
    if lower.iter().any(|&value| value != Rational128::ZERO) {
        return Err(WideError::InvalidDomain);
    }
    let sign_and_scale = Rational128::from_i128(if moment_order % 2 == 0 { 2 } else { -2 });
    let ordinary = selected
        .checked_mul(*selected)?
        .checked_mul(sign_and_scale)?;
    Ok(ScaledMomentJet { order, ordinary })
}

/// Contract the ascending polynomial coefficients against centered moments.
///
/// Computes `Σ_j polynomial[j] * M_j`, equivalently the weighted sum of
/// polynomial evaluations on the P19 window. An empty polynomial gives zero
/// on a valid window. Uses `polynomial.len()` rational scratch entries.
pub fn polynomial_moment_contraction(
    weights: &[Rational128],
    polynomial: &[Rational128],
    scratch: &mut [Rational128],
) -> Result<Rational128, WideError> {
    let moments = scratch
        .get_mut(..polynomial.len())
        .ok_or(WideError::DimensionMismatch)?;
    moments_into(weights, moments)?;
    polynomial
        .iter()
        .zip(moments.iter())
        .try_fold(Rational128::ZERO, |sum, (&coefficient, &moment)| {
            sum.checked_add(coefficient.checked_mul(moment)?)
        })
}

/// The three supplied order-independent terms subtracted from the pole–prime channel.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RieszChannels {
    /// Reduced archimedean diagonal energy.
    pub archimedean_diagonal: Rational128,
    /// Reduced archimedean off-diagonal energy.
    pub archimedean_off_diagonal: Rational128,
    /// Scalar correction with the squared input norm already included.
    pub scalar_correction: Rational128,
}

/// Identity and shared corrections for a supplied finite Riesz ledger side.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RieszContext<'a> {
    /// Strictly positive supplied aperture.
    pub aperture: Rational128,
    /// Centered cutoff `K`, giving exactly `2*K + 1` real coordinates.
    pub cutoff: usize,
    /// The supplied source coordinates, in increasing centered index order.
    pub coordinates: &'a [Rational128],
    /// Nonempty caller-supplied source identity bytes.
    pub source: &'a [u8],
    /// Corrections that must agree on both sides of the step.
    pub channels: RieszChannels,
}

/// One exact supplied pole–prime value and complete Riesz total.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RieszLedger<'a> {
    /// Supplied source identity and shared corrections.
    pub context: RieszContext<'a>,
    /// Riesz order of this ledger side.
    pub order: usize,
    /// Supplied pole–prime value at this order.
    pub pole_prime: Rational128,
    /// Claimed pole–prime value minus the three correction terms.
    pub total: Rational128,
}

/// One supplied signed boundary product for a step from order `j` to `j + 1`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RieszEndpoint {
    /// Derivative order of the supplied endpoint jet, equal to `j + 1`.
    pub derivative_order: usize,
    /// Signed endpoint coefficient in the supplied jet's scale.
    pub factor: Rational128,
    /// Supplied ordinary endpoint jet value, with scale accounted for in `factor`.
    pub jet: Rational128,
}

fn validate_context(context: RieszContext<'_>) -> Result<(), WideError> {
    let count = context
        .cutoff
        .checked_mul(2)
        .and_then(|value| value.checked_add(1))
        .ok_or(WideError::Overflow)?;
    if context.coordinates.len() != count {
        return Err(WideError::DimensionMismatch);
    }
    if context.aperture <= Rational128::ZERO || context.source.is_empty() {
        return Err(WideError::InvalidDomain);
    }
    Ok(())
}

fn check_total(ledger: RieszLedger<'_>) -> Result<bool, WideError> {
    let channels = ledger.context.channels;
    Ok(ledger
        .pole_prime
        .checked_sub(channels.archimedean_diagonal)?
        .checked_sub(channels.archimedean_off_diagonal)?
        .checked_sub(channels.scalar_correction)?
        == ledger.total)
}

/// Check both complete totals and the signed adjacent-step endpoint identity.
///
/// The same aperture, cutoff, coordinates, source identity and three correction
/// terms must occur on both sides. A mismatch or wrong supplied total returns
/// `Ok(false)`. Invalid domain or bounded arithmetic failure returns an error.
/// Source bytes identify a supplied ledger; this check does not attest their
/// origin or establish any physical integral or derivative.
pub fn check_riesz_step(
    previous: RieszLedger<'_>,
    next: RieszLedger<'_>,
    endpoint: RieszEndpoint,
) -> Result<bool, WideError> {
    validate_context(previous.context)?;
    validate_context(next.context)?;
    let order = previous.order.checked_add(1).ok_or(WideError::Overflow)?;
    if previous.context != next.context
        || next.order != order
        || endpoint.derivative_order != order
        || !check_total(previous)?
        || !check_total(next)?
    {
        return Ok(false);
    }
    Ok(next
        .total
        .checked_add(endpoint.factor.checked_mul(endpoint.jet)?)?
        == previous.total)
}

/// Check equal left and right seam jets and a vanishing signed entering jet.
///
/// All three slices use the same coefficient convention and contain consecutive
/// orders starting at zero. They must have a common positive length. Equality
/// certifies only the supplied finite arrays.
pub fn check_seam_jets(
    left: &[Rational128],
    right: &[Rational128],
    entering: &[Rational128],
) -> Result<bool, WideError> {
    if left.is_empty() || left.len() != right.len() || left.len() != entering.len() {
        return Err(WideError::DimensionMismatch);
    }
    Ok(left == right && entering.iter().all(|&value| value == Rational128::ZERO))
}
