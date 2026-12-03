//! Finite Möbius sieve and weighted hyperbola terms.

use crate::wide::{Rational128, WideError};

/// Fill the caller's table with genuine Möbius values at indices `n - 1`.
///
/// The table length is the inclusive upper bound `N`. The value at one is
/// one. Other values are zero for multiples of a prime square, and otherwise
/// alternate sign by the number of distinct prime factors. An empty table
/// is valid. The sieve visits multiples and square multiples of each prime,
/// with constant auxiliary storage and a worst-case O(N log(N + 1)) bound.
pub fn mobius_sieve_into(table: &mut [i8]) {
    let Some((one, others)) = table.split_first_mut() else {
        return;
    };
    *one = 1;
    // Two marks a value with no prime factor processed yet.
    others.fill(2);
    let limit = table.len();
    for p in 2..=limit {
        if table[p - 1] != 2 {
            continue;
        }
        for n in (p..=limit).step_by(p) {
            let value = &mut table[n - 1];
            *value = if *value == 2 { -1 } else { -*value };
        }
        if p <= limit / p {
            let square = p * p;
            for n in (square..=limit).step_by(square) {
                table[n - 1] = 0;
            }
        }
    }
}

/// Finite hyperbola terms for weights on `1..=N`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct HyperbolaTerms {
    /// The inclusive short-sum cutoff, `floor(sqrt(N))`.
    pub cutoff: usize,
    /// The direct sum of `mu(n) * w[n - 1]` over the entire support.
    pub u: Rational128,
    /// The direct sum restricted to the cutoff.
    pub e: Rational128,
    /// The sum of `mu(a)*mu(b)*w[a*b*c - 1]` for `a,b <= cutoff`
    /// and positive `c` with `a*b*c <= N`.
    pub t: Rational128,
}

/// Sieve the genuine Möbius values and compute the exact identity `U = 2E - T`.
///
/// Weights use positive index `n - 1`. The required worktable has exactly
/// `weights.len()` entries. A shape error leaves it untouched. After shape
/// validation the table is completely sieved before any fallible arithmetic,
/// so it holds valid Möbius values even if a weighted sum exceeds capacity.
/// Empty weights and table yield cutoff zero and three zero sums.
///
/// Beyond the sieve, work consists of N direct visits and at most
/// `sum floor(N/(a*b))` signed updates over `1 <= a,b <= cutoff`.
/// The function computes the three components separately. Auxiliary storage
/// beyond the caller's Möbius table is constant.
pub fn hyperbola_terms(
    weights: &[Rational128],
    table: &mut [i8],
) -> Result<HyperbolaTerms, WideError> {
    let limit = weights.len();
    if table.len() != limit {
        return Err(WideError::DimensionMismatch);
    }
    mobius_sieve_into(table);

    let cutoff = limit.isqrt();
    let mut e = Rational128::ZERO;
    for (&weight, &sign) in weights[..cutoff].iter().zip(&table[..cutoff]) {
        e = add_signed(e, weight, sign)?;
    }
    let mut u = e;
    for (&weight, &sign) in weights[cutoff..].iter().zip(&table[cutoff..]) {
        u = add_signed(u, weight, sign)?;
    }
    let mut t = Rational128::ZERO;
    visit_hyperbola_triples(table, |index, sign| -> Result<(), WideError> {
        t = add_signed(t, weights[index], sign)?;
        Ok(())
    })?;
    Ok(HyperbolaTerms { cutoff, u, e, t })
}

pub(crate) fn visit_hyperbola_triples<E>(
    table: &[i8],
    mut add: impl FnMut(usize, i8) -> Result<(), E>,
) -> Result<(), E> {
    let limit = table.len();
    let cutoff = limit.isqrt();
    for a in 1..=cutoff {
        let left = table[a - 1];
        if left == 0 {
            continue;
        }
        // cutoff <= limit/a by its square-root bound; this keeps a*b in range.
        for b in 1..=cutoff.min(limit / a) {
            let sign = left * table[b - 1];
            if sign == 0 {
                continue;
            }
            let pair = a * b;
            for n in (pair..=limit).step_by(pair) {
                add(n - 1, sign)?;
            }
        }
    }
    Ok(())
}

pub(crate) fn add_signed(
    total: Rational128,
    value: Rational128,
    sign: i8,
) -> Result<Rational128, WideError> {
    match sign {
        -1 => total.checked_sub(value),
        1 => total.checked_add(value),
        _ => Ok(total),
    }
}
