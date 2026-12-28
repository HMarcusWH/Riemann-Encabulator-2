//! Search for a delayed constant matrix up to filtered changes of basis.
//! Each step adds a positive shift of another row or column. Its inverse
//! negates the multiplier, so both directions preserve finite support.

use super::{json, Matrix, One, Polynomial, Signed, Value, Zero, Z};

const MAX_DEGREE: usize = 42;
const MAX_STEPS: usize = 16;
const MAX_TRIALS: usize = 128;

pub(super) fn normalize(numerator: &Matrix, det: &Polynomial) -> Option<(usize, Matrix, Value)> {
    if !det.coefficient(0).abs().is_one() {
        return None;
    }
    let delay = numerator
        .rows
        .iter()
        .flatten()
        .filter_map(|p| p.0.iter().position(|v| !v.is_zero()))
        .min()
        .unwrap_or(0);
    let mut steps = Vec::new();
    let mut trials = MAX_TRIALS;
    let (k, m) = search(numerator, det, delay, &mut steps, &mut trials)?;
    Some((k, m, Value::Array(steps)))
}

// Every allowed step fixes N[k], so the only possible M is d[0] N[k].
// The first incorrect layer gives the correction needed there. Include
// the tail of d z^k M even if N ends earlier.
fn correction(n: &Matrix, d: &Polynomial, k: usize) -> Option<(usize, Vec<Vec<Z>>)> {
    for lag in 1..n.length().max(k + d.0.len()) - k {
        let scale = d.coefficient(lag) * &d.0[0];
        let delta: Vec<Vec<_>> = n
            .rows
            .iter()
            .map(|row| {
                row.iter()
                    .map(|p| &scale * p.coefficient(k) - p.coefficient(k + lag))
                    .collect()
            })
            .collect();
        if delta.iter().flatten().any(|v| !v.is_zero()) {
            return Some((lag, delta));
        }
    }
    None
}

struct Candidate {
    axis: &'static str,
    target: usize,
    source: usize,
    factor: Z,
}

fn at(axis: &str, line: usize, pos: usize) -> (usize, usize) {
    if axis == "row" {
        (line, pos)
    } else {
        (pos, line)
    }
}

// At k+lag a shear adds exactly factor times the leading source line.
// Try whole lines first across both axes, then partial cancellations.
fn candidates(n: &Matrix, k: usize, delta: &[Vec<Z>]) -> impl Iterator<Item = Candidate> {
    let mut full = Vec::new();
    let mut partial = Vec::new();
    let (rows, cols) = (n.rows.len(), n.width);
    for (axis, count, width) in [("row", rows, cols), ("column", cols, rows)] {
        for target in 0..count {
            let change = |pos| {
                let (i, j) = at(axis, target, pos);
                &delta[i][j]
            };
            if (0..width).all(|j| change(j).is_zero()) {
                continue;
            }
            for source in 0..count {
                if source == target {
                    continue;
                }
                let leading: Vec<_> = (0..width)
                    .map(|pos| {
                        let (i, j) = at(axis, source, pos);
                        n.rows[i][j].coefficient(k)
                    })
                    .collect();
                // Never disturb a correct entry. Earlier layers are fixed
                // automatically since the source vanishes below k.
                if (0..width).any(|j| change(j).is_zero() && !leading[j].is_zero()) {
                    continue;
                }
                // Every factor clears at least its pivot, strictly shrinking
                // the error support. Try each exact ratio just once.
                let mut seen = Vec::new();
                for (pivot, entry) in leading.iter().enumerate() {
                    if entry.is_zero() {
                        continue;
                    }
                    let factor = change(pivot) / entry;
                    if factor.bits() > 64
                        || &factor * entry != *change(pivot)
                        || seen.contains(&factor)
                    {
                        continue;
                    }
                    seen.push(factor.clone());
                    let whole = (0..width).all(|j| &factor * &leading[j] == *change(j));
                    let list = if whole { &mut full } else { &mut partial };
                    list.push(Candidate {
                        axis,
                        target,
                        source,
                        factor,
                    });
                }
            }
        }
    }
    full.into_iter().chain(partial)
}

fn search(
    n: &Matrix,
    d: &Polynomial,
    k: usize,
    steps: &mut Vec<Value>,
    trials: &mut usize,
) -> Option<(usize, Matrix)> {
    // Accept only the full polynomial identity, including on the last step.
    if let Some(normal) = n.monomial_quotient(d) {
        return Some(normal);
    }
    if steps.len() == MAX_STEPS || *trials == 0 {
        return None;
    }
    let (lag, delta) = correction(n, d, k)?;
    if lag > MAX_DEGREE {
        return None;
    }
    for Candidate {
        axis,
        target,
        source,
        factor,
    } in candidates(n, k, &delta)
    {
        *trials = trials.checked_sub(1)?;
        let mut shift = Polynomial::default();
        shift.set(lag, factor.clone());
        let mut next = n.clone();
        let width = if axis == "row" { n.width } else { n.rows.len() };
        let valid = (0..width).all(|j| {
            let (a, b) = at(axis, target, j);
            let (c, e) = at(axis, source, j);
            let p = &mut next.rows[a][b];
            p.add_product(&shift, &n.rows[c][e], false);
            p.0.len() <= MAX_DEGREE + 1 && p.0.iter().all(|v| v.bits() <= 512)
        });
        if valid {
            steps.push(json!([axis, target, source, lag, factor.to_string()]));
            if let Some(normal) = search(&next, d, k, steps, trials) {
                return Some(normal);
            }
            steps.pop();
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    fn poly(values: &[i32]) -> Polynomial {
        Polynomial(values.iter().copied().map(Z::from).collect())
    }

    #[test]
    fn a_square_of_four_errors_needs_a_partial_first_step() {
        // A=1 and B=C=0. The four shifted entries of F lie in the top
        // right corner. No row or column can clear a whole line at first.
        let mut constant = vec![vec!["0"; 5]; 5];
        for (i, row) in constant.iter_mut().enumerate() {
            row[i] = "1";
        }
        let mut lag_one = vec![vec!["0"; 5]; 5];
        for row in &mut lag_one[1..3] {
            row[3..5].fill("1");
        }
        let subject = json!({
            "kind": "causal_complex", "objective": "strong", "assembly": "direct_sum",
            "cells": [[1, 4, 4]], "bands": [constant, lag_one]
        });
        let answer = super::super::solve(&subject).unwrap();
        let claim = &answer["conclusion"];
        assert_eq!(claim["status"], "certified");
        assert_eq!(claim["convergence"]["strong"], true);
        assert_eq!(claim["convergence"]["smith"], json!(["1", "1", "1", "1"]));
        assert_eq!(answer["witness"]["shears"].as_array().unwrap().len(), 4);
    }

    #[test]
    fn mixed_shears_preserve_delay_and_cancel_the_denominator() {
        // N = z(-1+2z²)(I + 2z E12) M (I - 3z² E12).
        let n = Matrix {
            rows: vec![
                vec![
                    poly(&[0, -2, -6, 4, 12]),
                    poly(&[0, -5, -14, 16, 46, -12, -36]),
                ],
                vec![poly(&[0, -3, 0, 6]), poly(&[0, -7, 0, 23, 0, -18])],
            ],
            width: 2,
        };
        let (delay, m, steps) = normalize(&n, &poly(&[-1, 0, 2])).unwrap();
        assert_eq!(delay, 1);
        assert_eq!(m.series(1), json!([[["2", "5"], ["3", "7"]]]));
        assert_eq!(
            steps,
            json!([["row", 0, 1, 1, "-2"], ["column", 1, 0, 2, "3"]])
        );
    }

    #[test]
    fn rectangular_column_at_degree_limit_and_oversized_factor() {
        let mut n = Matrix::zero(1, 2);
        n.rows[0][0] = Polynomial::one();
        n.rows[0][1].set(42, -Z::from(u64::MAX));
        let (_, m, steps) = normalize(&n, &Polynomial::one()).unwrap();
        assert_eq!(m.series(1), json!([[["1", "0"]]]));
        assert_eq!(steps, json!([["column", 1, 0, 42, u64::MAX.to_string()]]));
        n.rows[0][1].0[42] -= 1;
        assert!(normalize(&n, &Polynomial::one()).is_none());
    }

    #[test]
    fn ambiguous_sources_backtrack_without_leaking_partial_steps() {
        // Rows 1 and 2 have equal leading terms. Subtracting z times row 1
        // would create a diagonal error, or exceed the degree limit.
        for lag in [2, MAX_DEGREE] {
            let mut n = Matrix::zero(3, 2);
            n.rows[0][0] = Polynomial::one();
            n.rows[0][1].set(1, Z::one());
            n.rows[1][0].set(lag, Z::one());
            n.rows[1][1] = Polynomial::one();
            n.rows[2][1] = Polynomial::one();
            let (_, _, steps) = normalize(&n, &Polynomial::one()).unwrap();
            assert_eq!(
                steps,
                json!([["row", 0, 2, 1, "-1"], ["row", 1, 0, lag, "-1"]])
            );
        }
    }

    #[test]
    fn an_inexact_tail_or_exhausted_budget_yields_no_certificate() {
        let mut n = Matrix::zero(2, 1);
        n.rows[0][0] = poly(&[1, 3]);
        n.rows[0][0].set(42, Z::one());
        n.rows[1][0] = poly(&[3]);
        assert!(normalize(&n, &Polynomial::one()).is_none());
        n.rows[1][0] = Polynomial::one();
        n.rows[0][0] = Polynomial(vec![Z::one(); MAX_STEPS + 1]);
        let (_, _, steps) = normalize(&n, &Polynomial::one()).unwrap();
        assert_eq!(steps.as_array().unwrap().len(), MAX_STEPS);
        n.rows[0][0].0.push(Z::one());
        assert!(normalize(&n, &Polynomial::one()).is_none());
    }
}
