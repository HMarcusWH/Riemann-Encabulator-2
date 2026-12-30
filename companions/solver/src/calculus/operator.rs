use super::{matrix::*, *};
use enc_arbitrary::secant;

fn coords(v: &V, n: usize) -> Res<Vec<Q>> {
    let x = vector(v, n)?;
    need(
        x.windows(2).all(|p| &p[1] - &p[0] == Q::one()),
        "ordered consecutive nodes required",
    )?;
    Ok(x)
}
fn dense(d: &[Q], psi: &[Q]) -> Mat {
    (0..d.len())
        .map(|i| {
            (0..d.len())
                .map(|j| {
                    if i == j {
                        d[i].clone()
                    } else {
                        (&psi[i] - &psi[j]) / int(i as i64 - j as i64)
                    }
                })
                .collect()
        })
        .collect()
}
fn parameters(operator: &V, n: usize) -> Res<(Vec<Q>, Vec<Q>)> {
    exact(operator, &["d", "psi"])?;
    Ok((vector(&operator["d"], n)?, vector(&operator["psi"], n)?))
}
fn build(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let s = &g["source"];
    let n = array(&g["basis"])?.len();
    need((1..=secant::MAX_DIMENSION).contains(&n), "basis dimension")?;
    m.charge(n * 8)?;
    let x = coords(&g["basis"], n)?;
    let shift = q(&g["shift"])?;
    let (mut d, psi) = if s["kind"] == "pick" {
        exact(s, &["kind", "poles", "weights"])?;
        let k = array(&s["poles"])?.len();
        need((1..=64).contains(&k), "expected a finite Pick source")?;
        m.charge(k * n * 8)?;
        let poles = vector(&s["poles"], k)?;
        let weights = vector(&s["weights"], k)?;
        let mut d = vec![Q::zero(); n];
        let mut psi = d.clone();
        for (i, u) in x.iter().enumerate() {
            for (p, w) in poles.iter().zip(&weights) {
                need(p != u, "pole on node")?;
                let t = p - u;
                psi[i] += w / &t;
                d[i] += w / t.pow(2);
            }
        }
        (d, psi)
    } else {
        exact(s, &["kind", "d", "psi"])?;
        need(s["kind"] == "explicit", "unsupported operator source")?;
        (vector(&s["d"], n)?, vector(&s["psi"], n)?)
    };
    for v in &mut d {
        *v += &shift;
    }
    answer(
        json!({"dimension":n,"d":vec_json(&d),"psi":vec_json(&psi),"residual":"0","source":s["kind"]}),
        json!({"shift":g["shift"],"off_diagonal":"divided_difference"}),
        "exact",
    )
}
fn action(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let n = array(&g["vector"])?.len();
    need((1..=secant::MAX_DIMENSION).contains(&n), "action dimension")?;
    m.charge(n * 8)?;
    let (d, psi) = parameters(&g["operator"], n)?;
    let v = vector(&g["vector"], n)?;
    if n > 128 {
        let rho = &psi[1] - &psi[0];
        if psi.windows(2).all(|w| &w[1] - &w[0] == rho) {
            m.charge(n * 4)?;
            let sum = v.iter().cloned().sum::<Q>();
            let y: Vec<Q> = v
                .iter()
                .zip(&d)
                .map(|(x, a)| (a - &rho) * x + &rho * &sum)
                .collect();
            return answer(
                json!({"value":vec_json(&y),"residual":"0"}),
                json!({"slope":rho.to_string(),"sum":sum.to_string(),"multiplication":"affine"}),
                "exact",
            );
        }
    }
    if n <= 128 {
        m.charge(n * n * 2)?;
        let mut first = vec![Q::zero(); n];
        let mut second = first.clone();
        for i in 0..n {
            for j in 0..n {
                if i == j {
                    continue;
                }
                let h = &v[j] / int(i as i64 - j as i64);
                first[i] += &h;
                second[i] += h * &psi[j];
            }
        }
        let y: Vec<Q> = (0..n)
            .map(|i| &d[i] * &v[i] + &psi[i] * &first[i] - &second[i])
            .collect();
        return answer(
            json!({"value":vec_json(&y),"residual":"0"}),
            json!({"slice":n-1,"product_length":3*n-2,"multiplication":"exact"}),
            "exact",
        );
    }
    let ints = |row: &[Q]| -> Res<Vec<Z>> {
        need(
            row.iter().all(Q::is_integer),
            "large action requires integral inputs",
        )?;
        Ok(row.iter().map(Q::to_integer).collect())
    };
    let p = count(&g["precision_bits"], 1, 512)?;
    let computed = secant::action(
        &ints(&d)?,
        &ints(&psi)?,
        &ints(&v)?,
        p,
        m.max_bits,
        m.remaining(),
    )
    .map_err(|e| match e {
        secant::Error::Budget => "budget",
        _ => "capacity",
    })?;
    m.charge(computed.work)?;
    let t = Z::one() << p;
    let y: Vec<_> = computed
        .center
        .into_iter()
        .map(|z| frac(z, t.clone()))
        .collect();
    let radius = frac(computed.radius.into_iter().max().unwrap(), t);
    answer(
        json!({"value":vec_json(&y),"residual":radius.to_string()}),
        json!({"slice":n-1,"product_length":3*n-2,"multiplication":"dyadic_floor"}),
        "enclosed",
    )
}
fn compress(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let n = dim(&g["matrix"], m)?;
    let a = matrix(&g["matrix"], n)?;
    let x = coords(&g["basis"], n)?;
    let c = count(&g["center"], 0, n - 1)?;
    let d: Vec<_> = (0..n).map(|i| a[i][i].clone()).collect();
    let psi: Vec<_> = (0..n).map(|i| (&x[i] - &x[c]) * &a[i][c]).collect();
    let b = dense(&d, &psi);
    let mut matched = 0;
    let rows: Vec<Q> = (0..n)
        .map(|i| {
            (0..n)
                .map(|j| {
                    let e = (&a[i][j] - &b[i][j]).abs();
                    if e.is_zero() {
                        matched += 1
                    }
                    e
                })
                .sum()
        })
        .collect();
    answer(
        json!({"d":vec_json(&d),"psi":vec_json(&psi),"residual":rows.iter().max().unwrap().to_string()}),
        json!({"row_bounds":vec_json(&rows),"matched":matched}),
        "exact",
    )
}
fn certify(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let s = &g["operator"];
    let a = if let Some(value) = s.get("matrix") {
        exact(s, &["matrix"])?;
        let n = dim(value, m)?;
        matrix(value, n)?
    } else {
        let n = dim(&s["d"], m)?;
        let (d, psi) = parameters(s, n)?;
        dense(&d, &psi)
    };
    let n = a.len();
    let b = basis(&g["subspace"], n)?;
    let costs = &g["costs"];
    exact(costs, &["source", "compression", "action", "truncation"])?;
    let mut cost = Q::zero();
    for x in costs.as_object().unwrap().values() {
        let allowance = q(x)?;
        need(!allowance.is_negative(), "negative error allowance")?;
        cost += allowance;
    }
    let test = &g["test"];
    let margin;
    let mut sign = "unresolved";
    if *test == "positive" {
        margin = lower(&a, &b)? - &cost;
        if margin.is_positive() {
            sign = "positive";
        }
    } else if test["kind"] == "lower" {
        exact(test, &["kind", "margin"])?;
        let requested = q(&test["margin"])?;
        let mut f = congruence(&a, &b);
        add(&mut f, &(-&requested - &cost), &congruence(&eye(n), &b));
        if inertia(f)[1] == 0 {
            margin = requested;
            sign = "lower_bound";
        } else {
            margin = lower(&a, &b)? - &cost;
        }
    } else {
        exact(test, &["direction"])?;
        let v = apply(&transpose(&b), &vector(&test["direction"], b.len())?);
        let norm = dot(&v, &v);
        need(norm.is_positive(), "nonzero direction required")?;
        margin = dot(&v, &apply(&a, &v)) / norm + &cost;
        if margin.is_negative() {
            sign = "negative_direction";
        }
    }
    answer(
        json!({"sign":sign,"margin":margin.to_string()}),
        json!({"allowance":cost.to_string(),"rank":b.len()}),
        if sign == "unresolved" {
            "unresolved"
        } else {
            "exact"
        },
    )
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    match text(&g["op"])? {
        "build" => build(g, m),
        "compress" => compress(g, m),
        "apply" => action(g, m),
        "certify" => certify(g, m),
        _ => Err("unknown operator operation".into()),
    }
}
