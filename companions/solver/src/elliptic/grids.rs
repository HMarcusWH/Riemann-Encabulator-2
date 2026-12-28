//! Signed Plücker faces, pole filtration, triangular inverse and terminal comparison.
use super::*;
type Chart = Map<Vec<usize>, F>;
const EDGES: [[usize; 2]; 6] = [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]];
fn frame(f: &[F]) -> Res<Chart> {
    let h = &f[0];
    require(
        h.degree() == 6 && h.lead(6).is_one(),
        "expected an order-six monic chart",
    )?;
    let mut cols = vec![vec![F::default(); 3]; 6];
    for i in 0..3 {
        cols[i][i] = h.clone();
        for j in 0..3 {
            cols[j + 3][i] = f[i * 3 + j + 1].clone();
        }
    }
    let mut out = Chart::new();
    for t in triples(6) {
        let mut z = F::default();
        for p in perms(&t) {
            let term = cols[p[0]][0].mul(&cols[p[1]][1]).mul(&cols[p[2]][2]);
            z = z.plus(&term, &Z::from(parity(&p)));
        }
        out.insert(t, z.div(h)?.div(h)?);
    }
    Ok(out)
}
fn general(chart: &Chart, m: &Meter) -> Res<()> {
    let mut labels = Set::new();
    let mut polys: Vec<(Vec<usize>, Vec<i64>)> = vec![];
    for (t, f) in chart {
        require(
            (1..=6).contains(&f.degree()) && labels.insert(f.norm()?),
            "degenerate grid labels",
        )?;
        require(f.fits(m), "coefficient bit limit")?;
        let p = if f.1.is_empty() {
            let u = f.norm()?;
            ring::pivot_witness(&u.scale(&u.lead(6).signum()))?
        } else {
            f.witness()?
        };
        for (u, r) in &polys {
            if t.iter().filter(|x| u.contains(x)).count() == 2 {
                ring::coprime(&p, r)?;
            }
        }
        polys.push((t.clone(), p));
    }
    Ok(())
}
fn face(chart: &Chart, a: usize, b: usize) -> Chart {
    let left = (0..6).filter(|i| *i != a && *i != b).collect::<Vec<_>>();
    EDGES
        .iter()
        .map(|&[i, j]| {
            let mut t = vec![a, left[i], left[j]];
            let s = parity(&t);
            t.sort_unstable();
            (vec![i, j], chart[&t].scale(&Z::from(s)))
        })
        .collect()
}
fn orient(w: Vec<F>) -> (Key, i64) {
    let mut order = vec![0, 1, 2, 3];
    order.sort_by_cached_key(|i| {
        let mut star = EDGES
            .iter()
            .zip(&w)
            .filter(|(e, _)| e.contains(i))
            .map(|(_, x)| x)
            .collect::<Vec<_>>();
        star.sort_unstable();
        star
    });
    let row = EDGES
        .iter()
        .map(|&[i, j]| {
            let mut e = [order[i], order[j]];
            e.sort_unstable();
            w[EDGES.binary_search(&e).expect("edge on four slots")].clone()
        })
        .collect();
    (Key::Faces(row), parity(&order))
}
fn rank(mut rows: Vec<P>) -> usize {
    let mut k = 0;
    for j in 0..4 {
        let Some(i) = (k..rows.len()).find(|&i| !rows[i][j].is_zero()) else {
            continue;
        };
        rows.swap(k, i);
        let a = rows[k].clone();
        for r in &mut rows[k + 1..] {
            let z = r[j].clone();
            for t in j..4 {
                r[t] = &r[t] * &a[j] - &a[t] * &z;
            }
        }
        k += 1;
    }
    k
}
fn plane(q: &Chart) -> Res<Value> {
    let height = q.values().map(F::degree).max().unwrap_or_default();
    let mut d = Z::zero();
    for f in q.values() {
        d = ring::gcd(d, Z::from(f.degree()));
    }
    // The field index divides every pole order. An x-only collection lies
    // in the fixed field of y -> -y. Never decide an unsupported residual case.
    let full = if d.is_one() {
        true
    } else if q.values().all(|f| f.1.is_empty()) {
        false
    } else {
        return Err("field-generation witness required".into());
    };
    let mut ker = vec![];
    let mut image = vec![];
    for n in 0..=height {
        let mut p = vec![vec![Z::zero(); 4]; 4];
        for (edge, z) in q {
            let (i, j) = (edge[0], edge[1]);
            p[i][j] = z.lead(n);
            p[j][i] = -&p[i][j];
        }
        for t in triples(4) {
            let (a, b, c) = (t[0], t[1], t[2]);
            let mut w = vec![Z::zero(); 4];
            w[a] = p[b][c].clone();
            w[b] = -&p[a][c];
            w[c] = p[a][b].clone();
            image.push(w);
        }
        ker.extend(p);
    }
    let (im, kn) = (rank(image), rank(ker));
    Ok(
        json!({"height":height,"index_divisor":d.to_string(),"full_field":full,
   "row_constants":4-im,"kernel_constants":4-kn,"retained":full&&height>=5&&im==4&&kn==4}),
    )
}
// On a four-slot face the two next maps are the incident and opposite
// edge triples. Their orders differ by a fixed sign, irrelevant to zero.
fn closed(z: &Col) -> Res<()> {
    let mut boundary = Map::new();
    for (row, t) in z {
        let Key::Faces(w) = row else {
            return Err("expected signed face".into());
        };
        for incident in [false, true] {
            for i in 0..4 {
                let mut tri = EDGES
                    .iter()
                    .zip(w)
                    .filter(|(e, _)| e.contains(&i) == incident)
                    .map(|(_, x)| x)
                    .collect::<Vec<_>>();
                let inv = usize::from(tri[0] > tri[1])
                    + usize::from(tri[1] > tri[2])
                    + usize::from(tri[0] > tri[2]);
                tri.sort_unstable();
                *boundary.entry((incident, tri)).or_insert(0) +=
                    if (i + inv) % 2 == 0 { *t } else { -*t };
            }
        }
        // Check both eigenspaces even when rows cancel.
        let (dual, s) = orient(w.iter().rev().cloned().collect());
        require(z.get(&dual) == Some(&(-s * t)), "complement sign mismatch")?;
        let (inv, r) = orient(w.iter().map(|x| x.invert().norm()).collect::<Res<_>>()?);
        require(z.get(&inv) == Some(&(-r * t)), "inversion sign mismatch")?;
    }
    require(
        boundary.values().all(|&x| x == 0),
        "nonzero outgoing boundary",
    )
}
fn compile(chart: &Chart, sigma: bool, m: &mut Meter) -> Res<(Col, Col)> {
    general(chart, m)?;
    let mut raw = Col::new();
    let mut retained = Col::new();
    // Complement on projective determinant labels. D followed by d on
    // this array uses the two slots in reverse order, with opposite sign.
    let star = chart
        .iter()
        .map(|(t, f)| ((0..6).filter(|k| !t.contains(k)).collect(), f.clone()))
        .collect::<Chart>();
    for a in 0..6 {
        for b in 0..6 {
            if a == b {
                continue;
            }
            let q = face(chart, a, b);
            let keep = sigma && plane(&q)?["retained"] == true;
            let sign = if (a + b - usize::from(a < b)) % 2 == 0 {
                1
            } else {
                -1
            };
            let mut w = q.values().map(F::norm).collect::<Res<Vec<_>>>()?;
            let dual = face(&star, b, a)
                .values()
                .rev()
                .map(F::norm)
                .collect::<Res<Vec<_>>>()?;
            require(dual == w, "complementary face mismatch")?;
            for s in [sign, -sign] {
                for inv in [false, true] {
                    let v = if inv {
                        w.iter()
                            .map(|z| z.invert().norm())
                            .collect::<Res<Vec<_>>>()?
                    } else {
                        w.clone()
                    };
                    let (key, p) = orient(v);
                    let t = if inv { -p * s } else { p * s };
                    if keep {
                        add_to(&mut retained, key.clone(), t);
                    }
                    add_to(&mut raw, key, t);
                }
                w.reverse();
            }
        }
    }
    raw.retain(|_, t| *t != 0);
    retained.retain(|_, t| *t != 0);
    closed(&raw)?;
    if sigma {
        // A retained orbit is either wholly kept or wholly omitted.
        require(
            retained.iter().all(|(k, t)| raw.get(k) == Some(t)),
            "non-invariant projection",
        )?;
    }
    Ok((raw, retained))
}
fn column(chart: &Chart, m: &mut Meter) -> Res<Col> {
    Ok(compile(chart, false, m)?.0)
}
fn exchange(t: &[usize], a: usize, b: usize) -> (Vec<usize>, i64) {
    let mut u = t
        .iter()
        .map(|k| if *k == a { b } else { *k })
        .collect::<Vec<_>>();
    let sign = parity(&u);
    u.sort_unstable();
    (u, sign)
}
fn shear(q: &Chart, t: &[usize], r: usize, c: usize, n: usize, m: &Meter) -> Res<Chart> {
    let (u, s) = exchange(t, r, c);
    let mut a = q[t].lead(n);
    let mut b = q[&u].lead(n) * s;
    if b.is_zero() {
        return Ok(q.clone());
    }
    let d = ring::gcd(a.clone(), b.clone());
    a /= &d;
    b /= d;
    let mut v = q.clone();
    for (i, z) in q {
        if i.contains(&c) {
            let mut y = z.scale(&a);
            if !i.contains(&r) {
                let (j, p) = exchange(i, c, r);
                y = y.plus(&q[&j], &(-&b * p));
            }
            require(y.fits(m), "shear bit limit")?;
            v.insert(i.to_vec(), y);
        }
    }
    require(v[&u].degree() < n, "pivot shear failed")?;
    Ok(v)
}
fn high(q: &Chart) -> Res<Chart> {
    q.iter()
        .filter(|(_, f)| f.degree() == 6)
        .map(|(i, f)| Ok((i.clone(), f.norm()?)))
        .collect()
}
fn correct(q: Chart, s: i64, m: &mut Meter, trace: &mut Vec<(Col, i64)>) -> Res<()> {
    m.charge(850)?;
    require(trace.len() < 256, "block expansion limit")?;
    let top = high(&q)?;
    trace.push((column(&q, m)?, s));
    if top.len() == 1 {
        return Ok(());
    }
    let mut done = Set::new();
    for (pivot, f) in &top {
        for mask in 0..64 {
            let keep = top
                .iter()
                .filter(|(t, _)| {
                    (0..6).all(|a| t.contains(&a) == pivot.contains(&a) || mask & (1 << a) != 0)
                })
                .map(|(_, g)| g.clone())
                .collect::<Set<_>>();
            if keep.len() == top.len() || keep.first() != Some(f) || !done.insert(keep.clone()) {
                continue;
            }
            let mut u = q.clone();
            for &r in pivot {
                for c in 0..6 {
                    if !pivot.contains(&c)
                        && (mask & (1 << r) == 0 || mask & (1 << c) == 0)
                        && top.contains_key(&exchange(pivot, r, c).0)
                    {
                        u = shear(&u, pivot, r, c, 6, m)?;
                    }
                }
            }
            require(
                high(&u)?.into_values().collect::<Set<_>>() == keep,
                "block inverse changed a retained pivot",
            )?;
            correct(u, -s, m, trace)?;
        }
    }
    Ok(())
}
pub(super) fn image(col: &Col) -> Value {
    let rows = col.keys().collect::<Vec<_>>();
    let values = col.values().copied().collect::<Vec<_>>();
    json!({"labels_sha256":label_hash(&rows),"coefficients":values})
}
pub(super) fn run(g: &Value, m: &mut Meter, replay: Option<&Value>) -> Res<Value> {
    let route = g["method"].as_str().ok_or("missing route")?;
    if route == "terminal_comparison" {
        return super::flags::comparison(g, m);
    }
    if route == "both_planes" {
        if g.get("points").is_some() {
            fields(g, &["matrix", "points"])?;
        } else {
            fields(g, &["matrix"])?;
        }
        m.charge(512)?;
        let v = list(&g["matrix"], 8)?
            .iter()
            .map(|z| F::parse(z, m))
            .collect::<Res<Vec<_>>>()?;
        let mut q = Chart::new();
        for [i, j] in EDGES {
            let z = v[i].mul(&v[4 + j]).plus(&v[j].mul(&v[4 + i]), &Z::from(-1));
            require(z != F::default(), "degenerate minor")?;
            require(z.fits(m), "minor bit limit")?;
            q.insert(vec![i, j], z);
        }
        let mut p = plane(&q)?;
        if let Some(points) = g.get("points") {
            let mut seen = Set::new();
            let mut orders = vec![];
            let mut left = q.values().map(F::degree).collect::<Vec<_>>();
            for point in arr(points, 32)? {
                m.charge(450)?;
                let xy = list(point, 2)?;
                let (x, y) = (int(&xy[0], m)?, int(&xy[1], m)?);
                require(
                    !y.is_zero() && &y * &y == &x * &x * &x + 17,
                    "point off curve",
                )?;
                let row = q
                    .values()
                    .map(|f| f.valuation(&x, &y))
                    .collect::<Res<Vec<_>>>()?;
                require(seen.insert((x, y)), "duplicate point")?;
                for (n, v) in left.iter_mut().zip(&row) {
                    *n = n.checked_sub(*v).ok_or("excess divisor degree")?;
                }
                orders.push(row);
            }
            p["orders"] = json!(orders);
            p["unaccounted_degree"] = json!(left);
        }
        return Ok(describe(
            route,
            json!({"type":"curve.project","retained":p["retained"]}),
            p,
        ));
    }
    let keys: &[&str] = match route {
        "marked_minor_faces" => &["frames"],
        "order_six_blocks" => &["frames", "weights"],
        "prepared_signed_grid" if g.get("preparation").is_some() => &[
            "frames",
            "weights",
            "columns",
            "rows",
            "target_rows",
            "preparation",
        ],
        _ => &["frames", "weights", "columns", "rows", "target_rows"],
    };
    fields(g, keys)?;
    let v = arr(&g["frames"], 32)?;
    require(!v.is_empty(), "no frames")?;
    m.charge(v.len() * 450)?;
    let frames = v
        .iter()
        .map(|x| {
            let f = list(x, 10)?
                .iter()
                .map(|z| F::parse(z, m))
                .collect::<Res<Vec<_>>>()?;
            frame(&f)
        })
        .collect::<Res<Vec<_>>>()?;
    if route == "order_six_blocks" {
        let coeff = weights(&g["weights"], frames.len(), m)?;
        let mut trace = vec![];
        for (q, s) in frames.into_iter().zip(coeff) {
            correct(q, s, m, &mut trace)?;
        }
        let (cols, coefs): (Vec<_>, Vec<_>) = trace.into_iter().unzip();
        let out = combine(&cols, &coefs);
        require(
            out.values()
                .all(|t| Z::from(*t).bits() <= m.max_bits as u64),
            "image bit limit",
        )?;
        let high = out.keys().filter(|k| k.height() == 6).count();
        let correction = cols
            .iter()
            .map(|c| hash(image(c).to_string()))
            .collect::<Vec<_>>();
        return Ok(describe(
            route,
            json!({"type":"elliptic.block_image","kernel":high==0,"high_terms":high,"image_terms":out.keys().filter(|k|k.height()==5).count()}),
            json!({"trace":correction,"weights":coefs,"output":image(&out)}),
        ));
    }
    if route == "marked_minor_faces" {
        require(frames.len() == 1, "one frame required")?;
        let c = column(&frames[0], m)?;
        return Ok(describe(
            route,
            json!({"type":"array.signed","faces":30,"support":c.len()}),
            image(&c),
        ));
    }
    let mode = g["rows"].as_str().ok_or("rows missing")?;
    require(
        matches!(mode, "top" | "all" | "sigma"),
        "unknown row filter",
    )?;
    let tr = g["target_rows"].as_str().ok_or("target_rows missing")?;
    require(
        matches!(tr, "all" | "top" | "lower"),
        "unknown target filter",
    )?;
    if route == "prepared_signed_grid" {
        require(
            mode == "sigma" && tr == "lower",
            "expected a height-five target under sigma",
        )?;
    }
    let mut raw = vec![];
    let mut cols = vec![];
    for frame in &frames {
        let (all, retained) = compile(frame, mode == "sigma", m)?;
        if mode == "sigma" {
            raw.push(all);
            cols.push(retained);
        } else {
            cols.push(all);
        }
    }
    let mut b = combine(&cols, &weights(&g["weights"], cols.len(), m)?);
    b.retain(|k, _| tr == "all" || (tr == "top") == (k.height() == 6));
    if mode == "top" {
        for c in &mut cols {
            c.retain(|k, _| k.height() == 6);
        }
        b.retain(|k, _| k.height() == 6);
    }
    let mut result = Equation::new(&cols, &b).answer(g, m, replay)?;
    if route == "prepared_signed_grid" {
        prep(g, &raw, &b, &mut result, m)?;
    }
    Ok(result)
}

pub(super) fn projected(h: &F, v: &Map<(usize, usize), F>, m: &Meter) -> Res<Col> {
    let mut out = Col::new();
    let mut opposite = Map::new();
    for r in triples(6) {
        let c = (0..6).filter(|a| !r.contains(a)).collect::<Vec<_>>();
        let s = parity(&[&r[..], &c[..]].concat());
        let mut x = vec![h.clone()];
        for &i in &r {
            for &j in &c {
                x.push(v[&(i, j)].clone());
            }
        }
        let chart = frame(&x)?;
        general(&chart, m)?;
        for (a, b) in super::flags::pairs(6) {
            let q = face(&chart, a, b);
            if q.values().map(F::degree).max() != Some(5) {
                continue;
            }
            let sign = if (a + b - usize::from(a < b)) % 2 == 0 {
                1
            } else {
                -1
            };
            for (t, z) in &q {
                if z.degree() != 5 {
                    continue;
                }
                let other = (0..4).filter(|k| !t.contains(k)).collect::<Vec<_>>();
                let mut u = q.clone();
                for &row in t {
                    for &col in &other {
                        u = shear(&u, t, row, col, 5, m)?;
                    }
                }
                let mut square = vec![];
                for &row in t {
                    for &col in &other {
                        square.push(u[&exchange(t, row, col).0].norm()?);
                    }
                }
                let (key, p) = super::flags::rectangle(z, &square)?;
                require(key.fits(m), "rectangle bit limit")?;
                let den = u[&other].norm()?;
                require(
                    opposite.entry(key.clone()).or_insert_with(|| den.clone()) == &den,
                    "opposite coordinate mismatch",
                )?;
                add_to(
                    &mut out,
                    key,
                    sign * p * s * parity(&[&t[..], &other[..]].concat()),
                );
            }
        }
    }
    out.retain(|_, z| *z != 0);
    Ok(out)
}

// Finite preparation in the signed grid complex, before sigma. A group
// cycle, twist, or a bridge to the unrestricted quotient is not inferred.
fn prep(g: &Value, raw: &[Col], projected: &Col, result: &mut Value, m: &mut Meter) -> Res<()> {
    let w = weights(&g["weights"], raw.len(), m)?;
    let z = combine(raw, &w);
    m.charge(raw.len() * 360)?;
    require(
        !z.is_empty() && z.keys().all(|k| k.height() <= 5),
        "prepared target still has order-six faces or is empty",
    )?;
    require(
        projected.iter().all(|(k, v)| z.get(k) == Some(v)),
        "inconsistent projected target",
    )?;
    let mut details = json!({"before_projection":image(&z),"excluded":z.len()-projected.len()});
    if let Some(data) = g.get("preparation") {
        require(
            data.as_object().is_some_and(|o| o.len() == 2),
            "invalid finite preparation",
        )?;
        let source = weights(&data["source"], raw.len(), m)?;
        let subtract = weights(&data["subtract"], raw.len(), m)?;
        require(
            source
                .iter()
                .zip(subtract.iter())
                .zip(w)
                .all(|((a, b), c)| a - b == c),
            "subtraction changed the target",
        )?;
        let start = combine(raw, &source);
        let correction = combine(raw, &subtract);
        let top = start.keys().filter(|k| k.height() == 6).count();
        require(top > 0, "descent requires order-six source rows")?;
        require(
            start
                .values()
                .chain(correction.values())
                .all(|v| Z::from(*v).bits() <= m.max_bits as u64),
            "subtraction bit limit",
        )?;
        details["subtraction"] = json!({"source":image(&start),"correction":image(&correction),"removed_height_six":top});
    }
    require(
        z.values().all(|v| Z::from(*v).bits() <= m.max_bits as u64),
        "raw target bit limit",
    )?;
    let cert = &result["proof"]["initial"];
    if cert["member"] == true {
        let mut diff = Map::new();
        for (k, v) in z {
            diff.insert(k, Q::from_integer(Z::from(v)));
        }
        let indices = columns(&g["columns"], raw.len())?;
        for pair in arr(&cert["vector"], indices.len())? {
            let i = pair[0].as_u64().ok_or("solution index")? as usize;
            let c = rat(&pair[1], m)?;
            for (k, v) in &raw[indices[i]] {
                *diff.entry(k.clone()).or_default() -= &c * Z::from(*v);
            }
        }
        diff.retain(|_, t| !t.is_zero());
        require(
            diff.values()
                .all(|t| t.numer().bits().max(t.denom().bits()) <= m.max_bits as u64),
            "raw residual bit limit",
        )?;
        details["residual"] = json!({"labels_sha256":label_hash(&diff.keys().collect::<Vec<_>>()),
        "coefficients":diff.values().map(ToString::to_string).collect::<Vec<_>>()});
        result["conclusion"]["raw_equal"] = json!(diff.is_empty());
    }
    result["proof"]["preparation"] = details;
    Ok(())
}
