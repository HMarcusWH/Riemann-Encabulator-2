use riemann_encabulator_solver::{schur, Meter};
use serde_json::{json, Value};

fn meter() -> Meter {
    Meter::new(1_000_000, 4096)
}
fn run(g: &Value) -> Value {
    schur::validate(g).unwrap();
    let result = schur::solve(g, &mut meter()).unwrap();
    schur::check(g, &result, &mut meter()).unwrap();
    result
}
fn block() -> Value {
    json!({"kind":"integral_schur","ring":"Z","degree":0,
        "weights":[[0,0],[0,2]],"differentials":[[["1","1"],["1","3"]]],
        "pivot":null,"rhs":["0","1"]})
}

#[test]
fn parity_and_the_filtered_pivot() {
    let mut g = block();
    let cert = run(&g);
    assert_eq!(cert["cancelled"], 1);
    assert_eq!(cert["smith"]["diagonal"], json!(["1", "2"]));
    assert_eq!(
        cert["reduced"],
        json!({"weights":[[0],[2]],"differentials":[[["2"]]]})
    );
    assert_eq!(cert["response"]["modulus"], "2");
    assert_eq!(cert["projection"], json!([[["0", "1"]], [["-1", "1"]]]));
    assert_eq!(cert["inclusion"], json!([[["-1"], ["1"]], [["0"], ["1"]]]));
    assert_eq!(cert["homotopy"], json!([[["1", "0"], ["0", "0"]]]));
    g["rhs"] = json!(["3", "5"]);
    assert_eq!(run(&g)["response"], json!({"solution":["2","1"]}));
    // The full differential still has a Smith unit. The selected pivot now
    // raises filtration, so its inverse could not define a filtered homotopy.
    g["pivot"] = json!({"rows":[0],"columns":[0]});
    g["weights"] = json!([[0, 0], [1, 0]]);
    let kept = run(&g);
    assert_eq!(kept["cancelled"], 0);
    assert_eq!(kept["inverse"], Value::Null);
    assert_eq!(kept["reduced"]["differentials"], g["differentials"]);
    assert!(schur::check(&g, &cert, &mut meter()).is_err());
    g["pivot"] = Value::Null;
    let other = run(&g);
    assert_eq!(other["cancelled"], 1);
    assert_eq!(other["rows"], json!([1]));
    assert_eq!(other["reduced"]["weights"], json!([[0], [1]]));
}

#[test]
fn nonunit_submatrix_can_have_a_smith_unit() {
    let mut g = block();
    g["weights"] = json!([[0, 0], [0, 0]]);
    g["differentials"] = json!([[["2", "0"], ["0", "3"]]]);
    g["pivot"] = json!({"rows":[0],"columns":[0]});
    let keep = run(&g);
    assert_eq!(keep["cancelled"], 0);
    assert_eq!(keep["reduced"]["differentials"], g["differentials"]);
    g["pivot"] = json!({"rows":[1,0],"columns":[0,1]});
    let compress = run(&g);
    assert_eq!(compress["rows"], json!([1]));
    assert_eq!(compress["columns"], json!([0]));
    assert_eq!(compress["cancelled"], 1);
    assert_eq!(compress["reduced"]["differentials"], json!([[["6"]]]));
    assert_eq!(compress["smith"]["diagonal"], json!(["1", "6"]));
    // The exact same matrix with the two factors on distinct layers
    // cannot combine their relatively prime pivots by a filtered operation.
    g["weights"] = json!([[-1, 1], [-1, 1]]);
    assert_eq!(run(&g)["cancelled"], 0);
}

#[test]
fn adjacent_maps_and_free_obstruction() {
    let g = json!({"kind":"integral_schur","ring":"Z","degree":1,
        "weights":[[-1],[0,0,0],[0,0,0],[1]],
        "differentials":[[["1"],["-1"],["2"]],[["1","1","0"],["1","1","0"],["0","2","1"]],[["1","-1","0"]]],
        "pivot":{"rows":[2,0],"columns":[2,0]},"rhs":["0","1","0"]});
    let c = run(&g);
    assert_eq!(c["cancelled"], 2);
    assert_eq!(
        c["reduced"]["differentials"],
        json!([[["-1"]], [["0"]], [["-1"]]])
    );
    assert_eq!(c["response"]["modulus"], "0");
    assert_eq!(c["smith"]["rank"], 2);
    let mut other = c.clone();
    other["response"] = json!({"obstruction":["2","-2","0"],"modulus":"0"});
    schur::check(&g, &other, &mut meter()).unwrap();
    other["response"]["obstruction"][1] = json!("-1");
    assert!(schur::check(&g, &other, &mut meter()).is_err());
    other = c;
    other["reduced"]["differentials"][2][0][0] = json!("1");
    assert!(schur::check(&g, &other, &mut meter()).is_err());
    let mut curved = g;
    curved["differentials"][2][0][0] = json!("0");
    assert!(schur::validate(&curved).is_err());
}

#[test]
fn exact_reconstruction_over_long_weight_gaps_and_large_coefficients() {
    let mut g = block();
    let a = "340282366920938463463374607431768211456";
    g["differentials"] = json!([[["1", "0"], [a, "1"]]]);
    g["weights"] = json!([[-1000000000, 1000000000], [-1000000000, 1000000000]]);
    g["rhs"] = json!(["1", a]);
    let c = run(&g);
    assert_eq!(c["cancelled"], 2);
    assert_eq!(c["inverse"], json!([["1", "0"], [format!("-{a}"), "1"]]));
    assert_eq!(c["homotopy"][0], c["inverse"]);
    assert_eq!(c["reduced"]["weights"], json!([[], []]));
    assert_eq!(c["reduced"]["differentials"], json!([[]]));
    assert_eq!(c["response"]["solution"], json!(["1", "0"]));
    assert_eq!(
        schur::solve(&g, &mut Meter::new(50000, 128)).unwrap_err(),
        "budget"
    );
    assert_eq!(
        schur::solve(&g, &mut Meter::new(15, 4096)).unwrap_err(),
        "budget"
    );
    assert_eq!(
        schur::check(&g, &c, &mut Meter::new(15, 4096)).unwrap_err(),
        "budget"
    );
}

#[test]
fn rectangular_and_zero_groups() {
    let mut g = block();
    g["weights"] = json!([[], [0, 0], [-1, 0, 2], []]);
    g["differentials"] = json!([[[], []], [["0", "0"], ["2", "3"], ["3", "4"]], []]);
    g["degree"] = json!(1);
    g["rhs"] = json!(["0", "1", "1"]);
    let c = run(&g);
    assert_eq!(c["cancelled"], 1);
    assert_eq!(c["reduced"]["weights"], json!([[], [0], [-1, 2], []]));
    assert_eq!(c["response"]["solution"], json!(["-1", "1"]));
    g["degree"] = json!(0);
    g["rhs"] = json!(["1", "0"]);
    let c = run(&g);
    assert_eq!(c["response"]["modulus"], "0");
    assert_eq!(c["smith"]["rank"], 0);
    g["degree"] = json!(2);
    g["rhs"] = json!([]);
    assert_eq!(run(&g)["response"]["solution"], json!(["0", "0", "0"]));
    g["rhs"] = Value::Null;
    assert_eq!(run(&g)["response"], Value::Null);
}

#[test]
fn malformed_subjects_and_mutated_witnesses_are_rejected() {
    let g = block();
    let c = run(&g);
    for (field, val) in [
        ("degree", json!(1)),
        ("ring", json!("Q")),
        ("weights", json!([[1, 0], [0, 2]])),
        ("pivot", json!({"rows":[0,0],"columns":[0,1]})),
        ("pivot", json!({"rows":[1],"columns":[0,1]})),
        ("pivot", json!({"rows":[0],"columns":[2]})),
        ("rhs", json!([0, 1])),
        ("rhs", json!(["01", "2"])),
        ("rhs", json!(["-0", "1"])),
        ("hypotheses", json!([])),
    ] {
        let mut bad = g.clone();
        bad[field] = val;
        assert!(schur::validate(&bad).is_err(), "{bad}");
        assert!(schur::check(&bad, &c, &mut meter()).is_err());
    }
    for (pointer, value) in [
        ("/smith/diagonal/1", json!("1")),
        ("/smith/rank", json!(1)),
        ("/blocks/0/smith/u_inverse/0/0", json!("2")),
        ("/blocks/0/weight", json!(3)),
        ("/blocks", json!([])),
        ("/projection/1/0/0", json!("0")),
        ("/inclusion/0/0/0", json!("1")),
        ("/homotopy/0/0/1", json!("1")),
        ("/inverse/0/0", json!("-1")),
        ("/response/modulus", json!("3")),
        ("/response", json!({"solution":["0","0"]})),
        ("/rows/0", json!(1)),
        ("/columns/0", json!(1)),
        ("/cancelled", json!(2)),
        ("/reduced/weights/1/0", json!(1)),
        ("/reduced/differentials/0/0/0", json!("1")),
    ] {
        let mut other = c.clone();
        *other.pointer_mut(pointer).unwrap() = value;
        assert!(schur::check(&g, &other, &mut meter()).is_err(), "{pointer}");
    }
}

#[test]
fn exhaustive_integral_minors() {
    // For two rows the gcd of entries and the determinant determine
    // the invariant factors. Test D x = (1,0) separately by Cramer's rule.
    fn gcd(a: i32, b: i32) -> i32 {
        if b == 0 {
            a.abs()
        } else {
            gcd(b, a % b)
        }
    }
    let mut g = block();
    g["weights"] = json!([[0, 0], [0, 0]]);
    g["rhs"] = json!(["1", "0"]);
    for mut n in 0i32..625 {
        let [a, b, c, d] = std::array::from_fn(|_| {
            let x = n % 5 - 2;
            n /= 5;
            x
        });
        let det = (a * d - b * c).abs();
        let k = gcd(gcd(a, b), gcd(c, d));
        let member = if det == 0 {
            c == 0 && d == 0 && k == 1
        } else {
            d % det == 0 && c % det == 0
        };
        let count = usize::from(k == 1) + usize::from(det == 1);
        g["differentials"] = json!([[
            [a.to_string(), b.to_string()],
            [c.to_string(), d.to_string()]
        ]]);
        let t = run(&g);
        assert_eq!(t["cancelled"], count, "{g}");
        assert_eq!(t["response"]["solution"].is_array(), member, "{g}");
        if count == 1 {
            assert_eq!(
                t["reduced"]["differentials"][0][0][0],
                det.to_string(),
                "{g}"
            );
        }
    }
}
