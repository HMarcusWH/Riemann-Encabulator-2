//! Filtered real rational half-aperture forms and the centered-index norm bound.

use crate::elimination::RankWorkspace;
use crate::inertia::{symmetric_congruence_into, CongruenceOutput, Inertia};
use crate::moment_filtration::row_entry;
use crate::moment_space::{centered_len, Parity, Q};
use crate::moments::centered_moment;
use crate::structured_minors::StructuredError;
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Checked storage sizes for a filtered half-aperture carrier.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FilteredHalfSize {
    /// Fraction-free Laurent kernel entries, exactly `2s+1`.
    pub kernel: usize,
    /// Exact number of coefficient basis entries.
    pub basis: usize,
    /// Exact number of restricted form entries.
    pub form: usize,
}

/// A verified filtered carrier in centered Laurent coefficient coordinates.
/// Its columns use `1, z+z^-1, …, z^m+z^-m` times the scaled common filter.
#[derive(Clone, Copy, Debug)]
pub struct FilteredHalfBasis<'a> {
    cutoff: usize,
    degree: usize,
    parity: Parity,
    basis: Rational128Matrix<'a>,
}

impl<'a> FilteredHalfBasis<'a> {
    /// The centered cutoff `m+s` (even) or `m+s+1` (odd).
    pub const fn cutoff(self) -> usize {
        self.cutoff
    }

    /// Verified complete coefficient basis in increasing parameter frequency order.
    pub const fn matrix(self) -> Rational128Matrix<'a> {
        self.basis
    }

    /// The half-aperture inertia predicted by the finite parity decomposition.
    pub const fn expected_inertia(self) -> Inertia {
        let even_parameters = self.degree / 2 + 1;
        let odd_parameters = self.degree.div_ceil(2);
        match self.parity {
            Parity::Even => Inertia {
                positive: even_parameters,
                negative: odd_parameters,
                zero: 0,
            },
            Parity::Odd => Inertia {
                positive: odd_parameters,
                negative: even_parameters,
                zero: 0,
            },
        }
    }
}

fn cutoff(m: usize, s: usize, parity: Parity) -> Result<usize, WideError> {
    if matches!(parity, Parity::Even) && s == 0 {
        return Err(WideError::InvalidDomain);
    }
    m.checked_add(s)
        .and_then(|k| k.checked_add(usize::from(parity == Parity::Odd)))
        .ok_or(WideError::Overflow)
}

/// Size the exact Laurent filter, `m+1` full centered columns and their form.
/// The even branch requires at least one filter factor. The odd branch admits zero.
pub fn filtered_half_workspace_size(
    m: usize,
    s: usize,
    parity: Parity,
) -> Result<FilteredHalfSize, WideError> {
    let rows = centered_len(cutoff(m, s, parity)?)?;
    let cols = m.checked_add(1).ok_or(WideError::Overflow)?;
    Ok(FilteredHalfSize {
        kernel: centered_len(s)?,
        basis: rows.checked_mul(cols).ok_or(WideError::Overflow)?,
        form: cols.checked_mul(cols).ok_or(WideError::Overflow)?,
    })
}

fn build_kernel(s: usize, kernel: &mut [Q]) -> Result<(), WideError> {
    let mut magnitude = Q::ONE;
    for i in 0..=s {
        let value = if (s - i) % 2 == 0 {
            magnitude
        } else {
            magnitude.checked_neg()?
        };
        kernel[i] = value;
        kernel[2 * s - i] = value;
        if i < s {
            let ratio = Q::new((2 * s - i) as i128, (i + 1) as i128)?;
            magnitude = magnitude.checked_mul(ratio)?;
        }
    }
    Ok(())
}

fn coefficient(n: i128, s: i128, kernel: &[Q]) -> Q {
    if (-s..=s).contains(&n) {
        kernel[(s + n) as usize]
    } else {
        Q::ZERO
    }
}

fn filtered_coefficient(n: i128, s: i128, parity: Parity, kernel: &[Q]) -> Result<Q, WideError> {
    match parity {
        Parity::Even => Ok(coefficient(n, s, kernel)),
        Parity::Odd => coefficient(n - 1, s, kernel).checked_sub(coefficient(n + 1, s, kernel)),
    }
}

fn verify_filtered_basis(
    matrix: Rational128Matrix<'_>,
    k: usize,
    s: usize,
    parity: Parity,
) -> Result<bool, WideError> {
    let offset = usize::from(parity == Parity::Odd);
    let reflect = Q::from_i128(if offset == 0 { 1 } else { -1 });
    let leading = Q::from_i128(if s % 2 == 0 { 1 } else { -1 });
    for j in 0..matrix.cols() {
        let support = s + j + offset;
        if matrix.get(k + support, j) != Some(leading) {
            return Ok(false);
        }
        for n in 0..=k {
            let v = matrix.get(k + n, j).expect("validated basis index");
            if matrix.get(k - n, j) != Some(v.checked_mul(reflect)?)
                || (n > support && v != Q::ZERO)
            {
                return Ok(false);
            }
        }
        for r in 0..s {
            let order = 2 * r + offset;
            let mut actual = Q::ZERO;
            for i in 0..support + 1 - offset {
                let value = matrix
                    .get(k + i + offset, j)
                    .expect("validated basis index");
                if value != Q::ZERO {
                    actual = actual.checked_add(value.checked_mul(row_entry(
                        k,
                        Some(parity),
                        order,
                        i,
                    )?)?)?;
                }
            }
            if actual != Q::ZERO {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Build the actual filtered carrier from the scaled Laurent factor `(2-z-z^-1)^s`.
/// The odd carrier has the extra factor `z-z^-1`. These nonzero constant scalings
/// preserve the real coefficient carrier and inertia. The output is row-major.
/// Shape and cutoff checks precede writes. Discard buffers on a late error.
pub fn filtered_half_basis_into<'a>(
    degree: usize,
    filter_order: usize,
    parity: Parity,
    out: &'a mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<FilteredHalfBasis<'a>, StructuredError> {
    let sizes = filtered_half_workspace_size(degree, filter_order, parity)?;
    if out.len() != sizes.basis || scratch.len() < sizes.kernel {
        return Err(WideError::DimensionMismatch.into());
    }
    let k = cutoff(degree, filter_order, parity)?;
    let kernel = &mut scratch[..sizes.kernel];
    build_kernel(filter_order, kernel)?;
    let width = degree + 1;
    let s = filter_order as i128;
    for (row, entries) in out.chunks_exact_mut(width).enumerate() {
        let n = row as i128 - k as i128;
        entries[0] = filtered_coefficient(n, s, parity, kernel)?;
        for (j, slot) in entries.iter_mut().enumerate().skip(1) {
            *slot = filtered_coefficient(n - j as i128, s, parity, kernel)?
                .checked_add(filtered_coefficient(n + j as i128, s, parity, kernel)?)?;
        }
    }
    let basis = Rational128Matrix::new(centered_len(k)?, width, out)?;
    if !verify_filtered_basis(basis, k, filter_order, parity)? {
        return Err(StructuredError::Verification);
    }
    Ok(FilteredHalfBasis {
        cutoff: k,
        degree,
        parity,
        basis,
    })
}

/// Compute the restricted half-aperture form `C^T diag((-1)^n) C`.
/// The exact square output is row-major. Discard `out` on checked overflow.
pub fn half_aperture_form_into(
    basis: FilteredHalfBasis<'_>,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let width = basis.basis.cols();
    if out.len() != width.checked_mul(width).ok_or(WideError::Overflow)? {
        return Err(WideError::DimensionMismatch);
    }
    let radius = basis.cutoff - basis.degree;
    out.fill(Q::ZERO);
    for i in 0..width {
        let last = i.saturating_add(2 * radius).min(width - 1);
        for j in i..=last {
            let mut value = Q::ZERO;
            // Each column is supported around its two signed frequencies.
            // Process the intersections in the original row order, including
            // any overlap at the origin just once.
            let left = [basis.cutoff - i, basis.cutoff + i];
            let right = [basis.cutoff - j, basis.cutoff + j];
            let overlap = |a: usize, b: usize| (a.max(b) - radius, a.min(b) + radius);
            let mut ranges = [
                overlap(left[0], right[0]),
                overlap(left[0], right[1]),
                overlap(left[1], right[0]),
                overlap(left[1], right[1]),
            ];
            ranges.sort_unstable();
            let mut next = 0;
            for (start, end) in ranges {
                for row in start.max(next)..=end {
                    let left = basis.basis.get(row, i).expect("validated basis index");
                    let right = basis.basis.get(row, j).expect("validated basis index");
                    let product = left.checked_mul(right)?;
                    value = if row.abs_diff(basis.cutoff) % 2 == 0 {
                        value.checked_add(product)?
                    } else {
                        value.checked_sub(product)?
                    };
                    next = row + 1;
                }
            }
            out[i * width + j] = value;
            out[j * width + i] = value;
        }
    }
    Ok(())
}

/// Compute the exact restricted form and check its inertia against A25 Thm. 4.6.
/// The form is evaluated at fixed half aperture. `factors` and `scratch`
/// use `inertia::congruence_workspace_size(m+1)`. A later error invalidates buffers.
pub fn half_aperture_inertia_into(
    basis: FilteredHalfBasis<'_>,
    form: &mut [Rational128],
    factors: CongruenceOutput<'_>,
    scratch: RankWorkspace<'_>,
) -> Result<Inertia, StructuredError> {
    half_aperture_form_into(basis, form)?;
    let width = basis.basis.cols();
    let observed = symmetric_congruence_into(
        Rational128Matrix::new(width, width, form)?,
        factors,
        scratch,
    )?
    .inertia();
    if observed != basis.expected_inertia() {
        return Err(StructuredError::Verification);
    }
    Ok(observed)
}

/// Exact norm comparison for a supplied centered zero-sum vector.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Poincare {
    /// Squared Euclidean coefficient norm.
    pub norm_squared: Rational128,
    /// Squared norm after multiplying each coefficient by its centered index.
    pub index_norm_squared: Rational128,
    /// The exact upper bound `4 × index_norm_squared`.
    pub upper_bound: Rational128,
    /// The computed inequality result.
    pub within_bound: bool,
    /// Whether the computed inequality is strict.
    pub strict: bool,
}

/// Check `||u||² <= 4 ||n*u||²` on supplied zero-sum centered coefficients.
/// The vector must have odd nonzero length. Its zero moment is checked before
/// any squares. The valid all-zero case gives equality, including `K=0`.
pub fn centered_index_poincare(input: &[Rational128]) -> Result<Poincare, WideError> {
    if centered_moment(input, 0)? != Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    let center = input.len() / 2;
    let mut norm = Q::ZERO;
    let mut index_norm = Q::ZERO;
    for (i, &value) in input.iter().enumerate() {
        let weighted = value.checked_mul(Q::from_i128(i as i128 - center as i128))?;
        norm = norm.checked_add(value.checked_mul(value)?)?;
        index_norm = index_norm.checked_add(weighted.checked_mul(weighted)?)?;
    }
    let upper = Q::from_i128(4).checked_mul(index_norm)?;
    Ok(Poincare {
        norm_squared: norm,
        index_norm_squared: index_norm,
        upper_bound: upper,
        within_bound: norm <= upper,
        strict: norm < upper,
    })
}
