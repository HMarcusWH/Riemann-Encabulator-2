use riemann_encabulator_solver::{
    homological::{check, solve},
    Meter,
};
use serde_json::{json, Value};
use std::path::Path;
fn input(method: &str) -> Value {
    serde_json::from_slice(
        &std::fs::read(
            Path::new(env!("CARGO_MANIFEST_DIR"))
                .join("examples/homological")
                .join(format!("{method}.json")),
        )
        .unwrap(),
    )
    .unwrap()
}
fn run(g: &Value) -> Result<Value, String> {
    solve(g, &mut Meter::new(1_000_000, 256))
}
#[test]
fn all_routes_and_refusals() {
    for file in
        std::fs::read_dir(Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/homological"))
            .unwrap()
    {
        let path = file.unwrap().path();
        let method = path.file_stem().unwrap().to_str().unwrap();
        let mut g = input(method);
        let mut result = run(&g).unwrap_or_else(|s| panic!("{method} {s}"));
        check(&g, &result, &mut Meter::new(1_000_000, 256)).unwrap();
        result["proof"] = json!({});
        assert!(check(&g, &result, &mut Meter::new(1_000_000, 256)).is_err());
        assert!(solve(&g, &mut Meter::new(1, 256)).is_err());
        g["untrusted"] = json!(true);
        assert!(run(&g).is_err());
    }
}
#[test]
fn torsion_and_connecting_map() {
    let mut g = input("based_homology");
    g["ring"] = json!("Z");
    g["complex"] = json!({"grading":"cochain","degrees":[0,1],"d":[["0","2"],["0","0"]]});
    assert_eq!(
        run(&g).unwrap()["conclusion"]["groups"][1]["group"]["torsion"],
        json!(["2"])
    );
    let g = json!({"kind":"chain.exact","format":"encabulator/solver-goal-v1","method":"minor_pair","ring":"Q",
        "left":{"grading":"cochain","degrees":[1],"d":[["0"]]},
        "middle":{"grading":"cochain","degrees":[0,1],"d":[["0","1"],["0","0"]]},
        "right":{"grading":"cochain","degrees":[0],"d":[["0"]]},
        "inclusion":[["0","1"]],"projection":[["1"],["0"]]});
    assert_eq!(run(&g).unwrap()["proof"]["delta"], json!([["1"]]));
}
#[test]
fn whole_plane_uses_the_kernel_image_tower() {
    let mut g = input("boardman_whole");
    let missing = run(&g).unwrap();
    assert_eq!(missing["proof"]["obligations"], json!(["W", "theorem_8_2"]));
    assert!(missing["conclusion"].get("W_zero").is_none());
    g["compute_W"] = json!(true);
    let mut result = run(&g).unwrap();
    assert_eq!(result["conclusion"]["W_zero"], true);
    assert_eq!(result["conclusion"]["boardman_applied"], false);
    assert_eq!(result["proof"]["obligations"], json!(["theorem_8_2"]));
    assert_eq!(
        result["proof"]["whole_plane"]["towers"],
        json!([
            {"level":1,"zero_from":2,"dimensions":[1,1]},
            {"level":2,"zero_from":1,"dimensions":[1]}
        ])
    );
    check(&g, &result, &mut Meter::new(1_000_000, 256)).unwrap();
    assert!(check(&g, &missing, &mut Meter::new(1_000_000, 256)).is_err());
    result["proof"]["whole_plane"]["towers"][0]["dimensions"][1] = json!(0);
    assert!(check(&g, &result, &mut Meter::new(1_000_000, 256)).is_err());
    g["filtration"] = json!([-16, 16, 16]);
    let extremes = run(&g).unwrap();
    let rows = extremes["proof"]["whole_plane"]["towers"]
        .as_array()
        .unwrap();
    assert_eq!(rows.len(), 32);
    assert_eq!(rows[0]["dimensions"], json!(vec![1; 32]));
    g["filtration"] = json!([0, 0, 0]);
    assert_eq!(
        run(&g).unwrap()["proof"]["whole_plane"]["towers"],
        json!([])
    );
    g["compute_W"] = json!(1);
    assert!(run(&g).is_err());
    g["compute_W"] = json!(true);
    g["method"] = json!("boardman_half");
    assert!(run(&g).is_err());
}

#[test]
fn mutations_and_page_comparison() {
    let mut g = input("filtered_lifts");
    let coupled = run(&input("derived_couple")).unwrap();
    let direct = run(&g).unwrap();
    assert_eq!(direct["proof"]["source"]["d"], coupled["proof"]["d"]);
    assert_eq!(direct["conclusion"]["d_rank"], 1);
    g["page"] = json!(1);
    assert_eq!(run(&g).unwrap()["conclusion"]["d_rank"], 0);
    g["filtration"] = json!([0]);
    assert!(run(&g).is_err());
    let mut g = input("bounded_barratt_eccles");
    g["operations"][3][0][0] = json!("0");
    assert!(run(&g).is_err());
    g["operations"].as_array_mut().unwrap().pop();
    assert!(run(&g).is_err());
    let mut g = input("symbol_derivation");
    g["symbols"] = json!([[1, "2", "5"]]);
    g["steps"] = json!([]);
    assert_eq!(run(&g).unwrap()["conclusion"]["tame"], 2);
    g["prime"] = json!(15);
    assert!(run(&g).is_err());
    let mut g = input("boardman_half");
    g["step"] = json!(1);
    assert!(run(&g).is_err());
    let mut g = input("parity_sequence");
    g["cutoff"] = json!(3);
    assert!(run(&g).is_err());
}

#[test]
fn filtered_page_characteristic_and_rejections() {
    let mut g = input("filtered_lifts");
    g["complex"] = json!({"grading":"cochain", "degrees":[0,1,1],
        "d":[["0","2","-1"],["0","0","0"],["0","0","0"]]});
    g["filtration"] = json!([0, 0, 2]);
    assert_eq!(run(&g).unwrap()["conclusion"]["d_rank"], 0);
    g["ring"] = json!("F_p");
    assert!(run(&g).is_err());
    g["prime"] = json!(2);
    let mut page = run(&g).unwrap();
    assert_eq!(page["conclusion"]["d_rank"], 1);
    assert_eq!(page["proof"]["source"]["d"][0][2], "1");
    page["proof"]["source"]["d"][0][2] = json!("3");
    assert!(check(&g, &page, &mut Meter::new(1_000_000, 256)).is_err());

    for p in [json!(false), json!(1), json!(49), json!(65537), json!("3")] {
        g["prime"] = p;
        assert!(run(&g).is_err());
    }
    g["prime"] = json!(3);
    assert_eq!(run(&g).unwrap()["conclusion"]["d_rank"], 0);
    g["complex"]["d"][0][1] = json!("1/2");
    assert!(run(&g).is_err());
}
