//! Exact interpolation from grouped factorial-normalized polynomial jets.

use crate::{
    jets::normalized_jets_into,
    wide::{Rational128, WideError},
};

fn group_size(nodes: &[Rational128], multiplicities: &[usize]) -> Result<usize, WideError> {
    if nodes.len() != multiplicities.len() {
        return Err(WideError::DimensionMismatch);
    }
    let mut size = 0usize;
    for (group, (&node, &multiplicity)) in nodes.iter().zip(multiplicities).enumerate() {
        if multiplicity == 0 || nodes[..group].contains(&node) {
            return Err(WideError::InvalidDomain);
        }
        size = size.checked_add(multiplicity).ok_or(WideError::Overflow)?;
    }
    Ok(size)
}

/// Construct the unique degree-`<M` polynomial for nodes with given jet
/// multiplicities. `M` is the sum of the positive multiplicities. `values`
/// and `out` have length `M`. The caller supplies `2M` scratch entries.
/// Empty groups yield the zero polynomial. Validation precedes writes.
/// Discard output and scratch after a late arithmetic failure.
pub fn hermite_interpolate_into(
    nodes: &[Rational128],
    multiplicities: &[usize],
    values: &[Rational128],
    out: &mut [Rational128],
    scratch: &mut [Rational128],
) -> Result<(), WideError> {
    let size = group_size(nodes, multiplicities)?;
    let required = size.checked_mul(2).ok_or(WideError::Overflow)?;
    if out.len() != size || values.len() != size || scratch.len() < required {
        return Err(WideError::DimensionMismatch);
    }
    if size == 0 {
        return Ok(());
    }

    let (differences, expanded_nodes) = scratch[..required].split_at_mut(size);
    let mut start = 0;
    for (&node, &multiplicity) in nodes.iter().zip(multiplicities) {
        let end = start + multiplicity;
        expanded_nodes[start..end].fill(node);
        differences[start..end].fill(values[start]);
        start = end;
    }
    for order in 1..size {
        let mut end = size;
        for &multiplicity in multiplicities.iter().rev() {
            let start = end - multiplicity;
            for row in (start.max(order)..end).rev() {
                let left = row - order;
                differences[row] = if left >= start {
                    values[start + order]
                } else {
                    differences[row]
                        .checked_sub(differences[row - 1])?
                        .checked_div(expanded_nodes[row].checked_sub(expanded_nodes[left])?)?
                };
            }
            end = start;
        }
    }

    out[0] = differences[size - 1];
    for j in (0..size - 1).rev() {
        let highest = size - 1 - j;
        out[highest] = out[highest - 1];
        for k in (1..highest).rev() {
            out[k] = out[k - 1].checked_sub(expanded_nodes[j].checked_mul(out[k])?)?;
        }
        out[0] = differences[j].checked_sub(expanded_nodes[j].checked_mul(out[0])?)?;
    }
    Ok(())
}

/// Verify the degree cap and all supplied normalized derivatives. Scratch
/// length is at least the largest multiplicity. Trailing zero coefficients
/// are permitted and shorter coefficient lists represent implicit zeros.
pub fn check_hermite_interpolation(
    nodes: &[Rational128],
    multiplicities: &[usize],
    values: &[Rational128],
    coefficients: &[Rational128],
    scratch: &mut [Rational128],
) -> Result<bool, WideError> {
    let size = group_size(nodes, multiplicities)?;
    if size != values.len() || scratch.len() < multiplicities.iter().copied().max().unwrap_or(0) {
        return Err(WideError::DimensionMismatch);
    }
    if coefficients
        .iter()
        .skip(size)
        .any(|&entry| entry != Rational128::ZERO)
    {
        return Ok(false);
    }
    let mut start = 0;
    for (&node, &multiplicity) in nodes.iter().zip(multiplicities) {
        let jets = &mut scratch[..multiplicity];
        normalized_jets_into(coefficients, node, jets)?;
        if jets != &values[start..start + multiplicity] {
            return Ok(false);
        }
        start += multiplicity;
    }
    Ok(true)
}

fn power(mut base: Rational128, mut exponent: usize) -> Result<Rational128, WideError> {
    let mut result = Rational128::ONE;
    while exponent != 0 {
        if exponent % 2 == 1 {
            result = result.checked_mul(base)?;
        }
        exponent /= 2;
        if exponent != 0 {
            base = base.checked_mul(base)?;
        }
    }
    Ok(result)
}

/// The exact grouped monomial Hermite determinant. The group order determines
/// the sign. Uses the pair product with two exponentiations to avoid forming
/// the multiplicity product as a machine-sized index.
pub fn normalized_confluent_det(
    nodes: &[Rational128],
    multiplicities: &[usize],
) -> Result<Rational128, WideError> {
    group_size(nodes, multiplicities)?;
    let mut determinant = Rational128::ONE;
    for (right, (&node, &count)) in nodes.iter().zip(multiplicities).enumerate() {
        for (&earlier, &repeats) in nodes[..right].iter().zip(multiplicities) {
            let factor = power(node.checked_sub(earlier)?, repeats)?;
            determinant = determinant.checked_mul(power(factor, count)?)?;
        }
    }
    Ok(determinant)
}
