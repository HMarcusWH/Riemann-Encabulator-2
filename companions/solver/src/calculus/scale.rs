use super::*;

// Fixed-point nonnegative series. u <= 1/3, hence each floor costs
// < 1 unit and the propagated error contracts by at least 8/9.
// The omitted tail is <= 2 u^(2n+1)/((2n+1)(1-u^2)) < 1 grid unit.
fn series(a: &Z, b: &Z, p: usize) -> Z {
    let u = ((a - b) << p) / (a + b);
    let square = (&u * &u) >> p;
    let mut power = u;
    let mut total = Z::zero();
    for i in 0..(p / 3 + 2) {
        total += &power / (2 * i + 1);
        power = (power * &square) >> p;
    }
    total << 1
}

/// Guard bits protect the outward dyadic projection at small arguments.
pub(super) fn log(x: &Q, bits: usize) -> Res<(Q, Q)> {
    need(x.is_positive(), "logarithm needs a positive argument")?;
    if x.is_one() {
        return Ok((Q::zero(), Q::zero()));
    }
    if x < &Q::one() {
        let (a, b) = log(&x.recip(), bits)?;
        return Ok((-b, -a));
    }
    let p = bits + 48;
    let (a, b) = (x.numer(), x.denom());
    let mut k = (a.bits() - b.bits()) as usize;
    if a < &(b << k) {
        k -= 1;
    }
    let v = series(a, &(b << k), p) + series(&Z::from(2), &Z::one(), p) * k;
    let err = (k + 1) * 16 * (p / 3 + 3);
    let t = Z::one() << p;
    Ok((frac(v.clone(), t.clone()), frac(v + err, t)))
}

fn window(g: &V, p: usize) -> Res<Evaluation> {
    let r = count(&g["level"], 2, 2_000_000)? as u64;
    let n = count(&g["n"], 1, 1_000_000)?;
    let (y, x) = (r * r, r * r * r);
    let (l, h) = log(&int(r), p)?;
    let (a, b) = (&l * int(2), &h * int(2));
    let (c, d) = (&l * int(3), &h * int(3));
    let k = a.pow(4).ceil().to_integer().to_u64().ok_or("capacity")?;
    let (al, ah) = (int(x) / d.pow(2), int(x) / c.pow(2));
    need(
        b.pow(4).ceil() == int(k)
            && (al >= int(y)) == (ah >= int(y))
            && (a >= int(n + 2)) == (b >= int(n + 2))
            && (a >= int(2)) == (b >= int(2))
            && (c >= int(4) && al >= int(2)) == (d >= int(4) && ah >= int(2)),
        "window unresolved",
    )?;
    let raw = (a >= int(2)).then(|| k - 4);
    answer(
        json!({"Y":y,"X":x,"A":dyadic(&al,&ah,p),"aperture":dyadic(&a,&b,p),
        "raw_cutoff":raw,"cutoff":k,"dimension":2*k+1,"contained":al>=int(y),
        "aperture_ok":a>=int(n+2),"green_ok":c>=int(4)&&al>=int(2)}),
        json!({"log_level":bounds(&l,&h),"terms":(p+48)/3+2,"guard":48}),
        "enclosed",
    )
}

fn power(g: &V, p: usize, m: &mut Meter) -> Res<Evaluation> {
    let (x, e) = (q(&g["base"])?, q(&g["exponent"])?);
    let d = e
        .denom()
        .to_u32()
        .filter(|d| *d <= 128)
        .ok_or("unsupported root order")?;
    let j = e
        .numer()
        .to_i32()
        .filter(|n| n.unsigned_abs() <= 1024)
        .ok_or("unsupported exponent")?;
    need(
        !(x.is_negative() && d % 2 == 0 || x.is_zero() && j <= 0),
        "undefined real power",
    )?;
    let size = (x.numer().bits().max(x.denom().bits()) as usize) * (j.unsigned_abs() as usize)
        + p * d as usize;
    need(size <= m.max_bits, "capacity")?;
    m.charge(size.div_ceil(8))?;
    let z = x.pow(j);
    let t = Z::one() << p;
    let mag = z.abs();
    let scaled = mag.numer().clone() << (p * d as usize);
    let root = (&scaled / mag.denom()).nth_root(d);
    let exact = root.pow(d) * mag.denom() == scaled;
    let (u, v) = (
        frac(root.clone(), t.clone()),
        frac(&root + usize::from(!exact), t),
    );
    let pair = if z.is_negative() {
        bounds(&-v, &-u)
    } else {
        bounds(&u, &v)
    };
    answer(
        json!({"enclosure":pair}),
        json!({"root":root.to_string(),"degree":d,"tie":exact}),
        if exact { "exact" } else { "enclosed" },
    )
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let p = count(&g["precision_bits"], 1, 512)?;
    match text(&g["op"])? {
        "window" => window(g, p),
        "log" => {
            let x = q(&g["argument"])?;
            let (lo, hi) = log(&x, p)?;
            answer(
                json!({"enclosure":dyadic(&lo,&hi,p)}),
                json!({"terms":(p+48)/3+2,"guard":48,"remainder":(&hi-&lo).to_string()}),
                if lo == hi { "exact" } else { "enclosed" },
            )
        }
        "power" => power(g, p, m),
        "ceil" | "floor" => {
            let expr = &g["expression"];
            let (a, b) = if expr.is_array() {
                interval(expr)?
            } else {
                (q(expr)?, q(expr)?)
            };
            let round = |x: Q| {
                if g["op"] == "ceil" {
                    x.ceil()
                } else {
                    x.floor()
                }
            };
            let (lo, hi) = (round(a), round(b));
            if lo != hi {
                let left = lo.to_integer().to_i64().ok_or("capacity")?;
                let right = hi.to_integer().to_i64().ok_or("capacity")?;
                return answer(
                    json!({"integer":null, "reason":"different_endpoint_integers"}),
                    json!({"endpoints":[left,right]}),
                    "unresolved",
                );
            }
            answer(
                json!({"integer":lo.to_integer().to_i64().ok_or("capacity")?}),
                json!({"tie":expr.as_str()==Some(lo.to_string().as_str())}),
                "exact",
            )
        }
        _ => Err("unknown scale operation".into()),
    }
}
