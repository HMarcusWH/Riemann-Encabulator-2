//! Finite Dirichlet convolution over exact rational coefficients.

use crate::wide::{Rational128, WideError};

/// Fill `out[n - 1]` with the sum of `left[a - 1] * right[b - 1]`
/// over positive pairs satisfying `a * b = n`.
///
/// The three slices must share length `N` and represent positive indices
/// `1..=N`. The empty convolution succeeds. A length error leaves `out`
/// untouched. Discard `out` after an arithmetic error.
///
/// Work is O(N log(N + 1)) checked operations in ascending factor order,
/// with constant auxiliary storage beyond the caller's output.
pub fn convolve_into(
    left: &[Rational128],
    right: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let limit = out.len();
    if left.len() != limit || right.len() != limit {
        return Err(WideError::DimensionMismatch);
    }

    out.fill(Rational128::ZERO);
    visit_pairs(limit, |i, j, index| {
        let product = left[i].checked_mul(right[j])?;
        out[index] = out[index].checked_add(product)?;
        Ok(())
    })
}

/// Return the weighted convolution sum over positive indices `1..=N`.
///
/// All three slices have length `N` and use index `n - 1` for `n`.
/// The result is the sum of `left[a - 1] * right[b - 1] * weights[a*b - 1]`
/// over `a*b <= N`, formed in ascending factor order. Empty input returns
/// zero. Work is O(N log(N + 1)) checked operations and constant space.
pub fn weighted_convolution(
    left: &[Rational128],
    right: &[Rational128],
    weights: &[Rational128],
) -> Result<Rational128, WideError> {
    let limit = weights.len();
    if left.len() != limit || right.len() != limit {
        return Err(WideError::DimensionMismatch);
    }

    let mut total = Rational128::ZERO;
    visit_pairs(limit, |i, j, index| {
        let product = left[i].checked_mul(right[j])?;
        total = total.checked_add(product.checked_mul(weights[index])?)?;
        Ok(())
    })?;
    Ok(total)
}

/// Construct the exact finite Dirichlet inverse through the supplied horizon.
///
/// The two slices share length and use positive indexing with slot
/// `n - 1`. The first coefficient must be nonzero for nonempty input.
/// Empty arrays succeed. An invalid shape or zero first coefficient
/// leaves the output untouched. Discard the output after arithmetic error.
///
/// The output serves first as the accumulator for contributions to
/// unsolved indices and then as the inverse. Work is O(N log(N + 1))
/// checked operations with constant space beyond output.
pub fn dirichlet_inverse(
    function: &[Rational128],
    inverse: &mut [Rational128],
) -> Result<(), WideError> {
    let limit = function.len();
    if inverse.len() != limit {
        return Err(WideError::DimensionMismatch);
    }
    let Some(&unit) = function.first() else {
        return Ok(());
    };
    if unit == Rational128::ZERO {
        return Err(WideError::InvalidDomain);
    }
    inverse.fill(Rational128::ZERO);
    for k in 1..=limit {
        let delta = Rational128::from_i128(i128::from(k == 1));
        let value = delta.checked_sub(inverse[k - 1])?.checked_div(unit)?;
        inverse[k - 1] = value;
        for d in 2..=limit / k {
            let slot = &mut inverse[d * k - 1];
            *slot = slot.checked_add(function[d - 1].checked_mul(value)?)?;
        }
    }
    Ok(())
}

/// Check every coefficient of the putative inverse in original coordinates.
///
/// Both slices share a horizon. An empty pair satisfies the empty identity.
/// A nonempty function requires a nonzero first coefficient. The checker
/// enumerates each divisor pair of each index independently of the
/// constructor. The same checked sum represents both multiplication orders
/// since the field multiplication is commutative and divisors pair up.
/// Work is O(N sqrt(N)) divisibility tests and O(N log(N + 1)) checked
/// rational operations with constant extra storage.
pub fn verify_inverse(
    function: &[Rational128],
    inverse: &[Rational128],
) -> Result<bool, WideError> {
    if function.len() != inverse.len() {
        return Err(WideError::DimensionMismatch);
    }
    if function.first() == Some(&Rational128::ZERO) {
        return Err(WideError::InvalidDomain);
    }
    for n in 1..=function.len() {
        let divisors = (1..=n.isqrt()).filter(|d| n % d == 0);
        if !check_inverse_entry(function, inverse, n, divisors)? {
            return Ok(false);
        }
    }
    Ok(true)
}

fn check_inverse_entry(
    function: &[Rational128],
    inverse: &[Rational128],
    n: usize,
    divisors: impl Iterator<Item = usize>,
) -> Result<bool, WideError> {
    let mut sum = Rational128::ZERO;
    for divisor in divisors {
        let partner = n / divisor;
        sum = sum.checked_add(function[divisor - 1].checked_mul(inverse[partner - 1])?)?;
        if partner != divisor {
            sum = sum.checked_add(function[partner - 1].checked_mul(inverse[divisor - 1])?)?;
        }
    }
    Ok(sum == Rational128::from_i128(i128::from(n == 1)))
}

/// A checked caller-owned sieve of all smaller divisors at a fixed horizon.
/// The immutable index and divisor slices are borrowed from the workspace
/// filled by [`DivisorPairs::prepare`].
pub struct DivisorPairs<'a> {
    offsets: &'a [usize],
    divisors: &'a [usize],
}

impl<'a> DivisorPairs<'a> {
    /// Returns the required lengths of the offset and smaller-divisor slices.
    pub fn workspace_size(horizon: usize) -> Result<(usize, usize), WideError> {
        let offsets = horizon.checked_add(1).ok_or(WideError::Overflow)?;
        let divisors = (1..=horizon.isqrt()).try_fold(0usize, |total, d| {
            total
                .checked_add(horizon / d - d + 1)
                .ok_or(WideError::Overflow)
        })?;
        Ok((offsets, divisors))
    }

    /// Sieve the smaller member of each divisor pair, in increasing order
    /// within each index. A square divisor occurs exactly once. Short
    /// buffers are rejected before either buffer is modified.
    pub fn prepare(
        horizon: usize,
        offsets: &'a mut [usize],
        divisors: &'a mut [usize],
    ) -> Result<Self, WideError> {
        let (offset_len, divisor_len) = Self::workspace_size(horizon)?;
        let offsets = offsets
            .get_mut(..offset_len)
            .ok_or(WideError::DimensionMismatch)?;
        let divisors = divisors
            .get_mut(..divisor_len)
            .ok_or(WideError::DimensionMismatch)?;
        offsets.fill(0);
        let root = horizon.isqrt();
        for divisor in 1..=root {
            for index in (divisor * divisor..=horizon).step_by(divisor) {
                offsets[index - 1] += 1;
            }
        }
        let mut total = 0;
        for offset in &mut offsets[..horizon] {
            total += *offset;
            *offset = total;
        }
        offsets[horizon] = total;
        for divisor in (1..=root).rev() {
            for index in (divisor * divisor..=horizon).step_by(divisor) {
                let offset = &mut offsets[index - 1];
                *offset -= 1;
                divisors[*offset] = divisor;
            }
        }
        Ok(Self { offsets, divisors })
    }

    /// Check the same original-coordinate sum, in the same arithmetic order,
    /// as [`verify_inverse`] without repeating the divisibility scans.
    pub fn verify_inverse(
        &self,
        function: &[Rational128],
        inverse: &[Rational128],
    ) -> Result<bool, WideError> {
        if function.len() != self.offsets.len() - 1 || inverse.len() != function.len() {
            return Err(WideError::DimensionMismatch);
        }
        if function.first() == Some(&Rational128::ZERO) {
            return Err(WideError::InvalidDomain);
        }
        for (index, bounds) in self.offsets.windows(2).enumerate() {
            let divisors = self.divisors[bounds[0]..bounds[1]].iter().copied();
            if !check_inverse_entry(function, inverse, index + 1, divisors)? {
                return Ok(false);
            }
        }
        Ok(true)
    }
}

pub(crate) fn visit_pairs(
    limit: usize,
    mut add: impl FnMut(usize, usize, usize) -> Result<(), WideError>,
) -> Result<(), WideError> {
    for a in 1..=limit {
        // The quotient bounds b so a*b fits and indexes the supplied support.
        for b in 1..=limit / a {
            add(a - 1, b - 1, a * b - 1)?;
        }
    }
    Ok(())
}

#[test]
fn sieved_divisor_pairs_match_independent_replay_and_detect_a_forgery() {
    let n = 64;
    let mut offsets = [0; 65];
    let mut divisors = [0; 512];
    let pairs = DivisorPairs::prepare(n, &mut offsets, &mut divisors).unwrap();
    let f = [Rational128::ONE; 64];
    let mut inverse = [Rational128::ZERO; 64];
    dirichlet_inverse(&f, &mut inverse).unwrap();
    assert_eq!(
        pairs.verify_inverse(&f, &inverse),
        verify_inverse(&f, &inverse)
    );
    assert_eq!(pairs.verify_inverse(&f, &inverse), Ok(true));
    inverse[48] = Rational128::ONE;
    assert_eq!(
        pairs.verify_inverse(&f, &inverse),
        verify_inverse(&f, &inverse)
    );
    assert_eq!(pairs.verify_inverse(&f, &inverse), Ok(false));
}
