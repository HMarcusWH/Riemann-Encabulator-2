//! Free intermediate flags with prescribed essential legs. Quotienting
//! by simultaneous relabeling is valid only for this unconstrained problem.
use super::bands::{check_cuts, eye, profile, Bands, Frame};
use crate::Meter;
use num_rational::BigRational as Q;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Legs {
    pub n: usize,
    pub cuts: Vec<Q>,
    /// One sorted list of signed shifts per cut, with multiplicity.
    pub types: Vec<Vec<i32>>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Realization {
    Witness(Bands),
    /// Diagnostic sizes after zero through m legs. Verification reconstructs
    /// every labeled state from scratch before accepting impossibility.
    Impossible {
        frontier_sizes: Vec<usize>,
    },
}

fn validate(g: &Legs, b: &mut Meter) -> Result<(), String> {
    b.charge(1)?;
    if !(1..=4).contains(&g.n) || g.cuts.len() > 8 || g.cuts.len() != g.types.len() {
        return Err("invalid: inverse problem dimensions".into());
    }
    check_cuts(&g.cuts, b)?;
    for shifts in &g.types {
        if shifts.len() != g.n
            || shifts.iter().all(|&x| x == 0)
            || shifts.iter().any(|x| !(-2..=2).contains(x))
            || shifts.windows(2).any(|p| p[0] > p[1])
        {
            return Err("invalid: sorted nonzero type required".into());
        }
    }
    Ok(())
}

// The input is sorted, so lexicographic successors visit every distinct
// assignment exactly once, including types with repeated entries.
fn advance(v: &mut [i32]) -> bool {
    let Some(i) = v.windows(2).rposition(|w| w[0] < w[1]) else {
        return false;
    };
    let j = v.iter().rposition(|&x| x > v[i]).expect("increasing pair");
    v.swap(i, j);
    v[i + 1..].reverse();
    true
}

pub fn realize_legs(g: &Legs, b: &mut Meter) -> Result<Realization, String> {
    validate(g, b)?;
    let zero = vec![0; g.n];
    // Key by orbit. The value retains the entire path in fixed labels.
    let mut states = BTreeMap::from([(zero.clone(), vec![zero.clone()])]);
    let mut sizes = vec![1];
    for shifts in &g.types {
        let mut next = BTreeMap::new();
        for path in states.values() {
            let from = path.last().expect("initial state");
            let mut permutation = shifts.clone();
            loop {
                b.charge(1 + g.n * (path.len() + 4))?;
                let grades: Vec<i32> = from.iter().zip(&permutation).map(|(x, d)| x + d).collect();
                if grades.iter().all(|&j| j >= 0) {
                    let mut key = grades.clone();
                    key.sort_unstable();
                    next.entry(key).or_insert_with(|| {
                        let mut witness = path.clone();
                        witness.push(grades);
                        witness
                    });
                }
                if !advance(&mut permutation) {
                    break;
                }
            }
        }
        sizes.push(next.len());
        states = next;
    }
    let result = if let Some(path) = states.remove(&zero) {
        b.charge(1 + path.len() * g.n * g.n)?;
        let states = path
            .into_iter()
            .skip(1)
            .take(g.cuts.len().saturating_sub(1))
            .map(|levels| Frame {
                levels,
                basis: eye(g.n),
            })
            .collect();
        Realization::Witness(Bands {
            n: g.n,
            cuts: g.cuts.clone(),
            states,
        })
    } else {
        Realization::Impossible {
            frontier_sizes: sizes,
        }
    };
    verify_realization(g, &result, b)?;
    Ok(result)
}

// Independent enumeration by words in the type's alphabet. Filtering on
// the sorted word enforces the full specified multiset of shifts.
fn assignments(shifts: &[i32], b: &mut Meter) -> Result<BTreeSet<Vec<i32>>, String> {
    let n = shifts.len();
    let mut result = BTreeSet::new();
    for mut code in 0..n.pow(n as u32) {
        b.charge(1 + 3 * n)?;
        let word: Vec<_> = (0..n)
            .map(|_| {
                let value = shifts[code % n];
                code /= n;
                value
            })
            .collect();
        let mut key = word.clone();
        key.sort_unstable();
        if key == shifts {
            result.insert(word);
        }
    }
    Ok(result)
}

pub fn verify_realization(g: &Legs, answer: &Realization, b: &mut Meter) -> Result<(), String> {
    validate(g, b)?;
    match answer {
        Realization::Witness(bands) => {
            let p = profile(bands, b)?;
            if p.bands.n != g.n
                || p.bands.cuts != g.cuts
                || !p.legs.iter().map(|e| &e.shifts).eq(&g.types)
            {
                return Err("rejected: witness has different legs".into());
            }
        }
        Realization::Impossible { frontier_sizes } => {
            if frontier_sizes.len() != 1 + g.cuts.len() || frontier_sizes[0] != 1 {
                return Err("rejected: initial frontier".into());
            }
            let zero = vec![0; g.n];
            let mut labeled = BTreeSet::from([zero.clone()]);
            for (step, shifts) in g.types.iter().enumerate() {
                let deltas = assignments(shifts, b)?;
                let mut next = BTreeSet::new();
                let mut keys = BTreeSet::new();
                for state in &labeled {
                    for d in &deltas {
                        b.charge(1 + g.n * 5)?;
                        let mut v = state.clone();
                        for (x, delta) in v.iter_mut().zip(d) {
                            *x += delta;
                        }
                        if v.iter().any(|&x| x < 0) {
                            continue;
                        }
                        next.insert(v.clone());
                        v.sort_unstable();
                        keys.insert(v);
                    }
                }
                if keys.len() != frontier_sizes[step + 1] {
                    return Err("rejected: changed frontier".into());
                }
                labeled = next;
            }
            if labeled.contains(&zero) {
                return Err("rejected: zero is reachable".into());
            }
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::super::bands::q;
    use super::*;

    #[test]
    fn replay_labeled_search_and_respect_budget() {
        let b = &mut Meter::new(1_000_000, 256);
        let mut g = Legs {
            n: 2,
            cuts: vec![q(1), q(2), q(3)],
            types: vec![vec![0, 2], vec![-1, 1], vec![-2, 0]],
        };
        let answer = realize_legs(&g, b).unwrap();
        assert_eq!(
            answer,
            Realization::Impossible {
                frontier_sizes: vec![1, 1, 1, 0]
            }
        );
        assert!(verify_realization(
            &g,
            &Realization::Impossible {
                frontier_sizes: vec![1, 2, 1, 0]
            },
            b
        )
        .is_err());
        assert_eq!(
            realize_legs(&g, &mut Meter::new(20, 256)).unwrap_err(),
            "budget"
        );
        g.types[2] = vec![-1, -1];
        assert!(matches!(
            realize_legs(&g, b).unwrap(),
            Realization::Witness(_)
        ));
        assert!(verify_realization(
            &g,
            &Realization::Impossible {
                frontier_sizes: vec![1, 1, 1, 1]
            },
            b
        )
        .is_err());
        g.types[1].reverse();
        assert!(realize_legs(&g, b).is_err());
        let empty = Legs {
            n: 1,
            cuts: vec![],
            types: vec![],
        };
        assert!(matches!(
            realize_legs(&empty, b).unwrap(),
            Realization::Witness(_)
        ));
    }

    #[test]
    fn all_rank_two_triples() {
        let choices: Vec<_> = (-2..=2)
            .flat_map(|i| (i..=2).map(move |j| vec![i, j]))
            .filter(|v| v != &[0, 0])
            .collect();
        let mut counts = [0usize; 5];
        let b = &mut Meter::new(50_000_000, 256);
        for x in &choices {
            for y in &choices {
                for z in &choices {
                    let g = Legs {
                        n: 2,
                        cuts: vec![q(1), q(2), q(3)],
                        types: vec![x.clone(), y.clone(), z.clone()],
                    };
                    counts[0] += 1;
                    if g.types.iter().flatten().sum::<i32>() == 0 {
                        counts[1] += 1;
                        if x.iter().sum::<i32>() >= 0 && z.iter().sum::<i32>() <= 0 {
                            counts[2] += 1;
                            if x[0] >= 0 && z[1] <= 0 {
                                counts[3] += 1;
                            }
                        }
                    }
                    if matches!(realize_legs(&g, b).unwrap(), Realization::Witness(_)) {
                        counts[4] += 1;
                    }
                }
            }
        }
        assert_eq!(counts, [2744, 272, 116, 48, 29]);
    }
}
