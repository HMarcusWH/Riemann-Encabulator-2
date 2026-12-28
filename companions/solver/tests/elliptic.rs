use riemann_encabulator_solver::{
    elliptic::{check, solve},
    Meter,
};
use serde_json::{json, Value};
use std::path::Path;

fn example(name: &str) -> Value {
    serde_json::from_slice(
        &std::fs::read(
            Path::new(env!("CARGO_MANIFEST_DIR"))
                .join("examples/elliptic")
                .join(format!("{name}.json")),
        )
        .unwrap(),
    )
    .unwrap()
}
fn run(g: &Value) -> Value {
    let v = solve(g, &mut Meter::new(10_000_000, 1024)).unwrap();
    check(g, &v, &mut Meter::new(100_000, 1024)).unwrap();
    v
}
fn reject(g: &Value) {
    assert!(solve(g, &mut Meter::new(10_000_000, 1024)).is_err());
}
#[test]
fn filters_are_part_of_the_question() {
    let mut g = example("compatible_pool");
    let full = run(&g);
    assert_eq!(full["conclusion"]["member"], false);
    assert_eq!(full["proof"]["initial"]["rows"], 456);
    let mut forged = full.clone();
    forged["proof"]["initial"]["vector"] = json!([]);
    assert!(check(&g, &forged, &mut Meter::new(100_000, 1024)).is_err());
    g["rows"] = json!("top");
    let projected = run(&g);
    assert_eq!(projected["conclusion"]["member"], true);
    assert_eq!(projected["proof"]["initial"]["rows"], 120);
    assert!(check(&g, &full, &mut Meter::new(100_000, 1024)).is_err());
    g["rows"] = json!("all");
    g["target_rows"] = json!("all");
    assert_eq!(run(&g)["conclusion"]["member"], true);
    let repair = run(&example("separator_enlargement"));
    assert_eq!(repair["proof"]["initial"]["member"], false);
    assert_eq!(repair["proof"]["expanded"]["member"], true);
    assert_eq!(repair["proof"]["priorities"][0][0], 3);
    assert_ne!(repair["proof"]["priorities"][0][1], "0");
    let mut stale = repair.clone();
    stale["proof"]["expanded"] = stale["proof"]["initial"].clone();
    assert!(check(
        &example("separator_enlargement"),
        &stale,
        &mut Meter::new(100_000, 1024)
    )
    .is_err());
    let mut bad = full.clone();
    bad["proof"]["initial"]["conflict"][0][2][0] = json!(9999);
    assert!(check(
        &example("compatible_pool"),
        &bad,
        &mut Meter::new(100_000, 1024)
    )
    .is_err());
}
#[test]
fn geometric_replay_checks_width_pivots_and_both_planes() {
    let mut g = example("marked_minor_faces");
    assert_eq!(run(&g)["conclusion"]["support"], 120);
    assert!(solve(&g, &mut Meter::new(1, 1024)).is_err());
    assert!(solve(&g, &mut Meter::new(100_000, 8)).is_err());
    g["frames"][0][0][0][3] = json!("0");
    reject(&g);
    let mut p = example("both_planes");
    assert_eq!(run(&p)["conclusion"]["retained"], false);
    p["matrix"][7] = json!([["0", "0", "2"], []]);
    assert_eq!(run(&p)["conclusion"]["retained"], true);
    p["matrix"][0] = json!([[], []]);
    reject(&p);
}
#[test]
fn verify_symbol_templates_and_reject_bad_places() {
    let mut v = example("symbol_templates");
    v["places"] = json!([7, 11]);
    let s = run(&v);
    assert_eq!(s["proof"]["specializations"][0]["distinct"], 5);
    for bad in [json!([2]), json!([9]), json!([7, 7]), json!([11, 7])] {
        v["places"] = bad;
        reject(&v);
    }
    v["places"] = json!([]);
    v["weight"] = json!(3);
    v["tuples"] = json!([["2", "3", "5"]]);
    v["target"] = json!([["-30", 1]]);
    assert_eq!(run(&v)["conclusion"]["member"], false);
    for scalar in ["1", "0", "2/2", "2/0", "1e999999999"] {
        v["tuples"][0][0] = json!(scalar);
        reject(&v);
    }
}
#[test]
fn triangular_and_negative_terminal_sign() {
    let g = example("order_six_blocks");
    let mut ans = run(&g);
    assert_eq!(ans["proof"]["trace"].as_array().unwrap().len(), 18);
    assert_eq!(ans["conclusion"]["high_terms"], 0);
    assert_eq!(ans["conclusion"]["image_terms"], 576);
    ans["proof"]["weights"][0] = json!(-1);
    assert!(check(&g, &ans, &mut Meter::new(100_000, 1024)).is_err());
    let c = run(&example("terminal_comparison"));
    assert_eq!(c["conclusion"]["comparison"], true);
    assert_eq!(c["conclusion"]["support"], 900);
}
#[test]
fn one_coefficient_per_incoming_determinant() {
    let mut g = example("joint_terminal_flags");
    let cert = run(&g);
    let leaf = &cert["proof"]["initial"];
    assert_eq!(leaf["rows"], 9600);
    assert_eq!(leaf["entries"], 10800);
    assert_eq!(
        leaf["labels_sha256"],
        "143728d1e117180087423c09f69f7e3d96ac9a8b577a872f329dd9a3691cb601"
    );
    assert_eq!(leaf["vector"], json!([[0, "1"], [1, "-3"], [2, "2"]]));
    g["weights"] = json!([1, -3, 3]);
    g["target_rows"] = json!("private");
    assert_eq!(run(&g)["conclusion"]["member"], false);
    g["rows"] = json!("private");
    let result = run(&g);
    assert_eq!(result["conclusion"]["member"], true);
    assert_eq!(result["proof"]["initial"]["rows"], 9000);
}
#[test]
fn signed_projection_keeps_the_360_zero_target_rows() {
    let mut g = example("prepared_signed_grid");
    let mut source = g["weights"].clone();
    let mut subtract = vec![0; 20];
    subtract[0] = 1;
    source[0] = json!(source[0].as_i64().unwrap() + 1);
    g["preparation"] = json!({"source":source,"subtract":subtract});
    let cert = run(&g);
    assert_eq!(cert["conclusion"]["raw_equal"], true);
    assert_eq!(
        cert["proof"]["preparation"]["subtraction"]["removed_height_six"],
        36
    );
    g["preparation"]["subtract"][0] = json!(0);
    reject(&g);
    let leaf = &cert["proof"]["initial"];
    assert_eq!(leaf["rows"], 2040);
    assert_eq!(leaf["entries"], 2400);
    assert_eq!(leaf["vector"].as_array().unwrap().len(), 20);
    assert_eq!(
        leaf["labels_sha256"],
        "f01f7a0bd80797dd708d0ded1663c9f18bea4c272e02baa7e69352af8cc059cc"
    );
}

#[test]
fn divisor_support_never_assumes_unlisted_points() {
    let mut g = example("both_planes");
    g["matrix"][2] = json!([["-2", "1"], []]);
    g["points"] = json!([["2", "5"], ["2", "-5"]]);
    let v = run(&g);
    assert_eq!(v["proof"]["orders"][0][3], 1);
    assert_eq!(v["proof"]["orders"][1][3], 1);
    assert_eq!(v["proof"]["unaccounted_degree"][3], 0);
    g["matrix"][2] = json!([["-5"], ["1"]]);
    let v = run(&g);
    assert_eq!(v["proof"]["orders"][0][3], 1);
    assert_eq!(v["proof"]["orders"][1][3], 0);
    assert_eq!(v["proof"]["unaccounted_degree"][3], 2);
    g["points"][0][1] = json!("-5");
    reject(&g);
    g["points"][0][1] = json!("6");
    reject(&g);
}
