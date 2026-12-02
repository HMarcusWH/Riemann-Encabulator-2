//! Exact two-shell residual bounds for fixed two-dimensional calibration vectors.

use crate::selector::{weighted_square, Bound, Failure};
use crate::wide::Rational128;

const ZERO: Rational128 = Rational128::ZERO;

/// Exact data for the residuals `f * vectors[i] − coefficients[i] * vector`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TwoShellSample {
    /// The common two-dimensional comparison vector.
    pub vector: [Rational128; 2],
    /// The scalar whose squared size the bound controls.
    pub f: Rational128,
    /// Independent multipliers of the comparison vector for each residual.
    pub coefficients: [Rational128; 2],
}

/// A nonnegative weight and its two-shell sample.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct WeightedTwoShellSample {
    /// Weight for this sample's squared quantities.
    pub weight: Rational128,
    /// Exact residual inputs.
    pub sample: TwoShellSample,
}

/// Compare `det(vectors)^2 * f^2` with the sum of residual squared norms
/// multiplied by the sum of squared calibration vector norms.
///
/// A zero determinant is valid. Its target quantity is zero.
pub fn two_shell_bound(
    vectors: [[Rational128; 2]; 2],
    sample: TwoShellSample,
) -> Result<Bound, Failure> {
    weighted_two_shell_bound(
        vectors,
        &[WeightedTwoShellSample {
            weight: Rational128::ONE,
            sample,
        }],
    )
}

/// Apply the same two calibration vectors to a finite weighted family.
///
/// Each weight must be nonnegative. The empty family and a family of zero
/// weights both return an exact zero bound.
pub fn weighted_two_shell_bound(
    vectors: [[Rational128; 2]; 2],
    samples: &[WeightedTwoShellSample],
) -> Result<Bound, Failure> {
    if samples.iter().any(|entry| entry.weight < ZERO) {
        return Err(Failure::NegativeWeight);
    }
    if samples.iter().all(|entry| entry.weight == ZERO) || vectors == [[ZERO; 2]; 2] {
        return Ok(Bound::new(ZERO, ZERO));
    }

    let has_nonzero_target = samples
        .iter()
        .any(|entry| entry.weight != ZERO && entry.sample.f != ZERO);
    let [[p1, a1], [p2, a2]] = vectors;
    let determinant = if has_nonzero_target {
        p1.checked_mul(a2)?.checked_sub(p2.checked_mul(a1)?)?
    } else {
        ZERO
    };
    let mut weighted_target = ZERO;
    let mut residual_energy = ZERO;
    for entry in samples.iter().filter(|entry| entry.weight != ZERO) {
        let sample = entry.sample;
        if determinant != ZERO {
            weighted_target =
                weighted_target.checked_add(weighted_square(entry.weight, sample.f)?)?;
        }
        for (vector, coefficient) in vectors.into_iter().zip(sample.coefficients) {
            for (fixed, comparison) in vector.into_iter().zip(sample.vector) {
                let residual = sample
                    .f
                    .checked_mul(fixed)?
                    .checked_sub(coefficient.checked_mul(comparison)?)?;
                residual_energy =
                    residual_energy.checked_add(weighted_square(entry.weight, residual)?)?;
            }
        }
    }

    let mut budget = ZERO;
    if residual_energy != ZERO {
        for coordinate in vectors.into_iter().flatten() {
            budget = budget.checked_add(weighted_square(residual_energy, coordinate)?)?;
        }
    }
    Ok(Bound::new(
        weighted_square(weighted_target, determinant)?,
        budget,
    ))
}
