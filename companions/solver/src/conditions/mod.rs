//! Sufficient and exact conditions on explicitly presented integral families.
//! The law fixes the index, support and target. A formula is a conjunction of
//! polynomial equalities or unit tests. Empty conjunction = true, null = open.
//! Search only produces example assignments. The derivations use all indices.
use crate::{array, exact, Meter, Res};
use serde_json::{json, Value as V};
use std::collections::{BTreeMap, BTreeSet};

mod affine;
mod poly;
#[cfg(test)]
mod tests;

use poly::{Clause, Poly};

fn need(condition: bool, msg: &str) -> Res<()> {
    condition.then_some(()).ok_or_else(|| msg.to_owned())
}

fn bound(v: i64, meter: &Meter) -> Res<i64> {
    need(
        v.unsigned_abs() < (1u64 << meter.max_bits.min(63)),
        "budget",
    )?;
    Ok(v)
}

fn integer(v: &V, meter: &Meter) -> Res<i64> {
    let n = v
        .as_i64()
        .filter(|x| x.unsigned_abs() <= 1_000_000)
        .ok_or("integer coefficient")?;
    bound(n, meter)
}

fn index(v: &V, n: usize) -> Res<usize> {
    v.as_u64()
        .filter(|x| *x < n as u64)
        .map(|x| x as usize)
        .ok_or("state out of range".into())
}

fn increasing(xs: &[V], n: usize) -> Res<Vec<usize>> {
    need(xs.len() <= 64, "too many entries")?;
    let entries = xs.iter().map(|x| index(x, n)).collect::<Res<Vec<_>>>()?;
    need(
        entries.windows(2).all(|p| p[0] < p[1]),
        "expected increasing entries",
    )?;
    Ok(entries)
}

fn label(x: &V) -> Res<&str> {
    x.as_str()
        .filter(|s| {
            s.len() <= 32
                && *s != "n"
                && s.starts_with(|c: char| c.is_ascii_lowercase())
                && s.bytes()
                    .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_')
        })
        .ok_or("invalid parameter name".into())
}

#[derive(Clone, Copy)]
enum Weight<'a> {
    Constant(i64),
    Variable(&'a str),
}

enum Law<'a> {
    Shift {
        successor: Vec<usize>,
        weights: Vec<Weight<'a>>,
        torsion: bool,
    },
    Polynomial {
        head: usize,
        tails: Vec<Vec<Vec<Poly<'a>>>>,
    },
    Shear {
        start: Option<usize>,
    },
    Affine(affine::Pair),
    Crossing(Vec<Vec<usize>>, bool),
}

struct Family<'a> {
    variables: Vec<&'a str>,
    sum: bool,
    law: Law<'a>,
}

fn parse<'a>(s: &'a V, meter: &mut Meter) -> Res<Family<'a>> {
    meter.charge(1)?;
    exact(
        s,
        &[
            "kind",
            "ring",
            "index",
            "grading",
            "assembly",
            "filtration",
            "target",
            "variables",
            "law",
        ],
    )?;
    let sum = s["assembly"] == "sum";
    need(
        s["kind"] == "parametric"
            && s["index"] == "N"
            && s["grading"] == "cochain"
            && s["ring"] == "Z"
            && (sum || s["assembly"] == "product")
            && s["filtration"] == "tail",
        "unsupported parameter family",
    )?;
    let vars = array(&s["variables"])?;
    need(vars.len() <= 8, "too many variables")?;
    let variables = vars.iter().map(label).collect::<Res<Vec<_>>>()?;
    let names: BTreeSet<_> = variables.iter().copied().collect();
    need(names.len() == variables.len(), "duplicate variable")?;
    let mut used = BTreeSet::new();
    let a = &s["law"];
    let (law, target) = match a["type"].as_str() {
        Some("shift") => {
            exact(a, &["type", "successor", "weights", "q", "d", "block"])?;
            let succ = array(&a["successor"])?;
            let n = succ.len();
            need((1..=32).contains(&n), "expected 1 to 32 states")?;
            let successor = succ.iter().map(|x| index(x, n)).collect::<Res<_>>()?;
            meter.charge(4 * n)?;
            for k in ["q", "d"] {
                let v = array(&a[k])?;
                need(v.len() == n, "level law extent")?;
                for e in v {
                    need(integer(e, meter)? > 0, "level map must raise strictly")?;
                }
            }
            let w = array(&a["weights"])?;
            need(w.len() == n, "weight extent")?;
            let mut weights = Vec::new();
            for x in w {
                weights.push(if x.is_string() {
                    let name = label(x)?;
                    used.insert(name);
                    Weight::Variable(name)
                } else {
                    Weight::Constant(integer(x, meter)?)
                });
            }
            let torsion = a["block"] == "torsion";
            need(
                torsion || a["block"] == "pivot",
                "unsupported block differential",
            )?;
            (
                Law::Shift {
                    successor,
                    weights,
                    torsion,
                },
                "ordinary_cohomology",
            )
        }
        Some("polynomial") => {
            exact(a, &["type", "head", "tails"])?;
            let (head, tails) = poly::parse_family(a, &mut used, meter)?;
            (Law::Polynomial { head, tails }, "ordinary_cohomology")
        }
        Some("shear") => {
            exact(a, &["type", "zeros", "shear"])?;
            poly::parse(&a["shear"], &mut used, meter)?;
            let z = &a["zeros"];
            let start = match z["kind"].as_str() {
                Some("squares") => {
                    exact(z, &["kind"])?;
                    None
                }
                Some("finite") => {
                    exact(z, &["kind", "levels"])?;
                    let levels = increasing(array(&z["levels"])?, 1_000_001)?;
                    meter.charge(levels.len())?;
                    Some(levels.last().map_or(0, |x| x + 1))
                }
                _ => return Err("unsupported zero law".into()),
            };
            (Law::Shear { start }, "ML")
        }
        Some("affine") => {
            exact(a, &["type", "incoming", "outgoing"])?;
            used.extend(names.iter().copied());
            (
                Law::Affine(affine::Pair::parse(a, variables.len(), meter)?),
                "exactness",
            )
        }
        Some("differential") => {
            exact(a, &["type", "matrix", "degrees"])?;
            let degrees = array(&a["degrees"])?
                .iter()
                .map(|z| integer(z, meter))
                .collect::<Res<Vec<_>>>()?;
            let n = degrees.len();
            need((1..=12).contains(&n), "differential rank")?;
            meter.charge(n * n * (n + 2))?;
            let d = array(&a["matrix"])?
                .iter()
                .map(|r| {
                    array(r)?
                        .iter()
                        .map(|z| integer(z, meter))
                        .collect::<Res<Vec<_>>>()
                })
                .collect::<Res<Vec<_>>>()?;
            need(
                d.len() == n && d.iter().all(|r| r.len() == n),
                "differential shape",
            )?;
            let mut edges = vec![vec![]; n];
            for i in 0..n {
                for j in 0..n {
                    if d[i][j] != 0 {
                        need(degrees[i] == degrees[j] + 1, "differential degree")?;
                        edges[j].push(i);
                    }
                    let mut sum = 0;
                    for k in 0..n {
                        sum = bound(sum + bound(d[i][k] * d[k][j], meter)?, meter)?;
                    }
                    need(sum == 0, "differential square")?;
                }
            }
            (Law::Crossing(edges, true), "chain_bound")
        }
        Some("crossing") => {
            exact(a, &["type", "successors"])?;
            let graph = array(&a["successors"])?;
            need(
                (1..=64).contains(&graph.len()),
                "expected 1 to 64 crossing states",
            )?;
            let mut edges = Vec::new();
            for row in graph {
                let successors = increasing(array(row)?, graph.len())?;
                meter.charge(1 + successors.len())?;
                edges.push(successors);
            }
            (Law::Crossing(edges, false), "chain_bound")
        }
        _ => return Err("unsupported condition law".into()),
    };
    need(used == names, "unbound or unused variables")?;
    need(
        s["target"] == target && (!sum || target == "ordinary_cohomology"),
        "wrong family target or support",
    )?;
    Ok(Family {
        variables,
        sum,
        law,
    })
}

pub fn validate(s: &V) -> Res<()> {
    parse(s, &mut Meter::new(1_000_000, 63)).map(|_| ())
}

/// The direct sum admits the inverse precisely when each cycle loses an edge.
/// On a product strict increase makes every output coordinate a finite sum.
/// A torsion block additionally leaves a repeated 2I summand regardless of A.
fn shift<'a>(
    successor: &[usize],
    weights: &[Weight<'a>],
    torsion: bool,
    sum: bool,
    meter: &mut Meter,
) -> Res<(Vec<Clause<'a>>, V)> {
    let mut visited = vec![false; successor.len()];
    let mut cycles = Vec::new();
    for start in 0..successor.len() {
        let mut path = Vec::new();
        let mut current = start;
        while !visited[current] {
            visited[current] = true;
            path.push(current);
            current = successor[current];
        }
        if let Some(i) = path.iter().position(|&x| x == current) {
            let mut cycle = path.split_off(i);
            let least = cycle
                .iter()
                .enumerate()
                .min_by_key(|(_, x)| **x)
                .ok_or("empty cycle")?
                .0;
            cycle.rotate_left(least);
            cycles.push(cycle);
        }
    }
    meter.charge(successor.len())?;
    cycles.sort();
    let mut clauses = Vec::new();
    if sum {
        for cycle in &cycles {
            if cycle
                .iter()
                .any(|&i| matches!(weights[i], Weight::Constant(0)))
            {
                continue;
            }
            let names = cycle
                .iter()
                .filter_map(|&i| match weights[i] {
                    Weight::Constant(_) => None,
                    Weight::Variable(n) => Some(n),
                })
                .collect::<BTreeSet<_>>();
            clauses.push(Clause::zero(names.into_iter().collect()));
        }
    }
    let cert = json!({"cycles":cycles,"pivot_formula":poly::wire(&clauses),
                    "residual":if torsion {Some(2)} else {None}});
    if torsion && sum {
        clauses = vec![Clause::zero(vec![])];
    }
    Ok((clauses, cert))
}

fn open(obligations: &[&str]) -> V {
    json!({"formula":null,"satisfying":null,"refuting":null,"equivalence":false,
          "certificate":{},"obligations":obligations})
}

/// Longest path on the finite transition relation. The rank only controls
/// the supplied graph. Coverage of actual differentials is a separate premise.
fn crossing(graph: &[Vec<usize>], covered: bool, meter: &mut Meter) -> Res<V> {
    let mut potential = vec![None; graph.len()];
    let mut remaining = graph.len();
    while remaining > 0 {
        let old = remaining;
        for (i, next) in graph.iter().enumerate() {
            if potential[i].is_some() {
                continue;
            }
            meter.charge(next.len() + 1)?;
            if next.iter().all(|&j| potential[j].is_some()) {
                potential[i] = Some(
                    next.iter()
                        .filter_map(|&j| potential[j])
                        .map(|h: usize| h + 1)
                        .max()
                        .unwrap_or(0),
                );
                remaining -= 1;
            }
        }
        if remaining == old {
            return Ok(open(&["strict_potential", "differential_coverage"]));
        }
    }
    let b = potential
        .iter()
        .flatten()
        .copied()
        .max()
        .ok_or("empty crossing graph")?;
    bound((b + 2) as i64, meter)?;
    Ok(
        json!({"formula":[],"satisfying":{},"refuting":null,"equivalence":false,
        "certificate":{"potential":potential,"bound":b,"excluded_length":b+2},
        "obligations":if covered{vec![]}else{vec!["differential_coverage"]}}),
    )
}

pub fn derive(s: &V, work: usize, bits: usize, attempts: usize) -> Res<V> {
    measured(s, work, bits, attempts).map(|(value, _, _)| value)
}

pub fn measured(s: &V, work: usize, bits: usize, attempts: usize) -> Res<(V, usize, usize)> {
    need(bits > 0 && attempts > 0, "budget")?;
    let limit = work.min(2_000_000);
    let mut meter = Meter::new(limit, bits.min(63));
    let mut trials = 0;
    let value = solve(s, &mut meter, attempts.min(256), &mut trials)?;
    Ok((value, limit - meter.remaining(), trials.max(1)))
}

fn solve(s: &V, meter: &mut Meter, attempts: usize, trials: &mut usize) -> Res<V> {
    let Family {
        variables,
        sum,
        law,
    } = parse(s, meter)?;
    let exact = !matches!(law, Law::Affine(_));
    let (formula, certificate) = match law {
        Law::Shift {
            successor,
            weights,
            torsion,
        } => shift(&successor, &weights, torsion, sum, meter)?,
        Law::Polynomial { head, tails } => poly::conditions(head, tails, sum, meter)?,
        Law::Shear { start: None } => {
            (vec![], json!({"image":[[1,0]],"cutoff":"ceil_sqrt(n)^2+1"}))
        }
        Law::Shear { start: Some(start) } => {
            bound(start as i64, meter)?;
            (
                vec![Clause::zero(vec![])],
                json!({"start":start,"rhs":[1,0],"modulus_base":4}),
            )
        }
        Law::Affine(pair) => match pair.search(&variables, attempts, trials, meter)? {
            Some(answer) => answer,
            None => return Ok(open(&["integral_inclusion"])),
        },
        Law::Crossing(graph, covered) => return crossing(&graph, covered, meter),
    };
    let (satisfying, refuting) =
        poly::examples(&formula, &variables, exact, attempts, trials, meter)?;
    Ok(
        json!({"formula":poly::wire(&formula),"satisfying":satisfying,"refuting":refuting,
              "equivalence":exact,"certificate":certificate,"obligations":[]}),
    )
}
