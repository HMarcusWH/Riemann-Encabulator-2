//! Bound a finite algebra calculation to the requested category and comparison.
//! These certificates describe coordinates and diagrams, never higher groups.
use super::*;

pub(super) fn parse(s: &V) -> Res<&V> {
    exact(s, &["kind", "category", "goal", "comparison"])?;
    let g = &s["goal"];
    let count = |key: &str| -> Res<usize> { Ok(array(&g[key])?.len()) };
    let (category, comparison) = match g["method"].as_str() {
        Some("field_classes") => {
            if g["degree"] == 0 {
                let t = array(&g["shape"])?;
                check(
                    t.len() == 3 && t.iter().all(|n| matches!(n.as_u64(), Some(1..=4))),
                    "split shape",
                )?;
                ("split_Q", "dimension")
            } else {
                check((1..=4).contains(&count("matrix")?), "field rank")?;
                ("split_Q", "elementary_reduction")
            }
        }
        Some("grothendieck_smith") => {
            check(
                (1..=5).contains(&count("generators")?) && (1..=5).contains(&count("relations")?),
                "presentation size",
            )?;
            ("abelian_presentation", "smith_coordinates")
        }
        Some("higher_interface") => {
            let dims = array(&g["dimensions"])?;
            check(
                (2..=4).contains(&dims.len())
                    && dims.iter().all(|n| matches!(n.as_u64(), Some(1..=4))),
                "flag size",
            )?;
            ("split_Q", "flag_only")
        }
        Some("symbol_derivation") => {
            check(
                (1..=8).contains(&count("symbols")?) && count("steps")? <= 8,
                "symbol count",
            )?;
            ("milnor_Q", "relation_or_residue")
        }
        _ => return Err("unsupported coordinate route".into()),
    };
    check(
        s["category"] == category && s["comparison"] == comparison,
        "different category or comparison",
    )?;
    Ok(g)
}

pub(super) fn derive(g: &V) -> Res<V> {
    let mut budget = crate::Meter::new(32768, 4096);
    let r = crate::homological::solve(g, &mut budget)?;
    Ok(
        json!({"witness":{"scope":r["scope"],"route":r["route"],"proof":r["proof"]},
        "conclusion":{"status":"certified","calculation":r["conclusion"],"higher_comparison":false}}),
    )
}
