use enc_boardman::{certify, check};
use serde_json::{json, Value};

const METHOD: &str = "convergence_boardman";

fn couple(bars: Vec<Value>) -> Value {
    json!({"grading":"cohomological","bars":bars})
}

fn bar(left: Value, right: Value, degree: Value) -> Value {
    json!({"domain":"N","degree":degree,"module":"Z","left":left,"right":right})
}

fn app(c: &Value, t: &str, rule: &str, w: &str) -> Value {
    json!({"couple":c,"target":t,"theorem":rule,"obstruction":w})
}

fn evaluate(x: &Value) -> Value {
    let y = certify(METHOD, x).unwrap();
    check(METHOD, x, &y).unwrap();
    let mut broken = y.clone();
    broken["conclusion"]["conditional"] = Value::Null;
    assert!(check(METHOD, x, &broken).is_err());
    let mut alt = x.clone();
    alt["couple"]["grading"] = json!("homological");
    assert!(check(METHOD, &alt, &y).is_err());
    y["conclusion"].clone()
}

#[test]
fn positive_both_targets_all_criteria() {
    for target in ["limit", "colimit"] {
        let col = target == "colimit";
        for (edge, rules) in [
            (-1, vec!["6.1", "auto"]),
            (1, vec!["7.1", if col { "7.3" } else { "7.4" }, "auto"]),
            (0, vec!["8.2", if col { "8.10" } else { "8.13" }, "auto"]),
        ] {
            let at = json!([edge, edge, 0]);
            let mut bars = vec![if col {
                bar(Value::Null, at, json!([0, 1, 0]))
            } else {
                bar(json!([edge + 1, edge, 0]), Value::Null, json!([0, 1, 0]))
            }];
            if edge == 0 {
                bars.push(bar(json!([0, -1, 0]), json!([0, 0, 1]), json!([2, 1, 0])))
            }
            let c = couple(bars);
            for rule in rules {
                for route in ["direct", "crossing", "auto"] {
                    let ans = evaluate(&app(&c, target, rule, route));
                    assert_eq!(ans["strong_convergence"], true, "{ans}");
                    if rule == "auto" {
                        assert_eq!(ans["theorem"], ["6.1", "8.2", "7.1"][(edge + 1) as usize]);
                    }
                    assert_eq!(ans["boardman_applied"], true);
                }
            }
        }
    }
}

#[test]
fn nonzero_w_is_not_a_blanket_disproof() {
    let c = couple(vec![bar(
        json!([0, -1, 0]),
        json!([0, 1, 0]),
        json!([0, 0, 0]),
    )]);
    for rule in ["auto", "whole_limit"] {
        let q = app(&c, "limit", rule, "auto");
        let r = evaluate(&q);
        assert_eq!(r["theorem"], "whole_limit");
        assert_eq!(r["strong_convergence"], true);
        assert_eq!(r["obstruction_route"], "not_required");
        assert!(r.get("RA_infty_zero").is_none());
        let mut answer = certify(METHOD, &q).unwrap();
        let facts = &answer["proof"]["facts"]["couple"];
        assert_eq!(facts["W_zero"], false);
        assert_eq!(facts["derived_limit_zero"], false);
        answer["conclusion"]["RA_infty_zero"] = json!(true);
        assert!(check(METHOD, &q, &answer).is_err());
    }
    assert!(certify(METHOD, &app(&c, "colimit", "whole_limit", "auto")).is_err());
    for rule in ["auto", "8.2", "8.13"] {
        let r = evaluate(&app(&c, "limit", rule, "direct"));
        assert_eq!(r["missing"], json!(["W_zero"]));
        assert!(r["strong_convergence"].is_null());
        assert_eq!(r["boardman_applied"], false);
    }
    let fold = couple(vec![
        json!({"model":"boardman_fold","completion":"product"}),
    ]);
    let x = evaluate(&app(&fold, "colimit", "8.10", "direct"));
    assert_eq!(x["strong_convergence"], false);
    assert_eq!(x["status"], "disproved");
    let wrong = app(&fold, "limit", "8.10", "auto");
    assert!(certify(METHOD, &wrong).is_err());
    assert_eq!(
        evaluate(&app(&fold, "colimit", "8.2", "omit"))["status"],
        "inconclusive"
    );
    let raw = couple(vec![json!({"model":"boardman_fold","completion":"sum"})]);
    assert_eq!(
        evaluate(&app(&raw, "colimit", "8.10", "direct"))["status"],
        "inconclusive"
    );
}

#[test]
fn comparison_validates_survivors_and_permits_reordered_proof() {
    let g = bar(Value::Null, json!([0, 1, 0]), json!([0, 1, 0]));
    let h = bar(Value::Null, json!([1, 0, 0]), json!([1, 1, 0]));
    let p = bar(json!([1, 0, 0]), json!([1, 1, 0]), json!([1, 1, 0]));
    let a = couple(vec![g.clone(), p, h.clone()]);
    let b = couple(vec![h, g]);
    let f = json!({"source":a,"destination":b,"target":"colimit","map":"common_survivors"});
    let m = "convergence_compare";
    let mut y = certify(m, &f).unwrap();
    assert_eq!(y["conclusion"]["filtered_isomorphism"], true);
    let pairs = y["proof"]["facts"]["pairs"].as_array_mut().unwrap();
    pairs.reverse();
    check(m, &f, &y).unwrap();
    y["proof"]["facts"]["pairs"][0] = json!([0, 0]);
    assert!(check(m, &f, &y).is_err());
    let mut bad = f.clone();
    bad["destination"]["bars"][0]["module"] = json!("Q");
    assert!(certify(m, &bad).is_err());
}

#[test]
fn refuse_an_unverified_obstruction_and_false_plateau() {
    let a = couple(vec![bar(Value::Null, json!([0, 1, 0]), json!([0, 1, 0]))]);
    let mut bad = app(&a, "colimit", "8.2", "direct");
    bad["W_zero"] = json!(true);
    assert!(certify(METHOD, &bad).is_err());
    let x =
        json!({"direction":"inverse","ring":"Z","family":{"kind":"unknown","prefix":vec![1;32]}});
    let r = certify("tower_mittag_leffler", &x).unwrap();
    assert!(r["conclusion"]["ml"].is_null());
    assert_eq!(r["conclusion"]["status"], "inconclusive");
    assert!(certify("tower_colimit", &x).is_err());
}
