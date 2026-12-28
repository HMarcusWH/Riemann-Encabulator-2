use super::*;

fn family(target: &str, variables: V, law: V) -> V {
    json!({"kind":"parametric","ring":"Z","index":"N","grading":"cochain",
        "assembly":if target=="ordinary_cohomology"{"sum"}else{"product"},
        "filtration":"tail","target":target,"variables":variables,"law":law})
}

fn solve_family(s: &V) -> V {
    derive(s, 100_000, 63, 32).expect("family result")
}

// Evaluate the public formula directly, without using the producer's polynomial type.
fn accepts(answer: &V, assignment: &V) -> bool {
    answer["formula"].as_array().unwrap().iter().all(|atom| {
        let value = atom["terms"]
            .as_array()
            .unwrap()
            .iter()
            .map(|term| {
                term[1]
                    .as_array()
                    .unwrap()
                    .iter()
                    .fold(term[0].as_i64().unwrap(), |v, name| {
                        v * assignment[name.as_str().unwrap()].as_i64().unwrap()
                    })
            })
            .sum::<i64>();
        if atom["test"] == "unit" {
            value.abs() == 1
        } else {
            assert_eq!(atom["test"], "zero");
            value == 0
        }
    })
}

fn blocks() -> V {
    family(
        "ordinary_cohomology",
        json!(["a", "b", "c"]),
        json!({"type":"polynomial",
        "head":[],"tails":[[[1,[[1,["n"]]]],[[[1,["a"]]],[[1,["b","n"]],[1,["c"]]]]]]}),
    )
}

#[test]
fn polynomial_row_operation_and_changed_power() {
    let a = solve_family(&blocks());
    let mut b = blocks();
    b["law"]["tails"][0] = json!([
        [
            [[1, []], [-17, ["a"]], [1, ["n", "a", "n"]]],
            [
                [1, ["n"]],
                [1, ["b", "n", "n", "n"]],
                [-17, ["n", "b"]],
                [1, ["c", "n", "n"]],
                [-17, ["c"]]
            ],
            0
        ],
        [[[1, ["a"]]], [[1, ["b", "n"]], [1, ["c"]]], 0],
        [0, 0, 1]
    ]);
    let b = solve_family(&b);
    assert_eq!(a, b);
    let mut c = blocks();
    c["law"]["tails"][0][0][1] = json!([[1, ["n", "n"]]]);
    let c = solve_family(&c);
    assert_ne!(a["formula"], c["formula"]);
    let mut checks = 0;
    for x in -4i64..=4 {
        for y in -4i64..=4 {
            for z in -4i64..=4 {
                let point = json!({"a":x,"b":y,"c":z});
                for (report, ok) in [(&a, x == y), (&b, x == y), (&c, x == 0 && y == 0)] {
                    assert_eq!(accepts(report, &point), ok && z.abs() == 1);
                    checks += 1;
                }
            }
        }
    }
    assert_eq!(checks, 2187);
}

#[test]
fn linear_witness_beyond_sample_grid_requires_exact_divisibility() {
    let mut s = family(
        "ordinary_cohomology",
        json!(["p", "q"]),
        json!({"type":"polynomial","head":[],"tails":[[[[[3,["p"]],[-30001,[]],[1,["q","n"]],[-9234,["n"]]]]]]}),
    );
    let (a, work, trials) = measured(&s, 100000, 63, 3).unwrap();
    assert_eq!(a["satisfying"], json!({"p":10000,"q":9234}));
    assert!(accepts(&a, &a["satisfying"]));
    assert!(!accepts(&a, &a["refuting"]));
    assert!(trials <= 3);
    assert_eq!(derive(&s, work - 1, 63, 3).unwrap_err(), "budget");
    // Neither 30,001 nor 29,999 is a multiple of 3.
    s["law"]["tails"][0][0][0][1][0] = json!(-30000);
    assert_eq!(derive(&s, 100000, 63, 32).unwrap_err(), "budget");
}

#[test]
fn every_residue_matters_but_finite_heads_do_not() {
    let mut s = family(
        "ordinary_cohomology",
        json!([]),
        json!({"type":"polynomial","head":[[[2]],[[0]]],"tails":[[[1]],[[-1]]]}),
    );
    let good = solve_family(&s);
    assert!(accepts(&good, &json!({})));
    assert_eq!(good["certificate"]["head_levels"], 2);
    s["law"]["tails"][1][0][0] = json!([[1, ["n"]]]);
    let bad = solve_family(&s);
    assert!(bad["satisfying"].is_null() && bad["refuting"] == json!({}));
    s["assembly"] = json!("product");
    assert_eq!(solve_family(&s)["formula"], json!([]));
}

fn shift_family(successor: &[usize], weights: &[&str]) -> V {
    family(
        "ordinary_cohomology",
        json!(weights),
        json!({"type":"shift","block":"pivot",
        "successor":successor,"q":vec![2;weights.len()],"d":vec![1;weights.len()],"weights":weights}),
    )
}

#[test]
fn all_small_functional_graphs_agree_with_path_multiplication() {
    let mut checks = 0;
    for n in 1usize..=4 {
        let vars = &["a", "b", "c", "d"][..n];
        for mut choice in 0..n.pow(n as u32) {
            let succ: Vec<_> = (0..n)
                .map(|_| {
                    let s = choice % n;
                    choice /= n;
                    s
                })
                .collect();
            let report = solve_family(&shift_family(&succ, vars));
            for mut assignment in 0..3usize.pow(n as u32) {
                let mut point = json!({});
                let weights: Vec<_> = vars
                    .iter()
                    .map(|name| {
                        let w = [-2, 0, 3][assignment % 3];
                        assignment /= 3;
                        point[*name] = json!(w);
                        w
                    })
                    .collect();
                let nilpotent = (0..n).all(|mut s| {
                    let mut w = 1;
                    for _ in 0..n {
                        w *= weights[s];
                        s = succ[s];
                    }
                    w == 0
                });
                assert_eq!(accepts(&report, &point), nilpotent);
                checks += 1;
            }
        }
    }
    assert_eq!(checks, 21504);
}

#[test]
fn pivot_is_distinct_from_the_torsion_block() {
    let mut s = shift_family(&[1, 0, 3, 4, 2, 1], &["a", "b", "c", "d", "e", "f"]);
    let pivot = solve_family(&s);
    assert_eq!(
        pivot["formula"],
        json!([{"test":"zero","terms":[[1,["a","b"]]]},
                                       {"test":"zero","terms":[[1,["c","d","e"]]]}])
    );
    s["law"]["block"] = json!("torsion");
    let sum = solve_family(&s);
    assert_eq!(pivot["formula"], sum["certificate"]["pivot_formula"]);
    assert_eq!(sum["certificate"]["residual"], 2);
    assert!(sum["satisfying"].is_null());
    s["assembly"] = json!("product");
    let product = solve_family(&s);
    assert_eq!(product["formula"], json!([]));
    assert_eq!(product["certificate"]["residual"], 2);
}

#[test]
fn repeated_weights_and_constants() {
    let mut s = shift_family(&[1, 0, 2, 3], &["a", "b", "c", "d"]);
    s["variables"] = json!(["rate"]);
    s["law"]["weights"] = json!(["rate", "rate", 0, 3]);
    let v = solve_family(&s);
    assert_eq!(
        v["formula"],
        json!([{"test":"zero","terms":[[1,["rate"]]]},
                                   {"test":"zero","terms":[[1,[]]]}])
    );
    assert!(v["satisfying"].is_null());
    assert_eq!(v["refuting"], json!({"rate":0}));
}

#[test]
fn nonuniform_cutoff_and_eventual_alternating_obstruction() {
    let mut s = family(
        "ML",
        json!(["t"]),
        json!({"type":"shear","zeros":{"kind":"squares"},"shear":[[1,["t"]],[1,["n","n"]]]}),
    );
    let all = solve_family(&s);
    assert_eq!(all["formula"], json!([]));
    assert_eq!(all["certificate"]["image"], json!([[1, 0]]));
    for (levels, start) in [(json!([0, 1, 4, 9]), 10), (json!([]), 0)] {
        s["law"]["zeros"] = json!({"kind":"finite","levels":levels});
        let none = solve_family(&s);
        assert!(none["satisfying"].is_null());
        assert_eq!(none["certificate"]["start"], start);
    }
    s["law"]["zeros"]["levels"] = json!([1, 0]);
    assert!(validate(&s).is_err());
}

#[test]
fn integral_inclusion_splits_and_divisibility() {
    let mut s = family(
        "exactness",
        json!(["u"]),
        json!({"type":"affine",
        "incoming":[[[1],[0]],[[1],[0]]],"outgoing":[[[0,1]],[[0,0]]]}),
    );
    let (a, work, attempts) = measured(&s, 100000, 63, 32).unwrap();
    assert_eq!(attempts, 2);
    assert_eq!(a["formula"], json!([{"test":"zero","terms":[[1,["u"]]]}]));
    assert_eq!(a["equivalence"], false);
    assert!(a["refuting"].is_null());
    assert_eq!(derive(&s, work - 1, 63, 32).unwrap_err(), "budget");
    assert_eq!(derive(&s, work, 63, 1).unwrap_err(), "budget");
    s["law"]["incoming"][1][0][0] = json!(0);
    let all = solve_family(&s);
    assert_eq!(all["formula"], json!([]));
    s["law"]["incoming"][0][0][0] = json!(2);
    let open = solve_family(&s);
    assert_eq!(open["obligations"], json!(["integral_inclusion"]));
    assert!(open["formula"].is_null());
    s["law"]["outgoing"][1][0][0] = json!(1);
    assert!(validate(&s).is_err());
}

#[test]
fn crossing_bound_only_controls_the_given_relation() {
    let mut s = family(
        "chain_bound",
        json!([]),
        json!({"type":"crossing","successors":[[1,2],[2],[]]}),
    );
    let report = solve_family(&s);
    assert_eq!(
        report["certificate"],
        json!({"bound":2,"excluded_length":4,"potential":[2,1,0]})
    );
    assert_eq!(report["obligations"], json!(["differential_coverage"]));
    s["law"]["successors"][2] = json!([0]);
    let cycle = solve_family(&s);
    assert!(cycle["formula"].is_null());
    assert_eq!(
        cycle["obligations"],
        json!(["strict_potential", "differential_coverage"])
    );
}

#[test]
fn malformed_input_or_exhaustion_never_proves_divergence() {
    let mut s = shift_family(&[1, 0], &["a", "b"]);
    for key in ["d", "q"] {
        s["law"][key][0] = json!(0);
        assert!(validate(&s).is_err());
        s["law"][key][0] = json!(1);
    }
    for field in [
        "assembly",
        "index",
        "filtration",
        "grading",
        "target",
        "variables",
    ] {
        let mut bad = s.clone();
        bad[field] = json!(false);
        assert!(validate(&bad).is_err());
    }
    s["law"]["successor"] = json!([[1, 0], [0]]);
    assert!(validate(&s).is_err());
    let mut p = blocks();
    assert_eq!(derive(&p, 1, 63, 32).unwrap_err(), "budget");
    assert_eq!(derive(&p, 100_000, 63, 1).unwrap_err(), "budget");
    p["law"]["tails"][0][0][0] = json!(256);
    assert_eq!(derive(&p, 100_000, 8, 32).unwrap_err(), "budget");
    p["law"]["tails"][0][0][0] = json!([[1, ["unknown"]]]);
    assert!(validate(&p).is_err());
}
#[test]
fn composition_binds_support_parameters_coefficients_and_proof() {
    use crate::Composer;
    for example in [
        include_str!("../../examples/composition/parametric.json"),
        include_str!("../../examples/conditions/transient.json"),
        include_str!("../../examples/conditions/torsion.json"),
        include_str!("../../examples/conditions/block_n.json"),
        include_str!("../../examples/conditions/block_nn.json"),
        include_str!("../../examples/conditions/shear_finite.json"),
        include_str!("../../examples/conditions/shear_squares.json"),
        include_str!("../../examples/conditions/affine.json"),
        include_str!("../../examples/conditions/crossing.json"),
    ] {
        let q: V = serde_json::from_str(example).unwrap();
        let s = &q["objects"]["family"];
        let plan = Composer::plan(&q).unwrap();
        assert_eq!(plan["missing"], json!([]));
        let answer = Composer::solve(&q).unwrap();
        assert_eq!(answer["status"], "constructed", "{answer}");
        let mut candidate = answer["candidate"].clone();
        let check = Composer::check(&q, &candidate).unwrap();
        assert_eq!(check["conclusion"], solve_family(s));
        let mut other = q.clone();
        other["objects"]["family"]["assembly"] = json!(if s["assembly"] == "sum" {
            "product"
        } else {
            "sum"
        });
        assert!(Composer::check(&other, &candidate).is_err());
        other = q.clone();
        other["objective"]["quantifiers"]
            .as_array_mut()
            .unwrap()
            .reverse();
        assert!(Composer::check(&other, &candidate).is_err());
        let evidence = &mut candidate["nodes"][0]["evidence"]["conditions"];
        let was_exact = evidence["equivalence"] == true;
        evidence["equivalence"] = json!(!was_exact);
        assert!(Composer::check(&q, &candidate).is_err());
    }
}
