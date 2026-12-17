//! The digit and valuation skeleton of the two interpolations.
//!
//! Section 2 of the preprint recovers an exponent `x < N = q^d - 1`, written in
//! radix `q = s^2` with each digit split at weight `s`, from two multiplicity
//! vectors read off an interpolation. The first pass pins each half-digit only
//! to within a one-sided residue error; a **single simultaneous shift** then
//! moves every half-digit into a central window, which is what makes the second
//! pass exact. This module is that shift, its two window predicates, the
//! end-around carry arithmetic they rest on, and the exact digit reassembly.
//!
//! Everything here is arithmetic on natural-number digits. There is no field,
//! no polynomial and no modulus in the residue-ring sense, which is why the
//! skeleton ports at all: the interpolations themselves run over `F_{q^d}` and
//! are not represented anywhere in this library.
//!
//! # What is being checked
//!
//! Write `high[i]` and `low[i]` for the two halves of radix-`q` digit `i`.
//! Given multiplicity vectors `nu` and `mu`, the shift digits are
//!
//! ```text
//! u[i] = (s/2 - nu[i]) mod s,    v[i] = (s/2 + mu[i] + 1) mod s
//! ```
//!
//! and the claim is that adding them, with the end-around carry of the modulus
//! `q^d - 1`, moves every half-digit from the approximation window
//!
//! ```text
//! (nu[i] + s - high[i]) mod s <= e,    (mu[i] + low[i] + 1) mod s <= e
//! ```
//!
//! into the central window
//!
//! ```text
//! s/2 - e <= high[i] <= s/2 + 1,    s/2 <= low[i] <= s/2 + e + 1
//! ```
//!
//! where `e = 4d + 4` is the margin of the preprint's Lemma 2.2. Both windows
//! are decidable on bare digits, so [`apply_centre_shift`] checks the first,
//! performs the shift, and then checks the second **independently** rather than
//! trusting the implication; a disagreement is reported as
//! [`ShiftVerdict::Escaped`] instead of being hidden.
//!
//! # Why one carry bit per half suffices
//!
//! The shift is added in radix `s` over `2 * d` positions, interleaved
//! `low[0], high[0], low[1], high[1], ...`, with the carry out of the top
//! position added back at the bottom. Each half-digit therefore receives an
//! incoming carry of `0` or `1`, and the two windows are wide enough to absorb
//! one bit on each side. The windows fit inside `[0, s)` exactly when
//! `e + 1 < s/2`, which an admissible shape guarantees: `s >= 32d` and
//! `d >= 2` give `s/2 >= 16d > 4d + 5`.

use crate::{require_positions, LatticeError};

/// The largest number of radix-`q` positions a shape may declare.
pub const MAX_DIGIT_POSITIONS: usize = 4096;

/// The largest half-digit radix, so that `q = s * s` and the per-digit
/// intermediates stay inside a `u64`.
pub const MAX_DIGIT_SPLIT: u64 = 1 << 31;

/// A radix shape: `positions` digits in radix `split * split`, each split at
/// weight `split`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct DigitShape {
    /// The number of radix-`q` positions, written `d` in the preprint.
    pub positions: usize,
    /// The half-digit radix, written `s`.
    pub split: u64,
}

/// The outcome of a simultaneous centring shift.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ShiftVerdict {
    /// Every shifted half-digit lies in its central window.
    Centred,
    /// The multiplicities do not approximate the digits at this position, so
    /// the shift is not the one the statement is about.
    NotApproximate {
        /// The first position at which the approximation window fails.
        position: usize,
    },
    /// The approximation held, the shift was applied, and a half-digit still
    /// lies outside its window. Unreachable unless the statement or this
    /// transcription is wrong, and reported rather than hidden.
    Escaped {
        /// The first position at which the central window fails.
        position: usize,
    },
}

/// Whether a shape is one the statement covers: at least two positions, a
/// power-of-two split, and `split` at least `32 * positions`.
///
/// Refuses the position count as [`LatticeError::DimensionMismatch`] and the
/// split as [`LatticeError::InvalidModulus`], the latter being the error this
/// profile uses for a radix outside its admissible range.
pub fn check_digit_shape(shape: DigitShape) -> Result<(), LatticeError> {
    if shape.positions < 2 || shape.positions > MAX_DIGIT_POSITIONS {
        return Err(LatticeError::DimensionMismatch);
    }
    if shape.split > MAX_DIGIT_SPLIT || !shape.split.is_power_of_two() {
        return Err(LatticeError::InvalidModulus);
    }
    let least = 32u64
        .checked_mul(shape.positions as u64)
        .ok_or(LatticeError::Capacity)?;
    if shape.split < least {
        return Err(LatticeError::InvalidModulus);
    }
    Ok(())
}

/// The margin `e = 4 * positions + 4` of the preprint's Lemma 2.2.
pub fn multiplicity_margin(positions: usize) -> Result<u64, LatticeError> {
    if positions == 0 || positions > MAX_DIGIT_POSITIONS {
        return Err(LatticeError::DimensionMismatch);
    }
    Ok(4 * positions as u64 + 4)
}

/// An upper bound on the integer operations [`apply_centre_shift`] performs.
///
/// A **bound and not an exact count**, which sets it apart from the other
/// preflights in this crate: the carry ripple stops at the first position that
/// does not carry, so the true figure lies between `14 * positions + 2` and
/// this. The bound is what a caller sizing a budget needs.
pub fn digit_shift_cost(positions: usize) -> Result<u64, LatticeError> {
    if positions == 0 || positions > MAX_DIGIT_POSITIONS {
        return Err(LatticeError::DimensionMismatch);
    }
    Ok(18 * positions as u64 + 4)
}

/// `q^positions - 1`, the modulus the digits wrap at.
///
/// Built as `n = n * q + (q - 1)` so that it overflows exactly when the answer
/// would, which is [`LatticeError::Capacity`]. The boundary is sharp: a shape
/// whose box is `2^128` has `q^d - 1 = u128::MAX` and is accepted.
pub fn digit_box(shape: DigitShape) -> Result<u128, LatticeError> {
    check_digit_shape(shape)?;
    let radix = u128::from(shape.split)
        .checked_mul(u128::from(shape.split))
        .ok_or(LatticeError::Capacity)?;
    let mut box_size = 0u128;
    for _ in 0..shape.positions {
        box_size = box_size
            .checked_mul(radix)
            .and_then(|scaled| scaled.checked_add(radix - 1))
            .ok_or(LatticeError::Capacity)?;
    }
    Ok(box_size)
}

/// The shift digits `u[i] = (s/2 - nu[i]) mod s` and
/// `v[i] = (s/2 + mu[i] + 1) mod s`.
///
/// The multiplicities are reduced modulo the split before anything else, which
/// changes no result — the windows and the shift both see them only modulo the
/// split — and keeps every intermediate inside a `u64` whatever the caller
/// supplies.
pub fn centre_shift(
    shape: DigitShape,
    nu: &[u64],
    mu: &[u64],
    high: &mut [u64],
    low: &mut [u64],
) -> Result<(), LatticeError> {
    check_digit_shape(shape)?;
    require_positions(
        shape.positions,
        &[nu.len(), mu.len(), high.len(), low.len()],
    )?;
    let split = shape.split;
    let half = split / 2;
    for index in 0..shape.positions {
        high[index] = (half + split - nu[index] % split) % split;
        low[index] = (half + mu[index] % split + 1) % split;
    }
    Ok(())
}

/// The exact digits of the second pass: `a[i] = nu[i] - 1`, `b[i] = s - mu[i]`.
///
/// `Ok(false)` when a multiplicity is outside `1..=split`, so that the
/// subtraction would leave the canonical digit range. That is the preprint's
/// range rejection and is an answer about the input, not a failure. On a
/// rejection the output arrays hold partial data.
pub fn recover_digits(
    shape: DigitShape,
    nu: &[u64],
    mu: &[u64],
    high: &mut [u64],
    low: &mut [u64],
) -> Result<bool, LatticeError> {
    check_digit_shape(shape)?;
    require_positions(
        shape.positions,
        &[nu.len(), mu.len(), high.len(), low.len()],
    )?;
    let split = shape.split;
    for index in 0..shape.positions {
        if nu[index] == 0 || nu[index] > split || mu[index] == 0 || mu[index] > split {
            return Ok(false);
        }
        high[index] = nu[index] - 1;
        low[index] = split - mu[index];
    }
    Ok(true)
}

/// Whether the multiplicities approximate the digits to within the margin.
///
/// `Ok(None)` when every position holds; `Ok(Some(i))` names the first that
/// does not. Refuses a half-digit at or above the split as
/// [`LatticeError::DimensionMismatch`], since that is not a digit.
pub fn check_approximate(
    shape: DigitShape,
    high: &[u64],
    low: &[u64],
    nu: &[u64],
    mu: &[u64],
) -> Result<Option<usize>, LatticeError> {
    check_digit_shape(shape)?;
    require_positions(
        shape.positions,
        &[nu.len(), mu.len(), high.len(), low.len()],
    )?;
    let split = shape.split;
    let margin = multiplicity_margin(shape.positions)?;
    for index in 0..shape.positions {
        if high[index] >= split || low[index] >= split {
            return Err(LatticeError::DimensionMismatch);
        }
        let first = (nu[index] % split + split - high[index]) % split;
        let second = (mu[index] % split + low[index] + 1) % split;
        if first > margin || second > margin {
            return Ok(Some(index));
        }
    }
    Ok(None)
}

/// Whether every half-digit lies in its central window.
///
/// `Ok(None)` when every position holds; `Ok(Some(i))` names the first that
/// does not.
pub fn check_central(
    shape: DigitShape,
    high: &[u64],
    low: &[u64],
) -> Result<Option<usize>, LatticeError> {
    check_digit_shape(shape)?;
    require_positions(shape.positions, &[high.len(), low.len()])?;
    let split = shape.split;
    let half = split / 2;
    let margin = multiplicity_margin(shape.positions)?;
    // An admissible shape has margin + 1 < half, so neither bound saturates;
    // the saturating subtraction is there so that the predicate is total.
    let floor = half.saturating_sub(margin);
    for index in 0..shape.positions {
        if high[index] >= split || low[index] >= split {
            return Err(LatticeError::DimensionMismatch);
        }
        let centred = floor <= high[index]
            && high[index] <= half + 1
            && half <= low[index]
            && low[index] <= half + margin + 1;
        if !centred {
            return Ok(Some(index));
        }
    }
    Ok(None)
}

/// Every digit of both halves must lie below the split.
///
/// Checked before any half is written, so a refused call leaves the caller's
/// vectors exactly as they were and can be retried with corrected input.
fn digits_in_range(shape: DigitShape, halves: &[&[u64]]) -> Result<(), LatticeError> {
    for half in halves {
        for index in 0..shape.positions {
            if half[index] >= shape.split {
                return Err(LatticeError::DimensionMismatch);
            }
        }
    }
    Ok(())
}

/// Replace the all-maximal vector by zero, reporting whether it did.
///
/// `q^positions - 1` has two representations in this digit system: all zeros
/// and all `split - 1`. The ripple can land on either, and both paths of both
/// operations normalize through here, so a result is never the non-canonical
/// one. Without it `check_central` reports a centred value as outside the
/// window, because every digit sits at the top of its range rather than in the
/// middle.
fn normalize_non_canonical_zero(shape: DigitShape, high: &mut [u64], low: &mut [u64]) -> bool {
    let split = shape.split;
    let maximal =
        (0..shape.positions).all(|index| high[index] == split - 1 && low[index] == split - 1);
    if maximal {
        for index in 0..shape.positions {
            high[index] = 0;
            low[index] = 0;
        }
    }
    maximal
}

/// Add a digit vector modulo `q^positions - 1`, in place.
///
/// A radix-`split` ripple over the `2 * positions` half-digits, interleaved
/// low half first, with the carry out of the top added back at the bottom.
///
/// **Returns whether the ripple reduced**, which is exactly when the sum of the
/// two operands as integers reaches or exceeds the modulus. That covers two
/// paths and not one: the cyclic carry fires when the sum is strictly above the
/// modulus, and the sum lands on the all-maximal vector when it equals the
/// modulus exactly, which the normalization below then rewrites as zero. An
/// earlier revision documented this as the cyclic carry alone, which the
/// normalizing path contradicts — it returns `true` having fired no carry. The
/// two paths are not distinguished in the return value because a caller can see
/// the difference only in the result, and the predicate the shift needs is
/// whether a reduction happened.
///
/// An all-maximal vector is the non-canonical representative of zero and is
/// normalized to zero on both branches, which is what makes the reduction exact
/// rather than off by one at the two points where a sum lands on the modulus.
///
/// Every position of both operands is checked before any digit is written, so
/// a refusal leaves the caller's vectors as they were and the call can be
/// retried.
pub fn add_end_around(
    shape: DigitShape,
    high: &mut [u64],
    low: &mut [u64],
    addend_high: &[u64],
    addend_low: &[u64],
) -> Result<bool, LatticeError> {
    check_digit_shape(shape)?;
    require_positions(
        shape.positions,
        &[high.len(), low.len(), addend_high.len(), addend_low.len()],
    )?;
    digits_in_range(shape, &[high, low, addend_high, addend_low])?;
    let split = shape.split;
    let mut carry = 0u64;
    for index in 0..shape.positions {
        let total = low[index] + addend_low[index] + carry;
        low[index] = total % split;
        carry = total / split;
        let total = high[index] + addend_high[index] + carry;
        high[index] = total % split;
        carry = total / split;
    }
    if carry == 0 {
        // No wrap, but the sum can still have landed exactly on the modulus,
        // which is zero.
        return Ok(normalize_non_canonical_zero(shape, high, low));
    }
    // One end-around bit, which cannot carry out a second time.
    let mut pending = 1u64;
    for index in 0..shape.positions {
        if pending == 0 {
            break;
        }
        let total = low[index] + pending;
        low[index] = total % split;
        pending = total / split;
        if pending == 0 {
            break;
        }
        let total = high[index] + pending;
        high[index] = total % split;
        pending = total / split;
    }
    // This path lands on the modulus too, at the single point where both
    // operands are it: `box + box - (box + 1) + 1 = box`. Normalizing only the
    // other branch left that one sum reporting the non-canonical zero.
    normalize_non_canonical_zero(shape, high, low);
    Ok(true)
}

/// Subtract a digit vector modulo `q^positions - 1`, in place.
///
/// The complement of a digit vector is its difference from the modulus, digit
/// by digit, so subtraction is the same ripple applied to the complemented
/// subtrahend. It normalizes the all-maximal result to zero on both branches,
/// as the addition does.
///
/// **Returns whether the ripple reduced**, on the same reading as
/// [`add_end_around`]: the sum formed internally is `minuend + modulus -
/// subtrahend`, which reaches the modulus exactly when the minuend is at least
/// the subtrahend, so the returned value is that comparison. As in the addition
/// it is `true` on the normalizing path as well as on the carry path.
///
/// Every position of both operands is checked before any digit is written, so
/// a refusal leaves the caller's vectors as they were and the call can be
/// retried.
pub fn subtract_end_around(
    shape: DigitShape,
    high: &mut [u64],
    low: &mut [u64],
    subtrahend_high: &[u64],
    subtrahend_low: &[u64],
) -> Result<bool, LatticeError> {
    check_digit_shape(shape)?;
    require_positions(
        shape.positions,
        &[
            high.len(),
            low.len(),
            subtrahend_high.len(),
            subtrahend_low.len(),
        ],
    )?;
    // Checked up front, not inside the loop below: validating a position in the
    // same pass that rewrites it left the caller's vectors half-updated when a
    // later digit was out of range, with nothing to retry from. The addition
    // has always checked first; this is the same contract.
    digits_in_range(shape, &[high, low, subtrahend_high, subtrahend_low])?;
    let split = shape.split;
    let mut carry = 0u64;
    for index in 0..shape.positions {
        let total = low[index] + (split - 1 - subtrahend_low[index]) + carry;
        low[index] = total % split;
        carry = total / split;
        let total = high[index] + (split - 1 - subtrahend_high[index]) + carry;
        high[index] = total % split;
        carry = total / split;
    }
    if carry == 0 {
        return Ok(normalize_non_canonical_zero(shape, high, low));
    }
    let mut pending = 1u64;
    for index in 0..shape.positions {
        if pending == 0 {
            break;
        }
        let total = low[index] + pending;
        low[index] = total % split;
        pending = total / split;
        if pending == 0 {
            break;
        }
        let total = high[index] + pending;
        high[index] = total % split;
        pending = total / split;
    }
    // Subtracting zero from the modulus reaches this branch and lands back on
    // the all-maximal vector, so it normalizes here as well.
    normalize_non_canonical_zero(shape, high, low);
    Ok(true)
}

/// Check the approximation window, apply the centring shift, and check the
/// central window independently.
///
/// The shift is written into the caller's scratch arrays, which must be as long
/// as the position count. On [`ShiftVerdict::NotApproximate`] the digits are
/// left untouched; otherwise they hold the shifted value, whether or not the
/// central window held.
#[allow(clippy::too_many_arguments)]
pub fn apply_centre_shift(
    shape: DigitShape,
    high: &mut [u64],
    low: &mut [u64],
    nu: &[u64],
    mu: &[u64],
    shift_high: &mut [u64],
    shift_low: &mut [u64],
) -> Result<ShiftVerdict, LatticeError> {
    check_digit_shape(shape)?;
    digit_shift_cost(shape.positions)?;
    require_positions(shape.positions, &[shift_high.len(), shift_low.len()])?;
    if let Some(position) = check_approximate(shape, high, low, nu, mu)? {
        return Ok(ShiftVerdict::NotApproximate { position });
    }
    centre_shift(shape, nu, mu, shift_high, shift_low)?;
    add_end_around(shape, high, low, shift_high, shift_low)?;
    if let Some(position) = check_central(shape, high, low)? {
        return Ok(ShiftVerdict::Escaped { position });
    }
    Ok(ShiftVerdict::Centred)
}

/// Pack half-digits into the integer they represent.
///
/// Refuses a shape whose box exceeds the `u128` range as
/// [`LatticeError::Capacity`], which is the same boundary [`digit_box`] reports.
pub fn pack_digits(shape: DigitShape, high: &[u64], low: &[u64]) -> Result<u128, LatticeError> {
    digit_box(shape)?;
    require_positions(shape.positions, &[high.len(), low.len()])?;
    let split = u128::from(shape.split);
    let radix = split * split;
    let mut packed = 0u128;
    for index in (0..shape.positions).rev() {
        if high[index] >= shape.split || low[index] >= shape.split {
            return Err(LatticeError::DimensionMismatch);
        }
        let digit = split * u128::from(high[index]) + u128::from(low[index]);
        packed = packed
            .checked_mul(radix)
            .and_then(|scaled| scaled.checked_add(digit))
            .ok_or(LatticeError::Capacity)?;
    }
    Ok(packed)
}

/// Split an integer into half-digits, the inverse of [`pack_digits`] on the
/// canonical range.
///
/// A value above [`digit_box`] is refused as
/// [`LatticeError::DimensionMismatch`], which is the refusal [`pack_digits`]
/// gives a digit at or above the split and means the same thing here: the
/// value needs more positions than the shape declares. The range is tested
/// before anything is written, so a refusal leaves the caller's arrays
/// untouched and the call can be retried. An earlier revision divided the
/// surplus out instead and returned the value modulo the box as a well-formed
/// answer, so unpacking one above the box reported every digit zero and
/// reported success, and a caller lost the high part without being told.
/// Where the box is the whole `u128` range no value can be refused, and the
/// test costs one comparison.
pub fn unpack_digits(
    shape: DigitShape,
    packed: u128,
    high: &mut [u64],
    low: &mut [u64],
) -> Result<(), LatticeError> {
    let box_size = digit_box(shape)?;
    require_positions(shape.positions, &[high.len(), low.len()])?;
    if packed > box_size {
        return Err(LatticeError::DimensionMismatch);
    }
    let split = u128::from(shape.split);
    let radix = split * split;
    let mut remaining = packed;
    for index in 0..shape.positions {
        let digit = remaining % radix;
        remaining /= radix;
        high[index] = (digit / split) as u64;
        low[index] = (digit % split) as u64;
    }
    Ok(())
}
