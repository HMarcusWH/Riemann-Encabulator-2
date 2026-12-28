//! Rational five-term and 22-term relation dictionaries, with optional
//! good-reduction witnesses for a common list of primes.
use super::*;
fn template(x: &[Q]) -> Res<Vec<(i64, Q)>> {
    let one = Q::one();
    let mut terms = vec![];
    match x {
        [a, b] => {
            let u = &one - a;
            let v = &one - b;
            terms.extend([
                (1, a.clone()),
                (-1, b.clone()),
                (1, b / a),
                (-1, b * &u / (a * &v)),
                (1, u / v),
            ]);
        }
        [a, b, c] => {
            let u = (0..3)
                .map(|i| &one + (&x[(i + 2) % 3] - &one) * &x[i])
                .collect::<Vec<_>>();
            require(
                !u.iter().any(Zero::is_zero),
                "singular 22-term specialization",
            )?;
            for i in 0..3 {
                let (p, q, r) = (&x[i], &x[(i + 1) % 3], &x[(i + 2) % 3]);
                let (v, w) = (&u[i], &u[(i + 2) % 3]);
                terms.extend([
                    (1, v.clone()),
                    (1, v / r / p),
                    (1, w / v / q),
                    (-1, v / r),
                    (1, -w * p / v),
                    (-1, w / v / q / r),
                    (1, p.clone()),
                ]);
            }
            terms.push((1, -a * b * c));
        }
        _ => return Err("five-term takes two inputs, 22-term takes three".into()),
    }
    require(
        !terms.iter().any(|(_, v)| v.is_one() || v.is_zero()),
        "inadmissible specialized symbol",
    )?;
    Ok(terms)
}
fn letter(v: &Value, m: &Meter) -> Res<Q> {
    let t = rat(v, m)?;
    require(
        t.numer().bits().max(t.denom().bits()) <= 512,
        "wide alphabet input",
    )?;
    require(!t.is_zero() && !t.is_one(), "symbol equals zero or one")?;
    Ok(t)
}
fn places(g: &Value, rows: &[&Key], m: &mut Meter) -> Res<Value> {
    let mut out = vec![];
    let mut previous = 1_u64;
    for x in arr(&g["places"], 16)? {
        let p = x
            .as_u64()
            .filter(|t| *t <= 65521 && *t > previous)
            .ok_or("ordered small prime list required")?;
        m.charge(255 + rows.len() * 16)?;
        require(
            !(2..).take_while(|i| i * i <= p).any(|i| p % i == 0),
            "composite place",
        )?;
        previous = p;
        let mut seen = Set::new();
        let mut residues = vec![];
        for key in rows {
            let Key::Symbol(label) = key else {
                return Err("nonsymbol key".into());
            };
            let t = Q::from_str(label).map_err(|_| "invalid letter")?;
            let d = (t.denom() % p).to_u64().ok_or("invalid denominator")?;
            require(d != 0, "pole at specialization")?;
            let mut num = (t.numer() % p)
                .to_i64()
                .ok_or("invalid numerator")?
                .rem_euclid(p as i64) as u64;
            let (mut k, mut b) = (p - 2, d);
            while k > 0 {
                if k % 2 == 1 {
                    num = num * b % p;
                }
                b = b * b % p;
                k /= 2;
            }
            require(num > 1, "specialization at zero or one")?;
            seen.insert(num);
            residues.push(num);
        }
        out.push(json!({"prime":p,"distinct":seen.len(),"residues_sha256":hash(json!(residues).to_string())}));
    }
    Ok(Value::Array(out))
}
pub(super) fn run(g: &Value, m: &mut Meter, replay: Option<&Value>) -> Res<Value> {
    if g.get("places").is_some() {
        fields(g, &["weight", "tuples", "target", "columns", "places"])?;
    } else {
        fields(g, &["weight", "tuples", "target", "columns"])?;
    }
    let n = match g["weight"].as_u64() {
        Some(2) => 2,
        Some(3) => 3,
        _ => return Err("unsupported weight".into()),
    };
    let mut cols = vec![];
    for row in arr(&g["tuples"], 64)? {
        m.charge(250)?;
        let v = list(row, n)?
            .iter()
            .map(|t| letter(t, m))
            .collect::<Res<Vec<_>>>()?;
        let mut col = Col::new();
        for (s, x) in template(&v)? {
            require(
                x.numer().bits().max(x.denom().bits()) <= m.max_bits as u64,
                "symbol bit limit",
            )?;
            add_to(&mut col, Key::Symbol(x.to_string()), s);
        }
        cols.push(col);
    }
    let mut target = Col::new();
    for t in arr(&g["target"], 1024)? {
        m.charge(3)?;
        let pair = list(t, 2)?;
        let x = letter(&pair[0], m)?;
        let a = pair[1]
            .as_i64()
            .filter(|x| {
                x.unsigned_abs() <= 1_000_000 && *x != 0 && Z::from(*x).bits() <= m.max_bits as u64
            })
            .ok_or("invalid multiplicity")?;
        add_to(&mut target, Key::Symbol(x.to_string()), a);
    }
    let eq = Equation::new(&cols, &target);
    let mut result = eq.answer(g, m, replay)?;
    if g.get("places").is_some() {
        result["proof"]["specializations"] = places(g, &eq.rows, m)?;
    }
    Ok(result)
}
