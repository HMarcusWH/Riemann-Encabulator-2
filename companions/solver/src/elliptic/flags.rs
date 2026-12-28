//! Determinant-indexed proper flags in L4. Build the child flags from exact
//! residue duals, then compare their signed boundary with five insertions.
use super::*;
type Table = Map<(usize, usize), F>;
pub(super) fn pairs(n: usize) -> impl Iterator<Item = (usize, usize)> {
    (0..n).flat_map(move |i| (0..n).filter(move |&j| j != i).map(move |j| (i, j)))
}
fn dot(a: &P, b: &[F]) -> F {
    a.iter().zip(b).fold(F::default(), |x, (c, t)| x.plus(t, c))
}
fn dual(gram: &[P], i: usize) -> Res<P> {
    ring::primitive(
        (0..6)
            .map(|j| {
                let minor = gram
                    .iter()
                    .enumerate()
                    .filter(|(k, _)| *k != i)
                    .map(|(_, r)| {
                        r.iter()
                            .enumerate()
                            .filter(|(k, _)| *k != j)
                            .map(|(_, z)| z.clone())
                            .collect()
                    })
                    .collect::<Vec<_>>();
                let z = ring::det(&minor);
                if (i + j) % 2 == 0 {
                    z
                } else {
                    -z
                }
            })
            .collect(),
    )
}
fn products(h: &F, v: &[F], m: &Meter) -> Res<Table> {
    let f = ring::pivot_witness(h)?;
    let mut gram = vec![];
    let mut rows = vec![];
    for x in v {
        ring::coprime(&f, &x.witness()?)?;
        let r = v
            .iter()
            .map(|y| Ok(x.mul(y).divmod(h)?.1))
            .collect::<Res<Vec<_>>>()?;
        gram.push(r.iter().map(|z| z.lead(7)).collect::<P>());
        rows.push(r);
    }
    require(!ring::det(&gram).is_zero(), "singular residue pairing")?;
    let mut s = Table::new();
    for i in 0..6 {
        let a = dual(&gram, i)?;
        ring::coprime(&f, &dot(&a, v).witness()?)?;
        for (j, p) in rows.iter().enumerate() {
            if i == j {
                continue;
            }
            let x = dot(&a, p);
            require(x.degree() == 5, "inadmissible lift degree")?;
            require(x.fits(m), "lift bit limit")?;
            ring::coprime(&f, &x.witness()?)?;
            s.insert((i, j), x);
        }
    }
    require(
        s.values().map(F::norm).collect::<Res<Set<_>>>()?.len() == 30,
        "repeated child determinant",
    )?;
    Ok(s)
}
fn difference(g: &F, q: &F) -> Res<F> {
    q.scale(&g.lead(5)).plus(g, &(-q.lead(5))).norm()
}
// Inside one four-vector basis a subset determines its span. Normalize
// projectively so reordering only affects the outer alternating sign.
fn flag(basis: &[P], order: &[usize], spans: &mut Map<u8, P>) -> Res<Vec<P>> {
    let mut ans = vec![];
    for k in 1..4 {
        let mask = order[..k].iter().fold(0u8, |mask, &i| mask | (1 << i));
        if let Some(span) = spans.get(&mask) {
            ans.push(span.clone());
            continue;
        }
        let mut row = vec![];
        let subsets = match k {
            1 => (0..4).map(|i| vec![i]).collect(),
            2 => (0..4)
                .flat_map(|i| (i + 1..4).map(move |j| vec![i, j]))
                .collect(),
            _ => triples(4),
        };
        for subset in subsets {
            let d = order[..k]
                .iter()
                .map(|&j| subset.iter().map(|&l| basis[j][l].clone()).collect())
                .collect::<Vec<_>>();
            row.push(ring::det(&d));
        }
        let key = ring::primitive(row)?;
        spans.insert(mask, key.clone());
        ans.push(key);
    }
    Ok(ans)
}
fn build(h: &F, v: &[F], m: &Meter) -> Res<Col> {
    let s = products(h, v, m)?;
    let mut by_children = Col::new();
    let mut by_source = Col::new();
    for (i, j) in pairs(6) {
        let g = &s[&(i, j)];
        let mid = (0..6).filter(|k| *k != i && *k != j).collect::<Vec<_>>();
        g.pairs(
            &std::iter::once(h)
                .chain(mid.iter().map(|&k| &s[&(i, k)]))
                .collect::<Vec<_>>(),
        )?;
        g.pairs(
            &std::iter::once(h)
                .chain(mid.iter().map(|&k| &s[&(k, j)]))
                .collect::<Vec<_>>(),
        )?;
        let order = std::iter::once(0)
            .chain(mid.iter().map(|t| t + 1))
            .collect::<Vec<_>>();
        let mut flags = Map::new();
        let determinant = g.norm()?;
        for &omitted in &order {
            let mut basis = vec![vec![]; 7];
            let mut indices = vec![];
            for &a in &order {
                if a == omitted {
                    continue;
                }
                let y = if omitted == 0 {
                    difference(g, &s[&(i, a - 1)])?
                } else if a == 0 {
                    difference(g, &s[&(omitted - 1, j)])?
                } else {
                    let (k, l) = (omitted - 1, a - 1);
                    s[&(i, l)]
                        .mul(&s[&(k, j)])
                        .plus(&g.mul(&s[&(k, l)]), &Z::from(-1))
                        .div(h)?
                        .norm()?
                };
                require(y.degree() == 4, "noncanonical L4 input")?;
                indices.push(a);
                basis[a] = vec![y.lead(0), y.lead(2), y.lead(4), y.lead(3)];
            }
            require(
                !ring::det(
                    &indices
                        .iter()
                        .map(|&k| basis[k].clone())
                        .collect::<Vec<_>>(),
                )
                .is_zero(),
                "deficient child",
            )?;
            let mut spans = Map::new();
            for mut p in perms(&indices) {
                let key = Key::Flag(determinant.clone(), flag(&basis, &p, &mut spans)?);
                require(key.fits(m), "flag bit limit")?;
                p.push(omitted);
                let t = if (i + j - usize::from(j > i)) % 2 == 0 {
                    1
                } else {
                    -1
                };
                add_to(&mut by_children, key.clone(), t * parity(&p));
                flags.insert(p, key);
            }
        }
        for p in perms(&order[1..]) {
            let start = std::iter::once(j + 1)
                .chain(p.iter().copied())
                .chain([i + 1])
                .collect::<Vec<_>>();
            for pos in 0..5 {
                let mut seq = p.clone();
                seq.insert(pos, 0);
                let key = flags.get(&seq).ok_or("missing insertion")?;
                let t = if pos % 2 == 0 { -1 } else { 1 };
                add_to(&mut by_source, key.clone(), t * parity(&start));
            }
        }
    }
    require(
        by_source == by_children && by_children.len() == 3600,
        "terminal insertions disagree or collide",
    )?;
    Ok(by_children)
}
pub(super) fn run(g: &Value, m: &mut Meter, replay: Option<&Value>) -> Res<Value> {
    fields(g, &["sources", "weights", "columns", "rows", "target_rows"])?;
    let sources = arr(&g["sources"], 6)?;
    m.charge(8500 * sources.len())?;
    let mut cols = vec![];
    for v in sources {
        let f = list(v, 7)?
            .iter()
            .map(|z| F::parse(z, m))
            .collect::<Res<Vec<_>>>()?;
        cols.push(build(&f[0], &f[1..], m)?);
    }
    let mut counts = Map::new();
    for col in &cols {
        for row in col.keys() {
            *counts.entry((*row).clone()).or_insert(0) += 1;
        }
    }
    let mut b = combine(&cols, &weights(&g["weights"], cols.len(), m)?);
    for v in ["rows", "target_rows"] {
        require(
            g[v] == "private" || g[v] == "all",
            "invalid terminal row filter",
        )?;
    }
    if g["target_rows"] == "private" || g["rows"] == "private" {
        b.retain(|k, _| counts[k] == 1);
    }
    if g["rows"] == "private" {
        for c in &mut cols {
            c.retain(|k, _| counts[k] == 1);
        }
    }
    Equation::new(&cols, &b).answer(g, m, replay)
}
pub(super) fn comparison(g: &Value, m: &mut Meter) -> Res<Value> {
    fields(g, &["pivot", "lifts"])?;
    m.charge(58000)?;
    let h = F::parse(&g["pivot"], m)?;
    let mut t = Table::new();
    for ((i, j), x) in pairs(6).zip(list(&g["lifts"], 30)?) {
        let u = F::parse(x, m)?;
        require(u.degree() == 5, "order-five lift required")?;
        t.insert((i, j), u);
    }
    let mut secondary = Col::new();
    for (i, j) in pairs(6) {
        let f = &t[&(i, j)];
        let mut y = Table::new();
        let order = std::iter::once(0)
            .chain((0..6).filter(|&k| k != i && k != j).map(|k| k + 1))
            .collect::<Vec<_>>();
        for (p, q) in pairs(5) {
            let (a, b) = (order[p], order[q]);
            let z = if a == 0 {
                difference(f, &t[&(i, b - 1)])?
            } else if b == 0 {
                difference(f, &t[&(a - 1, j)])?
            } else {
                f.mul(&t[&(a - 1, b - 1)])
                    .plus(&t[&(a - 1, j)].mul(&t[&(i, b - 1)]), &Z::from(-1))
                    .div(&h)?
                    .norm()?
            };
            require(z.degree() == 4, "secondary coordinate of wrong order")?;
            y.insert((p, q), z);
        }
        let sign = if (i + j - usize::from(j > i)) % 2 == 0 {
            1
        } else {
            -1
        };
        for r in triples(5) {
            let c = (0..5).filter(|a| !r.contains(a)).collect::<Vec<_>>();
            let d = parity(&[&r[..], &c[..]].concat()) * sign;
            for k in 0..3 {
                let mut u = r.clone();
                u.remove(k);
                let mut square = vec![];
                for &a in &u {
                    for &b in &c {
                        square.push(y[&(a, b)].clone());
                    }
                }
                let (key, s) = rectangle(f, &square)?;
                require(key.fits(m), "rectangle bit limit")?;
                add_to(&mut secondary, key, s * d * if k == 1 { -1 } else { 1 });
            }
        }
    }
    let primary = super::grids::projected(&h, &t, m)?;
    require(
        secondary.len() == 900 && secondary.values().all(|z| z.abs() == 1),
        "expected 900 distinct signed rows",
    )?;
    let agrees = primary.len() == secondary.len()
        && secondary.iter().all(|(k, c)| primary.get(k) == Some(&-c));
    let proof =
        json!({"grids":super::grids::image(&primary),"children":super::grids::image(&secondary)});
    Ok(describe(
        "terminal_comparison",
        json!({"type":"elliptic.terminal_member","comparison":agrees,"support":primary.len()}),
        proof,
    ))
}
pub(super) fn rectangle(g: &F, x: &[F]) -> Res<(Key, i64)> {
    require(
        x.iter().collect::<Set<_>>().len() == 4,
        "repeated square edge",
    )?;
    let mut a = vec![];
    for (p, s) in [
        ([0, 1, 2, 3], 1),
        ([2, 3, 0, 1], -1),
        ([1, 0, 3, 2], -1),
        ([3, 2, 1, 0], 1),
    ] {
        let mut y = vec![g.norm()?];
        y.extend(p.iter().map(|&i| x[i].clone()));
        a.push((Key::Faces(y), s));
    }
    a.into_iter().min().ok_or("missing rectangle".into())
}
