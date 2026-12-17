//! Unit-ideal generator extraction by factor-free modulus splitting.
//!
//! Consumes a [`SolutionModule`] built by the elimination in
//! [`crate::module_elimination`] and selects, from the projection of its
//! columns onto named coordinates, a single column combination whose entries
//! generate the unit ideal of `Z/LZ`. No primality test and no factorization
//! of `L` occur anywhere.
//!
//! # Method
//!
//! Start with `m = L`. On meeting an entry `b` of a projected column, put
//! `m' = gcd(m, b^k mod m)` with `k` the bit length of `L`. Because
//! `k >= log2(m) >= v_p(m)` for every prime `p`, this retains in `m'` the
//! *full* prime-power factor of `m` at each prime dividing `b`, and drops
//! every prime that does not divide `b`. So `m / m'` is exactly the product of
//! the full prime powers of `m` at primes missing from `b`: `b` is a unit
//! there, and `m'` and `m / m'` are coprime. Save that column on `m / m'` when
//! it exceeds one, continue with `m = m'`, and assemble the saved columns by
//! the Chinese remainder theorem.
//!
//! # Why the moduli stay unitary
//!
//! The idempotent step needs `gcd(d, L / d) = 1` for each saved modulus `d`,
//! which holds only when `d` is a *unitary* divisor of `L` — a product of full
//! prime powers. That is an invariant of the chain, not an assumption: `m = L`
//! is unitary, and both parts of the split keep the whole exponent `v_p(m)` of
//! every prime they retain, so every modulus the chain produces is unitary.
//! [`unitary_split`] is the step that guarantees it, and the replay checks
//! coprimality of the two parts on every published case.
//!
//! # Termination and the exact success condition
//!
//! A prime `p` survives in `m` only while every entry processed so far is
//! divisible by `p`. So after the whole projection has been scanned,
//! `m = 1` **iff** for every prime `p` dividing `L` some projected entry is a
//! unit mod `p`. That condition is independent of the order in which entries
//! are visited, and it is also exactly the condition for a primitive element
//! to exist at all: any element is a combination of the columns, so if every
//! projected entry vanishes mod `p` then so does every element's projection.
//! Extraction therefore succeeds precisely when a primitive projection
//! exists — the greedy scan loses nothing.

use crate::{
    gcd, require_modulus,
    residue_arithmetic::{add_mod, canonical, extended_cofactors, multiply_mod, power_mod},
    LatticeError, SolutionModule,
};

/// Split `modulus` into the part sharing primes with `entry` and the rest.
///
/// Returns `(retained, split)` with `retained * split == modulus`, where
/// `split` is the product of the full prime powers of `modulus` at primes that
/// do **not** divide `entry`. So `entry` is a unit modulo `split`, divisible by
/// every prime of `retained`, and `gcd(retained, split) == 1`.
///
/// `order` supplies the exponent: its bit length must be at least the largest
/// prime-power exponent in `modulus`, which holds for any `order >= modulus`.
/// Passing the top-level modulus of the chain is the intended use.
///
/// Returns [`LatticeError::InvalidModulus`] when either argument is below two
/// or when `modulus` exceeds `order`. `entry` is reduced on read; an entry
/// congruent to zero yields `(modulus, 1)`.
pub fn unitary_split(
    modulus: u128,
    entry: u128,
    order: u128,
) -> Result<(u128, u128), LatticeError> {
    require_modulus(modulus)?;
    require_modulus(order)?;
    if modulus > order {
        return Err(LatticeError::InvalidModulus);
    }
    let exponent = u128::BITS - order.leading_zeros();
    let power = power_mod(canonical(entry, modulus), exponent, modulus);
    let retained = gcd(modulus, power);
    Ok((retained, modulus / retained))
}

/// The idempotent of `Z/orderZ` that is one modulo `split` and zero modulo the
/// complementary factor, or `None` when the two are not coprime.
///
/// `None` cannot arise while `split` is a unitary divisor of `order`, which
/// the extraction chain maintains. It is reported rather than assumed so that
/// a future caller cannot trip a silent wrap.
fn crt_idempotent(split: u128, order: u128) -> Option<u128> {
    let cofactor = order / split;
    // `split` may equal `order` here, so the cofactors are reduced but the
    // divisor magnitude is exact.
    let (divisor, left, _) = extended_cofactors(cofactor, split, order);
    if divisor != 1 {
        return None;
    }
    Some(multiply_mod(left, cofactor, order))
}

impl SolutionModule<'_> {
    /// Write a column combination whose projection generates the unit ideal.
    ///
    /// `projection` names coordinates, each below [`SolutionModule::cols`];
    /// repeats are permitted and merely repeat work. `out` takes one entry per
    /// coordinate and receives the generator as canonical residues.
    ///
    /// Returns `Ok(true)` when a generator was written and `Ok(false)` when
    /// the projection admits none, in which case `out` is left zeroed. The
    /// distinction is mathematical, not a failure: see the module
    /// documentation for why the scan succeeds exactly when a primitive
    /// projection exists.
    ///
    /// Returns [`LatticeError::DimensionMismatch`] when `out` has the wrong
    /// length or a coordinate is out of range. Needs no workspace beyond
    /// `out`.
    pub fn extract_primitive_into(
        &self,
        projection: &[usize],
        out: &mut [u128],
    ) -> Result<bool, LatticeError> {
        if out.len() != self.cols() {
            return Err(LatticeError::DimensionMismatch);
        }
        if projection.iter().any(|&index| index >= self.cols()) {
            return Err(LatticeError::DimensionMismatch);
        }
        out.fill(0);
        let order = self.modulus();
        let mut remaining = order;
        for &coordinate in projection {
            for column in 0..self.cols() {
                let entry = self.entry(coordinate, column);
                // A zero entry would split off nothing: gcd(m, 0) is m.
                if entry == 0 {
                    continue;
                }
                let (retained, split) = unitary_split(remaining, entry, order)?;
                if split == 1 {
                    continue;
                }
                let Some(idempotent) = crt_idempotent(split, order) else {
                    continue;
                };
                for (row, slot) in out.iter_mut().enumerate() {
                    let scaled = multiply_mod(idempotent, self.entry(row, column), order);
                    *slot = add_mod(*slot, scaled, order);
                }
                remaining = retained;
                if remaining == 1 {
                    return Ok(true);
                }
            }
        }
        out.fill(0);
        Ok(false)
    }
}

/// Check that the projected entries generate the unit ideal of `Z/modulusZ`.
///
/// This is the certificate for [`SolutionModule::extract_primitive_into`], and
/// it is independent of how the vector was produced. It decides the predicate
/// *every scalar annihilating the projection is a multiple of the modulus*:
/// writing `g` for the gcd of the modulus and the projected entries, the
/// annihilator of the projection is generated by `modulus / g`, so the
/// predicate holds exactly when `g == 1`.
///
/// An empty projection is not primitive: every scalar annihilates it.
/// Entries are reduced on read. Returns [`LatticeError::DimensionMismatch`]
/// when a coordinate is out of range.
pub fn check_primitive_certificate(
    entries: &[u128],
    projection: &[usize],
    modulus: u128,
) -> Result<bool, LatticeError> {
    require_modulus(modulus)?;
    if projection.iter().any(|&index| index >= entries.len()) {
        return Err(LatticeError::DimensionMismatch);
    }
    let mut divisor = modulus;
    for &index in projection {
        divisor = gcd(divisor, canonical(entries[index], modulus));
        if divisor == 1 {
            return Ok(true);
        }
    }
    Ok(divisor == 1)
}

/// A divisor of `modulus` on which a pairing is already nonzero.
///
/// Given `pairing = y . b` for a witness `y` of the left kernel of a system
/// modulo `modulus`, this returns a divisor `d >= 2` of `modulus` with
/// `pairing` not congruent to zero modulo `d` — the `divisor` argument of
/// [`crate::verify_modular_obstruction`]. Returns `Ok(None)` when the pairing
/// is congruent to zero, which is no obstruction at all.
///
/// The unitary part on which the pairing is a unit is returned when it is
/// non-trivial, since an obstruction localised to a proper divisor is a
/// stronger statement. Otherwise the modulus itself is returned, which is
/// always valid once the pairing is nonzero.
///
/// # This is not the minimal such divisor
///
/// When every prime of the modulus divides the pairing the unitary part is
/// trivial and the modulus is returned, even though a proper divisor may
/// serve. With `modulus = p^3` and `pairing = p` the split is `(p^3, 1)`, so
/// `p^3` comes back although `p^2` would do.
///
/// That is a deliberate limit rather than an oversight. A minimal divisor is
/// always a prime power `p^(v + 1)`, where `v` is the exponent of `p` in the
/// pairing, so naming one means naming a prime of the modulus — precisely what
/// this module refuses to do. Nor is there a cheap gcd substitute:
/// `modulus / gcd(modulus, pairing)` is a valid divisor in some cases and not
/// in others — it fails for `modulus = 12, pairing = 6` — and even where it is
/// valid it need not be minimal, returning `8` for `modulus = 16, pairing = 2`
/// where `4` would serve. Taking it as an extra candidate would buy an
/// inconsistent sharpening at the cost of a contract no longer stated in one
/// sentence.
pub fn obstruction_divisor(pairing: u128, modulus: u128) -> Result<Option<u128>, LatticeError> {
    require_modulus(modulus)?;
    let reduced = canonical(pairing, modulus);
    if reduced == 0 {
        return Ok(None);
    }
    let (_, split) = unitary_split(modulus, reduced, modulus)?;
    Ok(Some(if split > 1 { split } else { modulus }))
}
