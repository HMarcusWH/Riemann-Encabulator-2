use riemann_encabulator_solver::{composition::run, digest, Composer};
use serde_json::{json, Value};

fn request() -> Value {
    serde_json::from_str(include_str!("../examples/composition.json")).unwrap()
}

fn solve(q: &Value) -> Value {
    let a = Composer::solve(q).unwrap();
    assert_eq!(a["status"], "constructed", "{a}");
    let c = Composer::check(q, &a["candidate"]).unwrap();
    assert_eq!(c["candidate_sha256"], digest(&a["candidate"]));
    c["conclusion"].clone()
}

#[test]
fn exhaustive_two_by_two_oracle() {
    // All pairs of scalar equations in two unknowns with entries -1,0,1.
    // The rank test uses only integer minors, independently of the Q solver.
    let mut q = request();
    let mut positive = 0;
    for mut n in 0..729 {
        let [a, b, r, c, d, s] = std::array::from_fn(|_| {
            let i = n % 3 - 1;
            n /= 3;
            i
        });
        let feasible = if (a, b, c, d) == (0, 0, 0, 0) {
            (r, s) == (0, 0)
        } else {
            a * d != b * c || (a * s == r * c && b * s == r * d)
        };
        positive += usize::from(feasible);
        for (i, (x, y, z)) in [(a, b, r), (c, d, s)].into_iter().enumerate() {
            let row = &mut q["objects"]["panels"]["rows"][i];
            row["coefficients"] = json!([x.to_string(), y.to_string()]);
            row["rhs"] = json!(z.to_string());
        }
        let claim = solve(&q);
        assert_eq!(claim["member"], feasible, "{q}");
        let mut direct = q.clone();
        direct["policy"]["preferred_strategies"] = json!(["direct"]);
        assert_eq!(solve(&direct), claim);
        let mut completion = q.clone();
        completion["policy"]["version"] = json!(2);
        for attempts in [2, 5] {
            completion["limits"]["max_attempts"] = json!(attempts);
            assert_eq!(solve(&completion), claim);
        }
        let mut required = q.clone();
        required["objective"]["required_rule"] = json!("same_coefficients_v1");
        let answer = Composer::solve(&required).unwrap();
        assert_eq!(answer["status"] == "constructed", feasible);
        if feasible {
            assert_eq!(
                Composer::check(&required, &answer["candidate"]).unwrap()["conclusion"],
                claim
            );
        } else {
            assert!(answer["candidate"].is_null());
        }
    }
    println!(
        "729 systems, {positive} consistent, {} inconsistent across v1, direct, required joint and v2 at two budgets",
        729 - positive
    );
}

#[test]
fn completion_first_preserves_authority_and_checkpoint_semantics() {
    for member in [false, true] {
        let mut q = request();
        q["policy"]["version"] = json!(2);
        if !member {
            q["objects"]["panels"]["rows"][1]["coefficients"] = json!(["1", "1"]);
            q["objects"]["panels"]["rows"][1]["rhs"] = json!("2");
        }
        for rule in [
            Value::Null,
            json!("q_sparse"),
            json!("same_coefficients_v1"),
        ] {
            q["objective"]["required_rule"] = rule.clone();
            q["policy"]["preferred_strategies"] = json!(["joint"]);
            for cap in 1..=5 {
                q["limits"]["max_attempts"] = json!(cap);
                let result = Composer::solve(&q).unwrap();
                assert!(result["work"]["attempts"].as_u64().unwrap() <= cap);
                if rule == "same_coefficients_v1" && (!member || cap < 4) {
                    assert_eq!(result["status"], "open");
                    assert!(result["candidate"].is_null());
                    if cap == 2 {
                        assert_eq!(result["checkpoint"]["leaves"].as_object().unwrap().len(), 2);
                        let mut larger = q.clone();
                        larger["limits"]["max_attempts"] = json!(4);
                        let resumed = run(
                            "continue",
                            &json!({"request":larger,"checkpoint":result["checkpoint"]}),
                        )
                        .unwrap();
                        let fresh = Composer::solve(&larger).unwrap();
                        assert_eq!(resumed["candidate"], fresh["candidate"]);
                        assert_eq!(resumed["work"]["attempts"], fresh["work"]["attempts"]);
                    }
                    continue;
                }
                assert_eq!(result["status"], "constructed");
                let c = &result["candidate"];
                let check = Composer::check(&q, c).unwrap();
                assert_eq!(check["conclusion"]["member"], member);
                if !rule.is_null() {
                    assert_eq!(c["rule"], rule);
                } else if cap < 5 || !member {
                    assert_eq!(c["strategy"], "direct");
                } else {
                    assert_eq!(c["strategy"], "joint");
                    assert_eq!(result["work"]["attempts"], 4);
                }
            }
        }
    }
}

#[test]
fn completion_first_budgets_replay_result_and_construction() {
    let mut q = request();
    q["policy"]["version"] = json!(2);
    q["policy"]["preferred_strategies"] = json!(["direct"]);
    let direct = Composer::solve(&q).unwrap();
    let work = &direct["work"];
    assert_eq!(direct["candidate"]["strategy"], "direct");
    q["policy"]["preferred_strategies"] = json!(["joint"]);
    for (resource, limit) in [
        ("construct_work", work["construct"].clone()),
        ("replay_work", json!(60)),
        ("max_result_bytes", json!(2600)),
        ("max_result_bytes", json!(3500)),
    ] {
        let mut tight = q.clone();
        tight["limits"][resource] = limit;
        let result = Composer::solve(&tight).unwrap();
        assert_eq!(
            result["candidate"], direct["candidate"],
            "{resource} {result}"
        );
        assert_eq!(solve(&tight)["member"], true);
    }
    q["policy"]["allowed_operations"] = json!(["same_coefficients_v1"]);
    assert_eq!(Composer::solve(&q).unwrap()["status"], "open");
    q["policy"]["version"] = json!(3);
    assert!(Composer::plan(&q).is_err());
}

#[test]
fn same_claim_and_refreshed_digests_are_insufficient() {
    let q = request();
    let a = Composer::solve(&q).unwrap();
    assert_eq!(a["trace"][0]["event"], "rebind");
    let mut bad = a["candidate"].clone();
    let nodes = bad["nodes"].as_array_mut().unwrap();
    assert_eq!(
        nodes[0]["evidence"]["leaf"]["certificate"]["solution"],
        json!([[1, "1"]])
    );
    nodes[0]["evidence"]["leaf"]["certificate"]["solution"] = json!([[0, "1"]]);
    nodes[2]["parents"][0]["receipt_sha256"] = json!(digest(&nodes[0]));
    assert!(Composer::check(&q, &bad)
        .unwrap_err()
        .contains("incompatible"));
    for key in ["id", "method", "parents", "goal_sha256", "evidence"] {
        let mut bad = a["candidate"].clone();
        bad["nodes"][1][key] = bad["nodes"][0][key].clone();
        if key != "method" && key != "parents" {
            assert!(Composer::check(&q, &bad).is_err());
        }
    }
    for role in ["schedule", "hint", "assumption"] {
        let mut bad = a["candidate"].clone();
        bad["nodes"][2]["parents"][0]["role"] = json!(role);
        assert!(Composer::check(&q, &bad).is_err());
    }
}

#[test]
fn resume_rechecks_and_charges_previously_completed_work() {
    let mut q = request();
    q["limits"]["max_attempts"] = json!(2);
    let first = Composer::solve(&q).unwrap();
    assert!(first["candidate"].is_null());
    let saved = &first["checkpoint"];
    assert_eq!(saved["leaves"].as_object().unwrap().len(), 2);
    q["limits"]["max_attempts"] = json!(4);
    let again = run("continue", &json!({"request":q,"checkpoint":saved})).unwrap();
    let fresh = Composer::solve(&q).unwrap();
    assert_eq!(again["candidate"], fresh["candidate"]);
    assert_eq!(again["work"]["attempts"], fresh["work"]["attempts"]);
    assert!(again["work"]["replay"].as_u64() > fresh["work"]["replay"].as_u64());
    let mut wrong = saved.clone();
    for ev in wrong["leaves"].as_object_mut().unwrap().values_mut() {
        ev["leaf"]["certificate"]["solution"] = json!(["0", "0"]);
    }
    assert!(run("continue", &json!({"request":q,"checkpoint":wrong})).is_err());
    q["objects"]["panels"]["variables"] = json!(["v", "u"]);
    assert!(run("continue", &json!({"request":q,"checkpoint":saved})).is_err());
}

#[test]
fn planning_has_no_authority() {
    let mut q = request();
    let plan = Composer::plan(&q).unwrap();
    assert_eq!(plan["alternatives"][0]["nodes"], 3);
    assert!(plan.get("conclusion").is_none());
    assert!(Composer::check(&q, &plan).is_err());
    q["limits"]["max_depth"] = json!(1);
    assert_eq!(
        Composer::solve(&q).unwrap()["candidate"]["strategy"],
        "direct"
    );
    q["objective"]["required_rule"] = json!("same_coefficients_v1");
    assert_eq!(Composer::plan(&q).unwrap()["missing"], json!(["max_depth"]));
    assert_eq!(Composer::solve(&q).unwrap()["status"], "open");
    q["policy"]["allow_experimental"] = json!(true);
    assert!(Composer::plan(&q).is_err());
    for name in ["variables", "rows"] {
        let mut q = request();
        let arr = q["objects"]["panels"][name].as_array_mut().unwrap();
        arr[1] = arr[0].clone();
        assert!(Composer::plan(&q).is_err());
    }
}

#[test]
fn native_only_never_asserts_an_external_proof() {
    let f: Value =
        serde_json::from_str(include_str!("../examples/composition/filtered_family.json")).unwrap();
    let a = Composer::solve(&f).unwrap();
    let verified = Composer::check(&f, &a["candidate"]).unwrap();
    assert_eq!(verified["formal"], false);
    assert_eq!(verified["requires_lean"], true);
    let orbit: Value =
        serde_json::from_str(include_str!("../examples/composition/model_orbit.json")).unwrap();
    assert_eq!(
        Composer::solve(&orbit).unwrap()["missing"],
        json!(["python_provider"])
    );
}
