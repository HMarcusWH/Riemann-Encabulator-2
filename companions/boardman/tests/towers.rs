//! Public tower API, golden replay and intentionally adverse controls.
use enc_boardman::towers::certify;
use serde_json::{json, Value};

fn inverse(ring: &str, family: Value) -> Value {
    certify(&json!({"direction":"inverse","ring":ring,"family":family})).unwrap()
}

#[test]
fn independent_fixtures() {
    let corpus: Value = serde_json::from_str(include_str!("../data/towers/replay.json")).unwrap();
    let cases = corpus["cases"].as_array().unwrap();
    assert_eq!(cases.len(), 98);
    for case in cases {
        let v = certify(&case["input"]).unwrap();
        assert_eq!(v, case["certificate"], "{}", case["name"]);
    }
    for bad in corpus["rejections"].as_array().unwrap() {
        assert!(certify(bad).is_err(), "accepted {bad}");
    }
}

#[test]
fn unknown_is_never_zero_by_sampling() {
    for x in [0, 1, 2] {
        let prefix = vec![x; 32];
        let unknown = inverse("Z", json!({"kind":"unknown","prefix":prefix}));
        for key in ["limit_zero", "lim1_zero", "ml", "colimit_zero"] {
            assert!(unknown[key].is_null());
        }
        let tower = |a| inverse("Z", json!({"kind":"periodic","prefix":prefix,"cycle":[a]}));
        assert_eq!(tower(0)["limit_zero"], true);
        assert_eq!(tower(1)["limit_zero"], false);
        assert_eq!(tower(2)["lim1_zero"], false);
    }
}

#[test]
fn doubling_obstructs_only_over_integers() {
    let f = json!({"kind":"periodic","prefix":[],"cycle":[2]});
    let v = inverse("Z", f.clone());
    assert_eq!(v["limit_zero"], true);
    assert_eq!(v["ml"], false);
    assert_eq!(v["lim1_zero"], false);
    assert_eq!(v["proof"]["divisibility_base"], "4");
    assert_eq!(v["proof"]["offset_coefficient"], "3");
    assert_eq!(
        v["proof"]["rhs"],
        json!({"first":0,"stride":2,"value":1,"else":0})
    );
    for r in ["Q", "F:2", "F:5", "Z/8", "Z/12"] {
        let a = inverse(r, f.clone());
        assert_eq!(a["lim1_zero"], true);
        assert_eq!(a["limit_zero"], r == "F:2" || r == "Z/8");
    }
    let direct = certify(&json!({"family":f,"direction":"direct","ring":"Z"})).unwrap();
    assert_eq!(direct["proof"]["invert"], "2");
    assert_eq!(direct["colimit_zero"], false);
    assert!(direct["lim1_zero"].is_null());
}

#[test]
fn checked_nonuniform_stabilization() {
    let v = inverse("Z", json!({"kind":"affine_zero","slope":1,"intercept":4}));
    assert_eq!(v["proof"]["uniform_in_degree"], false);
    assert_eq!(v["ml"], true);
    let s = inverse("Q", json!({"kind":"sparse_zero"}));
    assert_eq!(s["proof"]["uniform_delay"], false);
    assert_eq!(s["limit_zero"], true);
    let p = inverse("Z", json!({"kind":"projection"}));
    assert_eq!(p["limit_zero"], false);
    assert_eq!(p["lim1_zero"], true);
}

#[test]
fn finite_module_stability_by_element_enumeration() {
    // All two by two binary matrices over Z/4 and Z/6. Compare stable
    // cardinalities to direct iteration on the entire finite module.
    for q in [4usize, 6] {
        for mask in 0..16usize {
            let coeff = |i: usize| (mask >> i) & 1;
            let (a, b, c, d) = (coeff(0), coeff(1), coeff(2), coeff(3));
            let t = inverse(
                &format!("Z/{q}"),
                json!({"kind":"matrix","cycle":[[[a,b],[c,d]]],"prefix":[]}),
            );
            let mut elems: Vec<_> = (0..q * q).map(|k| (k / q, k % q)).collect();
            loop {
                let n = elems.len();
                for v in &mut elems {
                    *v = ((a * v.0 + b * v.1) % q, (c * v.0 + d * v.1) % q);
                }
                elems.sort();
                elems.dedup();
                if elems.len() == n {
                    break;
                }
            }
            assert_eq!(t["proof"]["stable_order"], elems.len().to_string());
            assert_eq!(t["limit_zero"], elems.len() == 1);
        }
    }
}

#[test]
fn determinant_distinguishes_unit_subspaces() {
    for (matrix, zero) in [
        (json!([[2, 1], [0, 2]]), true),
        (json!([[1, 1], [0, 2]]), false),
        (json!([[0, -1, 0], [1, 0, 0], [0, 0, 5]]), false),
    ] {
        let t = inverse("Z", json!({"kind":"matrix","prefix":[],"cycle":[matrix]}));
        assert_eq!(t["ml"], false);
        assert_eq!(t["lim1_zero"], false);
        assert_eq!(t["limit_zero"], zero);
    }
}

#[test]
fn source_identity_and_composition_order() {
    let family = json!({"kind":"matrix","prefix":[],"cycle":[[[1,2],[0,1]],[[2,0],[1,1]]]});
    let inv = inverse("Q", family.clone());
    let dir = certify(&json!({"direction":"direct","family":family,"ring":"Q"})).unwrap();
    assert_eq!(
        inv["proof"]["period_matrix"],
        json!([["4", "2"], ["1", "1"]])
    );
    assert_eq!(
        dir["proof"]["period_matrix"],
        json!([["2", "4"], ["1", "3"]])
    );
    let bad =
        json!({"family":{"kind":"projection"},"direction":"inverse","ring":"Z","verified":true});
    assert!(certify(&bad).is_err());
}

#[test]
fn homology_keeps_torsion_and_enforces_composition() {
    let f = json!({"kind":"diagram","operation":"homology","maps":[[[3],[6]],[[-2,1]]]});
    let z = inverse("Z", f.clone());
    assert_eq!(z["proof"]["torsion"], json!(["3"]));
    assert_eq!(z["proof"]["exact_at_middle"], false);
    assert_eq!(inverse("Q", f.clone())["proof"]["exact_at_middle"], true);
    assert_eq!(inverse("F:3", f)["proof"]["exact_at_middle"], false);
    let g = json!({"kind":"diagram","operation":"homology","maps":[[[2]],[[3]]]});
    assert_eq!(inverse("Z/6", g.clone())["proof"]["exact_at_middle"], true);
    assert!(certify(&json!({"direction":"inverse","ring":"Z","family":g})).is_err());
}

#[test]
fn pullback_and_intersection_over_torsion_are_distinct() {
    // At multiplication by 2 on Z/4 the image has two elements and the
    // pullback with itself has eight. Their dimensions cannot be substituted.
    let f = |operation: &str| {
        inverse(
            "Z/4",
            json!({"kind":"diagram","operation":operation,"maps":[[[2]],[[2]]]}),
        )
    };
    assert_eq!(f("pullback")["proof"]["order"], "8");
    assert_eq!(f("pushout")["proof"]["order"], "8");
    assert_eq!(f("intersection")["proof"]["order"], "2");
}

#[test]
fn periodic_sections_must_split_the_original_ring() {
    let family = json!({"kind":"simultaneous","cycle":[[[[2]],[[3]]],[[[-1]],[[7]]]]});
    assert!(certify(&json!({"direction":"inverse","ring":"Z","family":family})).is_err());
    let t = inverse("Q", family);
    assert_eq!(t["lim1_zero"], true);
    assert_eq!(t["limit_zero"], false);
    assert_eq!(
        t["proof"]["period"][0]["compressed"],
        json!([[["-2"]], [["11"]], [["21"]]])
    );
    assert_eq!(t["proof"]["period"][0]["section_denominator"], "2");
    assert_eq!(t["proof"]["quantifier"], "all_product_targets");
}
