//! Deterministic search data for a ratio of known multiplicative order.
//!
//! Section 20.1 of the preprint chooses `theta` by a scan: maintain an element
//! of the *same known order* in every remaining residue field of the working
//! modulus, test each candidate `a = 2, ..., m` against that order, and either
//! adopt `a` as the ratio or replace the maintained element by one whose order
//! is the least common multiple of the two. The scan never factors the working
//! modulus; whenever a difference from one turns out to be a nonzero nonunit it
//! splits the modulus by the rule of section 8.4 and continues on each part.
//!
//! This module supplies the three exact steps the scan is built from and does
//! not supply the scan. The loop, its split tree and the counting argument that
//! some `a` below `12c` works are the caller's; see `docs/adr/`.
//!
//! # The uniform-order certificate
//!
//! The load-bearing observation is that the scan's invariant — order exactly
//! `e` in *every* residue field — has a finite certificate that does not factor
//! the modulus. For `g` with `g^e = 1` modulo `D`:
//!
//! > `g` has order exactly `e` in every residue field of `D` if and only if
//! > `gcd(g^(e/p) - 1, D) = 1` for every prime `p` dividing `e`.
//!
//! One direction is the one that matters. Let `q` be a prime divisor of `D`.
//! From `g^e = 1` the order of `g` modulo `q` divides `e`; were it proper it
//! would divide `e/p` for some prime `p | e`, so `q` would divide both
//! `g^(e/p) - 1` and `D`, and hence that gcd. The order modulo `D` is *not*
//! enough on its own: `4` has order two modulo `15` and order one modulo `3`.
//!
//! The test has three outcomes and they are the scan's three outcomes. Every
//! gcd one is [`OrderVerdict::Uniform`]. A gcd equal to the modulus means
//! `g^(e/p) = 1` modulo `D` already, so the order divides `e/p` everywhere and
//! the claimed order is wrong: [`OrderVerdict::Smaller`]. A gcd strictly
//! between is [`OrderVerdict::Split`], and the value it reports is a nonzero
//! nonunit, which is what the rule of section 8.4 consumes.
//!
//! An intermediate gcd carries no more information than that. It does **not**
//! mean the order survives at some prime divisors of `D` and not others: at
//! `D = 12`, `g = 7`, `e = 2` the gcd is `gcd(6, 12) = 6`, yet `7 = 1` modulo
//! both `2` and `3`, so the order is one in both residue fields. The gcd sees
//! prime powers, not primes.
//!
//! # Cost
//!
//! Only [`least_unit_exponent`] has an unbounded cost, and
//! [`ratio_search_cost`] states it. Everything else here is bounded by a
//! constant: [`order_prime_divisors`] performs at most 65,535 trial divisions,
//! because a `u32` with no prime factor below its square root is prime, and
//! [`check_uniform_order`] adds at most nine modular exponentiations of at most
//! 32 squaring steps each, since nine is the largest number of distinct primes a
//! `u32` admits.

use crate::{
    gcd, require_modulus,
    residue_arithmetic::{canonical, multiply_mod, power_mod, sub_mod},
    unitary_split, LatticeError,
};

/// The largest order a verdict may mention.
///
/// Orders are exponents, and the modular exponentiation this module is built on
/// takes a `u32`, so this is the width of that exponent rather than a choice.
pub const MAX_RATIO_ORDER: u32 = u32::MAX;

/// The largest number of successive powers [`least_unit_exponent`] will take.
pub const MAX_RATIO_WORK: u64 = 1 << 24;

/// The largest number of distinct prime divisors a `u32` order can have.
///
/// Tight: `2 * 3 * 5 * 7 * 11 * 13 * 17 * 19 * 23 = 223_092_870` is below
/// `2^32` and multiplying by the tenth prime exceeds it.
pub const MAX_ORDER_PRIMES: usize = 9;

/// The outcome of testing a claimed uniform order.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum OrderVerdict {
    /// The residue has the claimed order in every residue field of the modulus.
    Uniform,
    /// `base^order` is not one, so `order` is not an exponent of the residue.
    NotAnExponent,
    /// `base^(order / prime)` is already one modulo the whole modulus, so the
    /// true order divides `order / prime` in every residue field.
    Smaller {
        /// The least prime divisor of the claimed order that witnesses this.
        prime: u32,
    },
    /// `base^(order / prime) - 1` is a nonzero nonunit sharing `divisor` with
    /// the modulus: the split trigger of section 8.4.
    Split {
        /// The least prime divisor of the claimed order that witnesses this.
        prime: u32,
        /// `gcd(base^(order / prime) - 1, modulus)`, strictly between one and
        /// the modulus.
        divisor: u128,
    },
}

/// An upper bound on the modular multiplications [`least_unit_exponent`]
/// performs.
///
/// One fewer than the limit, because the power tested at the limit is never
/// advanced: the next exponent is outside the range being searched. This is a
/// **bound and not an exact count** — a search that finds the exponent `e`
/// performs `e - 1` multiplications and stops, so only an exhausted search
/// reaches the figure.
///
/// Refuses a limit above [`MAX_RATIO_WORK`] as [`LatticeError::Capacity`]
/// rather than reporting a cost the profile will not spend. The ceiling is
/// compared against the limit itself, so lowering the reported figure does not
/// admit a longer search than before.
pub fn ratio_search_cost(limit: u32) -> Result<u64, LatticeError> {
    if limit == 0 {
        return Err(LatticeError::DimensionMismatch);
    }
    if u64::from(limit) > MAX_RATIO_WORK {
        return Err(LatticeError::Capacity);
    }
    Ok(u64::from(limit) - 1)
}

/// The distinct prime divisors of `order`, ascending, written into `into`.
///
/// Returns how many were written. `into` must hold at least
/// [`MAX_ORDER_PRIMES`] entries, which is enough for every `u32`, so this can
/// never run out of room. An `order` of one has no prime divisors and writes
/// nothing.
///
/// Trial division only: this factors the small order the scan carries, never
/// the working modulus.
pub fn order_prime_divisors(order: u32, into: &mut [u32]) -> Result<usize, LatticeError> {
    if order == 0 {
        return Err(LatticeError::DimensionMismatch);
    }
    if into.len() < MAX_ORDER_PRIMES {
        return Err(LatticeError::DimensionMismatch);
    }
    let mut remaining = order;
    let mut found = 0usize;
    let mut candidate = 2u32;
    while u64::from(candidate) * u64::from(candidate) <= u64::from(remaining) {
        if remaining % candidate == 0 {
            into[found] = candidate;
            found += 1;
            while remaining % candidate == 0 {
                remaining /= candidate;
            }
        }
        candidate += if candidate == 2 { 1 } else { 2 };
    }
    if remaining > 1 {
        into[found] = remaining;
        found += 1;
    }
    Ok(found)
}

/// Whether `base` has order exactly `order` in every residue field of
/// `modulus`.
///
/// The claimed order is tested, not computed: a caller that does not already
/// know it obtains one with [`least_unit_exponent`] first. The primes of
/// `order` are scanned in increasing order and the first gcd that is not one
/// decides the verdict, so the answer is a function of the input alone.
///
/// Refuses a modulus below two as [`LatticeError::InvalidModulus`] and an
/// `order` of zero as [`LatticeError::DimensionMismatch`]; every other input is
/// answered with a verdict.
pub fn check_uniform_order(
    base: u128,
    order: u32,
    modulus: u128,
) -> Result<OrderVerdict, LatticeError> {
    require_modulus(modulus)?;
    if order == 0 {
        return Err(LatticeError::DimensionMismatch);
    }
    let residue = canonical(base, modulus);
    let one = canonical(1, modulus);
    if power_mod(residue, order, modulus) != one {
        return Ok(OrderVerdict::NotAnExponent);
    }
    let mut primes = [0u32; MAX_ORDER_PRIMES];
    let found = order_prime_divisors(order, &mut primes)?;
    for prime in primes.iter().take(found) {
        let reduced = power_mod(residue, order / prime, modulus);
        let difference = sub_mod(reduced, one, modulus);
        let divisor = gcd(difference, modulus);
        if divisor == modulus {
            return Ok(OrderVerdict::Smaller { prime: *prime });
        }
        if divisor != 1 {
            return Ok(OrderVerdict::Split {
                prime: *prime,
                divisor,
            });
        }
    }
    Ok(OrderVerdict::Uniform)
}

/// The least exponent at or below `limit` at which `base` becomes one.
///
/// This is the preprint's order computation: successive powers, no factoring of
/// any kind. `Ok(None)` means no exponent in `1..=limit` works, which is the
/// answer the scan reads as "adopt this candidate as the ratio" — it is a fact
/// about the input, not a failure.
///
/// The exponent returned is the order modulo `modulus`. It is **not** by itself
/// the uniform order the scan maintains; pass it to [`check_uniform_order`] for
/// that.
pub fn least_unit_exponent(
    base: u128,
    limit: u32,
    modulus: u128,
) -> Result<Option<u32>, LatticeError> {
    require_modulus(modulus)?;
    ratio_search_cost(limit)?;
    let residue = canonical(base, modulus);
    let one = canonical(1, modulus);
    let mut power = residue;
    let mut exponent = 1u32;
    while exponent <= limit {
        if power == one {
            return Ok(Some(exponent));
        }
        if exponent == limit {
            // The next power would be `base^(limit + 1)`, which is outside the
            // range being searched. Advancing to it spent a multiplication on
            // an exponent the answer never mentions.
            break;
        }
        power = multiply_mod(power, residue, modulus);
        exponent += 1;
    }
    Ok(None)
}

/// Split the least common multiple of two orders into coprime divisors of each.
///
/// Returns `(multiple, left_keep, right_keep)` with `left_keep` dividing
/// `left_order`, `right_keep` dividing `right_order`,
/// `left_keep * right_keep == multiple` and `gcd(left_keep, right_keep) == 1`.
/// Each prime power of the multiple goes to whichever side carries it to the
/// higher power, so the assignment is total and needs no divisibility search.
///
/// Refuses a zero order as [`LatticeError::DimensionMismatch`] and a multiple
/// above [`MAX_RATIO_ORDER`] as [`LatticeError::Capacity`], since such a
/// multiple cannot be used as an exponent here.
pub fn coprime_assignment(
    left_order: u32,
    right_order: u32,
) -> Result<(u32, u32, u32), LatticeError> {
    if left_order == 0 || right_order == 0 {
        return Err(LatticeError::DimensionMismatch);
    }
    let divisor = gcd(u128::from(left_order), u128::from(right_order)) as u32;
    let multiple = u64::from(left_order / divisor) * u64::from(right_order);
    if multiple > u64::from(MAX_RATIO_ORDER) {
        return Err(LatticeError::Capacity);
    }
    let multiple = multiple as u32;
    let mut primes = [0u32; MAX_ORDER_PRIMES];
    let found = order_prime_divisors(multiple, &mut primes)?;
    let mut left_keep = 1u32;
    let mut right_keep = 1u32;
    for prime in primes.iter().take(found) {
        let (left_power, left_exponent) = valuation(left_order, *prime);
        let (right_power, right_exponent) = valuation(right_order, *prime);
        if left_exponent >= right_exponent {
            left_keep = left_keep
                .checked_mul(left_power)
                .ok_or(LatticeError::Capacity)?;
        } else {
            right_keep = right_keep
                .checked_mul(right_power)
                .ok_or(LatticeError::Capacity)?;
        }
    }
    Ok((multiple, left_keep, right_keep))
}

/// A residue whose order is the least common multiple of two known orders.
///
/// Powers each input down to the coprime divisor [`coprime_assignment`] gave it
/// and multiplies. In any abelian group elements of coprime orders multiply to
/// one of the product order, so if the inputs have their stated orders in every
/// residue field of `modulus` then so does the result — which is the invariant
/// the scan maintains.
///
/// Returns the residue and the multiple. The stated input orders are *assumed*,
/// not checked: pass the result to [`check_uniform_order`] to certify it.
pub fn combine_orders(
    left: u128,
    left_order: u32,
    right: u128,
    right_order: u32,
    modulus: u128,
) -> Result<(u128, u32), LatticeError> {
    require_modulus(modulus)?;
    let (multiple, left_keep, right_keep) = coprime_assignment(left_order, right_order)?;
    let left_part = power_mod(canonical(left, modulus), left_order / left_keep, modulus);
    let right_part = power_mod(canonical(right, modulus), right_order / right_keep, modulus);
    Ok((multiply_mod(left_part, right_part, modulus), multiple))
}

/// Whether replacing an order by a multiple is progress, and by how much.
///
/// `Ok(None)` means the candidate order divides the maintained one, so the
/// multiple equals it and the scan skips the candidate. Otherwise the multiple
/// is at least twice the maintained order — the preprint's doubling bound,
/// which is why a scan reaching `m` performs at most `log2(m)` replacements —
/// and the returned value is that multiple.
pub fn order_growth(maintained: u32, candidate: u32) -> Result<Option<u32>, LatticeError> {
    let (multiple, _, _) = coprime_assignment(maintained, candidate)?;
    if multiple == maintained {
        return Ok(None);
    }
    Ok(Some(multiple))
}

/// The two moduli the rule of section 8.4 retains at a nonzero nonunit witness.
///
/// Returns `(first, second)` where `first = gcd(modulus, witness)` and
/// `second = modulus / gcd(modulus, first^k)` with `k` the bit length of the
/// modulus — the second being exactly the unitary complement
/// [`unitary_split`] computes. A `second` of one is the rule's discard case and
/// is reported as such rather than hidden.
///
/// Both parts are strictly smaller than the modulus, they are coprime, and
/// every prime divisor of the modulus divides one of them; their product may be
/// a proper divisor of the modulus.
///
/// `Ok(None)` means the witness is zero or a unit modulo the modulus, so no
/// split is available — an answer about the input, not a failure.
///
/// Passing the witness itself to [`unitary_split`] in place of `first` gives
/// the same `second`, since the primes of `gcd(modulus, witness)` are exactly
/// the primes of the modulus dividing the witness; checked over every nonunit
/// witness below modulus 600, 69,762 of them, with no disagreement. The gcd is
/// taken first because the rule of section 8.4 names it as the first part, not
/// because the complement needs it.
pub fn split_moduli(modulus: u128, witness: u128) -> Result<Option<(u128, u128)>, LatticeError> {
    require_modulus(modulus)?;
    let residue = canonical(witness, modulus);
    if residue == 0 {
        return Ok(None);
    }
    let first = gcd(residue, modulus);
    if first == 1 {
        return Ok(None);
    }
    let (_, second) = unitary_split(modulus, first, modulus)?;
    Ok(Some((first, second)))
}

/// The highest power of `prime` dividing `value`, with its exponent.
fn valuation(value: u32, prime: u32) -> (u32, u32) {
    let mut power = 1u32;
    let mut exponent = 0u32;
    let mut remaining = value;
    while prime > 1 && remaining % prime == 0 {
        remaining /= prime;
        exponent += 1;
        power *= prime;
    }
    (power, exponent)
}
