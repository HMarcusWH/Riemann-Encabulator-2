//! Exact matrix identities on bounded rational cochain complexes.
//! Matrices use target rows. Checks read caller-owned data without allocation.
use crate::wide::{Rational128 as Q, Rational128Matrix as M, WideError as E};

fn entry(a: M<'_>, b: M<'_>, i: usize, j: usize) -> Result<Q, E> {
    let mut t = Q::ZERO;
    for k in 0..a.cols() {
        let x = a.get(i, k).ok_or(E::DimensionMismatch)?;
        if x != Q::ZERO {
            t = t.checked_add(x.checked_mul(b.get(k, j).ok_or(E::DimensionMismatch)?)?)?;
        }
    }
    Ok(t)
}

/// Verify that the composite of two adjacent maps vanishes.
pub fn zero_composite(after: M<'_>, before: M<'_>) -> Result<bool, E> {
    if after.cols() != before.rows() {
        return Err(E::DimensionMismatch);
    }
    if before.cols() == 0 || after.cols() == 0 {
        return Ok(true);
    }
    for i in 0..after.rows() {
        for j in 0..before.cols() {
            if entry(after, before, i, j)? != Q::ZERO {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

fn shapes(a: M<'_>, b: M<'_>, f: M<'_>) -> Result<(), E> {
    if a.rows() != a.cols() || b.rows() != b.cols() || a.cols() != f.cols() || b.rows() != f.rows()
    {
        return Err(E::DimensionMismatch);
    }
    Ok(())
}

/// Check d_B f = f d_A. Check degrees and square-zero separately.
pub fn commutes(d_a: M<'_>, d_b: M<'_>, f: M<'_>) -> Result<bool, E> {
    shapes(d_a, d_b, f)?;
    for i in 0..f.rows() {
        for j in 0..f.cols() {
            if entry(d_b, f, i, j)? != entry(f, d_a, i, j)? {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Check f - g = d_B h + h d_A. Check degrees, the two cochain map
/// identities and the two square-zero identities separately.
pub fn homotopy(d_a: M<'_>, d_b: M<'_>, f: M<'_>, g: M<'_>, h: M<'_>) -> Result<bool, E> {
    for v in [f, g, h] {
        shapes(d_a, d_b, v)?
    }
    for i in 0..f.rows() {
        for j in 0..f.cols() {
            let diff = f
                .get(i, j)
                .ok_or(E::DimensionMismatch)?
                .checked_sub(g.get(i, j).ok_or(E::DimensionMismatch)?)?;
            if diff != entry(d_b, h, i, j)?.checked_add(entry(h, d_a, i, j)?)? {
                return Ok(false);
            }
        }
    }
    Ok(true)
}
