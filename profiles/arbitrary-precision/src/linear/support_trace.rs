//! Finite support enlargement and grouped descent over the original rational rows.
//! The calling adapter binds labels and semantic orders to these integer indices.

use super::{
    certify_reduction_shared, check_reduction, Budget, LinearError, ReductionCertificate,
    SparseMatrix,
};
use num_rational::BigRational;
use num_traits::Zero;
use std::collections::{BTreeMap, BTreeSet};

/// Injections from the preceding window, in its original orders.
pub struct Embedding {
    pub rows: Vec<usize>,
    pub relations: Vec<usize>,
    pub targets: Vec<usize>,
}

/// Operands and optional previously computed, untrusted evidence for one window.
pub struct Stage<'a> {
    pub relations: &'a SparseMatrix,
    pub targets: &'a SparseMatrix,
    pub from_previous: Option<Embedding>,
    pub candidate: Option<&'a ReductionCertificate>,
}

fn injection(ids: &[usize], n: usize, bound: usize) -> Result<(), LinearError> {
    if ids.len() != n
        || ids.iter().any(|&i| i >= bound)
        || ids.iter().collect::<BTreeSet<_>>().len() != n
    {
        return Err(LinearError::InvalidMatrix("expected injection"));
    }
    Ok(())
}

fn extension(
    old: &SparseMatrix,
    new: &SparseMatrix,
    rows: &[usize],
    cols: &[usize],
    work: &mut Budget,
) -> Result<(), LinearError> {
    work.charge((rows.len() + cols.len() + old.nonzeros() + new.nonzeros()) as u64)?;
    injection(rows, old.rows(), new.rows())?;
    injection(cols, old.columns(), new.columns())?;
    let keep: BTreeSet<_> = cols.iter().copied().collect();
    let expected: BTreeMap<_, _> = old
        .entries()
        .iter()
        .map(|(i, j, v)| ((rows[*i], cols[*j]), v))
        .collect();
    let actual: BTreeMap<_, _> = new
        .entries()
        .iter()
        .filter(|(_, j, _)| keep.contains(j))
        .map(|(i, j, v)| ((*i, *j), v))
        .collect();
    if expected != actual {
        return Err(LinearError::Rejected(
            "nonzero extension or changed old column".into(),
        ));
    }
    Ok(())
}

/// The result always includes the completed prefix, even on budget exhaustion.
/// The attached error applies to the next stage only.
pub struct Sequence {
    pub completed: Vec<ReductionCertificate>,
    pub aborted: Option<LinearError>,
}

/// Recompute the dual on every new dictionary. Replay even submitted candidates.
pub fn reduce_windows(stages: &[Stage<'_>], stop: bool, work: &mut Budget) -> Sequence {
    let mut completed: Vec<ReductionCertificate> = vec![];
    for (i, s) in stages.iter().enumerate() {
        let mut attempt = || {
            work.charge(1)?;
            if i == 0 && s.from_previous.is_some() {
                return Err(LinearError::InvalidMatrix("unexpected first embedding"));
            }
            if i > 0 {
                let prev = &stages[i - 1];
                let e = s
                    .from_previous
                    .as_ref()
                    .ok_or(LinearError::InvalidMatrix("missing embedding"))?;
                extension(prev.relations, s.relations, &e.rows, &e.relations, work)?;
                extension(prev.targets, s.targets, &e.rows, &e.targets, work)?;
            }
            let cert = if let Some(c) = s.candidate {
                check_reduction(s.relations, s.targets, c, work)?;
                c.clone()
            } else {
                certify_reduction_shared(s.relations, s.targets, work)?
            };
            if i > 0
                && stages[i - 1].targets.columns() == s.targets.columns()
                && cert.residual_dimension() > completed[i - 1].residual_dimension()
            {
                return Err(LinearError::Rejected("residual dimension increased".into()));
            }
            Ok(cert)
        };
        match (attempt)() {
            Ok(c) => {
                let done = stop && c.residual_dimension() == 0;
                completed.push(c);
                if done {
                    break;
                }
            }
            Err(error) => {
                return Sequence {
                    completed,
                    aborted: Some(error),
                }
            }
        }
    }
    Sequence {
        completed,
        aborted: None,
    }
}

/// One column of steps is one group, applied atomically. Higher intermediate
/// levels inside the group are harmless. The target includes its base remainder.
pub fn check_ordered_trace(
    relations: &SparseMatrix,
    target: &[BigRational],
    levels: &[usize],
    steps: &SparseMatrix,
    remainder: &[BigRational],
    work: &mut Budget,
) -> Result<Vec<BigRational>, LinearError> {
    if target.len() != relations.rows()
        || levels.len() != target.len()
        || remainder.len() != target.len()
        || steps.rows() != relations.columns()
    {
        return Err(LinearError::InvalidMatrix("descent shape"));
    }
    let highest = |v: &[BigRational]| {
        v.iter()
            .zip(levels)
            .filter(|(x, _)| !x.is_zero())
            .map(|(_, i)| *i)
            .max()
    };
    let cost = (relations.nonzeros() as u64)
        .saturating_add(target.len() as u64)
        .saturating_add(steps.rows() as u64)
        .saturating_add(1);
    work.charge(cost.saturating_mul((steps.columns() as u64).saturating_add(1)))?;
    let mut current = target.to_vec();
    let mut flat = vec![BigRational::zero(); steps.rows()];
    let by_step = steps.transpose();
    let mut iter = by_step.entries().iter().peekable();
    for k in 0..steps.columns() {
        let before = highest(&current);
        let mut group = vec![BigRational::zero(); steps.rows()];
        while let Some((_, j, v)) = iter.next_if(|(i, _, _)| *i == k) {
            group[*j] = v.clone();
            flat[*j] += v;
        }
        for (x, y) in current.iter_mut().zip(relations.apply(&group)) {
            *x -= y;
        }
        if highest(&current) >= before {
            return Err(LinearError::Rejected(format!(
                "group {k}: leading level did not decrease"
            )));
        }
    }
    if current != remainder
        || relations
            .apply(&flat)
            .iter()
            .zip(remainder)
            .zip(target)
            .any(|((v, r), t)| &(v + r) != t)
    {
        return Err(LinearError::Rejected(
            "final remainder or flattened equality".into(),
        ));
    }
    Ok(flat)
}

#[cfg(test)]
mod tests {
    use super::*;
    use num_traits::One;

    #[test]
    fn one_modular_pass_for_many_targets() {
        let q = BigRational::one();
        let a = SparseMatrix::new(1, 1, vec![(0, 0, q.clone())]).unwrap();
        let t = SparseMatrix::new(1, 32, (0..32).map(|i| (0, i, q.clone())).collect()).unwrap();
        let mut work = Budget::profiled(1_000_000);
        let c = certify_reduction_shared(&a, &t, &mut work).unwrap();
        let counts = work.elimination_stats().unwrap();
        assert_eq!(counts.modular_passes, 1);
        assert_eq!(counts.peak_nonzeros, 33);
        assert_eq!(counts.peak_matrix_bytes, 33 * 8);
        assert_eq!(counts.peak_reconstructed_bits, 1);
        assert_eq!(c.residual_dimension(), 0);
        let mut standard = Budget::new(1_000_000);
        assert_eq!(certify_reduction_shared(&a, &t, &mut standard).unwrap(), c);
        assert_eq!(work.used(), standard.used());
    }

    #[test]
    fn growth_and_cropped_columns() {
        let q = BigRational::one();
        let a = SparseMatrix::new(1, 1, vec![]).unwrap();
        let t = SparseMatrix::new(1, 1, vec![(0, 0, q.clone())]).unwrap();
        let b = SparseMatrix::new(2, 2, vec![(1, 1, q.clone())]).unwrap();
        let u = SparseMatrix::new(2, 1, vec![(1, 0, q.clone())]).unwrap();
        let run = |col, work| {
            reduce_windows(
                &[
                    Stage {
                        relations: &a,
                        targets: &t,
                        from_previous: None,
                        candidate: None,
                    },
                    Stage {
                        relations: &b,
                        targets: &u,
                        from_previous: Some(Embedding {
                            rows: vec![1],
                            relations: vec![col],
                            targets: vec![0],
                        }),
                        candidate: None,
                    },
                ],
                false,
                &mut Budget::new(work),
            )
        };
        let result = run(0, 10000000);
        assert!(result.aborted.is_none());
        assert_eq!(result.completed[0].residual_dimension(), 1);
        assert_eq!(result.completed[1].residual_dimension(), 0);
        assert_eq!(run(1, 10000000).completed.len(), 1);
        assert_eq!(run(0, 0).aborted, Some(LinearError::WorkLimit));
    }

    #[test]
    fn group_checks_after_expansion() {
        let q = BigRational::one();
        let z = BigRational::zero();
        let s = SparseMatrix::new(
            2,
            2,
            vec![(0, 0, q.clone()), (1, 0, q.clone()), (1, 1, -q.clone())],
        )
        .unwrap();
        let together = SparseMatrix::new(2, 1, vec![(0, 0, q.clone()), (1, 0, q.clone())]).unwrap();
        let apart = SparseMatrix::new(2, 2, vec![(0, 0, q.clone()), (1, 1, q.clone())]).unwrap();
        let run = |steps| {
            check_ordered_trace(
                &s,
                &[q.clone(), z.clone()],
                &[0, 1],
                steps,
                &[z.clone(), z.clone()],
                &mut Budget::new(10000),
            )
        };
        assert!(run(&together).is_ok());
        assert!(run(&apart).is_err());
    }
}
