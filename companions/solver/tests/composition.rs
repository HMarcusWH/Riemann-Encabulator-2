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
        "729 systems, {positive} consistent, {} inconsistent across three policies",
        729 - positive
    );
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
