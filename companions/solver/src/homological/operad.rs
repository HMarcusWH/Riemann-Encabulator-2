//! Normalized Barratt–Eccles operations in the positive arities 1, 2, 3.
//! A permutation lists inputs in product order. Relabelling the whole tuple
//! reduces its first entry to the identity, an exact free orbit transversal.
use super::*;
use std::collections::BTreeMap;
type Perm = Vec<usize>;
type Tuple = Vec<Perm>;
fn perms(a: usize) -> Vec<Perm> {
    match a {
        2 => vec![vec![0, 1], vec![1, 0]],
        _ => vec![
            vec![0, 1, 2],
            vec![0, 2, 1],
            vec![1, 0, 2],
            vec![1, 2, 0],
            vec![2, 0, 1],
            vec![2, 1, 0],
        ],
    }
}
fn tuples(a: usize, d: usize) -> Vec<Tuple> {
    let p = perms(a);
    let mut layer = p.iter().map(|x| vec![x.clone()]).collect::<Vec<_>>();
    let mut all = layer.clone();
    for _ in 0..d {
        let mut next = vec![];
        for t in layer {
            for x in &p {
                if Some(x) != t.last() {
                    let mut y = t.clone();
                    y.push(x.clone());
                    next.push(y)
                }
            }
        }
        all.extend_from_slice(&next);
        layer = next;
    }
    all
}
fn number(input: &[usize], n: usize) -> usize {
    input.iter().fold(0, |t, x| t * n + x)
}
fn word(mut i: usize, a: usize, n: usize) -> Vec<usize> {
    let mut v = vec![0; a];
    for r in v.iter_mut().rev() {
        *r = i % n;
        i /= n;
    }
    v
}
struct Action {
    c: Complex,
    weights: Vec<i32>,
    table: BTreeMap<Tuple, Mat>,
    binary: bool,
}
impl Action {
    fn value(&self, t: &[Perm], indices: &[usize]) -> R<Col> {
        let n = self.c.n();
        let p = &t[0];
        if t.windows(2).any(|s| s[0] == s[1]) {
            return Ok(vec![Q::zero(); n]);
        }
        let mut inv = vec![0; p.len()];
        for (i, &j) in p.iter().enumerate() {
            inv[j] = i;
        }
        let key = t
            .iter()
            .map(|x| x.iter().map(|&j| inv[j]).collect())
            .collect::<Tuple>();
        let permuted = p.iter().map(|&i| indices[i]).collect::<Vec<_>>();
        let sign = signed_action::permutation_sign(
            &indices
                .iter()
                .map(|&i| self.c.degrees[i])
                .collect::<Vec<_>>(),
            p,
        )
        .map_err(|e| e.to_string())?;
        let op = self.table.get(&key).ok_or("missing coherence cell")?;
        let mut value = op[number(&permuted, n)].clone();
        if sign < 0 {
            for x in &mut value {
                *x = -&*x;
            }
        }
        Ok(value)
    }
    fn vanishes(&self, y: &[Q]) -> bool {
        y.iter()
            .all(|x| x.is_zero() || self.binary && x.is_integer() && (x.numer() % 2i32).is_zero())
    }
    fn check_d(&self, t: &Tuple, input: &[usize]) -> R<()> {
        let n = self.c.n();
        let degree = (t.len() - 1) as i32;
        let y = self.value(t, input)?;
        let total = input.iter().map(|&i| self.c.degrees[i]).sum::<i32>();
        let level = input.iter().map(|&i| self.weights[i]).sum::<i32>();
        for (i, q) in y.iter().enumerate() {
            need(
                q.is_zero() || self.c.degrees[i] == total - degree && self.weights[i] >= level,
                "operation degree or filtration",
            )?;
        }
        let mut diff = apply(&self.c.d, &y, n);
        let mut prefix = degree;
        for (i, &j) in input.iter().enumerate() {
            for (k, v) in self.c.d[j].iter().enumerate() {
                if !v.is_zero() {
                    let mut x = input.to_vec();
                    x[i] = k;
                    axpy(
                        &mut diff,
                        &self.value(t, &x)?,
                        &(if prefix % 2 == 0 { -v } else { v.clone() }),
                    );
                }
            }
            prefix += self.c.degrees[j];
        }
        if degree > 0 {
            for i in 0..t.len() {
                let mut face = t.clone();
                face.remove(i);
                axpy(
                    &mut diff,
                    &self.value(&face, input)?,
                    &int(if i % 2 == 0 { -1 } else { 1 }),
                );
            }
        }
        need(self.vanishes(&diff), "operadic differential identity")
    }
    fn compose(&self, t: &Tuple, u: &Tuple, slot: usize, w: &[usize]) -> R<()> {
        let n = self.c.n();
        let y = self.value(u, &w[slot..slot + 2])?;
        let mut diff = vec![Q::zero(); n];
        let sign = if slot == 0 {
            1
        } else {
            i32::from(signed_action::koszul(
                self.c.degrees[w[0]],
                (u.len() - 1) as i32,
            ))
        };
        for (j, v) in y.iter().enumerate() {
            if !v.is_zero() {
                let input = if slot == 0 { [j, w[2]] } else { [w[0], j] };
                axpy(&mut diff, &self.value(t, &input)?, &(v * int(sign)));
            }
        }
        // Enumerate monotone grid paths, with the sign of the E-Z shuffle.
        let steps = t.len() + u.len() - 2;
        for mask in 0..(1usize << steps) {
            if mask.count_ones() as usize != u.len() - 1 {
                continue;
            }
            let (mut a, mut b, mut inversions) = (0, 0, 0);
            let mut product = vec![];
            for s in 0..=steps {
                let mut order = vec![];
                for &j in &t[a] {
                    if j == slot {
                        order.extend(u[b].iter().map(|i| i + slot))
                    } else {
                        order.push(j + usize::from(j > slot))
                    }
                }
                product.push(order);
                if s == steps {
                    break;
                }
                if mask & (1 << s) == 0 {
                    a += 1;
                    inversions += b
                } else {
                    b += 1
                }
            }
            axpy(
                &mut diff,
                &self.value(&product, w)?,
                &int(if inversions % 2 == 0 { -1 } else { 1 }),
            );
        }
        need(self.vanishes(&diff), "shuffle composition")
    }
}
pub(super) fn solve(g: &V, b: &mut Meter) -> R<V> {
    let ring = text(&g["ring"])?;
    need(["Q", "F2"].contains(&ring), "unsupported scalar ring")?;
    goal(
        g,
        "operad.action",
        ring,
        if g.get("page").is_some() {
            "complex filtration arity degree operations page"
        } else {
            "complex filtration arity degree operations"
        },
    )?;
    let c = Complex::read(&g["complex"], b)?;
    let n = c.n();
    need((1..=4).contains(&n), "budget")?;
    let limit = nat(&g["arity"], 3)?;
    need(limit >= 2, "arity must be two or three")?;
    let d = nat(&g["degree"], 2)?;
    let weights = arr(&g["filtration"])?
        .iter()
        .map(deg)
        .collect::<R<Vec<_>>>()?;
    need(weights.len() == n, "filtration shape")?;
    let data = wide(&c.d)?;
    need(
        enc_core::filtered_map::preserves(&weights, &weights, view(n, n, &data)?, 0)
            .map_err(|e| e.to_string())?,
        "differential escapes filtration",
    )?;
    let mut action = Action {
        c,
        weights,
        table: BTreeMap::new(),
        binary: ring == "F2",
    };
    let mut ops = arr(&g["operations"])?.iter();
    let mut cells = 1;
    let mut differential = 0;
    let mut composites = 0;
    for arity in 2..=limit {
        let size = n.pow(arity as u32);
        let ts = tuples(arity, d);
        cells += ts.len();
        b.charge(ts.len() * size * (arity + 1))?;
        for t in &ts {
            if t[0].iter().copied().eq(0..arity) {
                let input = ops.next().ok_or("missing orbit")?;
                let m = if arr(input)?.is_empty() {
                    vec![vec![Q::zero(); n]; size]
                } else {
                    mat(input, n, size, b)?
                };
                if action.binary {
                    need(
                        m.iter().flatten().all(|v| v.is_one() || v.is_zero()),
                        "binary table",
                    )?
                }
                action.table.insert(t.clone(), m);
            }
        }
        for t in ts {
            for i in 0..size {
                action.check_d(&t, &word(i, arity, n))?;
                differential += 1;
            }
        }
    }
    if action.binary {
        need(
            action.c.d.iter().flatten().all(Q::is_integer),
            "integer lift for F2",
        )?
    }
    need(ops.next().is_none(), "extra orbit")?;
    if limit == 3 {
        let ts = tuples(2, d);
        for t in &ts {
            for u in &ts {
                if t.len() + u.len() - 2 <= d {
                    for slot in 0..2 {
                        b.charge(4 * n.pow(3))?;
                        for i in 0..n.pow(3) {
                            action.compose(t, u, slot, &word(i, 3, n))?;
                            composites += 1;
                        }
                    }
                }
            }
        }
    }
    let mut conclusion = json!({"arity":limit,"degree":d,"checked":true,"unrestricted":false});
    let mut proof = json!({"cells":cells,"positive_arity_orbits":action.table.len()+1,"differential_checks":differential,"composition_checks":composites,"unit":"identity"});
    if let Some(page) = g.get("page") {
        need(!action.binary, "induced products require Q")?;
        let r = nat(page, 64)? as i32;
        let cup = action
            .table
            .get(&vec![vec![0, 1]])
            .ok_or("missing binary operation")?;
        proof["page_product"] = pages::product(g, cup, r, b)?;
        conclusion["product_at"] = json!(r);
    }
    Ok(answer(g, "bounded_action", conclusion, proof))
}
