//! Canonical residue arithmetic for any modulus up to `u128::MAX`.
//!
//! Every entry point takes and returns canonical residues in `[0, modulus)`.
//! A product that would exceed `u128` falls back to double-and-add over the
//! overflow-free [`add_mod`], so no narrowing, wrapping or saturation occurs at
//! any modulus width. The cost of that fallback is `O(log modulus)` additions.

/// Reduce an arbitrary value to its canonical residue.
pub(crate) fn canonical(value: u128, modulus: u128) -> u128 {
    value % modulus
}

/// Sum of two canonical residues.
pub(crate) fn add_mod(a: u128, b: u128, modulus: u128) -> u128 {
    debug_assert!(a < modulus && b < modulus);
    if a >= modulus - b {
        a - (modulus - b)
    } else {
        a + b
    }
}

/// Difference of two canonical residues.
pub(crate) fn sub_mod(a: u128, b: u128, modulus: u128) -> u128 {
    debug_assert!(a < modulus && b < modulus);
    if a >= b {
        a - b
    } else {
        modulus - (b - a)
    }
}

/// Product of two canonical residues.
pub(crate) fn multiply_mod(mut a: u128, mut b: u128, modulus: u128) -> u128 {
    debug_assert!(a < modulus && b < modulus);
    if let Some(product) = a.checked_mul(b) {
        return product % modulus;
    }
    let mut product = 0;
    while b != 0 {
        if b & 1 != 0 {
            product = add_mod(product, a, modulus);
        }
        b >>= 1;
        a = add_mod(a, a, modulus);
    }
    product
}


/// Bezout data for two exact magnitudes, with cofactors reduced.
///
/// Returns `(divisor, left_cofactor, right_cofactor)` where `divisor` is the
/// exact greatest common divisor and
/// `left_cofactor * left + right_cofactor * right` is congruent to `divisor`
/// modulo `modulus`. The magnitudes stay exact; only the cofactors are
/// reduced, which is sufficient because every use of them is modular.
pub(crate) fn extended_cofactors(left: u128, right: u128, modulus: u128) -> (u128, u128, u128) {
    let (mut r0, mut r1) = (left, right);
    let (mut x0, mut x1) = (canonical(1, modulus), 0u128);
    let (mut y0, mut y1) = (0u128, canonical(1, modulus));
    while r1 != 0 {
        let quotient = r0 / r1;
        let reduced = canonical(quotient, modulus);
        let following = r0 - quotient * r1;
        (r0, r1) = (r1, following);
        let next_x = sub_mod(x0, multiply_mod(reduced, x1, modulus), modulus);
        (x0, x1) = (x1, next_x);
        let next_y = sub_mod(y0, multiply_mod(reduced, y1, modulus), modulus);
        (y0, y1) = (y1, next_y);
    }
    (r0, x0, y0)
}
