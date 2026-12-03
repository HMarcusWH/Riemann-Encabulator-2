//! Sparse exact bases and coordinate maps for centered four-moment parity slices.

use crate::moments::centered_moment;
use crate::wide::{Rational128, WideError};

pub(crate) type Q = Rational128;
const ANCHORS: [usize; 4] = [1, 2, 3, 4];

/// Reversal parity of a centered moment seed.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Parity {
    /// Equal reflected entries and vanishing moments of orders `0, 2, 4, 6`.
    Even,
    /// Opposite reflected entries, a zero center, and moments `1, 3, 5, 7`.
    Odd,
}

/// Number of coefficients on the centered window `-cutoff..=cutoff`.
pub fn centered_len(cutoff: usize) -> Result<usize, WideError> {
    cutoff
        .checked_mul(2)
        .and_then(|length| length.checked_add(1))
        .ok_or(WideError::Overflow)
}

/// Dimension of the complete seed slice. Small cutoffs have dimension zero.
pub fn basis_dimension(cutoff: usize, parity: Parity) -> Result<usize, WideError> {
    centered_len(cutoff)?;
    Ok(match parity {
        Parity::Even => cutoff.saturating_sub(3),
        Parity::Odd => cutoff.saturating_sub(4),
    })
}

/// A verified compact basis on an explicitly centered window.
///
/// The owned buffer supplied at construction stores four anchor entries per
/// column. Each free coordinate contributes a unit entry in its own column.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct MomentBasis<'a> {
    cutoff: usize,
    parity: Parity,
    coefficients: &'a [[Rational128; 4]],
}

pub(crate) struct ColumnSupport {
    entries: [(usize, Q); 10],
    length: usize,
}

impl ColumnSupport {
    pub(crate) fn entries(&self) -> &[(usize, Q)] {
        &self.entries[..self.length]
    }
}

impl MomentBasis<'_> {
    /// Largest nonnegative centered index.
    pub const fn cutoff(self) -> usize {
        self.cutoff
    }

    /// Reversal parity of all columns.
    pub const fn parity(self) -> Parity {
        self.parity
    }

    /// Number of basis columns.
    pub const fn dimension(self) -> usize {
        self.coefficients.len()
    }

    /// Full centered ambient dimension.
    pub const fn ambient_len(self) -> usize {
        2 * self.cutoff + 1
    }

    /// The implicit unit coordinate of a column, in reduced nonnegative indices.
    /// Even order is `0, 5, …, cutoff`; odd order is `5, …, cutoff`.
    pub fn free_node(self, column: usize) -> Option<usize> {
        if column >= self.dimension() {
            return None;
        }
        Some(free_node(self.parity, column))
    }

    /// Four stored coefficients of a column at positive indices `1, 2, 3, 4`.
    pub fn anchor_coefficients(self, column: usize) -> Option<[Rational128; 4]> {
        self.coefficients.get(column).copied()
    }

    /// Materialize a single full centered seed column into an exact-size slice.
    /// For an even slice with nonzero dimension column zero is the center section.
    /// An error leaves `out` untouched.
    pub fn column_into(self, column: usize, out: &mut [Rational128]) -> Result<(), WideError> {
        if out.len() != self.ambient_len() {
            return Err(WideError::DimensionMismatch);
        }
        let support = self.support(column, None)?;
        out.fill(Q::ZERO);
        for &(position, value) in support.entries() {
            out[position] = value;
        }
        Ok(())
    }

    pub(crate) fn support(
        self,
        column: usize,
        beta: Option<Q>,
    ) -> Result<ColumnSupport, WideError> {
        let free = self.free_node(column).ok_or(WideError::InvalidDomain)?;
        let mut support = ColumnSupport {
            entries: [(0, Q::ZERO); 10],
            length: 0,
        };
        for (node, coefficient) in ANCHORS
            .into_iter()
            .zip(self.coefficients[column])
            .chain(core::iter::once((free, Q::ONE)))
        {
            let value = match beta {
                Some(beta) => coefficient.checked_mul(diagonal(beta, node)?)?,
                None => coefficient,
            };
            support.entries[support.length] = (self.cutoff + node, value);
            support.length += 1;
            if node != 0 {
                let reflected = match self.parity {
                    Parity::Even => value,
                    Parity::Odd => value.checked_neg()?,
                };
                support.entries[support.length] = (self.cutoff - node, reflected);
                support.length += 1;
            }
        }
        Ok(support)
    }
}

fn integer(node: usize) -> i128 {
    // Supported Rust targets have pointers narrower than i128.
    node as i128
}

fn node_square(node: usize) -> i128 {
    // A validated centered length leaves each index at most usize::MAX / 2.
    integer(node) * integer(node)
}

fn free_node(parity: Parity, column: usize) -> usize {
    match parity {
        Parity::Even if column == 0 => 0,
        Parity::Even => 4 + column,
        Parity::Odd => 5 + column,
    }
}

fn moment_weight(parity: Parity, node: usize) -> i128 {
    match parity {
        Parity::Even if node == 0 => 1,
        Parity::Even => 2,
        Parity::Odd => 2 * integer(node),
    }
}

fn anchor_column(parity: Parity, free: usize) -> Result<[Q; 4], WideError> {
    let mut coefficients = [Q::ZERO; 4];
    for (slot, anchor) in coefficients.iter_mut().zip(ANCHORS) {
        let mut lagrange_weight =
            Q::new(-moment_weight(parity, free), moment_weight(parity, anchor))?;
        for other in ANCHORS.into_iter().filter(|&node| node != anchor) {
            let numerator = Q::from_i128(node_square(free) - node_square(other));
            let denominator = Q::from_i128(node_square(anchor) - node_square(other));
            lagrange_weight = lagrange_weight
                .checked_mul(numerator)?
                .checked_div(denominator)?;
        }
        *slot = lagrange_weight;
    }
    Ok(coefficients)
}

fn reduced_moments_vanish(
    parity: Parity,
    free: usize,
    coefficients: [Q; 4],
) -> Result<bool, WideError> {
    let mut moments = [Q::ZERO; 4];
    for (node, coefficient) in ANCHORS
        .into_iter()
        .zip(coefficients)
        .chain(core::iter::once((free, Q::ONE)))
    {
        let mut term = coefficient.checked_mul(Q::from_i128(moment_weight(parity, node)))?;
        let t = Q::from_i128(node_square(node));
        for slot in &mut moments[..3] {
            *slot = slot.checked_add(term)?;
            term = term.checked_mul(t)?;
        }
        moments[3] = moments[3].checked_add(term)?;
    }
    Ok(moments == [Q::ZERO; 4])
}

/// Build and verify the four-anchor weighted-Vandermonde basis.
///
/// The buffer length must equal [`basis_dimension`]. Shape errors leave it
/// unchanged. Discard its contents if checked arithmetic fails. The implicit
/// free identity proves independence. The nonsingular anchor Vandermonde
/// proves spanning. When the seed dimension is zero no anchors are needed.
pub fn build_moment_basis_into(
    cutoff: usize,
    parity: Parity,
    coefficients: &mut [[Rational128; 4]],
) -> Result<MomentBasis<'_>, WideError> {
    if coefficients.len() != basis_dimension(cutoff, parity)? {
        return Err(WideError::DimensionMismatch);
    }
    for (column, slot) in coefficients.iter_mut().enumerate() {
        let node = free_node(parity, column);
        *slot = anchor_column(parity, node)?;
        if !reduced_moments_vanish(parity, node, *slot)? {
            return Err(WideError::InvalidDomain);
        }
    }
    Ok(MomentBasis {
        cutoff,
        parity,
        coefficients,
    })
}

fn vector_center(input: &[Q], length: usize) -> Result<usize, WideError> {
    if input.len() != length || length % 2 == 0 {
        return Err(WideError::DimensionMismatch);
    }
    Ok(length / 2)
}

/// Verify reflected parity and all four selected moments of supplied coefficients.
pub fn check_seed_vector(input: &[Rational128], parity: Parity) -> Result<bool, WideError> {
    let cutoff = vector_center(input, input.len())?;
    if !has_parity(input, cutoff, parity) {
        return Ok(false);
    }
    let first = usize::from(parity == Parity::Odd);
    for order in [first, first + 2, first + 4, first + 6] {
        if centered_moment(input, order)? != Q::ZERO {
            return Ok(false);
        }
    }
    Ok(true)
}

fn has_parity(input: &[Q], cutoff: usize, parity: Parity) -> bool {
    let (left, right) = (&input[..cutoff], &input[cutoff + 1..]);
    match parity {
        Parity::Even => left.iter().eq(right.iter().rev()),
        Parity::Odd => {
            input[cutoff] == Q::ZERO
                && left
                    .iter()
                    .zip(right.iter().rev())
                    .all(|(&left, &right)| right.checked_neg() == Ok(left))
        }
    }
}

pub(crate) fn diagonal(beta: Q, node: usize) -> Result<Q, WideError> {
    beta.checked_add(Q::from_i128(node_square(node)))
}

pub(crate) fn check_beta(beta: Q) -> Result<(), WideError> {
    if beta <= Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    Ok(())
}

fn apply_chart(input: &[Q], beta: Q, out: &mut [Q], invert: bool) -> Result<(), WideError> {
    let center = vector_center(input, out.len())?;
    check_beta(beta)?;
    for (position, (&value, output)) in input.iter().zip(out.iter_mut()).enumerate() {
        let scale = diagonal(beta, position.abs_diff(center))?;
        *output = if invert {
            value.checked_div(scale)?
        } else {
            value.checked_mul(scale)?
        };
    }
    Ok(())
}

/// Apply the diagonal chart `D_n = beta + n²` on an odd-length centered window.
/// Requires `beta > 0`. Validation precedes writes. Discard `out` on arithmetic error.
pub fn apply_seed_chart(
    input: &[Rational128],
    beta: Rational128,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    apply_chart(input, beta, out, false)
}

/// Apply the exact inverse diagonal chart on the same centered window.
/// Requires `beta > 0`. Validation precedes writes. Discard `out` on arithmetic error.
pub fn invert_seed_chart(
    input: &[Rational128],
    beta: Rational128,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    apply_chart(input, beta, out, true)
}

/// Map an odd seed into the center-zero even seed by multiplying by the index.
/// Shape and seed checks precede writes. Discard `out` on arithmetic error.
pub fn apply_parity_shift(input: &[Rational128], out: &mut [Rational128]) -> Result<(), WideError> {
    let center = vector_center(input, out.len())?;
    if !check_seed_vector(input, Parity::Odd)? {
        return Err(WideError::InvalidDomain);
    }
    for (position, (&value, output)) in input.iter().zip(out.iter_mut()).enumerate() {
        *output = value.checked_mul(Q::from_i128(integer(position) - integer(center)))?;
    }
    Ok(())
}

/// Invert the parity shift on an even seed with center zero.
/// The center remains zero. Shape and seed checks precede writes.
/// Discard `out` on arithmetic error.
pub fn invert_parity_shift(
    input: &[Rational128],
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let center = vector_center(input, out.len())?;
    if input[center] != Q::ZERO || !check_seed_vector(input, Parity::Even)? {
        return Err(WideError::InvalidDomain);
    }
    out[center] = Q::ZERO;
    for (position, (&value, output)) in input.iter().zip(out.iter_mut()).enumerate() {
        if position != center {
            *output = value.checked_div(Q::from_i128(integer(position) - integer(center)))?;
        }
    }
    Ok(())
}

/// Check the exact odd-to-even sequence in the supplied canonical bases.
/// Both slices must use the same cutoff of at least four and the stated parities.
/// Checks the unit central section and each anchor in the image of the shift.
pub fn check_parity_sequence(
    even: MomentBasis<'_>,
    odd: MomentBasis<'_>,
) -> Result<bool, WideError> {
    if even.parity != Parity::Even
        || odd.parity != Parity::Odd
        || even.cutoff != odd.cutoff
        || even.cutoff < 4
    {
        return Err(WideError::InvalidDomain);
    }
    if even.free_node(0) != Some(0) || even.dimension() != odd.dimension() + 1 {
        return Ok(false);
    }
    for (column, odd_anchors) in odd.coefficients.iter().enumerate() {
        let node = free_node(Parity::Odd, column);
        if even.free_node(column + 1) != Some(node) {
            return Ok(false);
        }
        let even_anchors = even.coefficients[column + 1];
        for ((anchor, &odd), even) in ANCHORS.into_iter().zip(odd_anchors).zip(even_anchors) {
            let image = Q::from_i128(integer(anchor)).checked_mul(odd)?;
            if image != Q::from_i128(integer(node)).checked_mul(even)? {
                return Ok(false);
            }
        }
    }
    Ok(true)
}
