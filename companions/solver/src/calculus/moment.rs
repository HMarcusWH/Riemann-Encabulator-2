//! Exact atomic sums and integration of finite polynomial/power data.
use super::*;
use std::collections::BTreeSet;

pub(super) fn ratpow(x: &Q, e: &Q) -> Res<Q> {
    let d = e
        .denom()
        .to_u32()
        .filter(|d| *d <= 128)
        .ok_or("unsupported root")?;
    let j = e
        .numer()
        .to_i32()
        .filter(|n| n.unsigned_abs() <= 256)
        .ok_or("unsupported power")?;
    need(
        (x >= &Q::zero() || d % 2 == 1) && !(x.is_zero() && j < 0),
        "undefined power",
    )?;
    let a = x.numer().abs().nth_root(d);
    let b = x.denom().nth_root(d);
    need(
        a.pow(d) == x.numer().abs() && b.pow(d) == *x.denom(),
        "root is not rational",
    )?;
    Ok(frac(a * x.signum().to_integer(), b).pow(j))
}
pub(super) fn integral(a: &Q, b: &Q, e: &Q) -> Res<(Q, Q)> {
    let n = e + Q::one();
    if n.is_zero() {
        need(a.is_positive(), "logarithmic singularity")?;
        scale::log(&(b / a), 96)
    } else {
        need(
            e.is_integer() || !a.is_negative(),
            "fractional power on negative interval",
        )?;
        need(!e.is_negative() || a.is_positive(), "singular power")?;
        let y = (ratpow(b, &n)? - ratpow(a, &n)?) / n;
        Ok((y.clone(), y))
    }
}
pub(super) fn add_scaled(pair: &mut (Q, Q), a: &Q, (x, y): (Q, Q)) {
    if a.is_negative() {
        pair.0 += a * y;
        pair.1 += a * x;
    } else {
        pair.0 += a * x;
        pair.1 += a * y;
    }
}
fn monomial(v: &V) -> Res<(Q, Q)> {
    exact(v, &["kind", "coefficient", "exponent"])?;
    need(v["kind"] == "power", "expected a power model")?;
    Ok((q(&v["coefficient"])?, q(&v["exponent"])?))
}
fn factors(g: &V) -> Res<Vec<(&V, Q)>> {
    match text(&g["op"])? {
        "mixed" => {
            let p = array(&g["powers"])?;
            need(p.len() == 2, "two powers required")?;
            Ok(vec![(&g["left"], q(&p[0])?), (&g["right"], q(&p[1])?)])
        }
        op => {
            let p = q(&g["p"])?;
            if op == "signed" {
                need(
                    g["convention"] == "integer" && p.is_integer()
                        || g["convention"] == "signed_power" && p.is_positive(),
                    "integer power or strictly positive signed power required",
                )?;
            }
            if op == "positive" {
                need(p >= Q::one(), "positive moment needs p >= 1")?;
            }
            Ok(vec![(&g["function"], p)])
        }
    }
}
fn adjusted(x: Q, op: &V, convention: &V, p: &Q) -> Res<Q> {
    need(p >= &Q::zero() && p <= &int(64), "unsupported moment power")?;
    if *op == "absolute" {
        ratpow(&x.abs(), p)
    } else if *op == "positive" {
        ratpow(&x.max(Q::zero()), p)
    } else if *convention == "signed_power" {
        Ok(x.signum() * ratpow(&x.abs(), p)?)
    } else {
        ratpow(&x, p)
    }
}
fn atomic(g: &V, a: &Q, b: &Q, m: &mut Meter) -> Res<Evaluation> {
    let measure = &g["measure"];
    exact(measure, &["kind", "atoms", "normalization"])?;
    need(
        measure["normalization"] == "mass",
        "unknown mass normalization",
    )?;
    let atoms = array(&measure["atoms"])?;
    need(
        !atoms.is_empty() && atoms.len() <= 1024,
        "atomic support size",
    )?;
    m.charge(atoms.len() * 64)?;
    let f = factors(g)?;
    let weight = q(&g["weight"])?;
    let mut labels = BTreeSet::new();
    let mut sum = Q::zero();
    let mut terms = Vec::new();
    for (i, t) in atoms.iter().enumerate() {
        exact(t, &["label", "x", "weight"])?;
        let name = text(&t["label"])?;
        need(
            !name.is_empty() && name.len() <= 64 && labels.insert(name),
            "duplicate support label",
        )?;
        let x = q(&t["x"])?;
        need(a <= &x && &x <= b, "atom outside window")?;
        let normalized = g["op"] == "positive";
        need(
            !normalized || x.is_positive(),
            "positive normalization needs x>0",
        )?;
        let mut term = &weight * q(&t["weight"])?;
        for (v, p) in &f {
            let (c, e) = if v["kind"] == "observations" {
                exact(v, &["kind", "values"])?;
                let xs = array(&v["values"])?;
                need(xs.len() == atoms.len(), "one observation per label")?;
                (q(&xs[i])?, int(0))
            } else {
                monomial(v)?
            };
            term *= if normalized {
                // A raw observation is c*x^0. Combine exponents before taking
                // roots so that e.g. f(x)=sqrt(x) at x=2 stays exact.
                need(p <= &int(64), "unsupported moment power")?;
                let e = e - frac(1, 2);
                if !c.is_positive() {
                    Q::zero()
                } else if (&e * int(2)).is_integer() {
                    let square = c.pow(2) * ratpow(&x, &(e * int(2)))?;
                    ratpow(&square, &(p / int(2)))?
                } else {
                    ratpow(&c, p)? * ratpow(&x, &(e * p))?
                }
            } else {
                let value = c * ratpow(&x, &e)?;
                adjusted(value, &g["op"], &g["convention"], p)?
            };
        }
        terms.push(term.to_string());
        sum += term;
    }
    answer(
        json!({"moment":sum.to_string(),"measure":"atomic_v1","remainder":"0"}),
        json!({"terms":terms}),
        "exact",
    )
}
fn interval_output(pair: (Q, Q), measure: &V, w: V) -> Res<Evaluation> {
    let (a, b) = pair;
    if a == b {
        answer(
            json!({"moment":a.to_string(),"measure":measure,"remainder":"0"}),
            w,
            "exact",
        )
    } else {
        let enclosure = dyadic(&a, &b, 96);
        let (u, v) = interval(&enclosure)?;
        answer(
            json!({"moment":enclosure,"measure":measure,"remainder":(v-u).to_string()}),
            w,
            "enclosed",
        )
    }
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    m.charge(128)?;
    let measure = &g["measure"];
    if g["function"]["kind"] == "literalG-v1" {
        exact(&g["function"], &["kind"])?;
        need(
            g["op"] == "positive" && g["p"] == "2" && measure == "dx/x" && g["weight"] == "1",
            "literal positive specialization",
        )?;
        let e = energy::integrate(&g["window"], m)?;
        let pair = energy::pair(&e.positive);
        let (lo, hi) = interval(&pair)?;
        return answer(
            json!({"moment":pair,"measure":measure,"remainder":(hi-lo).to_string()}),
            json!({"normalization":"divide_by_sqrt_x","cells":e.cells}),
            "enclosed",
        );
    }
    let (a, b) = interval(&g["window"])?;
    if measure["kind"] == "atomic_v1" {
        return atomic(g, &a, &b, m);
    }
    let mut exponent = match text(measure)? {
        "dx" => int(0),
        "dx/x" => int(-1),
        "dx/x^2" => int(-2),
        _ => return Err("unknown measure".into()),
    };
    need(exponent.is_zero() || a.is_positive(), "singular measure")?;
    let mut coefficient = q(&g["weight"])?;
    let mut polynomial = vec![Q::one()];
    let mut rate = Q::zero();
    for (v, p) in factors(g)? {
        if v["kind"] == "polynomial" || v["kind"] == "exp_poly" {
            let exp = v["kind"] == "exp_poly";
            if exp {
                exact(v, &["kind", "coefficients", "rate"])?;
                rate += q(&v["rate"])? * &p;
            } else {
                exact(v, &["kind", "coefficients"])?;
            }
            let coefficients = array(&v["coefficients"])?;
            need(
                !coefficients.is_empty()
                    && coefficients.len() <= 17
                    && p.is_integer()
                    && p >= int(0)
                    && p <= int(16),
                "polynomial degree or power",
            )?;
            let mut row = coefficients.iter().map(q).collect::<Res<Vec<_>>>()?;
            if g["op"] == "positive" || g["op"] == "absolute" || g["convention"] == "signed_power" {
                let sign = poly_sign(&row, &a, &b)?;
                if sign < 0 {
                    if g["op"] == "positive" {
                        row = vec![Q::zero()];
                    } else {
                        row.iter_mut().for_each(|x| *x = -x.clone());
                        if g["convention"] == "signed_power" {
                            coefficient = -coefficient;
                        }
                    }
                }
            }
            for _ in 0..p.to_integer().to_usize().unwrap() {
                m.charge(polynomial.len() * row.len())?;
                let mut next = vec![Q::zero(); polynomial.len() + row.len() - 1];
                for (i, x) in polynomial.iter().enumerate() {
                    for (j, y) in row.iter().enumerate() {
                        next[i + j] += x * y;
                    }
                }
                polynomial = next;
            }
        } else {
            let (c, e) = monomial(v)?;
            need(
                !a.is_negative()
                    || e.is_zero()
                    || (e.is_integer()
                        && p.is_integer()
                        && (g["op"] == "mixed" || g["convention"] == "integer")),
                "split at zero",
            )?;
            coefficient *= adjusted(c, &g["op"], &g["convention"], &p)?;
            exponent += e * p;
        }
    }
    if g["op"] == "positive" {
        need(a.is_positive(), "positive normalization needs x>0")?;
        exponent -= q(&g["p"])? / int(2);
    }
    let mut result = (Q::zero(), Q::zero());
    let mut terms = vec![];
    for (i, c) in polynomial.iter().enumerate() {
        if c.is_zero() {
            continue;
        }
        let e = &exponent + int(i);
        let k = &coefficient * c;
        m.charge(64)?;
        let term = if rate.is_zero() {
            integral(&a, &b, &e)?
        } else {
            exp_integral(&a, &b, &e, &rate, m)?
        };
        add_scaled(&mut result, &k, term);
        terms.push(json!([k.to_string(), e.to_string()]));
    }
    interval_output(
        result,
        measure,
        json!({"terms":terms,"rate":rate.to_string()}),
    )
}

// Power coefficients around the left endpoint. Nonnegative (respectively
// nonpositive) coefficients certify the sign over the entire interval.
fn poly_sign(row: &[Q], a: &Q, b: &Q) -> Res<i32> {
    for (origin, dir) in [(a, 1), (b, -1)] {
        let mut v = row.to_vec();
        for j in 1..v.len() {
            for i in (j..v.len()).rev() {
                let delta = &v[i] * origin;
                v[i - 1] += delta;
            }
        }
        if dir < 0 {
            for x in v.iter_mut().skip(1).step_by(2) {
                *x = -x.clone();
            }
        }
        if v.iter().all(|x| !x.is_negative()) {
            return Ok(1);
        }
        if v.iter().all(|x| !x.is_positive()) {
            return Ok(-1);
        }
    }
    Err("split polynomial at a sign change".into())
}

pub(super) fn exponential(x: &Q) -> Res<(Q, Q)> {
    need(x.abs() <= int(16), "exponential argument outside [-16,16]")?;
    let mut sum = Q::one();
    let mut term = Q::one();
    let z = x.abs();
    for j in 1..=144 {
        term = term * &z / int(j);
        sum += &term;
    }
    let tail = &term * &z / (int(145) - &z);
    if x.is_negative() {
        Ok(((&sum + tail).recip(), sum.recip()))
    } else {
        Ok((sum.clone(), sum + tail))
    }
}
pub(super) fn exp_integral(a: &Q, b: &Q, n: &Q, rate: &Q, m: &mut Meter) -> Res<(Q, Q)> {
    need(
        n.is_integer() && n >= &int(0) && n <= &int(32) && !rate.is_zero(),
        "exponential polynomial degree",
    )?;
    m.charge(512)?;
    let factor = |x: &Q| {
        let mut y = rate.recip();
        for j in 1..=n.to_integer().to_i32().unwrap() {
            y = (x.pow(j) - int(j) * y) / rate;
        }
        y
    };
    let mut out = (Q::zero(), Q::zero());
    for (x, sign) in [(a, -1), (b, 1)] {
        add_scaled(
            &mut out,
            &(int(sign) * factor(x)),
            exponential(&(x * rate))?,
        );
    }
    Ok(out)
}

pub(super) fn growth(g: &V, m: &mut Meter) -> Res<Evaluation> {
    m.charge(96)?;
    match text(&g["op"])? {
        "holder" => {
            let f = array(&g["functions"])?;
            need(
                f.len() == 2 && g["measure"] == "unit_mass",
                "two functions on unit mass",
            )?;
            let p = q(&g["p"])?;
            if p == Q::one() {
                need(g["dual"] == "supremum", "missing supremum")?;
            } else {
                need(
                    p > Q::one() && q(&g["dual"])? == &p / (&p - Q::one()),
                    "not conjugate",
                )?;
            }
            let b = array(&g["bounds"])?;
            need(
                b.len() == 2 && q(&b[0])? >= q(&f[0])?.abs() && q(&b[1])? >= q(&f[1])?.abs(),
                "invalid norm bound",
            )?;
            answer(
                json!({"upper":(q(&b[0])?*q(&b[1])?).to_string()}),
                json!({"dual":g["dual"]}),
                "exact",
            )
        }
        "envelope" => {
            let (a, b) = interval(&g["window"])?;
            let t = q(&g["exponents"])?;
            if g["model"] == "strip_envelope" {
                // Retain the quantified constant. A finite sample of G
                // cannot instantiate the uniform strip coefficient.
                need(
                    a >= int(2)
                        && a < b
                        && t > int(1) / int(2)
                        && t < int(1)
                        && g["side"] == "positive"
                        && g["bounds"] == "exists_C(beta,sigma)",
                    "strip envelope, coefficient or onset",
                )?;
                let power = int(2) * &t - int(1);
                let assumption = json!({"name":"absolute_strip_envelope","sigma":g["exponents"],
                    "constant":g["bounds"],"onset":"2"});
                return answer(
                    json!({"side":"positive","upper":{"quantity":"integral_positive_G_squared_dx/x^2",
                    "coefficient":"C(beta,sigma)^2","primitive":"x^p/p","p":power.to_string(),
                    "endpoints":g["window"]},"obligations":[assumption]}),
                    json!({"integrand_power":(power-int(1)).to_string(),"numeric_constant":false}),
                    "conditional",
                );
            }
            let c = q(&g["bounds"])?;
            need(
                a.is_positive() && !t.is_negative() && !c.is_negative(),
                "invalid envelope",
            )?;
            need(
                (g["model"] == "positive_power" && g["side"] == "positive")
                    || (g["model"] == "absolute_power" && g["side"] == "absolute"),
                "side not established",
            )?;
            let (lo, hi) = integral(&a, &b, &(int(2) * t - Q::one()))?;
            answer(
                json!({"upper":dyadic(&(lo*c.pow(2)),&(hi*c.pow(2)),96),"side":g["side"]}),
                json!({"coefficient":c.to_string()}),
                "enclosed",
            )
        }
        "displacement" => {
            let k = q(&g["kappa"])?;
            need(
                g["model"] == "literal"
                    && k >= int(0)
                    && q(&g["coefficient"])?.is_positive()
                    && g["quantifiers"] == json!(["fixed_coefficient", "all_late_windows"])
                    && g["suppliers"] == json!(["cofinal_upper", "eventual_lower"]),
                "incomplete displacement premises",
            )?;
            answer(
                json!({"implication":{"displacement_at_most":(k/int(3)).to_string()},"obligations":g["suppliers"]}),
                json!({"fixed":g["coefficient"]}),
                "conditional",
            )
        }
        "compare" => {
            let xs = array(&g["bounds"])?;
            need(
                xs.len() == 2
                    && g["quantifiers"] == "finite"
                    && g["exponents"] == json!(["0", "0"]),
                "common finite units required",
            )?;
            let margin = q(&xs[1])? - q(&xs[0])?;
            let yes = match text(&g["relation"])? {
                "lt" => margin.is_positive(),
                "le" => !margin.is_negative(),
                _ => return Err("expected lt or le".into()),
            };
            answer(
                json!({"margin":margin.to_string(),"verdict":yes}),
                json!({"relation":g["relation"]}),
                "exact",
            )
        }
        _ => Err("unknown bound".into()),
    }
}
