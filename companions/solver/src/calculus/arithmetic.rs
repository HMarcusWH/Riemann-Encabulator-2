//! Prime and prime-power measures. The named source is a formal affine
//! expression until its real logarithmic derivative is independently enclosed.
use super::range::{add, enc, ln, parse, pt, scale, sub, I};
use super::*;

const WEIGHT: &str = "Lambda(nu)*(1-Legendre(nu,d))";
fn prime(p: usize) -> bool {
    p > 1 && (2..=p.isqrt()).all(|d| p % d != 0)
}
fn allowed(v: &V) -> Res<usize> {
    let d = count(v, 2, 2_000_000)?;
    need(
        d % 18480 == 9239 && d % 8 == 7 && prime(d) && [2, 3, 5, 7, 11].iter().all(|p| d % p != 0),
        "inadmissible auxiliary prime",
    )?;
    Ok(d)
}
fn legendre(n: u64, d: usize) -> i32 {
    let p = d as u64;
    let (mut a, mut e, mut v) = (n % p, (p - 1) / 2, 1);
    while e > 0 {
        if e & 1 == 1 {
            v = v * a % p
        }
        a = a * a % p;
        e >>= 1;
    }
    if v == p - 1 {
        -1
    } else {
        v as i32
    }
}
fn sum(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let named = g["weight"] == WEIGHT;
    let character = &g["character"];
    let d = if named {
        exact(character, &["modulus", "class", "d"])?;
        need(
            character["modulus"] == 18480
                && character["class"] == 1
                && g["support"] == "prime_powers"
                && g["endpoints"] == "closed",
            "named summation class or endpoints",
        )?;
        allowed(&character["d"])?
    } else {
        need(
            g["weight"] == "Lambda"
                && *character == "trivial"
                && (g["support"] == "primes" || g["support"] == "prime_powers"),
            "unregistered weight",
        )?;
        0
    };
    let (a, b) = interval(&g["domain"])?;
    need(
        a >= int(1) && b <= int(2_000_000) && (!named || a == int(1)),
        "arithmetic support",
    )?;
    let limit = b.floor().to_integer().to_usize().unwrap();
    m.charge(limit + 256)?;
    let (left, right) = match text(&g["endpoints"])? {
        "closed" => (true, true),
        "open" => (false, false),
        "left_closed" => (true, false),
        "right_closed" => (false, true),
        _ => return Err("endpoint convention".into()),
    };
    let mut total = pt(int(0));
    let mut ramp = pt(int(0));
    let mut hits = 0;
    let mut terms = Vec::new();
    for (n, p) in energy::events(limit) {
        if (named && n % 18480 != 1) || (g["support"] == "primes" && n != p) {
            continue;
        }
        let x = int(n);
        if x < a || !left && x == a || !right && x == b {
            continue;
        }
        m.charge(96)?;
        let w = if named { 1 - legendre(n, d) } else { 1 };
        let v = scale(ln(&int(p))?, int(w));
        total = add(total, v.clone());
        if named {
            ramp = add(ramp, scale(v, x.recip() - b.recip()))
        }
        terms.push((n, p, w));
        hits += 1;
    }
    let mut c = json!({"sum":enc(&total),"events":hits,"support":g["support"]});
    if named {
        c["weighted_difference"] = enc(&ramp);
        c["prime"] = json!(d)
    }
    answer(
        c,
        json!({"stream":digest(&json!(terms)),"weight":g["weight"],"endpoints":g["endpoints"]}),
        if total.0 == total.1 {
            "exact"
        } else {
            "enclosed"
        },
    )
}
// A reported width belongs to the wire interval, including outward rounding.
fn normalized(v: I) -> Res<(V, String)> {
    let value = enc(&v);
    let (a, b) = parse(&value)?;
    Ok((value, (b - a).to_string()))
}
fn normalize(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let x = q(&g["argument"])?;
    let s = q(&g["scale"])?;
    need(x.is_positive(), "positive argument")?;
    if g["sum"].is_object() {
        let src = &g["sum"];
        exact(
            src,
            &["weight", "support", "character", "domain", "endpoints"],
        )?;
        need(
            src["weight"] == WEIGHT
                && src["domain"] == json!(["1", g["argument"]])
                && s == x
                && g["centering"] == "Re(logDerivMean(d,18480,1))",
            "named centering and ramp scale",
        )?;
        let (body, w) = sum(src, m)?;
        let v = sub(
            parse(&body["weighted_difference"])?,
            scale(ln(&x)?, frac(1, 3840)),
        );
        let (offset, error) = normalized(scale(v, s.clone()))?;
        let symbol = json!({"modulus":18480,"prime":body["prime"],"s":"1","phi":3840,
            "formula":"Re((sum_xi(logDeriv(entireL(quadTwist(xi,d)))-logDeriv(entireL(xi)))-1)/phi)"});
        return answer(
            json!({"value":{"offset":offset,"coefficient":(-s).to_string(),"symbol":symbol},
            "error":error,"normalization":"xR_d(x)","numeric":false,
            "obligations":["independent_enclosure_of_logDerivMean"]}),
            json!({"source":body,"stream":w}),
            "conditional",
        );
    }
    let (value, error) = normalized(scale(sub(parse(&g["sum"])?, parse(&g["centering"])?), s))?;
    answer(
        json!({"value":value,"error":error}),
        json!({"argument":g["argument"],"sign":"subtract"}),
        if value.is_string() {
            "exact"
        } else {
            "enclosed"
        },
    )
}
pub(super) fn gamma() -> Res<I> {
    // Signed first omitted harmonic correction (B16 < 0).
    let n = 128;
    let mut h = (1..=n).map(|k| frac(1, k)).sum::<Q>() - frac(1, 2 * n);
    for (j, b) in [
        frac(1, 6),
        frac(-1, 30),
        frac(1, 42),
        frac(-1, 30),
        frac(5, 66),
        frac(-691, 2730),
        frac(7, 6),
    ]
    .into_iter()
    .enumerate()
    {
        let k = 2 * j + 2;
        h += b / (int(k) * int(n).pow(k as i32))
    }
    Ok(sub(
        (&h - frac(3617, 8160) / int(n).pow(16), h),
        ln(&int(n))?,
    ))
}
pub(super) fn ramp(x: &Q, m: &mut Meter) -> Res<(I, I)> {
    need(x >= &int(1) && x <= &int(100_000), "literal ramp domain")?;
    let n = x.floor().to_integer().to_usize().unwrap();
    m.charge(1024 + n)?;
    let mut sum = pt(int(0));
    for (a, p) in energy::events(n) {
        m.charge(96)?;
        sum = add(sum, scale(ln(&int(p))?, x / int(a) - int(1)))
    }
    let center = scale(sub(sub(ln(x)?, pt(int(1))), gamma()?), x.clone());
    Ok((sum, center))
}
fn rate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let d = allowed(&g["prime"])?;
    let eps = q(&g["epsilon"])?;
    let k = q(&g["rate_constant"])?;
    need(
        eps > int(0) && !k.is_negative(),
        "positive epsilon and nonnegative constant",
    )?;
    let exp = frac(3, 2) + int(3) * &eps;
    let supplier = &g["supplier"];
    let mut inequality = json!({"lhs":"abs(G(Y))^3","exponent":exp.to_string(),"coefficient":k.pow(3).to_string(),"factor":"1+E_weighted(d,Y)"});
    if g["weight"] == WEIGHT {
        need(
            *supplier == "exists_fixed_d_K_before_late_Y"
                && g["onset"] == "depends_on(d,epsilon,K)"
                && g["domain"] == "eventually",
            "rate quantifiers or onset",
        )?;
        let ob = json!([{"name":"weighted_rate","epsilon":g["epsilon"],"d":d,"rate_constant":g["rate_constant"],"onset":g["onset"],"energy":"positive_part_xR_d_dx/x^2","quantifiers":supplier}]);
        return answer(
            json!({"inequality":inequality,"obligations":ob}),
            json!({"weight":WEIGHT,"scope":"eventual"}),
            "conditional",
        );
    }
    exact(supplier, &["prime", "energy"])?;
    let y = q(&g["domain"])?;
    let onset = q(&g["onset"])?;
    let energy = q(&supplier["energy"])?;
    need(
        g["weight"] == "synthetic"
            && supplier["prime"] == d
            && !energy.is_negative()
            && y >= onset
            && onset >= int(1),
        "finite supplier",
    )?;
    let rhs = k.pow(3) * moment::ratpow(&y, &exp)? * (int(1) + energy);
    let (p, r) = ramp(&y, m)?;
    let v = sub(p, r);
    let lower = if v.0 <= int(0) && v.1 >= int(0) {
        int(0)
    } else {
        v.0.abs().min(v.1.abs())
    };
    let upper = v.0.abs().max(v.1.abs());
    let cube = (lower.pow(3), upper.pow(3));
    inequality["rhs"] = json!(rhs.to_string());
    inequality["lhs_enclosure"] = enc(&cube);
    inequality["holds"] = if cube.1 <= rhs {
        json!(true)
    } else if cube.0 > rhs {
        json!(false)
    } else {
        V::Null
    };
    let state = if inequality["holds"].is_null() {
        "unresolved"
    } else {
        "enclosed"
    };
    answer(
        json!({"inequality":inequality,"rhs":rhs.to_string(),"obligations":[]}),
        json!({"scope":"single_synthetic","G":enc(&v),"prime":d}),
        state,
    )
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    match text(&g["op"])? {
        "sum" => sum(g, m),
        "normalize" => normalize(g, m),
        "rate" => rate(g, m),
        _ => {
            let b = q(&g["beta"])?;
            need(
                b > frac(1, 2)
                    && b < int(1)
                    && g["weight"] == WEIGHT
                    && g["class"] == json!({"modulus":18480,"d":9239,"nu":1})
                    && g["primes"] == "all_admissible"
                    && g["quantifiers"] == "forall_beta_forall_d_eventually_x",
                "universal prime premise",
            )?;
            let u = &b - frac(1, 2);
            let ob = json!([{"name":"PrincipalWeightedUpper","beta":g["beta"],"primes":"all_admissible","weight":WEIGHT}]);
            answer(
                json!({"inequality":{"lhs":"R_d(x)","direction":"<=","exponent":(b-int(1)).to_string()},
                "onset":"depends_on(d,beta)","obligations":ob}),
                json!({"energy_exponent":(int(3)*&u).to_string(),"energy_factor":(int(2)*u).recip().to_string(),"class":g["class"]}),
                "conditional",
            )
        }
    }
}
