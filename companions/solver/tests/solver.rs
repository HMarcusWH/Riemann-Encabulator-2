use riemann_encabulator_solver::{catalogue, digest, wire, Checker, Request, Solver};
use serde_json::{json, Value};
use std::fs;

fn pilot() -> Value {
    serde_json::from_str(include_str!("../examples/request.json")).unwrap()
}

#[test]
fn seven_compatibility_cases_and_tamper_checks() {
    let mut count = 0;
    for file in fs::read_dir("fixtures/examples").unwrap() {
        let data = fs::read(file.unwrap().path()).unwrap();
        wire::validate_bytes(&data).unwrap();
        let f: Value = serde_json::from_slice(&data).unwrap();
        let req = Request::parse(f["solve_call"]["params"]["arguments"].clone()).unwrap();
        let reply = Solver::solve_checked(&req).unwrap();
        assert_eq!(reply, f["expected_solve"]);
        count += 1;
        if reply["status"] == "open" {
            assert!(Checker::check(&req, &reply).is_err());
            continue;
        }
        assert_eq!(Solver::plan(&req).unwrap(), f["expected_plan"]);
        Checker::check(&req, &reply).unwrap();
        for field in [
            "route",
            "scope",
            "objective_sha256",
            "objective_met",
            "delivery",
            "goal_sha256",
            "conclusion",
        ] {
            let mut changed = reply.clone();
            changed[field] = Value::Null;
            assert!(Checker::check(&req, &changed).is_err());
        }
        let mut ev = reply["evidence"].clone();
        ev["leaf"]["certificate"] = json!({"solution":null,"witness":null});
        assert!(Checker::replay(&req, &ev).is_err());
    }
    assert_eq!(count, 7);
}

#[test]
fn independent_objectives_and_source_recompilation() {
    let mut request = pilot();
    let req = Request::parse(request.clone()).unwrap();
    let a = Solver::solve_checked(&req).unwrap();
    request["objective"]["conclusion"]["member"] = json!(true);
    let req2 = Request::parse(request.clone()).unwrap();
    assert!(Checker::check(&req2, &a).is_err());
    let r = Checker::replay(&req2, &a["evidence"]).unwrap();
    assert_eq!(r["objective_met"], false);
    assert_eq!(r["conclusion"]["member"], false);
    request["goal"]["blocks"][1]["columns"][0] = json!([]);
    let mut e = a["evidence"].clone();
    e["goal_sha256"] = json!(digest(&request["goal"]));
    assert!(Checker::replay(&Request::parse(request).unwrap(), &e).is_err());
}

#[test]
fn same_math_direct_and_disconnected() {
    let mut req = pilot();
    req["goal"] =
        serde_json::from_str(include_str!("../examples/relation/q_components.json")).unwrap();
    req["goal"].as_object_mut().unwrap().remove("method");
    let a = Solver::solve_checked(&Request::parse(req.clone()).unwrap()).unwrap();
    req["mode"] = json!("auto");
    let automatic = Request::parse(req).unwrap();
    let b = Solver::solve_checked(&automatic).unwrap();
    assert_eq!(a["route"], "q_sparse");
    assert_eq!(b["route"], "q_components");
    assert_eq!(a["conclusion"], b["conclusion"]);
    Checker::replay(&automatic, &a["evidence"]).unwrap();
}

#[test]
fn rank_cannot_be_forged_after_construction() {
    let mut raw = pilot();
    raw["goal"] =
        serde_json::from_str(include_str!("../examples/relation/q_prepared.json")).unwrap();
    let req = Request::parse(raw.clone()).unwrap();
    let mut reply = Solver::solve_checked(&req).unwrap();
    Checker::check(&req, &reply).unwrap();
    raw["goal"]["rank"] = json!({"rows":[],"columns":[],"coefficients":[]});
    reply["evidence"]["goal_sha256"] = json!(digest(&raw["goal"]));
    assert!(Checker::replay(&Request::parse(raw).unwrap(), &reply["evidence"]).is_err());
}

#[test]
fn wire_and_dispatch_reject_ambiguous_values() {
    assert_eq!(catalogue()["route_count"], 54);
    for v in [
        r#"{"a":1,"\u0061":0}"#,
        "[1.0]",
        "1e4",
        "true false",
        "[214748364898989898989999]",
    ] {
        assert!(wire::validate_bytes(v.as_bytes()).is_err());
    }
    for key in ["max_bits", "construct_work", "max_attempts", "replay_work"] {
        let mut q = pilot();
        q["limits"][key] = json!(false);
        assert!(Request::parse(q).is_err());
    }
}

#[test]
fn incomplete_search_is_open_then_resumes_with_a_gap_witness() {
    let mut raw = pilot();
    raw["mode"] = json!("auto");
    raw["goal"] =
        serde_json::from_str(include_str!("../examples/homological/gap_witness.json")).unwrap();
    raw["goal"].as_object_mut().unwrap().remove("method");
    raw["objective"] =
        json!({"scope":"finite_complex","conclusion":{"exact":false},"allowed_assumptions":[]});
    raw["limits"]["max_attempts"] = json!(1);
    let first = Request::parse(raw.clone()).unwrap();
    let pending = Solver::solve_checked(&first).unwrap();
    assert_eq!(pending["status"], "open");
    assert_eq!(pending["missing"], json!(["gap_witness"]));
    raw["limits"]["max_attempts"] = json!(2);
    let second = Request::parse(raw).unwrap();
    let plan = Solver::plan(&second).unwrap();
    assert_eq!(plan["routes"].as_array().unwrap().len(), 2);
    let done = Solver::solve_checked(&second).unwrap();
    assert_eq!(done["route"], "gap_witness");
    assert_eq!(done["objective_met"], true);
    Checker::check(&second, &done).unwrap();
    assert!(Checker::check(&first, &done).is_err());
}

#[test]
fn homogeneous_components_and_isolated_targets() {
    let mut raw = pilot();
    raw["mode"] = json!("auto");
    raw["goal"]["variables"] = json!(["u", "v", "w"]);
    raw["goal"]["blocks"] = json!([{"id":"sys","columns":[
        [["a","1"]],[["b","1"],["c","2"]],[["b","3"],["c","6"]]],
        "target":[["a","1"]]}]);
    for isolated in [false, true] {
        if isolated {
            raw["goal"]["blocks"][0]["target"] = json!([["a", "1"], ["z", "1"]]);
        }
        let q = Request::parse(raw.clone()).unwrap();
        let reply = Solver::solve_checked(&q).unwrap();
        assert_eq!(reply["route"], "q_components");
        assert_eq!(reply["conclusion"]["member"], !isolated);
        Checker::check(&q, &reply).unwrap();
        let mut direct = raw.clone();
        direct["mode"] = json!("direct");
        let a = Solver::solve_checked(&Request::parse(direct).unwrap()).unwrap();
        assert_eq!(a["conclusion"], reply["conclusion"]);
    }
}

#[test]
fn fallback_preserves_goal_budget_and_validation_boundaries() {
    let mut raw = pilot();
    raw["mode"] = json!("auto");
    raw["goal"] =
        serde_json::from_str(include_str!("../examples/homological/gap_witness.json")).unwrap();
    raw["objective"] =
        json!({"scope":"finite_complex","conclusion":{"exact":true},"allowed_assumptions":[]});
    raw["limits"]["max_attempts"] = json!(2);
    let solve = |v: &Value| Solver::solve_checked(&Request::parse(v.clone()).unwrap()).unwrap();

    // An explicitly selected method never silently changes.
    let forced = solve(&raw);
    assert_eq!(forced["route"], "gap_witness");
    assert!(forced.get("trace").is_none());
    raw["goal"]["method"] = json!("minor_pair");
    let miss = solve(&raw);
    assert_eq!(miss["status"], "open");
    assert_eq!(miss["trace"][0]["reason"], "inconclusive");
    assert!(miss.get("conclusion").is_none());

    raw["goal"].as_object_mut().unwrap().remove("method");
    let req = Request::parse(raw.clone()).unwrap();
    let mut decision = solve(&raw);
    assert_eq!(decision["trace"], miss["trace"]);
    assert_eq!(decision["conclusion"]["gap"], 1);
    assert_eq!(decision["objective_met"], false);
    assert_eq!(decision["goal_sha256"], digest(&raw["goal"]));
    assert_eq!(decision["objective_sha256"], digest(&raw["objective"]));
    let without_history = Checker::replay(&req, &decision["evidence"]).unwrap();
    assert!(without_history.get("trace").is_none());
    Checker::check(&req, &without_history).unwrap();
    let mut false_trace = decision.clone();
    false_trace["trace"][0]["reason"] = json!("verified");
    assert!(Checker::check(&req, &false_trace).is_err());
    decision["evidence"]["result"]["proof"]["dual"] = json!([]);
    assert!(Checker::check(&req, &decision).is_err());
    raw["limits"]["replay_work"] = json!(1);
    let exhausted = solve(&raw);
    assert_eq!(exhausted["trace"], miss["trace"]);
    assert_eq!(exhausted["missing"], json!(["check_leaf"]));
    assert_eq!(exhausted["reason"], "budget");
    raw["objective"]["allowed_assumptions"] = json!(["exact"]);
    assert!(Request::parse(raw).is_err());
}

#[test]
fn automatic_replay_uses_its_own_larger_meter() {
    let mut raw = pilot();
    raw["mode"] = json!("auto");
    raw["goal"] = serde_json::from_str(include_str!(
        "../examples/homological/filtered_page_ranks.json"
    ))
    .unwrap();
    raw["objective"] = json!({
        "scope": "finite_page_ranks",
        "conclusion": {"stable_from": 4, "stable_dimension": 0},
        "allowed_assumptions": []
    });
    raw["limits"]["construct_work"] = json!(100_000);
    raw["limits"]["replay_work"] = json!(10_000_000);
    let req = Request::parse(raw.clone()).unwrap();
    let plan = Solver::plan(&req).unwrap();
    assert_eq!(plan["budget"]["compiled"], 0);
    assert_eq!(plan["budget"]["construct_remaining"], 100_000);
    assert_eq!(plan["budget"]["replay_reserved"], 10_000_000);
    let answer = Solver::solve_checked(&req).unwrap();
    assert_eq!(answer["objective_met"], true);
    Checker::check(&req, &answer).unwrap();

    // A small replay budget still refuses independently of construction.
    raw["limits"]["replay_work"] = json!(1);
    let limited = Request::parse(raw).unwrap();
    let open = Solver::solve_checked(&limited).unwrap();
    assert_eq!(open["status"], "open");
    assert_eq!(open["missing"], json!(["check_leaf"]));
    assert!(Checker::check(&limited, &answer).is_err());
}
