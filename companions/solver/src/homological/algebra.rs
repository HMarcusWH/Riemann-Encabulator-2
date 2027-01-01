//! Presentations, field coordinates, Milnor relations and integral homology.
//! All Smith transforms are recorded row-major as in linear::SmithCertificate.
use super::*;
use std::collections::BTreeMap;

fn smith(a: &Mat, n: usize, b: &mut Meter) -> R<(lin::SmithCertificate, V)> {
    let m = sparse(a, n)?;
    let c = exact(b, |w| lin::smith_form(&m, w))?;
    exact(b, |w| lin::check_smith(&m, &c, w))?;
    let limit = b.max_bits.min(4096) as u64;
    need(
        c.u.iter()
            .chain(&c.v)
            .chain(&c.u_inverse)
            .chain(&c.v_inverse)
            .flatten()
            .chain(&c.invariants)
            .all(|x| x.bits() <= limit),
        "budget",
    )?;
    let encode = |a: &[Vec<Z>]| {
        a.iter()
            .map(|row| row.iter().map(Z::to_string).collect::<Vec<_>>())
            .collect::<Vec<_>>()
    };
    let proof = json!({"u":encode(&c.u),"v":encode(&c.v),"u_inverse":encode(&c.u_inverse),"v_inverse":encode(&c.v_inverse),"diagonal":c.invariants.iter().map(Z::to_string).collect::<Vec<_>>()});
    Ok((c, proof))
}
fn invariants(n: usize, c: &lin::SmithCertificate) -> V {
    json!({"free":n-c.invariants.len(),"torsion":c.invariants.iter().filter(|x|!x.is_one()).map(Z::to_string).collect::<Vec<_>>()})
}
pub(super) fn integral(g: &V, c: &Complex, b: &mut Meter) -> R<V> {
    need(
        c.d.iter().flatten().all(Q::is_integer),
        "integral coefficients required",
    )?;
    let mut groups = vec![];
    let mut proofs = vec![];
    for k in c.degrees.iter().copied().collect::<BTreeSet<_>>() {
        let idx = |j| {
            c.degrees
                .iter()
                .enumerate()
                .filter_map(|(i, &t)| (t == j).then_some(i))
                .collect::<Vec<_>>()
        };
        let at = idx(k);
        let outgoing = cols(&c.d, &at);
        let incoming = idx(k - 1)
            .iter()
            .map(|&j| at.iter().map(|&i| c.d[j][i].clone()).collect::<Col>())
            .collect::<Mat>();
        let (s, p) = smith(&outgoing, c.n(), b)?;
        let n = s.invariants.len();
        let kernel_rows = s.v_inverse[n..]
            .iter()
            .map(|row| row.iter().cloned().map(Q::from_integer).collect::<Col>())
            .collect::<Mat>();
        let incoming = composite(&transpose(&kernel_rows, at.len()), &incoming, at.len() - n);
        let (t, q) = smith(&incoming, at.len() - n, b)?;
        groups.push(json!({"degree":k,"group":invariants(at.len()-n,&t)}));
        proofs.push(json!({"outgoing":p,"boundaries_in_kernel":q}));
    }
    Ok(answer(
        g,
        "finite_complex",
        json!({"groups":groups}),
        json!({"transforms":proofs}),
    ))
}
fn presentation(g: &V, b: &mut Meter) -> R<V> {
    let named = g.get("dimensions").is_some();
    goal(
        g,
        "k.presentation",
        "Z",
        if named {
            "generators dimensions exact isomorphisms"
        } else {
            "generators relations"
        },
    )?;
    let names = arr(&g["generators"])?;
    let n = names.len();
    let m = if named {
        arr(&g["exact"])?.len() + arr(&g["isomorphisms"])?.len()
    } else {
        arr(&g["relations"])?.len()
    };
    if m > MAX_RELATIONS || n > MAX_TOTAL_GENERATORS || (named && n > MAX_GENERATORS) {
        return Err(presentation_limit());
    }
    need(
        names
            .iter()
            .all(|v| v.as_str().is_some_and(|x| !x.is_empty() && x.len() <= 64))
            && names.iter().map(V::as_str).collect::<BTreeSet<_>>().len() == n,
        "generator names",
    )?;
    if named {
        let dims = arr(&g["dimensions"])?;
        need(dims.len() == n, "presentation shape")?;
        let dims = dims.iter().map(|d| nat(d, 24)).collect::<R<Vec<_>>>()?;
        let triples = arr(&g["exact"])?;
        let isos = arr(&g["isomorphisms"])?;
        let object = |name: &V| {
            names
                .iter()
                .position(|v| v == name)
                .ok_or("unknown generator")
        };
        let mut relations = vec![];
        let mut splittings = vec![];
        let mut inverses = vec![];
        for triple in triples {
            keys(triple, "left middle right inclusion projection")?;
            let a = object(&triple["left"])?;
            let t = object(&triple["middle"])?;
            let z = object(&triple["right"])?;
            let checked = field(
                &json!({"format":g["format"],"kind":"k.field","method":"field_classes","ring":"Q","degree":0,
                "shape":[dims[a],dims[t],dims[z]],"inclusion":triple["inclusion"],"projection":triple["projection"]}),
                b,
            )?;
            let mut relation = unit(n, t);
            relation[a] -= Q::one();
            relation[z] -= Q::one();
            relations.push(relation);
            splittings.push(checked["proof"].clone());
        }
        for iso in isos {
            keys(iso, "from to matrix")?;
            let a = object(&iso["from"])?;
            let t = object(&iso["to"])?;
            need(dims[a] == dims[t], "isomorphism dimensions")?;
            let d = dims[a];
            let matrix = mat(&iso["matrix"], d, d, b)?;
            let r = Reduction::new(&matrix, b)?;
            let inverse = eye(d).iter().map(|v| r.lift(v, b)).collect::<R<Mat>>()?;
            inverses.push(pack(&inverse));
            let mut relation = unit(n, a);
            relation[t] -= Q::one();
            relations.push(relation);
        }
        let (c, proof) = smith(&relations, n, b)?;
        return Ok(answer(
            g,
            "finite_presentation",
            invariants(n, &c),
            json!({"relations":pack(&relations),"splittings":splittings,"inverses":inverses,"smith":proof}),
        ));
    }
    let relations = mat(&g["relations"], n, m, b)?;
    let (c, proof) = if n > MAX_GENERATORS {
        // Each unused generator contributes a direct free summand. Record the
        // original row indices and keep *all* generators in the rank below.
        let active: Vec<_> = (0..n)
            .filter(|&i| relations.iter().any(|column| !column[i].is_zero()))
            .collect();
        if active.len() > MAX_GENERATORS {
            return Err(presentation_limit());
        }
        b.charge(n * m)?;
        let reduced = relations
            .iter()
            .map(|column| active.iter().map(|&i| column[i].clone()).collect())
            .collect();
        let (c, witness) = smith(&reduced, active.len(), b)?;
        (c, json!({"active_rows":active,"smith":witness}))
    } else {
        smith(&relations, n, b)?
    };
    Ok(answer(g, "finite_presentation", invariants(n, &c), proof))
}
/// Reduce to diag(det A, 1, ..., 1) by elementary row additions alone.
/// Left multiplication by w(x) w(-1) = diag(x, x^-1) normalizes a
/// pivot without introducing row scalings as elementary operations.
fn transvections(a: &Mat, det: &Q, b: &mut Meter) -> R<Vec<V>> {
    let n = a.len();
    let mut ops = vec![];
    let mut rows = transpose(a, n);
    let mut add = |rows: &mut Mat, i: usize, j: usize, x: Q| -> R<()> {
        if x.is_zero() {
            return Ok(());
        }
        b.charge(n + 1)?;
        width(&x, b)?;
        let other = rows[j].clone();
        axpy(&mut rows[i], &other, &x);
        for entry in &rows[i] {
            width(entry, b)?
        }
        ops.push(json!([i, j, x.to_string()]));
        Ok(())
    };
    for j in (1..n).rev() {
        if rows[j][j].is_zero() {
            let i = (0..j).find(|&i| !rows[i][j].is_zero()).ok_or("singular")?;
            add(&mut rows, j, i, Q::one())?;
        }
        let pivot = rows[j][j].clone();
        if !pivot.is_one() {
            for x in [-Q::one(), pivot] {
                add(&mut rows, 0, j, x.clone())?;
                add(&mut rows, j, 0, -x.recip())?;
                add(&mut rows, 0, j, x)?;
            }
        }
        for i in 0..n {
            if i != j {
                let x = -&rows[i][j];
                add(&mut rows, i, j, x)?;
            }
        }
    }
    // Column zero collects the determinant. Clear its remaining off-diagonal entries.
    for j in 1..n {
        let factor = -&rows[j][0] / det;
        add(&mut rows, j, 0, factor)?;
    }
    let mut target = eye(n);
    if n > 0 {
        target[0][0] = det.clone()
    }
    need(rows == target, "stable scalar normal form")?;
    Ok(ops)
}
fn field(g: &V, b: &mut Meter) -> R<V> {
    if g["degree"] == 0 {
        goal(g, "k.field", "Q", "degree shape inclusion projection")?;
        let dims = arr(&g["shape"])?;
        need(dims.len() == 3, "three dimensions required")?;
        let (u, n, w) = (nat(&dims[0], 24)?, nat(&dims[1], 24)?, nat(&dims[2], 24)?);
        let i = mat(&g["inclusion"], n, u, b)?;
        let p = mat(&g["projection"], w, n, b)?;
        let proj = Reduction::new(&p, b)?;
        need(
            u + w == n
                && zero(&composite(&p, &i, w))
                && image(&i, b)?.len() == u
                && proj.basis.len() == w,
            "not a short exact sequence",
        )?;
        let lift = eye(w).iter().map(|v| proj.lift(v, b)).collect::<R<Mat>>()?;
        return Ok(answer(
            g,
            "field_coordinates",
            json!({"degree":0,"dimension":n,"additive":true}),
            json!({"section":pack(&lift),"line_basis":pack(&[i,lift].concat()),"split":theorem("KCoordinates.split_additive"),"completion":[theorem("KCoordinates.coordinates_left"),theorem("KCoordinates.coordinates_right")]}),
        ));
    }
    goal(g, "k.field", "Q", "degree matrix")?;
    need(g["degree"] == 1, "unsupported K degree")?;
    let n = arr(&g["matrix"])?.len();
    need(n <= 20, "budget")?;
    let a = mat(&g["matrix"], n, n, b)?;
    let r = Reduction::new(&a, b)?;
    let inverse = eye(n).iter().map(|e| r.lift(e, b)).collect::<R<Mat>>()?;
    let mut d = Q::one();
    let mut x = a.clone();
    for i in 0..n {
        let j = (i..n).find(|&j| !x[j][i].is_zero()).ok_or("singular")?;
        if i != j {
            x.swap(i, j);
            d = -d
        }
        d *= &x[i][i];
        width(&d, b)?;
        let pivot = x[i].clone();
        for col in &mut x[i + 1..] {
            let t = -&col[i] / &pivot[i];
            axpy(col, &pivot, &t)
        }
    }
    Ok(answer(
        g,
        "field_coordinates",
        json!({"degree":1,"determinant":d.to_string()}),
        json!({"inverse":pack(&inverse),"transvections":transvections(&a,&d,b)?,"normal_form":theorem("KCoordinates.scalar_normal_forms")}),
    ))
}

fn pow(mut u: i64, mut n: i32, p: i64) -> i64 {
    if n < 0 {
        u = pow(u, p as i32 - 2, p);
        n = -n
    }
    let mut v = 1;
    while n > 0 {
        if n % 2 == 1 {
            v = v * u % p
        };
        u = u * u % p;
        n /= 2;
    }
    v
}
fn residue(q: &Q, p: i64) -> (i32, i64) {
    fn unit(x: &Z, p: i64) -> (i32, i64) {
        let mut a = x.clone();
        let mut count = 0;
        while (&a % p).is_zero() {
            a /= p;
            count += 1;
        }
        (count, (&a % p).to_i64().unwrap_or_default().rem_euclid(p))
    }
    let (n, a) = unit(q.numer(), p);
    let (m, d) = unit(q.denom(), p);
    (n - m, a * pow(d, -1, p) % p)
}
fn milnor(g: &V, b: &mut Meter) -> R<V> {
    goal(g, "k.milnor", "Q", "prime symbols steps")?;
    let p = nat(&g["prime"], 65521)? as i64;
    need(
        p >= 2 && (2..).take_while(|d| d * d <= p).all(|d| p % d != 0),
        "prime required",
    )?;
    need(
        arr(&g["symbols"])?.len() <= 4096 && arr(&g["steps"])?.len() <= 4096,
        "budget",
    )?;
    let mut residual = BTreeMap::<(Q, Q), i32>::new();
    let mut tame = 1;
    let mut evidence = vec![];
    for term in arr(&g["symbols"])? {
        b.charge(50)?;
        let z = arr(term)?;
        need(z.len() == 3, "symbol arity")?;
        let (m, x, y) = (deg(&z[0])?, rat(&z[1], b)?, rat(&z[2], b)?);
        need(
            !x.is_zero() && !y.is_zero() && m != 0,
            "nonunit or empty term",
        )?;
        let (r, u) = residue(&x, p);
        let (s, v) = residue(&y, p);
        let t = pow(u, s, p) * pow(v, -r, p) % p * if (r * s) % 2 == 0 { 1 } else { p - 1 };
        tame = tame * pow(t, m, p) % p;
        evidence.push(json!([r, s, t]));
        *residual.entry((x, y)).or_default() += m;
    }
    for step in arr(&g["steps"])? {
        b.charge(20)?;
        let z = arr(step)?;
        need(z.len() >= 3, "relation arity")?;
        let (m, x) = (deg(&z[1])?, rat(&z[2], b)?);
        need(m != 0 && !x.is_zero(), "zero relation")?;
        match text(&z[0])? {
            "steinberg" => {
                need(
                    z.len() == 3 && !x.is_one(),
                    "Steinberg requires a,1-a nonzero",
                )?;
                let y = Q::one() - &x;
                *residual.entry((x, y)).or_default() -= m;
            }
            t @ ("left" | "right") => {
                need(z.len() == 5, "multilinearity")?;
                let y = rat(&z[3], b)?;
                let w = rat(&z[4], b)?;
                need(!y.is_zero() && !w.is_zero(), "nonunit")?;
                for (u, n) in [(&x * &y, -m), (x, m), (y, m)] {
                    let key = if t == "left" {
                        (u, w.clone())
                    } else {
                        (w.clone(), u)
                    };
                    *residual.entry(key).or_default() += n;
                }
            }
            _ => return Err("unknown symbol rule".into()),
        }
    }
    let relation = residual.values().all(|&x| x == 0);
    need(relation || tame != 1, "no derivation or nontrivial residue")?;
    need(!relation || tame == 1, "inconsistent residue")?;
    Ok(answer(
        g,
        "symbol_calculation",
        json!({"zero":relation,"tame":tame}),
        json!({"valuations":evidence}),
    ))
}
/// Faces drop a vertex, degeneracies duplicate one. Verify simplicial
/// identities on the ordinal of the flag. All diagrams below are indexed
/// by these ordinals and maps restrict by endpoint selection.
fn simplicial(n: usize) -> R<()> {
    let v = (0..n).collect::<Vec<_>>();
    let face = |x: &[usize], i: usize| {
        let mut y = x.to_vec();
        y.remove(i);
        y
    };
    let repeat = |x: &[usize], i: usize| {
        let mut y = x.to_vec();
        y.insert(i, x[i]);
        y
    };
    for j in 0..n {
        for i in 0..j {
            need(
                face(&face(&v, j), i) == face(&face(&v, i), j - 1),
                "face identity",
            )?;
        }
        for i in 0..=j {
            need(
                repeat(&repeat(&v, j), i) == repeat(&repeat(&v, i), j + 1),
                "degeneracy identity",
            )?;
        }
        for i in 0..=n {
            let expected = if i < j {
                repeat(&face(&v, i), j - 1)
            } else if i > j + 1 {
                repeat(&face(&v, i - 1), j)
            } else {
                v.clone()
            };
            need(face(&repeat(&v, j), i) == expected, "mixed identity")?;
        }
    }
    Ok(())
}
fn diagram(g: &V, b: &mut Meter) -> R<V> {
    goal(
        g,
        "k.comparison",
        "Q",
        "dimensions arrows weight motivic_degree k_degree",
    )?;
    let w = nat(&g["weight"], 128)?;
    let m = deg(&g["motivic_degree"])?;
    let k = nat(&g["k_degree"], 1024)?;
    need(2 * w as i32 - m == k as i32, "inconsistent motivic indices")?;
    let d = arr(&g["dimensions"])?
        .iter()
        .map(|x| nat(x, 16))
        .collect::<R<Vec<_>>>()?;
    let maps = arr(&g["arrows"])?;
    need(
        (2..=10).contains(&d.len()) && maps.len() + 1 == d.len(),
        "wrong nerve shape",
    )?;
    // Choose coherent bases B_i. Relative to these the maps in every
    // subflag are coordinate inclusions. Starting the S diagram at zero
    // gives quotient objects [d_i,d_j), with exact squares represented by
    // splitting [d_i,d_k) into adjacent intervals at d_j.
    let mut bases = vec![eye(d[0])];
    for (j, a) in maps.iter().enumerate() {
        let h = mat(a, d[j + 1], d[j], b)?;
        let mut lifted = composite(&h, &bases[j], d[j + 1]);
        need(image(&lifted, b)?.len() == d[j], "split injection required")?;
        lifted.extend(eye(d[j + 1]));
        bases.push(image(&lifted, b)?);
    }
    simplicial(d.len())?;
    simplicial(d.len() + 1)?;
    let cutoffs = [vec![0], d.clone()].concat();
    let mut squares = 0;
    for (i, &u) in cutoffs.iter().enumerate() {
        for (j, &v) in cutoffs.iter().enumerate().skip(i) {
            for &w in &cutoffs[j..] {
                b.charge(w - u + 1)?;
                need((u..v).chain(v..w).eq(u..w), "quotient exact square")?;
                squares += 1;
            }
        }
    }
    let mut composites = vec![];
    for i in 0..d.len() {
        let mut f = eye(d[i]);
        for j in i..d.len() - 1 {
            let a = mat(&maps[j], d[j + 1], d[j], b)?;
            b.charge(1 + d[j + 1] * d[i] * (d[j] + d[i]))?;
            f = composite(&a, &f, d[j + 1]);
            need(
                composite(&f, &bases[i], d[j + 1]) == bases[j + 1][..d[i]],
                "incoherent subflag",
            )?;
            composites
                .push(json!({"from":i,"to":j+1,"map":pack(&f),"quotient_dimension":d[j+1]-d[i]}));
        }
    }
    Ok(answer(
        g,
        "finite_diagram",
        json!({"nerve_degree":d.len()-1,"motivic_indices_match":true,"comparison_proved":false}),
        json!({"composites":composites,"flag_bases":bases.iter().map(|m|pack(m)).collect::<Vec<_>>(),
           "quotient_cuts":cutoffs,"exact_squares":squares,"S_degree":d.len()}),
    ))
}
pub(super) fn solve(g: &V, b: &mut Meter) -> R<V> {
    match text(&g["method"])? {
        "grothendieck_smith" => presentation(g, b),
        "field_classes" => field(g, b),
        "symbol_derivation" => milnor(g, b),
        _ => diagram(g, b),
    }
}
