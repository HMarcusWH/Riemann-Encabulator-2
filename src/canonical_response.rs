//! Canonical responses for symmetric singular rational systems.

use crate::{
    solve::{
        check_solution, factor, solve_factored, solve_into, LinearSystem, SolveError, SolveOutcome,
    },
    wide::{Rational128, WideError},
};

type Q = Rational128;

/// Caller scratch for canonical response. Use [`canonical_workspace_size`].
pub struct CanonicalWorkspace<'a> {
    pub rationals: &'a mut [Rational128],
    pub indices: &'a mut [usize],
}

/// Entries for the checked rank-coordinate Gram solve. The result is
/// (rational entries, index entries). Full rank only needs ordinary RHS scratch.
pub fn canonical_workspace_size(order: usize, rank: usize) -> Result<(usize, usize), SolveError> {
    if rank > order {
        return Err(SolveError::DimensionMismatch);
    }
    if rank == order {
        return Ok((rank, 0));
    }
    let need = rank
        .checked_mul(rank)
        .and_then(|n| n.checked_add(rank))
        .ok_or(WideError::Overflow)?;
    Ok((need, rank))
}

fn range_product(
    system: &LinearSystem<'_>,
    weights: &[Q],
    mut visit: impl FnMut(usize, Q) -> bool,
) -> Result<bool, WideError> {
    let certificate = system.rank_certificate();
    let n = system.matrix().cols();
    let free = n - system.rank();
    let mut position = 0;
    for column in 0..n {
        let value =
            if let Some(selected) = certificate.column_indices.iter().position(|&i| i == column) {
                weights[selected]
            } else {
                let mut sum = Q::ZERO;
                for (row, &weight) in weights.iter().enumerate() {
                    let coefficient = certificate.coefficients[row * free + position];
                    sum = sum.checked_add(weight.checked_mul(coefficient)?)?;
                }
                position += 1;
                sum
            };
        if !visit(column, value) {
            return Ok(false);
        }
    }
    Ok(true)
}

fn row_gram(system: &LinearSystem<'_>, gram: &mut [Q]) -> Result<(), WideError> {
    let rank = system.rank();
    let free = system.matrix().cols() - rank;
    let coefficients = system.rank_certificate().coefficients;
    for i in 0..rank {
        for j in 0..=i {
            let mut sum = if i == j { Q::ONE } else { Q::ZERO };
            for col in 0..free {
                sum = sum.checked_add(
                    coefficients[i * free + col].checked_mul(coefficients[j * free + col])?,
                )?;
            }
            gram[i * rank + j] = sum;
            gram[j * rank + i] = sum;
        }
    }
    Ok(())
}

/// Construct the unique Euclidean kernel-orthogonal solution, or an exact
/// inconsistency obstruction. The range coordinates have length equal to the
/// proved rank. They represent the returned solution in the certified row
/// coordinates. A late computational failure invalidates outputs. On success
/// unused output branches retain their contents.
pub fn canonical_response_into(
    system: &LinearSystem<'_>,
    rhs: &[Rational128],
    solution: &mut [Rational128],
    range_coordinates: &mut [Rational128],
    obstruction: &mut [Rational128],
    workspace: CanonicalWorkspace<'_>,
) -> Result<SolveOutcome, SolveError> {
    let a = system.matrix();
    if !a.is_symmetric() {
        return Err(WideError::InvalidDomain.into());
    }
    let rank = system.rank();
    let order = a.cols();
    let (rational_need, index_need) = canonical_workspace_size(order, rank)?;
    if range_coordinates.len() != rank
        || workspace.rationals.len() < rational_need
        || workspace.indices.len() < index_need
    {
        return Err(SolveError::DimensionMismatch);
    }
    let (rhs_coordinates, gram) = workspace.rationals[..rational_need].split_at_mut(rank);
    let outcome = solve_into(system, rhs, solution, obstruction, rhs_coordinates)?;
    if outcome == SolveOutcome::Inconsistent {
        return Ok(outcome);
    }
    for (out, &index) in rhs_coordinates
        .iter_mut()
        .zip(system.rank_certificate().column_indices)
    {
        *out = solution[index];
    }
    if rank == order {
        range_coordinates.copy_from_slice(rhs_coordinates);
        return Ok(outcome);
    }
    row_gram(system, gram)?;
    let pivots = &mut workspace.indices[..rank];
    if !factor(gram, pivots)? {
        return Err(SolveError::RankCertificateRejected);
    }
    solve_factored(gram, pivots, |i| rhs_coordinates[i], range_coordinates)?;
    range_product(system, range_coordinates, |i, value| {
        solution[i] = value;
        true
    })?;
    if !check_solution(a, rhs, solution)? {
        return Err(SolveError::RankCertificateRejected);
    }
    Ok(outcome)
}

/// Independently check the original system and exact row-range membership.
/// Symmetry identifies the row space with the image of the supplied matrix.
pub fn check_canonical_response(
    system: &LinearSystem<'_>,
    rhs: &[Rational128],
    solution: &[Rational128],
    range_coordinates: &[Rational128],
) -> Result<bool, SolveError> {
    let a = system.matrix();
    if !a.is_symmetric() {
        return Err(WideError::InvalidDomain.into());
    }
    if range_coordinates.len() != system.rank() || solution.len() != a.cols() {
        return Err(SolveError::DimensionMismatch);
    }
    if !range_product(system, range_coordinates, |i, value| solution[i] == value)? {
        return Ok(false);
    }
    check_solution(a, rhs, solution)
}
