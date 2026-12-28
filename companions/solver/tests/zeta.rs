//! Public-API checks. The independent Python campaign also exercises the CLI.
use riemann_encabulator_solver::{
    zeta::{check, solve},
    Meter,
};
use serde_json::{json, Value};

fn fixture(id: &str) -> Value {
    let path = format!("{}/examples/zeta/{id}.json", env!("CARGO_MANIFEST_DIR"));
    serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap()
}
fn meter() -> Meter {
    Meter::new(10_000_000, 65536)
}
fn run(goal: &Value) -> Value {
    let answer = solve(goal, &mut meter()).unwrap();
    check(goal, &answer, &mut meter()).unwrap();
    answer
}
fn bad(goal: &Value) {
    assert!(solve(goal, &mut meter()).is_err());
}

#[test]
fn all_routes_check_and_reject_false_scope_and_extras() {
    for id in [
        "frequent_eventual",
        "gain_contradiction",
        "supplier_audit",
        "squarefree_sum",
        "same_level_moments",
        "fixture_cover",
    ] {
        let mut g = fixture(id);
        let mut r = run(&g);
        assert_eq!(r["route"], id);
        assert!(check(&g, &r, &mut Meter::new(0, 65536)).is_err());
        assert!(check(&g, &r, &mut Meter::new(10_000_000, 1)).is_err());
        r["scope"] = json!("universal");
        assert!(check(&g, &r, &mut meter()).is_err());
        g["unbound"] = json!("ignored");
        bad(&g);
    }
}

#[test]
fn one_joint_witness_after_every_threshold() {
    let mut g = fixture("frequent_eventual");
    assert_eq!(run(&g)["conclusion"]["first"], 52);
    g["threshold"] = json!(53);
    assert_eq!(run(&g)["conclusion"]["first"], 59);
    g["eventual"][1]["family"] = json!("unrelated");
    bad(&g);
    g["eventual"][1] = g["eventual"][0].clone();
    bad(&g);
}

#[test]
fn absolute_power_is_insufficient_for_log_contraction() {
    let mut g = fixture("frequent_eventual");
    g["threshold"] = json!(100);
    g["receiver"] = json!({"kind":"S5","horizon":101,"growth":10,"epsilon_num":1,"epsilon_den":2});
    let r = run(&g);
    assert_eq!(
        r["conclusion"]["receiver"],
        json!({"type":"S5","absolute":true,"contraction":false})
    );
    g["receiver"]["growth"] = json!(9);
    assert_eq!(run(&g)["conclusion"]["receiver"]["contraction"], true);
    g["receiver"]["horizon"] = json!(100);
    bad(&g);
}

#[test]
fn parity_observations_need_one_aperture() {
    let mut g = fixture("frequent_eventual");
    let p = json!({"aperture":52,"cutoff":52_u64.pow(4),"error":"1/12"});
    g["receiver"] = json!({"kind":"C1","n":12,"delta":"1/3","even":p,"odd":p});
    let r = run(&g);
    assert_eq!(
        r["conclusion"]["receiver"],
        json!({"type":"C1","both":true,
                "exponent":"1/36","margin":"1/4","tolerance":"1/12"})
    );
    g["receiver"]["odd"]["error"] = json!("1/11");
    assert_eq!(run(&g)["conclusion"]["receiver"]["both"], false);
    g["receiver"]["odd"] = json!({"aperture":53,"cutoff":53_u64.pow(4),"error":"0"});
    bad(&g);
}

#[test]
fn shared_window_requires_actual_containment_and_domination() {
    let mut g = fixture("frequent_eventual");
    g["frequent"]["origin"] = json!(0);
    g["frequent"]["stride"] = json!(1);
    g["eventual"][0]["id"] = json!("S5");
    g["eventual"][1]["id"] = json!("C1");
    g["threshold"] = json!(2048);
    g["receiver"] = json!({"kind":"shared_window","level":2048,"epsilon":"1/16",
        "delta":"1","n":12,"full":"2","positive":"1/2"});
    let r = run(&g);
    assert_eq!(r["conclusion"]["receiver"]["exponent"], "1/16");
    assert_eq!(r["conclusion"]["receiver"]["Y"], 2048 * 2048);
    g["receiver"]["positive"] = json!("5/2");
    bad(&g);
    g["receiver"]["positive"] = json!("1/2");
    g["receiver"]["level"] = json!(64);
    g["threshold"] = json!(64);
    bad(&g);
}

#[test]
fn comparison_rejects_context_drift_or_weak_gains() {
    let g = fixture("gain_contradiction");
    assert_eq!(run(&g)["conclusion"]["scale"], 52);
    for path in [
        "/lower/context/field",
        "/upper/context/normality",
        "/excess/context/scale",
        "/upper/context/automorphism",
        "/admissibility/prices/H",
        "/lower/prices/J",
        "/upper/class",
    ] {
        let mut alt = g.clone();
        *alt.pointer_mut(path).unwrap() = json!("changed");
        bad(&alt);
    }
    for request in ["1/0", "7/2", "18/4", "10/2", "-1"] {
        let mut alt = g.clone();
        alt["lower"]["request"] = json!(request);
        bad(&alt);
    }
    let mut alt = g.clone();
    alt["selector"]["displacement"] = json!("1/10");
    bad(&alt);
    for path in [
        "/context",
        "/excess/context",
        "/lower/context",
        "/upper/context",
    ] {
        alt.pointer_mut(path).unwrap()["digit_prime"] = json!(1000001);
    }
    alt["selector"]["displacement"] = json!("1/5");
    bad(&alt);
}

#[test]
fn proof_edges_are_not_scheduling_edges() {
    let g = fixture("supplier_audit");
    let r = run(&g);
    assert_eq!(r["conclusion"]["root_count"], 7);
    assert_eq!(
        r["conclusion"]["origins"],
        json!(["alpoge-claude", "openai"])
    );
    assert!(!r["proof"]["suppliers"]["Finish"]["ancestors"]
        .as_array()
        .unwrap()
        .contains(&json!("S5")));
    for edge in ["body", "types", "structural"] {
        let mut alt = g.clone();
        alt["declarations"][0][edge] = json!(["Finish"]);
        bad(&alt);
        alt["declarations"][0][edge] = json!(["nonexistent"]);
        bad(&alt);
    }
    let mut alt = g.clone();
    alt["declarations"][1]["source_sha256"] = g["declarations"][0]["source_sha256"].clone();
    alt["declarations"][1]["origin"] = json!("invented");
    bad(&alt);
}

#[test]
fn actual_energies_cross_and_repair() {
    let mut g = fixture("squarefree_sum");
    g["level"] = json!(3);
    let mut r = run(&g);
    assert_eq!(r["conclusion"]["energy"], "0.016897");
    assert_eq!(r["conclusion"]["cross"], "-0.007955");
    assert_eq!(r["conclusion"]["s5_subwindow"], "outside");
    r["proof"]["exact_totals_sha256"] = json!("00".repeat(32));
    assert!(check(&g, &r, &mut meter()).is_err());
    g["level"] = json!(11);
    bad(&g);
    let mut g = fixture("same_level_moments");
    g["n"] = json!(2);
    let r = run(&g);
    assert_eq!(r["conclusion"]["max_abs"], "0.183574");
    assert_eq!(r["conclusion"]["zero_through"], 16);
    g["n"] = json!(7);
    assert_eq!(solve(&g, &mut meter()).unwrap_err(), "budget");
    g["n"] = json!(8);
    bad(&g);
}

#[test]
fn coverage_complete_missing_and_fallback() {
    let mut g = fixture("fixture_cover");
    let c = &run(&g)["conclusion"];
    assert_eq!(c["minimum_certified"], true);
    assert_eq!(c["size"], 3);
    g["requirements"]
        .as_array_mut()
        .unwrap()
        .push(json!("extra"));
    let c = &run(&g)["conclusion"];
    assert_eq!(c["missing"], json!(["extra"]));
    assert_eq!(c["complete"], false);
    assert_eq!(c["minimum_certified"], false);
    for count in [17, 18] {
        let req: Vec<_> = (0..count).map(|i| format!("r{i}")).collect();
        g["requirements"] = json!(req);
        g["fixtures"] = json!([{"id":"one","covers":req}]);
        let c = &run(&g)["conclusion"];
        assert_eq!(c["complete"], true);
        assert_eq!(c["minimum_certified"], count == 17);
    }
}
