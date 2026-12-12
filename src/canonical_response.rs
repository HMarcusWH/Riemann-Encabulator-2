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

/// A reusable exact row-range factor bound to one symmetric checked system.
pub struct PreparedCanonicalResponse<'a> {
    system: &'a LinearSystem<'a>,
    gram: &'a [Rational128],
    pivots: &'a [usize],
}

/// Prepare the row-coordinate Gram for repeated canonical responses.
/// From [`canonical_workspace_size`], reserve the rank-length RHS vector
/// separately for applications. A full-rank system has an empty Gram and pivot
/// workspace. The factor borrows its original checked system and retained scratch.
pub fn prepare_canonical_response<'a>(
    system: &'a LinearSystem<'a>,
    gram: &'a mut [Rational128],
    pivots: &'a mut [usize],
) -> Result<PreparedCanonicalResponse<'a>, SolveError> {
    let a = system.matrix();
    if !a.is_symmetric() {
        return Err(WideError::InvalidDomain.into());
    }
    let rank = system.rank();
    let (rational_need, index_need) = canonical_workspace_size(a.cols(), rank)?;
    let gram = gram
        .get_mut(..rational_need - rank)
        .ok_or(SolveError::DimensionMismatch)?;
    let pivots = pivots
        .get_mut(..index_need)
        .ok_or(SolveError::DimensionMismatch)?;
    if rank != a.cols() {
        factor_row_gram(system, gram, pivots)?;
    }
    Ok(PreparedCanonicalResponse {
        system,
        gram,
        pivots,
    })
}

impl PreparedCanonicalResponse<'_> {
    /// Apply the factor and check the original system or its inconsistency
    /// obstruction. The scratch and range output each need one entry per proved
    /// rank. Outputs follow the same rules as [`canonical_response_into`].
    pub fn apply_into(
        &self,
        rhs: &[Rational128],
        solution: &mut [Rational128],
        range_coordinates: &mut [Rational128],
        obstruction: &mut [Rational128],
        scratch: &mut [Rational128],
    ) -> Result<SolveOutcome, SolveError> {
        let rank = self.system.rank();
        if range_coordinates.len() != rank {
            return Err(SolveError::DimensionMismatch);
        }
        let rhs_coordinates = scratch
            .get_mut(..rank)
            .ok_or(SolveError::DimensionMismatch)?;
        canonical_response_with(
            self.system,
            rhs,
            solution,
            range_coordinates,
            obstruction,
            rhs_coordinates,
            |rhs, coordinates| {
                Ok(solve_factored(
                    self.gram,
                    self.pivots,
                    |i| rhs[i],
                    coordinates,
                )?)
            },
        )
    }
}

fn factor_row_gram(
    system: &LinearSystem<'_>,
    gram: &mut [Q],
    pivots: &mut [usize],
) -> Result<(), SolveError> {
    row_gram(system, gram)?;
    if !factor(gram, pivots)? {
        return Err(SolveError::RankCertificateRejected);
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
    let pivots = &mut workspace.indices[..index_need];
    canonical_response_with(
        system,
        rhs,
        solution,
        range_coordinates,
        obstruction,
        rhs_coordinates,
        |rhs, coordinates| {
            factor_row_gram(system, gram, pivots)?;
            Ok(solve_factored(gram, pivots, |i| rhs[i], coordinates)?)
        },
    )
}

fn canonical_response_with(
    system: &LinearSystem<'_>,
    rhs: &[Q],
    solution: &mut [Q],
    range_coordinates: &mut [Q],
    obstruction: &mut [Q],
    rhs_coordinates: &mut [Q],
    solve_gram: impl FnOnce(&[Q], &mut [Q]) -> Result<(), SolveError>,
) -> Result<SolveOutcome, SolveError> {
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
    let a = system.matrix();
    if system.rank() == a.cols() {
        range_coordinates.copy_from_slice(rhs_coordinates);
        return Ok(outcome);
    }
    solve_gram(rhs_coordinates, range_coordinates)?;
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

#[test]
fn prepared_response_matches_the_one_shot_range_and_obstruction() {
    use crate::{
        elimination::RankCertificate, solve::prepare_linear_system, wide::Rational128Matrix,
    };

    let matrix = Rational128Matrix::new(2, 2, &[Q::ONE; 4]).unwrap();
    let mut system_factor = [Q::ZERO];
    let mut system_pivots = [0];
    let system = prepare_linear_system(
        matrix,
        RankCertificate {
            row_indices: &[0],
            column_indices: &[0],
            coefficients: &[Q::ONE],
        },
        &mut system_factor,
        &mut system_pivots,
    )
    .unwrap();
    let mut gram = [Q::ZERO];
    let mut pivots = [0];
    let prepared = prepare_canonical_response(&system, &mut gram, &mut pivots).unwrap();

    for rhs in [[2, 2], [4, 4], [1, -1]] {
        let rhs = rhs.map(Q::from_i128);
        let (mut direct, mut reused) = ([Q::ZERO; 2], [Q::ZERO; 2]);
        let (mut direct_range, mut reused_range) = ([Q::ZERO], [Q::ZERO]);
        let (mut direct_obstruction, mut reused_obstruction) = ([Q::ZERO; 2], [Q::ZERO; 2]);
        let expected = canonical_response_into(
            &system,
            &rhs,
            &mut direct,
            &mut direct_range,
            &mut direct_obstruction,
            CanonicalWorkspace {
                rationals: &mut [Q::ZERO; 2],
                indices: &mut [0],
            },
        )
        .unwrap();
        let actual = prepared
            .apply_into(
                &rhs,
                &mut reused,
                &mut reused_range,
                &mut reused_obstruction,
                &mut [Q::ZERO],
            )
            .unwrap();
        assert_eq!(
            (actual, reused, reused_range, reused_obstruction),
            (expected, direct, direct_range, direct_obstruction)
        );
    }
}
