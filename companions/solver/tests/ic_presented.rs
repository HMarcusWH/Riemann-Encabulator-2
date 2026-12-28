use riemann_encabulator_solver::ic_presented::{solve, validate};
use serde_json::{json, Value};

fn request(p: Value, q: Value, f: Value, y: Value, objective: &str) -> Value {
    json!({"kind":"presented_map","source_relations":p,"target_relations":q,
           "map":f,"rhs":y,"objective":objective})
}

fn fixture(text: &str) -> Value {
    let v = serde_json::from_str(text).unwrap();
    validate(&v).unwrap();
    solve(&v).unwrap()
}

#[test]
fn nonsplit_epimorphism_has_lifts_but_no_section() {
    let proof = fixture(include_str!("../examples/integral/extension.json"));
    let c = &proof["conclusion"];
    assert_eq!(c["status"], "obstructed");
    assert_eq!(c["member"], true);
    assert_eq!(c["kernel"], json!({"free_rank":0,"torsion":["2"]}));
    assert_eq!(c["image"], c["target"]);
    assert_eq!(c["section_status"], "nonsplit");
    assert_eq!(c["image_index"], "1");
    assert!(proof["witness"]["section_lifts"][0]["row"].is_array());
}

#[test]
fn quotient_pivots_and_nontrivial_cokernel() {
    let proof = fixture(include_str!("../examples/integral/presented.json"));
    let c = &proof["conclusion"];
    assert_eq!(c["status"], "certified");
    assert_eq!(c["kernel"], json!({"free_rank":0,"torsion":["6"]}));
    assert_eq!(c["image"], json!({"free_rank":1,"torsion":["3"]}));
    assert_eq!(c["cokernel"], json!({"free_rank":0,"torsion":["2"]}));
    assert_eq!(c["retained_columns"], json!([0, 1]));
    assert_eq!(c["section_status"], "not_surjective");
    assert_eq!(c["primitive"], false);
}

#[test]
fn free_and_dependent_target_relations() {
    let mut s = request(
        json!([[]]),
        json!([[], []]),
        json!([["2"], ["0"]]),
        json!(["0", "1"]),
        "primitive",
    );
    let pair = solve(&s).unwrap();
    assert_eq!(pair["conclusion"]["status"], "obstructed");
    assert_eq!(pair["conclusion"]["image_index"], Value::Null);
    assert_eq!(pair["witness"]["response"]["modulus"], "0");
    // Quotient by a primitive proper subgroup is free, even when no
    // section of this non-surjective map exists.
    s["map"][0][0] = json!("1");
    let primitive = solve(&s).unwrap();
    assert_eq!(primitive["conclusion"]["primitive"], true);
    assert_eq!(primitive["conclusion"]["section_exists"], false);
    let rel = request(
        json!([["6", "12"]]),
        json!([["2", "4", "0"]]),
        json!([["1"]]),
        json!(["1"]),
        "section",
    );
    let split = solve(&rel).unwrap();
    assert_eq!(split["conclusion"]["section_status"], "split");
    assert_eq!(
        split["conclusion"]["kernel"],
        json!({"free_rank":0,"torsion":["3"]})
    );
}

#[test]
fn noncanonical_and_non_descending_maps_are_rejected() {
    let s = request(
        json!([["3"]]),
        json!([["2"]]),
        json!([["1"]]),
        json!(["0"]),
        "section",
    );
    assert!(validate(&s).is_err());
    assert!(solve(&s).is_err());
    for x in [
        json!("+2"),
        json!("02"),
        json!("-0"),
        json!(2),
        json!(false),
        json!("1/2"),
        json!("9".repeat(78)),
    ] {
        let mut bad = s.clone();
        bad["source_relations"][0][0] = x;
        assert!(validate(&bad).is_err());
    }
}

#[test]
fn exhaust_small_cyclic_maps_and_sections() {
    // Direct enumeration in the finite groups uses no Smith elimination.
    for p in 1..=8 {
        for q in 2..=8 {
            for a in 0..q {
                let args = request(
                    json!([[p.to_string()]]),
                    json!([[q.to_string()]]),
                    json!([[a.to_string()]]),
                    json!(["1"]),
                    "section",
                );
                if (a * p) % q != 0 {
                    assert!(validate(&args).is_err());
                    continue;
                }
                let c = solve(&args).unwrap()["conclusion"].clone();
                let mut lifts = (0..p).filter(|x| (a * x) % q == 1);
                let member = lifts.clone().next().is_some();
                let split = lifts.any(|x| (q * x) % p == 0);
                assert_eq!(c["member"], member);
                assert_eq!(c["surjective"], member);
                assert_eq!(c["section_exists"], split);
                let count = (0..p).filter(|x| (a * x) % q == 0).count() as i32;
                assert_eq!(c["image_index"], (q * count / p).to_string());
            }
        }
    }
}
