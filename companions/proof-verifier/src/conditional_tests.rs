use crate::{canonical_bytes, default_conditional_policy, verify_conditional, Result, Status};
use serde_json::{json, Value};

fn replay(proof: &Value, goal: &Value, policy: &Value) -> Result<Value> {
    verify_conditional(
        &canonical_bytes(proof)?,
        &canonical_bytes(goal)?,
        &canonical_bytes(policy)?,
    )
}

fn example() -> (Value, Value, Value) {
    let proof =
        serde_json::from_slice(include_bytes!("../examples/conditional-proof.json")).unwrap();
    let goal: Value =
        serde_json::from_slice(include_bytes!("../examples/conditional-goal.json")).unwrap();
    let mut policy = default_conditional_policy();
    policy["allowedAssumptions"] = goal["antecedents"].clone();
    (proof, goal, policy)
}

#[test]
fn sum_tracks_both_typed_hypotheses_in_external_order() {
    let (proof, goal, policy) = example();
    let receipt = replay(&proof, &goal, &policy).unwrap();
    assert_eq!(receipt["status"], "conditional");
    assert_eq!(receipt["statement"], goal["consequent"]);
    assert_eq!(receipt["usedAntecedentIndices"], json!([0, 1]));
    assert_eq!(receipt["usedAssumptions"], goal["antecedents"]);
}

#[test]
fn full_width_hypothesis_set_keeps_the_last_index_and_rejects_an_extra_entry() {
    let (mut proof, mut goal, mut policy) = example();
    let hypotheses: Vec<_> = (0..64)
        .map(|i| {
            json!({
                "type": "matrixLowerBound", "matrix": [["0"]], "lowerBound": i.to_string()
            })
        })
        .collect();
    goal["antecedents"] = json!(hypotheses);
    // This hypothesis is false. Its conditional identity is still a valid derivation.
    goal["consequent"] = hypotheses[63].clone();
    policy["allowedAssumptions"] = goal["antecedents"].clone();
    proof["steps"] = json!([{"rule": "assume", "hypothesis": 63}]);
    let receipt = replay(&proof, &goal, &policy).unwrap();
    assert_eq!(receipt["usedAntecedentIndices"], json!([63]));
    assert_eq!(receipt["usedAssumptions"], json!([hypotheses[63]]));
    assert_eq!(receipt["status"], "conditional");
    policy["allowedAssumptions"]
        .as_array_mut()
        .unwrap()
        .push(json!({
            "type": "matrixLowerBound", "matrix": [["0"]], "lowerBound": "64"
        }));
    assert_eq!(
        replay(&proof, &goal, &policy).unwrap_err().status,
        Status::ResourceLimit
    );
}

#[test]
fn dependency_union_reuses_a_hypothesis_and_cannot_drop_its_identity() {
    let (mut proof, mut goal, policy) = example();
    proof["steps"] = json!([
        {"rule": "assume", "hypothesis": 0},
        {"rule": "addLowerBounds", "left": 0, "right": 0},
        {"rule": "weakenLowerBound", "premise": 1, "lowerBound": "1/2"},
    ]);
    goal["consequent"] =
        json!({"type": "matrixLowerBound", "matrix": [["8"]], "lowerBound": "1/2"});
    let receipt = replay(&proof, &goal, &policy).unwrap();
    assert_eq!(receipt["usedAntecedentIndices"], json!([0]));
    assert_eq!(receipt["usedAssumptions"], json!([goal["antecedents"][0]]));
    proof["steps"][2]["lowerBound"] = json!("5");
    assert_eq!(
        replay(&proof, &goal, &policy).unwrap_err().status,
        Status::Rejected
    );
}

#[test]
fn claimed_root_changes_and_nonpositive_or_misshaped_bounds_fail() {
    let (proof, goal, policy) = example();
    let mut wrong = goal.clone();
    wrong["consequent"]["matrix"][0][0] = json!("4");
    assert_eq!(
        replay(&proof, &wrong, &policy).unwrap_err().status,
        Status::Rejected
    );
    for (field, replacement) in [
        ("lowerBound", json!("1")),
        ("matrix", json!([["4", "0"], ["0", "4"]])),
    ] {
        let mut wrong = goal.clone();
        wrong["antecedents"][0][field] = replacement;
        let mut same_claim = policy.clone();
        same_claim["allowedAssumptions"] = wrong["antecedents"].clone();
        assert_eq!(
            replay(&proof, &wrong, &same_claim).unwrap_err().status,
            Status::Rejected
        );
        assert_eq!(replay(&proof, &wrong, &policy).unwrap_err().phase, "goal");
    }
}

#[test]
fn nested_closed_replay_requires_real_evidence_and_shares_both_budgets() {
    let (mut proof, mut goal, mut policy) = example();
    let statement = json!({"type": "positiveDefinite", "matrix": [["2"]]});
    let mut inner = json!({
        "format": crate::PROOF_FORMAT, "conclusion": "pd", "statement": statement,
        "steps": [
            {"id":"m","rule":"rationalSymmetricMatrix","premises":[],"witness":[["2"]]},
            {"id":"pd","rule":"positiveByLdl","premises":["m"],"witness":{"lower":[["1"]],"diagonal":["2"]}}
        ]
    });
    let embed = |p: &Value| json!([{"rule":"closedReplay", "proof":String::from_utf8(canonical_bytes(p).unwrap()).unwrap()}]);
    proof["steps"] = embed(&inner);
    goal["consequent"] = statement;
    let receipt = replay(&proof, &goal, &policy).unwrap();
    let closed = crate::verify(
        &canonical_bytes(&inner).unwrap(),
        &canonical_bytes(&goal["consequent"]).unwrap(),
        &canonical_bytes(&policy["closedPolicy"]).unwrap(),
    )
    .unwrap();
    assert_eq!(
        receipt["verifierSourceSha256"],
        closed["verifierSourceSha256"]
    );
    assert_ne!(receipt["registrySha256"], closed["registrySha256"]);
    assert_eq!(receipt, replay(&proof, &goal, &policy).unwrap());
    assert_eq!(receipt["status"], "established");
    assert_eq!(receipt["usedAssumptions"], json!([]));
    assert_eq!(receipt["usedAntecedentIndices"], json!([]));
    policy["closedPolicy"]["limits"]["maxSteps"] = json!(2);
    assert_eq!(
        replay(&proof, &goal, &policy).unwrap_err().status,
        Status::ResourceLimit
    );
    policy["closedPolicy"]["limits"]["maxSteps"] = json!(3);
    let consumed = receipt["work"].as_u64().unwrap();
    policy["closedPolicy"]["limits"]["maxWork"] = json!(consumed - 1);
    assert_eq!(
        replay(&proof, &goal, &policy).unwrap_err().status,
        Status::ResourceLimit
    );
    policy["closedPolicy"]["limits"]["maxWork"] = json!(consumed);
    let limited = replay(&proof, &goal, &policy).unwrap();
    assert_eq!(limited["registrySha256"], receipt["registrySha256"]);
    assert_ne!(limited["policySha256"], receipt["policySha256"]);
    inner["steps"][1]["witness"]["diagonal"] = json!(["3"]);
    proof["steps"] = embed(&inner);
    assert_eq!(
        replay(&proof, &goal, &policy).unwrap_err().status,
        Status::Rejected
    );
}
