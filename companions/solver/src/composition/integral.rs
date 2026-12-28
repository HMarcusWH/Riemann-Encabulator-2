//! The integer weight a+b*n+c*|n| is ordered on both rays. Replace equal
//! triples by a common rank for Smith selection only. Comparing ranks alone
//! would incorrectly allow crossings. Check the actual partial order first.
use super::*;
use crate::{schur, Meter};

type Level = (i64, i64, i64);

fn coeff(x: &V) -> Res<i64> {
    x.as_i64()
        .filter(|a| a.unsigned_abs() <= 1_000_000_000)
        .ok_or("invalid filtration coefficient".into())
}
fn levels(s: &V) -> Res<Vec<Vec<Level>>> {
    let w = array(&s["weights"])?;
    need((2..=16).contains(&w.len()), "degree count")?;
    let idx = &s["index"];
    if !idx.is_null() {
        exact(idx, &["assembly", "absolute", "linear"])?;
        need(
            matches!(
                idx["assembly"].as_str(),
                Some("product" | "direct_sum" | "completion")
            ) && array(&idx["absolute"])?.len() == w.len()
                && array(&idx["linear"])?.len() == w.len(),
            "index shape",
        )?;
    }
    let mut result = vec![];
    for (j, a) in w.iter().enumerate() {
        let row = array(a)?;
        need(row.len() <= 32, "rank")?;
        if !idx.is_null() {
            for name in ["absolute", "linear"] {
                need(array(&idx[name][j])?.len() == row.len(), "slope shape")?;
            }
        }
        let mut keys = vec![];
        for (i, x) in row.iter().enumerate() {
            // Lexicographic (base,abs,linear) is a linear extension.
            keys.push(if idx.is_null() {
                (coeff(x)?, 0, 0)
            } else {
                (
                    coeff(x)?,
                    coeff(&idx["absolute"][j][i])?,
                    coeff(&idx["linear"][j][i])?,
                )
            });
        }
        result.push(keys);
    }
    Ok(result)
}
fn filtered(a: &V, from: &[Level], to: &[Level]) -> Res<()> {
    let rows = array(a)?;
    need(rows.len() == to.len(), "target rank")?;
    for (row, &(y, d, e)) in rows.iter().zip(to) {
        let entries = array(row)?;
        need(entries.len() == from.len(), "source rank")?;
        for (v, &(x, b, c)) in entries.iter().zip(from) {
            need(
                v == "0" || (y >= x && d - b >= (e - c).abs()),
                "filtration crossing",
            )?;
        }
    }
    Ok(())
}

pub(super) fn normalize(s: &V) -> Res<V> {
    let mut input = s.clone();
    input
        .as_object_mut()
        .and_then(|o| o.remove("index"))
        .ok_or("missing index")?;
    let w = levels(s)?;
    let order: Vec<Level> = w
        .iter()
        .flatten()
        .copied()
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    input["weights"] = json!(w
        .iter()
        .map(|r| r
            .iter()
            .map(|key| order.partition_point(|x| x < key))
            .collect::<Vec<_>>())
        .collect::<Vec<_>>());
    schur::validate(&input)?;
    for (j, d) in array(&s["differentials"])?.iter().enumerate() {
        filtered(d, &w[j], &w[j + 1])?;
    }
    Ok(input)
}

pub(super) fn conclusion(s: &V, c: &V) -> Res<V> {
    let old = levels(s)?;
    let order: Vec<Level> = old
        .iter()
        .flatten()
        .copied()
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let mut reduced = c["reduced"].clone();
    let mut idx = s["index"].clone();
    let mut new = vec![];
    for row in array(&reduced["weights"])? {
        new.push(
            array(row)?
                .iter()
                .map(|x| {
                    x.as_u64()
                        .and_then(|i| order.get(i as usize).copied())
                        .ok_or_else(|| "invalid rank".to_string())
                })
                .collect::<Res<Vec<_>>>()?,
        );
    }
    need(new.len() == old.len(), "retained degrees")?;
    for j in 0..old.len() {
        filtered(&c["projection"][j], &old[j], &new[j])?;
        filtered(&c["inclusion"][j], &new[j], &old[j])?;
        if j > 0 {
            filtered(&c["homotopy"][j - 1], &old[j], &old[j - 1])?;
            filtered(&reduced["differentials"][j - 1], &new[j - 1], &new[j])?;
        }
    }
    let project = |f: fn(Level) -> i64| {
        json!(new
            .iter()
            .map(|r| r.iter().copied().map(f).collect::<Vec<_>>())
            .collect::<Vec<_>>())
    };
    reduced["weights"] = project(|t| t.0);
    if !idx.is_null() {
        idx["linear"] = project(|t| t.2);
        idx["absolute"] = project(|t| t.1);
    }
    reduced["index"] = idx;
    let response = &c["response"];
    let result = if response.is_null() {
        V::Null
    } else {
        json!(response.get("solution").is_some())
    };
    Ok(
        json!({"type":"filtered_integral_equivalence","cancelled":c["cancelled"],
      "image_member":result,"smith_diagonal":c["smith"]["diagonal"],"reduced":reduced,
      "transport":["exact_couple","pages","RE_infinity","W"],"direction":"isomorphism"}),
    )
}
fn package(req: &CompositionRequest, choice: &Choice, cert: &V) -> Res<V> {
    let mut contraction = cert.clone();
    let o = contraction.as_object_mut().ok_or("integral certificate")?;
    let response = json!({"smith":o.remove("smith"),"response":o.remove("response")});
    let mut ids = BTreeMap::new();
    let mut nodes = vec![];
    for (slot, evidence) in
        choice
            .slots
            .iter()
            .zip([response, contraction, conclusion(req.subject, cert)?])
    {
        let n = node(slot, &req.goal(choice, slot)?, evidence, &ids)?;
        ids.insert(slot.id.clone(), digest(&n));
        nodes.push(n);
    }
    Ok(json!({"rule":choice.rule,"strategy":choice.strategy,"nodes":nodes}))
}
pub(super) fn build(req: &CompositionRequest, choice: &Choice, meter: &mut Meter) -> Res<V> {
    let c = schur::solve(&normalize(req.subject)?, meter)?;
    package(req, choice, &c)
}
pub(super) fn verify(
    req: &CompositionRequest,
    choice: &Choice,
    candidate: &V,
    meter: &mut Meter,
) -> Res<V> {
    let nodes = &candidate["nodes"];
    let a = &nodes[0]["evidence"];
    exact(a, &["smith", "response"])?;
    let mut c = nodes[1]["evidence"].clone();
    let obj = c.as_object_mut().ok_or("invalid contraction")?;
    for key in ["smith", "response"] {
        need(
            obj.insert(key.to_owned(), a[key].clone()).is_none(),
            "repeated evidence",
        )?;
    }
    schur::check(&normalize(req.subject)?, &c, meter)?;
    need(
        package(req, choice, &c)? == *candidate,
        "changed integral composition",
    )?;
    Ok(nodes[2]["evidence"].clone())
}
