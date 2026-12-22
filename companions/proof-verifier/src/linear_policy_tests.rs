use crate::{
    canonical_bytes, default_conditional_policy, default_policy, inspect, linear_policy, verify,
    verify_conditional, Status, PROOF_FORMAT,
};
use serde_json::{json, Value};

/// An inconsistent n-variable system: x_0 + ... + x_{n-1} = 1 and = 2.
fn packet(n: usize) -> (Value, Value) {
    let row: Vec<_> = (0..n).map(|_| "1").collect();
    let system = json!({"variables": n, "matrix": [row, row], "rhs": ["1", "2"]});
    let goal = json!({"type": "linearSystemInconsistent", "system": system});
    let proof = json!({
        "format": PROOF_FORMAT, "statement": goal, "conclusion": "no",
        "steps": [
            {"id": "s", "rule": "rationalLinearSystem", "premises": [], "witness": system},
            {"id": "no", "rule": "linearInconsistency", "premises": ["s"],
             "witness": {"left": ["1", "-1"]}}
        ]
    });
    (proof, goal)
}

fn check(proof: &Value, goal: &Value, policy: &Value) -> Result<Value, Status> {
    verify(
        &canonical_bytes(proof).unwrap(),
        &canonical_bytes(goal).unwrap(),
        &canonical_bytes(policy).unwrap(),
    )
    .map_err(|e| e.status)
}

#[test]
fn version_two_lifts_only_the_linear_rules() {
    let (proof, goal) = packet(300);
    assert_eq!(
        check(&proof, &goal, &default_policy()),
        Err(Status::ResourceLimit)
    );
    let receipt = check(&proof, &goal, &linear_policy()).unwrap();
    assert_eq!(receipt["status"], "established");
    let inspection = inspect(
        &canonical_bytes(&proof).unwrap(),
        &canonical_bytes(&linear_policy()).unwrap(),
    )
    .unwrap();
    assert_eq!(inspection["status"], "inspected");
    // Version 1 documents verify exactly as before.
    let (small, small_goal) = packet(3);
    assert!(check(&small, &small_goal, &default_policy()).is_ok());
    assert!(check(&small, &small_goal, &linear_policy()).is_ok());
    // The ceiling is the policy's own.
    let mut tight = linear_policy();
    tight["limits"]["maxLinearDimension"] = json!(299);
    assert_eq!(check(&proof, &goal, &tight), Err(Status::ResourceLimit));
    // A changed witness still fails.
    let mut wrong = proof.clone();
    wrong["steps"][1]["witness"]["left"] = json!(["1", "1"]);
    assert_eq!(
        check(&wrong, &goal, &linear_policy()),
        Err(Status::Rejected)
    );
}

#[test]
fn version_two_policies_are_strict() {
    let (proof, goal) = packet(30);
    let mut over = linear_policy();
    over["limits"]["maxLinearDimension"] = json!(1025);
    let mut under = linear_policy();
    under["limits"]["maxLinearDimension"] = json!(23);
    let mut nonlinear = linear_policy();
    nonlinear["allowedRules"] = json!([
        "linearInconsistency",
        "positiveByLdl",
        "rationalLinearSystem",
        "rationalSymmetricMatrix"
    ]);
    let mut missing = linear_policy();
    missing["limits"]
        .as_object_mut()
        .unwrap()
        .remove("maxLinearDimension");
    let mut extra = default_policy();
    extra["limits"]["maxLinearDimension"] = json!(1024);
    for (policy, status) in [
        (over, Status::InvalidInput),
        (under, Status::InvalidInput),
        (nonlinear, Status::Unsupported),
        (missing, Status::InvalidInput),
        (extra, Status::InvalidInput),
    ] {
        assert_eq!(check(&proof, &goal, &policy), Err(status), "{policy}");
    }
    // Nonlinear rules keep the version 1 ceiling and stay outside version 2.
    let matrix: Vec<Vec<String>> = (0..30)
        .map(|i| (0..30).map(|j| u8::from(i == j).to_string()).collect())
        .collect();
    let goal = json!({"type": "positiveDefinite", "matrix": matrix});
    let pd = json!({
        "format": PROOF_FORMAT, "statement": goal, "conclusion": "pd",
        "steps": [
            {"id": "m", "rule": "rationalSymmetricMatrix", "premises": [], "witness": matrix},
            {"id": "pd", "rule": "positiveByLdl", "premises": ["m"], "witness": null}
        ]
    });
    assert!(check(&pd, &goal, &linear_policy()).is_err());
    // A conditional policy cannot embed version 2.
    let mut conditional = default_conditional_policy();
    conditional["closedPolicy"] = linear_policy();
    let error = verify_conditional(
        &canonical_bytes(&proof).unwrap(),
        &canonical_bytes(&json!({})).unwrap(),
        &canonical_bytes(&conditional).unwrap(),
    )
    .unwrap_err();
    assert_eq!(error.status, Status::Unsupported);
}
