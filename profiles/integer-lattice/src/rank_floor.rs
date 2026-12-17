//! The two-sided rank floor of preprint Lemma 20.2.
//!
//! Section 20.2 measures a residual `T` with `J` matrices `V_l` and keeps the
//! measurement `V_l T V_l^T` of greatest rank. Lemma 20.2 is what bounds the
//! progress of that loop: some measurement reaches at least half the rank of
//! `T`, so a positive update always removes at least half, and only
//! `O(log 2c)` of them can happen on a continuing path.
//!
//! Two statements carry it, and both enter here only through ranks.
//!
//! `Adaptive.Condenser.two_sided` is Frobenius' inequality in the shape that
//! lets one block measure the row and column spaces at once. It is
//! **unconditional** over a field:
//!
//! ```text
//! rank(V T) + rank(V Tᵀ) ≤ rank(T) + rank(V T Vᵀ)
//! ```
//!
//! Rearranged, it is a lower bound on the two-sided rank — the *Frobenius
//! floor* of this module:
//!
//! ```text
//! rank(V T Vᵀ) ≥ max(0, rank(V T) + rank(V Tᵀ) - rank(T))
//! ```
//!
//! `Adaptive.Condenser.half` then averages over the `J` measurements. Given
//! `0 < rank(T)`, the counting condition `4(c-1) < J·k`, and the two summed
//! one-sided loss bounds, some measurement satisfies
//! `rank(T) ≤ 2·rank(V_l T V_l^T)`.
//!
//! # What this module checks, and what it cannot
//!
//! The matrices appear in both statements only through their ranks, so a
//! checker needs integers rather than matrices, and this module takes
//! integers. That is also its boundary: **it never sees a matrix and cannot
//! confirm that the numbers it is handed are the ranks they claim to be.**
//! That is the caller's premise, the same pattern as the incidence arrays of
//! the rank-one pinning check. Ranks carrying their own certificates come from
//! the core crate's `rank_with_certificate` and `check_rank_certificate` over
//! `Rational128Matrix`; pairing the two is a composition this module describes
//! and does not perform.
//!
//! `half` concludes about the true two-sided ranks, which the premise data
//! does not determine. Its proof uses only `two_sided`, so the same argument
//! already gives the conclusion for the Frobenius floor, which *is* a function
//! of the premise data, and that is the form checked here. Because the floor
//! never exceeds the true rank, establishing it establishes the Lean
//! conclusion too.
//!
//! One condition here is not in the Lean statement. For genuine ranks
//! `rank(V T) ≤ rank(T)` holds automatically, so `half` has no need to say it.
//! A checker handed bare integers does: with one-sided ranks above `rank(T)`
//! the floor is reached trivially while both loss bounds still pass on
//! truncated subtraction. `Realizable` is that guard, and it is a soundness
//! condition rather than part of the floor argument.
//!
//! Nothing here establishes where the loss bounds come from. In the preprint
//! they come from `Condenser.window_loss` over the folded Wronskian, which
//! needs `θ` of multiplicative order at least `12c` in every remaining residue
//! field. None of that is checked, required or represented here.

use crate::LatticeError;

/// The most measurements a single list may carry.
pub const MAX_MEASUREMENTS: usize = 4096;

/// The largest rank, matrix order or window this module will accept.
///
/// These two ceilings do **not** by themselves keep every intermediate inside
/// a `u64`: the summed loss times the window reaches `2^76` at the ceilings,
/// and `rank * (order - 1)` reaches `2^64`. Every such product is formed with
/// a checked multiplication and a configuration that overflows one is refused
/// as `Capacity`, which is a resource answer and carries no verdict.
pub const MAX_FLOOR_RANK: u64 = 1 << 32;

/// Which condition of `Adaptive.Condenser.half` a configuration failed.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RankFloorPremise {
    /// `0 < rank(T)`. At rank zero the conclusion is vacuous; the condition is
    /// kept to mirror the anchor, and refusing it gives up nothing.
    Positive,
    /// `4(c-1) < J·k`: enough measurements, or a wide enough window, for the
    /// averaging to bite. This is the condition that does the work.
    Window,
    /// The summed loss of `rank(V_l T)` over all measurements, times the
    /// window, exceeds `rank(T)·(c-1)`.
    LeftLoss,
    /// The same bound for `rank(V_l Tᵀ)`.
    RightLoss,
    /// The supplied numbers are not the ranks of any matrices of this shape:
    /// a one-sided rank above `rank(T)`, or `rank(T)` above the order `c`.
    /// Neither is part of the Lean statement, where both hold by construction.
    /// Without the first the certificate could be fabricated, since truncated
    /// subtraction hides it while the floor is reached trivially.
    Realizable,
}

/// The outcome of checking the floor on supplied rank data.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RankFloorVerdict {
    /// Every condition held and this measurement's Frobenius floor reaches at
    /// least half the rank of `T`. The floor is reported with it.
    Guaranteed { measurement: usize, floor: u64 },
    /// A condition failed. This is a mathematical refusal about the supplied
    /// data, not a failure.
    PremiseUnmet(RankFloorPremise),
    /// The conditions held and no measurement reached the floor. That cannot
    /// happen unless the theorem or this transcription is wrong, so it is
    /// reported rather than hidden.
    Inconsistent,
}

/// The shape of a measurement list: how many measurements, the order `c` of
/// the matrix being measured, and the window `k` of the loss bound.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FloorShape {
    pub measurements: usize,
    pub order: u64,
    pub window: u64,
}

/// Truncated subtraction, matching the natural subtraction the Lean statement
/// is written in. A loss is never negative.
const fn loss(whole: u64, part: u64) -> u64 {
    whole.saturating_sub(part)
}

/// An upper bound on the integer operations `check_rank_floor` performs, before
/// any work is done. Each measurement is read twice for the two loss sums and
/// once more for its floor, and the two bounds are formed once.
///
/// **A bound and not an exact count.** Every premise is a separate early exit,
/// and even a check that reaches the conclusion stops at the first measurement
/// whose Frobenius floor reaches half the rank, so only a check that refuses
/// the conclusion reads every measurement three times.
pub fn rank_floor_cost(measurements: usize) -> Result<u64, LatticeError> {
    if measurements > MAX_MEASUREMENTS {
        return Err(LatticeError::Capacity);
    }
    let measurements = measurements as u64;
    measurements
        .checked_mul(5)
        .and_then(|value| value.checked_add(4))
        .ok_or(LatticeError::Capacity)
}

/// The certified lower bound on `rank(V T Vᵀ)` from the three other ranks,
/// by `Adaptive.Condenser.two_sided`.
///
/// Returns `Ok(None)` when a one-sided rank exceeds `rank(T)`, which no
/// genuine measurement can do: that is an answer about the supplied numbers
/// rather than a failure.
pub fn frobenius_floor(rank: u64, left: u64, right: u64) -> Result<Option<u64>, LatticeError> {
    if rank > MAX_FLOOR_RANK || left > MAX_FLOOR_RANK || right > MAX_FLOOR_RANK {
        return Err(LatticeError::Capacity);
    }
    if left > rank || right > rank {
        return Ok(None);
    }
    // left + right cannot overflow: both are at most rank, itself bounded.
    Ok(Some(loss(left + right, rank)))
}

/// Whether a claimed two-sided rank is consistent with the three one-sided
/// ranks: at least the Frobenius floor of `Adaptive.Condenser.two_sided`, and
/// at most either one-sided rank.
///
/// A `false` **refutes** the supplied data: no matrices over a field have
/// those four ranks. It does not confirm that any do. `Ok(None)` reports the
/// same unrealizable one-sided ranks as `frobenius_floor`.
///
/// The ceiling is not in the cited theorem and does not need to be.
/// `V T Vᵀ = (V T) Vᵀ` and `V T Vᵀ = (V Tᵀ Vᵀ)ᵀ`, and the rank of a product is
/// at most the rank of either factor, so `rank(V T Vᵀ)` cannot exceed
/// `rank(V T)` or `rank(V Tᵀ)`. Without it the function reported `(1, 1, 1, 2)`
/// as consistent although no matrices realize it. The window is never empty:
/// `left` and `right` are each at most `rank`, so the floor
/// `left + right - rank` is at most either of them.
pub fn check_two_sided(
    rank: u64,
    left: u64,
    right: u64,
    two_sided: u64,
) -> Result<Option<bool>, LatticeError> {
    if two_sided > MAX_FLOOR_RANK {
        return Err(LatticeError::Capacity);
    }
    let Some(floor) = frobenius_floor(rank, left, right)? else {
        return Ok(None);
    };
    let ceiling = if left < right { left } else { right };
    Ok(Some(two_sided >= floor && two_sided <= ceiling))
}

/// Decide the conditions of `Adaptive.Condenser.half` on supplied rank data,
/// then verify the conclusion independently.
///
/// `left[l]` is `rank(V_l T)` and `right[l]` is `rank(V_l Tᵀ)`. Both have one
/// entry per measurement. `rank` is `rank(T)`.
pub fn check_rank_floor(
    rank: u64,
    shape: FloorShape,
    left: &[u64],
    right: &[u64],
) -> Result<RankFloorVerdict, LatticeError> {
    rank_floor_cost(shape.measurements)?;
    if rank > MAX_FLOOR_RANK || shape.order > MAX_FLOOR_RANK || shape.window > MAX_FLOOR_RANK {
        return Err(LatticeError::Capacity);
    }
    if left.len() != shape.measurements || right.len() != shape.measurements {
        return Err(LatticeError::DimensionMismatch);
    }

    // `pos`: at rank zero the conclusion holds vacuously, so refusing here
    // mirrors the anchor without giving anything up.
    if rank == 0 {
        return Ok(RankFloorVerdict::PremiseUnmet(RankFloorPremise::Positive));
    }

    // The guards the Lean statement does not need, because there the matrices
    // supply them. Checked before the loss sums, because truncated subtraction
    // hides exactly this violation while the floor is reached trivially.
    if rank > shape.order || left.iter().chain(right.iter()).any(|&value| value > rank) {
        return Ok(RankFloorVerdict::PremiseUnmet(RankFloorPremise::Realizable));
    }

    // `many`: 4(c-1) < J·k.
    let measurements = shape.measurements as u64;
    let reach = measurements
        .checked_mul(shape.window)
        .ok_or(LatticeError::Capacity)?;
    let span = loss(shape.order, 1);
    let demand = span.checked_mul(4).ok_or(LatticeError::Capacity)?;
    if demand >= reach {
        return Ok(RankFloorVerdict::PremiseUnmet(RankFloorPremise::Window));
    }

    // The two loss bounds. Each sum is at most `measurements * rank`, and the
    // product with the window can exceed a `u64` at the ceilings, so it is
    // formed with a checked multiplication rather than assumed to fit.
    let allowance = rank.checked_mul(span).ok_or(LatticeError::Capacity)?;
    for (side, premise) in [
        (left, RankFloorPremise::LeftLoss),
        (right, RankFloorPremise::RightLoss),
    ] {
        let mut total: u64 = 0;
        for &value in side {
            total = total
                .checked_add(loss(rank, value))
                .ok_or(LatticeError::Capacity)?;
        }
        let weighted = total
            .checked_mul(shape.window)
            .ok_or(LatticeError::Capacity)?;
        if weighted > allowance {
            return Ok(RankFloorVerdict::PremiseUnmet(premise));
        }
    }

    // Verify the conclusion independently of the argument that forces it: find
    // a measurement whose Frobenius floor is at least half the rank.
    for (measurement, (&a, &b)) in left.iter().zip(right.iter()).enumerate() {
        let floor = loss(a + b, rank);
        if rank <= 2 * floor {
            return Ok(RankFloorVerdict::Guaranteed { measurement, floor });
        }
    }
    Ok(RankFloorVerdict::Inconsistent)
}
