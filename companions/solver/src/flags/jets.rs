//! Weighted Taylor lifts and measurement recovery after a known erasure.
use super::bands::{
    annihilator, check_cuts, check_frame, eye, q, reduce, scalar, Bands, Columns, Frame,
};
use crate::Meter;
use enc_arbitrary::linear::ReductionCertificate;
use enc_core::{jets::normalized_jets_into, wide::Rational128};
use num_rational::BigRational as Q;
use num_traits::{ToPrimitive, Zero};
use serde_json::{json, Value};
type R<T> = Result<T, String>;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Site {
    /// None denotes infinity. Cut order is input order.
    pub at: Option<Q>,
    pub frame: Frame,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JetSource {
    pub dimension: usize,
    pub order: usize,
    pub sites: Vec<Site>,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Lift {
    pub source: JetSource,
    pub bands: Bands,
}
fn validate(src: &JetSource, m: &mut Meter) -> R<usize> {
    let n = src.dimension;
    if !(1..=12).contains(&n)
        || !(1..=12 / n).contains(&src.order)
        || !(1..=12).contains(&src.sites.len())
    {
        return Err("invalid jet shape".into());
    }
    for site in &src.sites {
        if let Some(t) = &site.at {
            scalar(t, 96, m)?;
        }
        check_frame(n, &site.frame, m)?;
        if site
            .frame
            .levels
            .iter()
            .any(|a| a + src.order as i32 - 1 > 16)
        {
            return Err("jet grade exceeds the finite range".into());
        }
    }
    let size = n * src.order;
    m.charge(1 + src.sites.len() * size * size * (1 + src.order))?;
    Ok(size)
}
fn cuts(src: &JetSource) -> Vec<Q> {
    (1..=src.sites.len() + 1).map(|i| q(i as i32)).collect()
}
/// Expand (X-t)^j by recurrence. Components vary fastest in coefficient order.
pub fn lift(src: &JetSource, m: &mut Meter) -> R<Lift> {
    let size = validate(src, m)?;
    let mut states = Vec::new();
    for site in &src.sites {
        let mut basis = Vec::new();
        let mut levels = Vec::new();
        let mut p = vec![q(0); src.order];
        p[0] = q(1);
        for j in 0..src.order {
            if let Some(t) = &site.at {
                if j > 0 {
                    for k in (1..=j).rev() {
                        p[k] = &p[k - 1] - t * &p[k];
                    }
                    p[0] *= -t;
                }
            } else {
                p.fill(q(0));
                p[src.order - 1 - j] = q(1);
            }
            for (u, &a) in site.frame.basis.iter().zip(&site.frame.levels) {
                let col: Vec<Q> = p
                    .iter()
                    .flat_map(|x| u.iter().map(move |y| x * y))
                    .collect();
                for val in &col {
                    scalar(val, 96, m)?;
                }
                basis.push(col);
                levels.push(a + j as i32);
            }
        }
        states.push(Frame { basis, levels });
    }
    let out = Lift {
        source: src.clone(),
        bands: Bands {
            n: size,
            cuts: cuts(src),
            states,
        },
    };
    verify(src, &out, m)?;
    Ok(out)
}
fn wide(v: &Q) -> Option<Rational128> {
    Rational128::new(v.numer().to_i128()?, v.denom().to_i128()?).ok()
}
fn taylor(mut coefficients: Vec<Q>, site: &Site, m: &mut Meter) -> R<Vec<Q>> {
    let Some(point) = &site.at else {
        coefficients.reverse();
        return Ok(coefficients);
    };
    let small: Option<Vec<_>> = coefficients.iter().map(wide).collect();
    if let (Some(pt), Some(poly)) = (wide(point), small) {
        let mut values = vec![Rational128::ZERO; poly.len()];
        if normalized_jets_into(&poly, pt, &mut values).is_ok() {
            let exact: Vec<_> = values
                .iter()
                .map(|x| Q::new(x.numerator().into(), x.denominator().into()))
                .collect();
            for x in &exact {
                scalar(x, 4096, m)?;
            }
            return Ok(exact);
        }
    }
    // A wide intermediate can overflow even when the answer fits. Replay by
    // repeated synthetic division, charging the failed checked-width attempt.
    let mut out = Vec::new();
    while !coefficients.is_empty() {
        for k in (1..coefficients.len()).rev() {
            let change = &coefficients[k] * point;
            coefficients[k - 1] += change;
            scalar(&coefficients[k - 1], 4096, m)?;
        }
        out.push(coefficients.remove(0));
    }
    Ok(out)
}

/// Bind the raw source separately. Two distinct order-one nodes can have
/// identical lifted matrices.
pub fn verify(src: &JetSource, lifted: &Lift, m: &mut Meter) -> R<()> {
    let size = validate(src, m)?;
    let n = src.dimension;
    let bands = &lifted.bands;
    if bands.n != size
        || bands.cuts.len() != src.sites.len() + 1
        || bands.states.len() != src.sites.len()
    {
        return Err("wrong jet dimensions".into());
    }
    // Rational equality identifies unreduced representatives and requires
    // valid denominators. Check the received source and cuts before comparing.
    validate(&lifted.source, m)?;
    check_cuts(&bands.cuts, m)?;
    if &lifted.source != src || bands.cuts != cuts(src) {
        return Err("wrong jet source or cuts".into());
    }
    for (s, f) in src.sites.iter().zip(&bands.states) {
        check_frame(size, f, m)?;
        for (index, col) in f.basis.iter().enumerate() {
            let (j, k) = (index / n, index % n);
            if f.levels[index] != s.frame.levels[k] + j as i32 {
                return Err("jet grade".into());
            }
            for h in 0..n {
                let poly = col.iter().skip(h).step_by(n).cloned().collect();
                let mut expected = vec![q(0); src.order];
                expected[j] = s.frame.basis[k][h].clone();
                if taylor(poly, s, m)? != expected {
                    return Err("Taylor basis mismatch".into());
                }
            }
        }
    }
    Ok(())
}

pub struct LossPanel {
    pub lost: usize,
    /// Coefficients and separating rows checked against retained measurements.
    pub reduction: ReductionCertificate,
    /// Split original targets into batches of at most 64. Empty source panels
    /// are checked by reduction alone because relation.batch needs a variable.
    pub goals: Vec<Value>,
}
pub struct Recovery {
    pub measurements: Columns,
    pub panels: Vec<LossPanel>,
    /// Intersection of the retained row spaces across all admissible losses.
    pub common: Columns,
}
fn batch(a: &[Vec<Q>], t: &[Vec<Q>]) -> Value {
    let terms = |v: &Vec<Q>| {
        v.iter()
            .enumerate()
            .filter(|(_, x)| !x.is_zero())
            .map(|(i, x)| json!([format!("r{i}"), x.to_string()]))
            .collect::<Vec<_>>()
    };
    json!({"format":"encabulator/solver-goal-v1","kind":"relation.batch","method":"shared_reduction",
        "ring":"Q","variables":(0..a.len()).map(|i|format!("m{i}")).collect::<Vec<_>>(),
        "blocks":[{"id":"jet","columns":a.iter().map(terms).collect::<Vec<_>>(),
          "targets":t.iter().map(terms).collect::<Vec<_>>()}]})
}

/// Take every dual coordinate below the cutoff. The complement of a
/// retained span is its annihilator. Summing those annihilators and
/// dualizing again yields the common recoverable subspace.
pub fn erasure_recovery(src: &JetSource, lifted: &Lift, level: i32, m: &mut Meter) -> R<Recovery> {
    verify(src, lifted, m)?;
    if !(0..=17).contains(&level) {
        return Err("invalid jet cutoff".into());
    }
    let n = lifted.bands.n;
    let mut measurements = Vec::new();
    let unit = eye(n);
    for f in &lifted.bands.states {
        let inv = reduce(n, &f.basis, &unit, m)?;
        if !inv.selected.is_empty() {
            return Err("singular lift".into());
        }
        for (u, &k) in unit.iter().zip(&f.levels) {
            if k < level {
                measurements.push(inv.coefficients.apply_left(u));
            }
        }
    }
    let mut panels = Vec::new();
    let mut blind = Vec::new();
    for lost in 0..measurements.len() {
        m.charge(1 + n * measurements.len())?;
        let mut a = measurements.clone();
        a.remove(lost);
        let reduction = reduce(n, &a, &measurements, m)?;
        blind.extend(annihilator(n, &a, m)?);
        let mut goals = Vec::new();
        if !a.is_empty() {
            for targets in measurements.chunks(64) {
                let v = batch(&a, targets);
                m.charge(serde_json::to_vec(&v).map_err(|e| e.to_string())?.len())?;
                goals.push(v);
            }
        }
        panels.push(LossPanel {
            lost,
            reduction,
            goals,
        });
    }
    let common = if panels.is_empty() {
        Vec::new()
    } else {
        annihilator(n, &blind, m)?
    };
    Ok(Recovery {
        measurements,
        panels,
        common,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Checker, Request, Solver};
    fn meter() -> Meter {
        Meter::new(10_000_000, 4096)
    }
    fn sample(cross: bool) -> JetSource {
        let first = Frame {
            basis: eye(2),
            levels: vec![2, 0],
        };
        let mut second = first.clone();
        if cross {
            second.levels.reverse();
        }
        JetSource {
            dimension: 2,
            order: 3,
            sites: vec![
                Site {
                    at: Some(q(0)),
                    frame: first,
                },
                Site {
                    at: Some(q(1)),
                    frame: second,
                },
            ],
        }
    }

    #[test]
    fn retained_rank_does_not_determine_common_recovery() {
        for crossed in [false, true] {
            let src = sample(crossed);
            let mut m = meter();
            let l = lift(&src, &mut m).unwrap();
            let r = erasure_recovery(&src, &l, 2, &mut m).unwrap();
            assert_eq!(r.common.len(), if crossed { 0 } else { 3 });
            assert_eq!(r.panels.len(), 4);
            for panel in r.panels {
                assert_eq!(panel.reduction.selected.len(), usize::from(crossed));
                assert_eq!(panel.goals.len(), 1);
                let members: Vec<_> = (0..4).map(|i| !crossed || i != panel.lost).collect();
                let req=Request::parse(json!({"goal":panel.goals[0],"mode":"direct",
                   "objective":{"scope":"finite_dictionary","allowed_assumptions":[],
                   "conclusion":{"type":"relation_batch","members":members}},
                   "limits":{"construct_work":1000000,"replay_work":100000,"max_bits":4096,"max_attempts":1}})).unwrap();
                let ans = Solver::solve_checked(&req).unwrap();
                Checker::check(&req, &ans).unwrap();
                assert_eq!(ans["objective_met"], true);
            }
        }
    }
    #[test]
    fn malformed_receipt_rationals_are_rejected_before_comparison() {
        let src = sample(false);
        let receipt = lift(&src, &mut meter()).unwrap();
        for (num, den) in [(0, 2), (3, 0)] {
            let mut bad = receipt.clone();
            bad.source.sites[0].at = Some(Q::new_raw(num.into(), den.into()));
            assert!(verify(&src, &bad, &mut meter()).is_err());
        }
        for (num, den) in [(2, 2), (-1, -1), (3, 0)] {
            let mut bad = receipt.clone();
            bad.bands.cuts[0] = Q::new_raw(num.into(), den.into());
            assert!(verify(&src, &bad, &mut meter()).is_err());
            let mut bad = receipt.clone();
            bad.source.sites[0].frame.basis[0][0] = Q::new_raw(num.into(), den.into());
            assert!(verify(&src, &bad, &mut meter()).is_err());
        }
        let mut bad = receipt.clone();
        bad.bands.cuts.pop();
        assert!(verify(&src, &bad, &mut meter()).is_err());
    }

    #[test]
    fn split_goals_keep_the_last_target_and_its_obstruction() {
        // Ten sites measure the first six coordinates. Only the last site
        // measures the seventh coordinate, at target index 64.
        let src = JetSource {
            dimension: 7,
            order: 1,
            sites: (0..11)
                .map(|i| Site {
                    at: Some(q(i)),
                    frame: Frame {
                        basis: eye(7),
                        levels: if i == 10 {
                            vec![0, 0, 0, 0, 1, 1, 0]
                        } else {
                            vec![0, 0, 0, 0, 0, 0, 1]
                        },
                    },
                })
                .collect(),
        };
        let lifted = lift(&src, &mut meter()).unwrap();
        let r = erasure_recovery(&src, &lifted, 1, &mut Meter::new(100_000_000, 4096)).unwrap();
        assert_eq!(r.common.len(), 6);
        assert_eq!(r.panels.len(), 65);
        let last = &r.panels[64];
        assert_eq!(last.lost, 64);
        assert_eq!(last.reduction.selected, vec![64]);
        assert_eq!(last.goals.len(), 2);
        for (goal, members) in last.goals.iter().zip([vec![true; 64], vec![false]]) {
            let req = Request::parse(json!({
                "goal":goal,"mode":"direct",
                "objective":{"scope":"finite_dictionary","allowed_assumptions":[],
                    "conclusion":{"type":"relation_batch","members":members}},
                "limits":{"construct_work":10000000,"replay_work":10000000,"max_bits":4096,"max_attempts":1}
            })).unwrap();
            let ans = Solver::solve_checked(&req).unwrap();
            Checker::check(&req, &ans).unwrap();
            assert_eq!(ans["objective_met"], true);
        }
    }

    #[test]
    fn jet_source_and_coordinate_controls() {
        let mut src = sample(false);
        src.sites[0].at = None;
        src.sites[1].at = Some(q(-3) / q(2));
        let mut receipt = lift(&src, &mut meter()).unwrap();
        receipt.bands.states[1].basis[0][0] = q(3);
        assert!(verify(&src, &receipt, &mut meter()).is_err());
        src.order = 1;
        let old = lift(&src, &mut meter()).unwrap();
        src.sites[0].at = Some(q(0));
        assert_eq!(old.bands, lift(&src, &mut meter()).unwrap().bands);
        assert!(verify(&src, &old, &mut meter()).is_err());
        assert!(lift(&src, &mut Meter::new(1, 96)).is_err());
        src.sites[1].frame.levels[1] = 17;
        assert!(lift(&src, &mut meter()).is_err());
    }
}
