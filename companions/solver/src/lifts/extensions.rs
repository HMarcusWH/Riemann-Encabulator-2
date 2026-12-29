//! Two explicit comparisons. A predicted order is conditional arithmetic.
//! Augmentation uses a degree-zero rank-one algebra in positive arities.
use super::*;

pub(super) fn field(s: &V) -> Res<System> {
    exact(
        s,
        &[
            "kind",
            "ring",
            "prime",
            "exponent",
            "degree",
            "order",
            "comparison",
        ],
    )?;
    let p = s["prime"].as_u64().ok_or("prime")?;
    let e = s["exponent"].as_u64().ok_or("field exponent")?;
    let n = s["degree"].as_u64().ok_or("degree")?;
    require(
        s["ring"] == "Z"
            && (2..=251).contains(&p)
            && (2..p).all(|d| p % d != 0)
            && (1..=8).contains(&e)
            && (1..=64).contains(&n),
        "prime power or degree",
    )?;
    require(
        matches!(
            s["comparison"].as_str(),
            Some("conditional" | "unconditional")
        ),
        "comparison",
    )?;
    let q = Z::from(p).pow(e as u32);
    let order = if n % 2 == 0 {
        Z::one()
    } else {
        q.pow(n.div_ceil(2) as u32) - 1
    };
    require(order.bits() <= 128, "order range")?;
    let proposed = integer(&s["order"])?;
    require(proposed > Z::zero(), "positive order")?;
    Ok(System {
        names: vec!["predicted_order".into()],
        rows: vec![
            (vec![Z::one()], order, Z::zero()),
            (vec![Z::one()], proposed, Z::zero()),
        ],
    })
}

pub(super) fn augmentation(s: &V) -> Res<System> {
    exact(
        s,
        &["kind", "ring", "scalars", "products", "weight", "degree"],
    )?;
    let binary = s["scalars"] == "F2";
    require(
        s["ring"] == "Z"
            && (binary || s["scalars"] == "Q")
            && s["degree"] == 0
            && matches!(s["weight"].as_i64(), Some(-128..=0)),
        "strict filtered algebra",
    )?;
    let data = array(&s["products"])?;
    require((1..=7).contains(&data.len()), "arity window")?;
    let coeffs = vector(&s["products"], data.len())?;
    require(
        coeffs.iter().all(|z| {
            if binary {
                z.is_one() || z.is_zero()
            } else {
                z.bits() <= 16
            }
        }),
        "coefficient",
    )?;
    // The value in arity n+1 is the n-th power of the binary constant.
    let mut rows = vec![(vec![Z::one()], Z::one(), Z::zero())];
    let mut expected = Z::one();
    for a in &coeffs {
        expected *= &coeffs[0];
        rows.push((vec![expected.clone()], a.clone(), Z::zero()));
    }
    Ok(System {
        names: vec!["unary_identity".into()],
        rows,
    })
}
