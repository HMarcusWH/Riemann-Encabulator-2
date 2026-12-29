//! Normalized Barratt–Eccles operations in the positive arities through four.
//! A permutation lists inputs in product order. Relabelling the whole tuple
//! reduces its first entry to the identity, an exact free orbit transversal.
use super::*;
use std::collections::BTreeMap;
type Perm = Vec<usize>;
type Tuple = Vec<Perm>;
// Lexicographic unranking keeps the v1 table order. Only the arity!
// permutations and the current normalized cell are held by the iterator.
fn tuples(a: usize, d: usize) -> impl Iterator<Item = Tuple> {
    let fact = (1..=a).product::<usize>();
    let perms: Vec<Perm> = (0..fact)
        .map(|mut id| {
            let mut unused = (0..a).collect::<Vec<_>>();
            let mut stride = fact;
            (1..=a)
                .rev()
                .map(|k| {
                    stride /= k;
                    let index = id / stride;
                    id %= stride;
                    unused.remove(index)
                })
                .collect()
        })
        .collect();
    (0..=d).flat_map(move |degree| {
        let p = perms.clone();
        let stride = (fact - 1).pow(degree as u32);
        (0..fact * stride).map(move |mut rank| {
            let mut last = rank / stride;
            rank %= stride;
            let mut t = vec![p[last].clone()];
            for exponent in (0..degree).rev() {
                let k = (fact - 1).pow(exponent as u32);
                let next = rank / k;
                rank %= k;
                last = next + usize::from(next >= last);
                t.push(p[last].clone());
            }
            t
        })
    })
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
        let inner = u[0].len();
        let y = self.value(u, &w[slot..slot + inner])?;
        let mut diff = vec![Q::zero(); n];
        let sign = w[..slot]
            .iter()
            .map(|&i| {
                i32::from(signed_action::koszul(
                    self.c.degrees[i],
                    (u.len() - 1) as i32,
                ))
            })
            .product::<i32>();
        for (j, v) in y.iter().enumerate() {
            if !v.is_zero() {
                let input = [&w[..slot], &[j], &w[slot + inner..]].concat();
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
                        order.push(j + (inner - 1) * usize::from(j > slot))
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
    let limit = nat(&g["arity"], 4)?;
    need(limit >= 2, "arity must be two through four")?;
    let d = nat(&g["degree"], 5 - limit)?;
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
        let fact = (1..=arity).product::<usize>();
        let count = (0..=d)
            .map(|k| fact * (fact - 1).pow(k as u32))
            .sum::<usize>();
        cells += count;
        b.charge(count * size * (arity + 1))?;
        for t in tuples(arity, d) {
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
                action.table.insert(t, m);
            }
        }
        for t in tuples(arity, d) {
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
    for outer in 2..limit {
        for inner in 2..=limit + 1 - outer {
            let arity = outer + inner - 1;
            let size = n.pow(arity as u32);
            for t in tuples(outer, d) {
                for u in tuples(inner, d + 1 - t.len()) {
                    for slot in 0..outer {
                        b.charge((arity + 1) * size)?;
                        for i in 0..size {
                            action.compose(&t, &u, slot, &word(i, arity, n))?;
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
