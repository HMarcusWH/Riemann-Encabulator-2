//! Sufficient uniform exactness by integral lifting. The two Smith reductions
//! run on the original integer matrices, not on their rational spans.
use super::*;
use enc_arbitrary::linear::{self, Budget, SmithCertificate as Smith, SparseMatrix};
use num_bigint::BigInt as Z;
use num_rational::BigRational;
use num_traits::{ToPrimitive, Zero};

type Matrix = Vec<Vec<i64>>;

pub(super) struct Pair {
    incoming: Vec<Matrix>,
    outgoing: Vec<Matrix>,
}

fn read(a: &V, n: usize, meter: &mut Meter) -> Res<Vec<Matrix>> {
    need(
        array(a)?.len() == n + 1,
        "one matrix per affine coefficient",
    )?;
    let mut result = Vec::new();
    let mut shape = None;
    for block in array(a)? {
        let rows = array(block)?;
        need((1..=4).contains(&rows.len()), "affine matrix height")?;
        let width = array(&rows[0])?.len();
        need((1..=4).contains(&width), "affine matrix width")?;
        let dimensions = (rows.len(), width);
        need(shape.is_none_or(|d| d == dimensions), "affine dimensions")?;
        shape = Some(dimensions);
        let mut matrix = Vec::new();
        for row in rows {
            let entries = array(row)?;
            need(entries.len() == width, "ragged affine matrix")?;
            meter.charge(width)?;
            matrix.push(
                entries
                    .iter()
                    .map(|x| integer(x, meter))
                    .collect::<Res<_>>()?,
            );
        }
        result.push(matrix);
    }
    Ok(result)
}

fn scaled_entry(d: &[i64], b: &Matrix, col: usize, meter: &mut Meter) -> Res<i64> {
    meter.charge(2 * d.len())?;
    let mut y = 0;
    for (&x, row) in d.iter().zip(b) {
        y = bound(y + bound(x * row[col], meter)?, meter)?;
    }
    Ok(y)
}

fn smith(a: &Matrix, meter: &mut Meter) -> Res<Smith> {
    let n = a[0].len();
    let entries = a
        .iter()
        .enumerate()
        .flat_map(|(i, row)| {
            row.iter()
                .enumerate()
                .filter(|(_, x)| **x != 0)
                .map(move |(j, &x)| (i, j, BigRational::from_integer(x.into())))
        })
        .collect();
    let matrix = SparseMatrix::new(a.len(), n, entries).map_err(|e| e.to_string())?;
    let mut work = Budget::new(meter.remaining() as u64);
    let c = linear::smith_form(&matrix, &mut work).map_err(|_| "budget")?;
    for row in
        c.u.iter()
            .chain(&c.u_inverse)
            .chain(&c.v)
            .chain(&c.v_inverse)
    {
        for x in row {
            bound(x.to_i64().ok_or("budget")?, meter)?;
        }
    }
    for d in &c.invariants {
        bound(d.to_i64().ok_or("budget")?, meter)?;
    }
    linear::check_smith(&matrix, &c, &mut work).map_err(|_| "budget")?;
    meter.charge(work.used() as usize)?;
    Ok(c)
}

fn apply(a: &[Vec<Z>], x: &[Z], meter: &mut Meter) -> Res<Vec<Z>> {
    meter.charge(a.len() * x.len() * 2)?;
    a.iter()
        .map(|row| {
            let mut sum = Z::zero();
            for (c, v) in row.iter().zip(x) {
                let term = c * v;
                bound(term.to_i64().ok_or("budget")?, meter)?;
                sum += term;
                bound(sum.to_i64().ok_or("budget")?, meter)?;
            }
            Ok(sum)
        })
        .collect()
}

fn lift(c: &Smith, target: &[Z], meter: &mut Meter) -> Res<Option<Vec<i64>>> {
    let y = apply(&c.u, target, meter)?;
    let mut x = vec![Z::zero(); c.v.len()];
    for (i, t) in y.iter().enumerate() {
        match c.invariants.get(i) {
            Some(d) if (t % d).is_zero() => x[i] = t / d,
            None if t.is_zero() => (),
            _ => return Ok(None),
        }
    }
    let lift = apply(&c.v, &x, meter)?;
    Ok(Some(
        lift.iter()
            .map(|v| v.to_i64().ok_or("budget"))
            .collect::<Result<Vec<_>, _>>()?,
    ))
}

fn wire(a: &[Vec<Z>]) -> Res<Matrix> {
    a.iter()
        .map(|row| {
            row.iter()
                .map(|x| x.to_i64().ok_or("budget".into()))
                .collect()
        })
        .collect()
}

impl Pair {
    pub(super) fn parse(a: &V, n: usize, meter: &mut Meter) -> Res<Self> {
        need(n <= 4, "at most four affine parameters")?;
        let incoming = read(&a["incoming"], n, meter)?;
        let outgoing = read(&a["outgoing"], n, meter)?;
        need(
            incoming[0].len() == outgoing[0][0].len(),
            "noncomposable maps",
        )?;
        // u_0 = 1. Each u_i*u_j has one coefficient if i=j and two otherwise.
        for i in 0..=n {
            for j in i..=n {
                for (r, row) in outgoing[i].iter().enumerate() {
                    for col in 0..incoming[0][0].len() {
                        let mut t = scaled_entry(row, &incoming[j], col, meter)?;
                        if i != j {
                            t = bound(
                                t + scaled_entry(&outgoing[j][r], &incoming[i], col, meter)?,
                                meter,
                            )?;
                        }
                        need(t == 0, "affine maps do not form a complex")?;
                    }
                }
            }
        }
        Ok(Self { incoming, outgoing })
    }

    /// Every element of ker D(u) is the first block of a vector killed by
    /// K=[D0 D1 ...]. The trailing columns of V span ker K over Z. To obtain
    /// a universal preimage for each projection, solve [B0;B1;...]z=[x;0;...].
    fn inclusion(&self, active: &[usize], fixed: &[&str], meter: &mut Meter) -> Res<Option<V>> {
        let m = self.incoming[0].len();
        let k: Matrix = (0..self.outgoing[0].len())
            .map(|r| {
                active
                    .iter()
                    .flat_map(|&i| self.outgoing[i][r].iter().copied())
                    .collect()
            })
            .collect();
        let b: Matrix = active
            .iter()
            .flat_map(|&i| self.incoming[i].iter().cloned())
            .collect();
        let ker = smith(&k, meter)?;
        let image = smith(&b, meter)?;
        let rank = ker.invariants.len();
        let mut lifts = Vec::new();
        for j in rank..ker.v.len() {
            let mut target = vec![Z::zero(); b.len()];
            for (p, row) in target[..m].iter_mut().zip(&ker.v) {
                *p = row[j].clone();
            }
            let Some(x) = lift(&image, &target, meter)? else {
                return Ok(None);
            };
            lifts.push(x);
        }
        Ok(Some(
            json!({"fixed_zero":fixed,"v":wire(&ker.v)?,"v_inverse":wire(&ker.v_inverse)?,
                  "rank":rank,"lifts":lifts}),
        ))
    }

    pub(super) fn search<'a>(
        &self,
        names: &[&'a str],
        limit: usize,
        trials: &mut usize,
        meter: &mut Meter,
    ) -> Res<Option<(Vec<Clause<'a>>, V)>> {
        let mut masks: Vec<_> = (0usize..(1 << names.len())).collect();
        masks.sort_by_key(|mask| (mask.count_ones(), *mask));
        for mask in masks {
            *trials += 1;
            need(*trials <= limit, "budget")?;
            let mut active = vec![0];
            let mut fixed = Vec::new();
            for (i, &name) in names.iter().enumerate() {
                if mask & (1 << i) == 0 {
                    active.push(i + 1);
                } else {
                    fixed.push(name);
                }
            }
            if let Some(cert) = self.inclusion(&active, &fixed, meter)? {
                return Ok(Some((
                    fixed.into_iter().map(|x| Clause::zero(vec![x])).collect(),
                    cert,
                )));
            }
        }
        Ok(None)
    }
}
