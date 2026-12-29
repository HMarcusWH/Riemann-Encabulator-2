//! Finite absolute shtuka adapters. Share a bounded ledger across nested
//! computations. A native proposal is replayed independently at the MCP edge.
use crate::flags::bands::{Bands, Columns, Frame};
use crate::{array, checked_leaf as solver_leaf, Meter, Res};
use num_rational::BigRational as Q;
use serde_json::{json, Value as V};
use std::sync::OnceLock;

mod advanced;
mod applications;
mod bridges;
mod discovery;
mod geometry;
mod integrated;

fn need(ok: bool, why: &str) -> Res<()> {
    if ok {
        Ok(())
    } else {
        Err(why.into())
    }
}
fn fields(v: &V, names: &str) -> Res<()> {
    crate::exact(v, &names.split_whitespace().collect::<Vec<_>>())
}
fn idx(v: &V, max: usize) -> Res<usize> {
    v.as_u64()
        .filter(|x| *x <= max as u64)
        .map(|x| x as usize)
        .ok_or_else(|| "index out of range".into())
}
fn int(v: &V, min: i32, max: i32) -> Res<i32> {
    v.as_i64()
        .filter(|x| (i64::from(min)..=i64::from(max)).contains(x))
        .map(|x| x as i32)
        .ok_or_else(|| "integer out of range".into())
}
fn scalar(v: &V, m: &mut Meter) -> Res<Q> {
    let s = v
        .as_str()
        .filter(|s| s.len() <= 60)
        .ok_or("expected bounded rational string")?;
    m.charge(1 + s.len() / 16)?;
    let x = s.parse::<Q>().map_err(|_| "invalid rational")?;
    need(
        x.numer().bits().max(x.denom().bits()) <= 96 && x.to_string() == s,
        "expected canonical 96-bit rational",
    )?;
    Ok(x)
}
fn cols(v: &V, max_cols: usize, max_rows: usize, m: &mut Meter) -> Res<Columns> {
    let a = array(v)?;
    need(a.len() <= max_cols, "column count")?;
    let rows = a.first().map(array).transpose()?.map_or(0, <[V]>::len);
    need(rows <= max_rows, "row count")?;
    a.iter()
        .map(|c| {
            let c = array(c)?;
            need(c.len() == rows, "ragged columns")?;
            c.iter().map(|x| scalar(x, m)).collect()
        })
        .collect()
}
fn frame(v: &V, m: &mut Meter) -> Res<Frame> {
    fields(v, "levels basis")?;
    let a = array(&v["levels"])?;
    need((1..=16).contains(&a.len()), "frame dimensions")?;
    let basis = cols(&v["basis"], a.len(), a.len(), m)?;
    need(
        basis.len() == a.len() && basis[0].len() == a.len(),
        "frame shape",
    )?;
    Ok(Frame {
        levels: a.iter().map(|x| int(x, 0, 16)).collect::<Res<_>>()?,
        basis,
    })
}
fn bands(v: &V, m: &mut Meter) -> Res<Bands> {
    fields(v, "n cuts states")?;
    let n = idx(&v["n"], 12)?;
    let cuts = array(&v["cuts"])?;
    let states = array(&v["states"])?;
    need(
        n > 0 && cuts.len() <= 13 && states.len() == cuts.len().saturating_sub(1),
        "band shape",
    )?;
    Ok(Bands {
        n,
        cuts: cuts.iter().map(|x| scalar(x, m)).collect::<Res<_>>()?,
        states: states.iter().map(|s| frame(s, m)).collect::<Res<_>>()?,
    })
}
fn strings(a: &[Vec<Q>]) -> V {
    json!(a
        .iter()
        .map(|c| c.iter().map(ToString::to_string).collect::<Vec<_>>())
        .collect::<Vec<_>>())
}
fn frame_json(f: &Frame) -> V {
    json!({"levels":f.levels,"basis":strings(&f.basis)})
}
fn bands_json(b: &Bands) -> V {
    json!({"n":b.n,"cuts":b.cuts.iter().map(ToString::to_string).collect::<Vec<_>>(),
           "states":b.states.iter().map(frame_json).collect::<Vec<_>>()})
}

const EXAMPLES: [&str; 6] = [
    include_str!("../../data/shtuka/advanced.json"),
    include_str!("../../data/shtuka/integrated.json"),
    include_str!("../../data/shtuka/geometry.json"),
    include_str!("../../data/shtuka/applications.json"),
    include_str!("../../data/shtuka/bridges.json"),
    include_str!("../../data/shtuka/discovery.json"),
];
fn catalogue() -> &'static V {
    static DATA: OnceLock<V> = OnceLock::new();
    DATA.get_or_init(|| {
        let mut entries = serde_json::Map::new();
        for (group, raw) in [
            "advanced",
            "integrated",
            "geometry",
            "applications",
            "bridges",
            "discovery",
        ]
        .into_iter()
        .zip(EXAMPLES)
        {
            let group_data: serde_json::Map<String, V> =
                serde_json::from_str(raw).expect("shtuka catalogue");
            for (name, mut entry) in group_data {
                entry["group"] = json!(group);
                assert!(entries.insert(name, entry).is_none());
            }
        }
        V::Object(entries)
    })
}
fn dispatch(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    match catalogue()[op]["group"].as_str() {
        Some("advanced") => advanced::solve(op, data, m),
        Some("integrated") => integrated::solve(op, data, m),
        Some("geometry") => geometry::solve(op, data, m),
        Some("applications") => applications::solve(op, data, m),
        Some("bridges") => bridges::solve(op, data, m),
        Some("discovery") => discovery::solve(op, data, m),
        _ => Err("unknown shtuka operation".into()),
    }
}

/// Produce bounded evidence for a single source-bound question.
pub fn run(action: &str, args: &V) -> Res<V> {
    if action == "capabilities" {
        fields(args, "")?;
        let shapes = catalogue()
            .as_object()
            .unwrap()
            .iter()
            .map(|(op, e)| {
                (
                    op.clone(),
                    json!([
                        e["group"],
                        e["data"].as_object().unwrap().keys().collect::<Vec<_>>()
                    ]),
                )
            })
            .collect::<serde_json::Map<String, V>>();
        let challenge = json!({"columns":[["1"]],"source":[2],"target":[0],"shift":0});
        let answer = dispatch(
            "filtered_defect",
            &challenge,
            &mut Meter::new(100_000, 4096),
        )?;
        let sources = [
            include_str!("mod.rs"),
            include_str!("advanced.rs"),
            include_str!("advanced/intervals.rs"),
            include_str!("advanced/integral.rs"),
            include_str!("applications.rs"),
            include_str!("geometry.rs"),
            include_str!("bridges.rs"),
            include_str!("discovery.rs"),
            include_str!("integrated.rs"),
            include_str!("integrated/observations.rs"),
        ];
        return Ok(
            json!({"version":2,"wire":"encabulator/shtuka-v1","schema_sha256":crate::digest(&V::Object(shapes)),
            "catalogue_sha256":crate::digest(catalogue()),"probe":answer,
            "adapter_sha256":crate::digest(&json!(sources))}),
        );
    }
    need(action == "solve", "expected solve")?;
    fields(args, "operation data")?;
    let op = args["operation"].as_str().ok_or("expected operation")?;
    let data = &args["data"];
    need(
        data.is_object() && args.to_string().len() <= 65536,
        "invalid or oversized shtuka input",
    )?;
    let result = dispatch(op, data, &mut Meter::new(10_000_000, 65536))?;
    let answer = json!({"format":"encabulator/shtuka-v1","operation":op,
                  "input_sha256":crate::digest(args),"result":result});
    need(answer.to_string().len() <= 163840, "budget")?;
    Ok(answer)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn run_catalogue_and_bind_each_source() {
        let cases = catalogue().as_object().unwrap();
        assert_eq!(cases.len(), 50);
        for (op, example) in cases {
            let args = json!({"operation":op,"data":example["data"]});
            let evidence = run("solve", &args).unwrap_or_else(|e| panic!("{op}: {e}"));
            assert_eq!(evidence["input_sha256"], crate::digest(&args));
            assert_eq!(evidence["operation"], *op);
            assert!(evidence["result"].is_object());
        }
    }

    #[test]
    fn invalid_or_exhausted_does_not_issue_a_decision() {
        let c = &catalogue()["compressed_tower"]["data"];
        assert!(dispatch("compressed_tower", c, &mut Meter::new(1, 65536)).is_err());
        assert!(run("check", &json!({})).is_err());
        assert!(run(
            "solve",
            &json!({"operation":"discover_conditions","data":{
            "operation":"discover_conditions","data":{},"stable_by":0,"chain_at_most":1}})
        )
        .is_err());
        for v in [
            "1/0",
            "0/2",
            "-0",
            "1.0",
            "2/4",
            "01",
            "79228162514264337593543950336",
        ] {
            assert!(scalar(&json!(v), &mut Meter::new(1000, 65536)).is_err());
        }
    }
}
