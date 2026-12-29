//! Cross-check image matches against the existing explicit lift constructor.
use enc_arbitrary::linear::{certify_rank, parse_rational, Budget, SparseMatrix};
use riemann_encabulator_solver::{
    flags::joint::match_image,
    homological::{check, solve},
    Meter,
};
use serde_json::{json, Value as V};

fn flags() -> V {
    json!({"format":"encabulator/solver-goal-v1","kind":"flag.joint","method":"flag_joint",
           "ring":"Q","n":2,
           "left":{"basis":[["1","0"],["0","1"]],"levels":[2,0]},
           "right":{"basis":[["1","0"],["0","1"]],"levels":[0,1]}})
}

fn cancellation() -> V {
    json!({"format":"encabulator/solver-goal-v1","kind":"spectral.page_ranks",
           "method":"filtered_page_ranks","ring":"Q","filtration":[0,1,1,3],
           "complex":{"grading":"cochain","degrees":[0,0,1,1],
           "d":[["0","0","1","0"],["0","0","1","1"],["0","0","0","0"],["0","0","0","0"]]}})
}

fn meter() -> Meter {
    Meter::new(1_000_000, 256)
}

fn replay(g: &V) -> V {
    let v = solve(g, &mut meter()).unwrap();
    check(g, &v, &mut meter()).unwrap();
    v
}

#[test]
fn signed_position_and_common_ambient_space() {
    let mut g = flags();
    let v = replay(&g);
    assert_eq!(
        v["conclusion"],
        json!({"type":"flag_joint","joint":[[0,1],[2,0]],"pos":[-2,1],"degree":-1})
    );
    assert_eq!(
        v["proof"]["quadrants"],
        json!([[0, 0, 2], [0, 1, 1], [2, 0, 1], [2, 1, 0]])
    );
    assert_eq!(
        v["proof"]["source_sha256"],
        "6d6b412d6c621f271211eb0207e06fe9779001fd4c05dc3c5e6315da9154bc0f"
    );
    let mut transposed = v.clone();
    transposed["conclusion"]["joint"] = json!([[0, 2], [1, 0]]);
    assert!(check(&g, &transposed, &mut meter()).is_err());
    g["left"]["basis"] = json!([["1/2", "1"], ["-1", "1"]]);
    g["right"]["basis"] = json!([["1", "-1"], ["1", "2"]]);
    let changed = replay(&g);
    assert_eq!(changed["conclusion"]["joint"], json!([[0, 0], [2, 1]]));
    g["right"]["levels"] = json!([1, 1]);
    g["left"]["levels"] = json!([0, 0]);
    let repeated = replay(&g);
    assert_eq!(repeated["conclusion"]["joint"], json!([[0, 1], [0, 1]]));
    assert_eq!(repeated["proof"]["right"], json!([[1, 2]]));
    g["right"]["basis"][0] = json!(["2", "-2"]);
    assert!(check(&g, &repeated, &mut meter()).is_err());
}

fn compare_lifts(g: &V, v: &V) {
    let mut lift = g.clone();
    lift["method"] = json!("filtered_lifts");
    lift["kind"] = json!("spectral.page");
    for page in v["conclusion"]["pages"].as_array().unwrap() {
        lift["page"] = page[0].clone();
        let original = solve(&lift, &mut meter()).unwrap();
        assert_eq!(page[1], original["conclusion"]["dimension"]);
        assert_eq!(page[2], original["conclusion"]["d_rank"]);
        let source = &original["proof"]["source"];
        let positions = source["bidegrees"].as_array().unwrap();
        for cell in v["proof"]["cells"].as_array().unwrap() {
            if cell[0] != page[0] {
                continue;
            }
            let columns: Vec<Vec<_>> = positions
                .iter()
                .enumerate()
                .filter(|(_, pos)| pos[0] == cell[1] && pos[1] == cell[2])
                .map(|(i, _)| {
                    source["d"][i]
                        .as_array()
                        .unwrap()
                        .iter()
                        .map(|x| parse_rational(x.as_str().unwrap(), 256).unwrap())
                        .collect()
                })
                .collect();
            assert_eq!(cell[3], columns.len());
            let matrix = SparseMatrix::from_columns(positions.len(), &columns).unwrap();
            let rank = if columns.is_empty() {
                0
            } else {
                certify_rank(&matrix, false, &mut Budget::new(1_000_000))
                    .unwrap()
                    .rank
            };
            assert_eq!(cell[4], rank);
        }
    }
}

#[test]
fn delayed_cancellation_and_normalization() {
    let mut g = cancellation();
    let v = replay(&g);
    assert_eq!(
        v["conclusion"]["pages"],
        json!([[0, 4, 1], [1, 2, 0], [2, 2, 0], [3, 2, 1], [4, 0, 0]])
    );
    assert_eq!(
        v["proof"]["source_sha256"],
        "9f674f9d768aa40967371adaa33674c5b3680ba0ed24b8185c332d4436c20c87"
    );
    assert_eq!(v["proof"]["images"][0]["joint"], json!([[0, 3], [1, 1]]));
    assert_eq!(v["proof"]["cells"].as_array().unwrap().len(), 20);
    assert_eq!(
        v["proof"]["block_8_7"],
        json!([[1, [1, 1, 1]], [2, [1, 1]], [3, [1]]])
    );
    compare_lifts(&g, &v);
    for path in [
        "/conclusion/pages/3/2",
        "/proof/cells/12/4",
        "/proof/block_8_7/0/1/1",
        "/proof/images/0/quadrants/0/2",
    ] {
        let mut bad = v.clone();
        *bad.pointer_mut(path).unwrap() = json!(0);
        assert!(check(&g, &bad, &mut meter()).is_err(), "{path}");
    }
    g["complex"]["grading"] = json!("chain");
    g["complex"]["degrees"] = json!([0, 0, -1, -1]);
    g["filtration"] = json!({"increasing":[0,-1,-1,-3]});
    let normalized = replay(&g);
    assert_eq!(v["conclusion"], normalized["conclusion"]);
    assert_eq!(v["proof"]["cells"], normalized["proof"]["cells"]);
    assert!(check(&g, &v, &mut meter()).is_err());
    compare_lifts(&g, &normalized);
}

#[test]
fn empty_zero_and_maximal_delay() {
    assert!(match_image(&[], &[], &[2, 4], &mut meter())
        .unwrap()
        .is_empty());
    let mut g = flags();
    g["n"] = json!(0);
    for side in ["left", "right"] {
        g[side] = json!({"levels":[],"basis":[]});
    }
    assert_eq!(replay(&g)["conclusion"]["joint"], json!([]));
    let mut g = cancellation();
    g["complex"] = json!({"grading":"cochain","degrees":[],"d":[]});
    g["filtration"] = json!([]);
    assert_eq!(replay(&g)["conclusion"]["pages"], json!([[0, 0, 0]]));
    g["complex"] = json!({"grading":"cochain","degrees":[-1024,-1023],"d":[["0","0"],["0","0"]]});
    g["filtration"] = json!([-16, 16]);
    assert_eq!(replay(&g)["conclusion"]["pages"], json!([[0, 2, 0]]));
    g["complex"]["d"][0][1] = json!("-2/3");
    let v = replay(&g);
    assert_eq!(v["conclusion"]["stable_from"], 33);
    assert_eq!(v["conclusion"]["pages"][32], json!([32, 2, 1]));
    compare_lifts(&g, &v);
}

#[test]
fn overlapping_incoming_and_outgoing() {
    let mut g = cancellation();
    g["complex"]["degrees"] = json!([0, 1, 1, 2]);
    g["complex"]["d"] = json!([
        ["0", "1", "1", "0"],
        ["0", "0", "0", "1"],
        ["0", "0", "0", "-1"],
        ["0", "0", "0", "0"]
    ]);
    let v = replay(&g);
    compare_lifts(&g, &v);
    assert_eq!(
        v["conclusion"]["pages"],
        json!([[0, 4, 0], [1, 4, 1], [2, 2, 1], [3, 0, 0]])
    );
    g["complex"]["d"][2][3] = json!("1");
    assert!(solve(&g, &mut meter()).is_err());
}

#[test]
fn invalid_inputs_and_resource_limits() {
    for (mut g, path, value) in [
        (flags(), "/left/levels/0", json!(true)),
        (flags(), "/left/levels/0", json!(17)),
        (flags(), "/right/basis/0", json!(["0", "1"])),
        (flags(), "/left/basis/0/0", json!("2/4")),
        (flags(), "/n", json!(17)),
        (cancellation(), "/complex/degrees/1", json!(2)),
        (cancellation(), "/filtration/0", json!(2)),
        (cancellation(), "/filtration/0", json!(false)),
    ] {
        *g.pointer_mut(path).unwrap() = value;
        assert!(solve(&g, &mut meter()).is_err(), "{path}");
    }
    for g in [flags(), cancellation()] {
        assert_eq!(solve(&g, &mut Meter::new(1, 256)).unwrap_err(), "budget");
        assert_eq!(
            check(&g, &replay(&g), &mut Meter::new(1, 256)).unwrap_err(),
            "budget"
        );
    }
    let mut g = flags();
    g["left"]["basis"][0][0] = json!("8");
    assert_eq!(
        solve(&g, &mut Meter::new(100_000, 3)).unwrap_err(),
        "budget"
    );
}
