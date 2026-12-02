//! Exact finite Abel summation with an explicit terminal kernel value.

use crate::wide::{Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;

/// Direct and reconstructed sums together with the positivity premises.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AbelSum {
    /// The direct signed pairing `Σ residue[i] × kernel[i]`.
    pub direct_sum: Rational128,
    /// The total signed residue `P_n`.
    pub final_prefix: Rational128,
    /// The final endpoint contribution `P_n × kernel[n]`.
    pub terminal_term: Rational128,
    /// The sum of `P_(i+1) × (kernel[i] − kernel[i+1])`.
    pub difference_sum: Rational128,
    /// The terminal and difference contributions added together.
    pub reconstructed_sum: Rational128,
    /// Whether the direct and reconstructed sums are exactly equal.
    pub identity_holds: bool,
    /// Whether every prefix, including `P_0 = 0`, is nonnegative.
    pub all_prefixes_nonnegative: bool,
    /// Whether every adjacent kernel pair is nonincreasing.
    pub kernel_nonincreasing: bool,
    /// Whether the final sample `kernel[n]` is nonnegative.
    pub terminal_nonnegative: bool,
    /// Whether the verified Abel premises certify a nonnegative direct sum.
    pub certifies_nonnegative: bool,
}

/// Compute the finite Abel identity and check its nonnegativity premises.
///
/// There must be exactly one more kernel sample than residue. For an empty
/// residue family the sole sample is the terminal value and both sums are zero.
/// Prefixes use `P_0 = 0` and `P_j = Σ_(i<j) residue[i]`.
pub fn prefix_abel(
    residues: &[Rational128],
    kernels: &[Rational128],
) -> Result<AbelSum, WideError> {
    let Some((&terminal, initial_kernels)) = kernels.split_last() else {
        return Err(WideError::DimensionMismatch);
    };
    if initial_kernels.len() != residues.len() {
        return Err(WideError::DimensionMismatch);
    }
    let mut direct_sum = ZERO;
    let mut prefix = ZERO;
    let mut difference_sum = ZERO;
    let mut all_prefixes_nonnegative = true;
    let mut kernel_nonincreasing = true;
    for ((&residue, &kernel), &next_kernel) in residues
        .iter()
        .zip(initial_kernels)
        .zip(kernels.iter().skip(1))
    {
        direct_sum = direct_sum.checked_add(residue.checked_mul(kernel)?)?;
        prefix = prefix.checked_add(residue)?;
        all_prefixes_nonnegative &= prefix >= ZERO;
        kernel_nonincreasing &= kernel >= next_kernel;
        if prefix != ZERO {
            let difference = kernel.checked_sub(next_kernel)?;
            difference_sum = difference_sum.checked_add(prefix.checked_mul(difference)?)?;
        }
    }
    let terminal_term = prefix.checked_mul(terminal)?;
    let reconstructed_sum = terminal_term.checked_add(difference_sum)?;
    let identity_holds = direct_sum == reconstructed_sum;
    let terminal_nonnegative = terminal >= ZERO;
    Ok(AbelSum {
        direct_sum,
        final_prefix: prefix,
        terminal_term,
        difference_sum,
        reconstructed_sum,
        identity_holds,
        all_prefixes_nonnegative,
        kernel_nonincreasing,
        terminal_nonnegative,
        certifies_nonnegative: identity_holds
            && all_prefixes_nonnegative
            && kernel_nonincreasing
            && terminal_nonnegative
            && direct_sum >= ZERO,
    })
}
