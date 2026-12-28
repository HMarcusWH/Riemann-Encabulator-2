use enc_boardman::couples::certify;
use serde_json::{json, Value};

fn couple(bars: Value) -> Value {
    json!({"grading":"cohomological","bars":bars})
}

fn sample(n: i64, s: i64, r: i64) -> Value {
    json!({"bar":0,"n":n,"s":s,"page":r,"depth":r-1})
}

fn moving() -> Value {
    json!({"module":"Z","domain":"N","degree":[0,1,0],"left":[0,-1,0],"right":[0,0,1]})
}

#[test]
fn arbitrarily_late_and_degreewise() {
    let n = 1_000_000;
    let delay = n * n + n + 1;
    let mut x = couple(json!([moving()]));
    x["probes"] = json!([
        sample(n, -n - 1, delay - 1),
        sample(n, -n - 1, delay),
        sample(n, -n - 1, delay + 1),
        sample(n, n * n, delay),
        sample(n, n * n, delay + 1)
    ]);
    let a = certify(&x).unwrap();
    assert_eq!(a["bounded"], false);
    assert_eq!(a["crossing"], true);
    assert_eq!(a["W_zero"], true);
    assert_eq!(a["RE_zero"], true);
    assert_eq!(a["bidegree_stable"], true);
    assert!(a["uniform_stable_from"].is_null());
    let p = &a["probes"];
    assert_eq!(p[0]["E_next"], true);
    assert_eq!(p[1]["d_r"], 1);
    assert_eq!(p[1]["E_next"], false);
    assert_eq!(p[2]["Z_r"], false);
    assert_eq!(p[3]["B_r"], false);
    assert_eq!(p[3]["E_next"], false);
    assert_eq!(p[4]["B_r"], true);
    assert_eq!(p[4]["E_infty"], false);
}

#[test]
fn independent_cycle_obstruction_and_outer_colimit() {
    let mut b = moving();
    b["degree"] = json!([0, 0, 0]);
    let a = certify(&couple(json!([b]))).unwrap();
    assert_eq!(a["RE_zero"], true);
    assert_eq!(a["W_zero"], false);
    assert_eq!(a["crossing"], false);
    assert_eq!(a["colimit_zero"], true);
    assert_eq!(a["derived_limit_zero"], false);
    assert_eq!(a["rows"][0]["outer_map"], "cofinal_isomorphisms");
    b["left"] = json!([0, 0, 0]);
    let a = certify(&couple(json!([b]))).unwrap();
    assert_eq!(a["RE_zero"], false);
    assert_eq!(a["W_zero"], true);
    assert_eq!(a["bidegree_stable"], false);
    assert_eq!(a["rows"][0]["inner_lim1"], "product_mod_sum");
    assert_eq!(a["rows"][0]["outer_map"], "killed_at_lower_endpoint");
    // Infinite incoming differentials at a single cell, yet no outgoing
    // cycle obstruction or persistent W.
    b["left"] = json!([0, -1, 0]);
    b["right"] = json!([0, 0, 0]);
    let a = certify(&couple(json!([b]))).unwrap();
    assert_eq!(a["exiting"], true);
    assert_eq!(a["bidegree_stable"], false);
    assert_eq!(a["RE_zero"], true);
    assert_eq!(a["W_zero"], true);
}

#[test]
fn rays_products_sums_and_filtration_defects() {
    let mut b = moving();
    b["degree"] = json!([0, 0, 0]);
    b["left"] = Value::Null;
    let a = certify(&couple(json!([b]))).unwrap();
    let f = &a["filtration"]["colimit"];
    assert_eq!(f["exhaustive"], true);
    assert_eq!(f["graded_iso"], true);
    assert_eq!(f["hausdorff"], true);
    assert_eq!(f["complete"], false);
    assert_eq!(a["limit_zero"], true);
    assert_eq!(a["derived_limit_zero"], false);
    b["right"] = Value::Null;
    let a = certify(&couple(json!([b]))).unwrap();
    assert_eq!(a["E_infty_zero"], true);
    assert_eq!(a["filtration"]["colimit"]["hausdorff"], false);
    assert_eq!(a["filtration"]["limit"]["exhaustive"], false);
    b["left"] = json!([1, 0, 1]);
    let a = certify(&couple(json!([b]))).unwrap();
    assert_eq!(a["entering"], true);
    assert_eq!(a["rows"][0]["limit"], "product");
    assert_eq!(a["filtration"]["limit"]["strong"], true);
    assert_eq!(a["colimit_zero"], true);
    b["left"] = Value::Null;
    b["right"] = json!([0, 0, -1]);
    let a = certify(&couple(json!([b]))).unwrap();
    assert_eq!(a["filtration"]["colimit"]["strong"], true);
    assert_eq!(a["derived_limit_zero"], true);
    assert_eq!(a["exiting"], true);
}

#[test]
fn signed_derived_couples_and_reindexing() {
    for module in [
        json!("Z"),
        json!("Q"),
        json!({"cyclic":12}),
        json!({"prime":65521}),
    ] {
        let mut x = couple(json!([{"module":module,"domain":"one","degree":[-3,0,0],
                                 "left":[-3,0,0],"right":[2,0,0],"maps":[-1,1,1]}]));
        x["grading"] = json!("homological");
        x["probes"] = json!([
            sample(0, -4, 6),
            sample(0, -3, 6),
            sample(0, -3, 2),
            sample(0, -3, 7)
        ]);
        let a = certify(&x).unwrap();
        assert_eq!(a["uniform_stable_from"], 7);
        let p = &a["probes"];
        assert_eq!(p[0]["d_r"], -1);
        assert_eq!(p[0]["E1"], 2);
        assert_eq!(p[0]["k_r"], json!([[0, 1]]));
        assert_eq!(p[1]["j_r"], -1);
        assert_eq!(p[1]["T"], true);
        assert_eq!(p[2]["i_r"], json!([[0, -1]]));
        assert_eq!(p[3]["D_r"], false);
    }
}

#[test]
fn boardman_fold_sum_and_completion() {
    for mode in ["sum", "product"] {
        let mut x = couple(json!([{"model":"boardman_fold","completion":mode}]));
        x["probes"] = json!([sample(4, -5, 9), sample(4, -4, 9), sample(4, 4, 10)]);
        let a = certify(&x).unwrap();
        assert_eq!(a["ML"], false);
        assert_eq!(a["derived_limit_zero"], mode == "product");
        assert_eq!(a["limit_zero"], true);
        assert_eq!(a["RE_zero"], true);
        assert_eq!(a["W_zero"], false);
        assert_eq!(a["filtration"]["colimit"]["hausdorff"], false);
        assert_eq!(a["probes"][0]["d_r"], 1);
        assert_eq!(a["probes"][0]["i_r"], json!([[5, 1]]));
        assert_eq!(a["probes"][0]["k_r"], json!([[4, 1], [5, -1]]));
        assert_eq!(a["probes"][1]["T"], true);
        assert_eq!(a["probes"][2]["B_r"], true);
    }
}

#[test]
fn refuse_bad_maps_high_index_gap_and_false_scope() {
    let mut b = moving();
    b["left"] = json!([0, 0, 0]);
    // The first hundred levels are valid. The minimum at 100 is -1.
    b["right"] = json!([9999, -200, 1]);
    assert!(certify(&couple(json!([b]))).is_err());
    b["right"] = json!([10000, -200, 1]);
    assert_eq!(
        certify(&couple(json!([b]))).unwrap()["rows"][0]["min_delay"],
        1
    );
    for (field, val) in [
        ("domain", json!("prefix")),
        ("degree", json!([0, 1, true])),
        ("maps", json!([1, 1, 0])),
        ("module", json!({"prime":49})),
        ("module", json!({"cyclic":1})),
        ("W_zero", json!(true)),
    ] {
        let mut bad = b.clone();
        bad[field] = val;
        assert!(certify(&couple(json!([bad]))).is_err());
    }
    assert!(certify(&couple(json!(vec![b; 33]))).is_err());
    let mut x = couple(json!([moving()]));
    for p in [
        json!([sample(0, 0, 0)]),
        json!([sample(1_000_001, 0, 1)]),
        json!(vec![sample(1, 1, 1); 97]),
    ] {
        x["probes"] = p;
        assert!(certify(&x).is_err());
    }
}

#[test]
fn polynomial_crossing_bounds_cover_both_grading_directions() {
    // At every n there is a crossing. They occur in different total
    // degrees, so admissible exclusions must depend on m.
    for grading in ["cohomological", "homological"] {
        for degree in [[2, -5, 1], [-3, 8, -2], [4, -1, 0], [0, 2, 0]] {
            let mut b = moving();
            b["degree"] = json!(degree);
            b["left"] = json!([-1, -2, -1]);
            let mut input = couple(json!([b]));
            input["grading"] = json!(grading);
            let result = certify(&input).unwrap();
            let bounds = &result["crossing_bounds"];
            assert_eq!(result["crossing"], true);
            let [a, b, c] = degree;
            for n in 0i64..=160 {
                let d = a + b * n + c * n * n;
                let m = if grading == "cohomological" {
                    d - 1
                } else {
                    -d - 1
                };
                let value = |k: usize| {
                    let p = &bounds[k];
                    p[0].as_i64().unwrap()
                        + p[1].as_i64().unwrap() * m.abs()
                        + p[2].as_i64().unwrap() * m * m
                };
                assert!(n * n + 2 * n + 2 < value(0) || n * n < value(1));
            }
        }
    }
}

fn grid(u: Value, v: Value, seed: Value) -> Value {
    couple(json!([{"model":"recurrence_grid","degree":0,"prime":5,"u":u,"v":v,"seed":seed}]))
}

#[test]
fn recurrence_differential_and_all_three_tail_cases() {
    let mut x = grid(json!([1]), json!([0, 0]), json!([[1, 2]]));
    x["probes"] = json!([
        {"bar":0,"u":1000000,"v":2,"s":-1000000,"page":1000002,"depth":2},
        {"bar":0,"u":1000000,"v":3,"s":-1000000,"page":1000003,"depth":2}
    ]);
    let a = certify(&x).unwrap();
    assert_eq!(a["crossing"], true);
    assert_eq!(a["W_zero"], true);
    assert_eq!(a["RE_zero"], true);
    assert_eq!(a["derived_limit_zero"], true);
    assert_eq!(a["bidegree_stable"], false);
    assert_eq!(a["rows"][0]["shifted_seed"], json!([[0, 0]]));
    assert_eq!(a["rows"][0]["nested_crossing_cap"], 2);
    let route = "convergence_crossing";
    let mut proof = enc_boardman::certify(route, &x).unwrap();
    enc_boardman::check(route, &x, &proof).unwrap();
    proof["proof"]["facts"]["rows"][0]["nested_crossing_cap"] = json!(1);
    assert!(enc_boardman::check(route, &x, &proof).is_err());
    assert_eq!(a["probes"][0]["summand"]["d_r"], 2);
    assert_eq!(a["probes"][1], json!({"coordinate":0,"summand":null}));

    // The persistent vertical stripe gives nonzero lim^1 in one column.
    // The shift of the u-coordinate kills its image in the outer colimit.
    let a = certify(&grid(json!([0]), json!([2]), json!([[1]]))).unwrap();
    assert_eq!(a["W_zero"], true);
    assert_eq!(a["RE_zero"], false);
    assert_eq!(a["derived_limit_zero"], false);
    assert_eq!(a["rows"][0]["outer_map"], "killed_below_stripes");

    // A checker must not infer the quadrant from one zero entry.
    let a = certify(&grid(json!([1, 0]), json!([1, 0]), json!([[0, 0], [0, 2]]))).unwrap();
    assert_eq!(a["W_zero"], false);
    assert_eq!(a["crossing"], false);
    assert_eq!(a["rows"][0]["outer_map"], "surviving_diagonal");
    assert_eq!(a["rows"][0]["nested_crossing_cap"], Value::Null);
}

#[test]
fn two_infinite_stripes_and_no_quadrant() {
    let mut x = grid(json!([0, 1]), json!([0, 1]), json!([[1, 1], [1, 0]]));
    let a = certify(&x).unwrap();
    assert_eq!(a["crossing_bounds"], json!([[3, 0, 0], [3, 0, 0]]));
    assert_eq!(a["rows"][0]["unbounded_u"], true);
    assert_eq!(a["rows"][0]["unbounded_v"], true);
    assert_eq!(a["RE_zero"], false);
    assert_eq!(a["W_zero"], true);
    x["bars"][0]["seed"][1][1] = json!(1);
    assert_eq!(certify(&x).unwrap()["crossing"], false);
    for (field, val) in [
        ("prime", json!(15)),
        ("seed", json!([[1]])),
        ("u", json!([])),
        ("v", json!([0, 5])),
        ("u", json!(vec![0; 9])),
        ("tail_zero", json!(true)),
    ] {
        let mut bad = x.clone();
        bad["bars"][0][field] = val;
        assert!(certify(&bad).is_err());
    }
    let mut zero = grid(json!([1]), json!([1]), json!([[0]]));
    assert_eq!(certify(&zero).unwrap()["uniform_stable_from"], 1);
    zero["probes"] = json!([{"bar":0,"u":1,"v":1,"s":0,"page":0,"depth":1}]);
    assert!(certify(&zero).is_err());
}
