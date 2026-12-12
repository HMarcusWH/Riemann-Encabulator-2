//! Finite weighted Gram algebra. Signed weights are allowed; positivity
//! requires additional hypotheses and is not inferred by this API.

use crate::{numeric, rational::Rational, Error};

/// Entries of a symmetric two-vector weighted Gram matrix.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Gram2 {
    pub aa: i128,
    pub ab: i128,
    pub bb: i128,
}

impl Gram2 {
    /// The exact two-by-two determinant, if representable.
    pub fn determinant(self) -> Result<i128, Error> {
        numeric::sub(numeric::mul(self.aa, self.bb)?, numeric::square(self.ab)?)
    }
}

/// Evaluate the weighted bilinear sum over matching finite arrays.
pub fn weighted_inner_product(w: &[i64], a: &[i64], b: &[i64]) -> Result<i128, Error> {
    if w.len() != a.len() || a.len() != b.len() {
        return Err(Error::DimensionMismatch);
    }
    w.iter()
        .zip(a)
        .zip(b)
        .try_fold(0, |sum, ((&wi, &ai), &bi)| {
            let pair = numeric::mul(i128::from(ai), i128::from(bi))?;
            numeric::add(sum, numeric::mul(i128::from(wi), pair)?)
        })
}

/// Evaluate the three exact entries. This does not require nonnegative weights.
pub fn weighted_gram(w: &[i64], a: &[i64], b: &[i64]) -> Result<Gram2, Error> {
    if w.len() != a.len() || a.len() != b.len() {
        // The scalar reference checks aa before the first term involving b.
        // Preserve that error order even on a malformed request.
        weighted_inner_product(w, a, a)?;
        return Err(Error::DimensionMismatch);
    }
    let mut gram = Gram2 {
        aa: 0,
        ab: 0,
        bb: 0,
    };
    for ((&wi, &ai), &bi) in w.iter().zip(a).zip(b) {
        // Every pair of i64 inputs multiplies exactly in i128. This lets
        // aa and ab share w*a, without moving any accumulator boundary.
        // The three-factor products and running sums can still overflow.
        if wi == 0 {
            continue;
        }
        let (w, a, b) = (i128::from(wi), i128::from(ai), i128::from(bi));
        let wa = w * a;
        gram.aa = numeric::add(gram.aa, numeric::mul(wa, a)?)?;
        gram.ab = numeric::add(gram.ab, numeric::mul(wa, b)?)?;
        gram.bb = numeric::add(gram.bb, numeric::mul(w * b, b)?)?;
    }
    Ok(gram)
}

/// Three exact bounded rational entries of a symmetric two-vector Gram form.
/// The fields alone do not assert provenance or nonnegativity.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct RationalGram2 {
    pub aa: Rational,
    pub ab: Rational,
    pub bb: Rational,
}

impl RationalGram2 {
    /// Exact determinant aa*bb - ab^2, if all intermediates are representable.
    pub fn determinant(self) -> Result<Rational, Error> {
        self.aa
            .checked_mul(self.bb)?
            .checked_sub(self.ab.checked_mul(self.ab)?)
    }
}

fn rational_gram_shape(w: &[Rational], a: &[Rational], b: &[Rational]) -> Result<(), Error> {
    if w.len() != a.len() || a.len() != b.len() {
        return Err(Error::DimensionMismatch);
    }
    Ok(())
}

/// Exact weighted bilinear sum on matching rational slices. Signed weights are valid.
pub fn rational_weighted_inner_product(
    w: &[Rational],
    a: &[Rational],
    b: &[Rational],
) -> Result<Rational, Error> {
    rational_gram_shape(w, a, b)?;
    w.iter()
        .zip(a)
        .zip(b)
        .try_fold(Rational::ZERO, |sum, ((&wi, &ai), &bi)| {
            sum.checked_add(wi.checked_mul(ai.checked_mul(bi)?)?)
        })
}

/// Exact weighted Gram entries. No positivity follows for arbitrary signed weights.
pub fn rational_weighted_gram(
    w: &[Rational],
    a: &[Rational],
    b: &[Rational],
) -> Result<RationalGram2, Error> {
    rational_gram_shape(w, a, b)?;
    let mut gram = RationalGram2 {
        aa: Rational::ZERO,
        ab: Rational::ZERO,
        bb: Rational::ZERO,
    };
    for ((&wi, &ai), &bi) in w.iter().zip(a).zip(b) {
        // Keep the original grouping even for wi == 0. Rational pair
        // products may exceed the representation before weighting.
        let aa = wi.checked_mul(ai.checked_mul(ai)?)?;
        let (ab, bb) = if ai == bi {
            (aa, aa)
        } else {
            (
                wi.checked_mul(ai.checked_mul(bi)?)?,
                wi.checked_mul(bi.checked_mul(bi)?)?,
            )
        };
        gram.aa = gram.aa.checked_add(aa)?;
        gram.ab = gram.ab.checked_add(ab)?;
        gram.bb = gram.bb.checked_add(bb)?;
    }
    Ok(gram)
}

/// Exact ordered pair sum w_i*w_j*(a_i*b_j-a_j*b_i)^2.
/// Equal-index summands are identically zero and are omitted. Both orientations
/// of every distinct pair are retained. Signed weights are allowed; this sum
/// equals twice the weighted Gram determinant in exact mathematics.
/// Success of one evaluation does not imply representability of the other.
pub fn rational_ordered_minors(
    w: &[Rational],
    a: &[Rational],
    b: &[Rational],
) -> Result<Rational, Error> {
    rational_gram_shape(w, a, b)?;
    let mut sum = Rational::ZERO;
    for (i, ((&wi, &ai), &bi)) in w.iter().zip(a).zip(b).enumerate() {
        for (j, ((&wj, &aj), &bj)) in w.iter().zip(a).zip(b).enumerate() {
            if i == j {
                continue;
            }
            let minor = ai.checked_mul(bj)?.checked_sub(aj.checked_mul(bi)?)?;
            let square = minor.checked_mul(minor)?;
            let term = wi.checked_mul(wj)?.checked_mul(square)?;
            sum = sum.checked_add(term)?;
        }
    }
    Ok(sum)
}

/// Evaluate the exact weighted Gram determinant under checked nonnegative weights.
/// Mismatched lengths or any negative weight are rejected before arithmetic.
/// The theorem gives nonnegativity of a successful result, not strict positivity.
pub fn rational_nonnegative_gram_determinant(
    w: &[Rational],
    a: &[Rational],
    b: &[Rational],
) -> Result<Rational, Error> {
    rational_gram_shape(w, a, b)?;
    if w.iter().any(|&wi| wi < Rational::ZERO) {
        return Err(Error::InvalidDomain);
    }
    rational_weighted_gram(w, a, b)?.determinant()
}
