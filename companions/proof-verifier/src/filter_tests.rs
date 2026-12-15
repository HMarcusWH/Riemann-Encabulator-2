use super::*;

fn packet() -> (Value, Value, Value) {
    // At a1=-1 (positive sign) or a1=1 (negative sign) the cost is one.
    // Both shifted two-by-two duals are singular.
    let goal = json!({
        "type":"positiveRealFilterOptimum",
        "problemSha256":"47cd74f5023c28b8b23cc49a2b638c63d58c5cf6ba00239d5e3b49a5e3d76143",
        "value":"1"
    });
    let packet = json!({
        "format":PROOF_FORMAT, "conclusion":"Q", "statement":goal,
        "steps":[
            {"id":"P","rule":filter::PROBLEM,"premises":[],"witness":{
                "kind":"positiveRealHingeV1", "rows":2,"columns":2,
                "rowMajor":["2","1","-2","1"], "signs":["-1","1"]}},
            {"id":"Q","rule":filter::OPTIMUM,"premises":["P"],"witness":{
                "sign":"1","value":"1","a":["1","-1"],"boundary":"l1",
                "lower":[{"sign":"-1","box":[[1,"1"]]},{"sign":"1","box":[[0,"1"]]}]}}
        ]
    });
    let mut policy = default_policy();
    policy["allowedRules"] = json!([filter::OPTIMUM, filter::PROBLEM]);
    (packet, goal, policy)
}

fn bytes(v: &Value) -> Vec<u8> {
    canonical_bytes(v).unwrap()
}

fn run(p: &Value, g: &Value, settings: &Value) -> Result<Value> {
    verify(&bytes(p), &bytes(g), &bytes(settings))
}

fn bind(p: &mut Value, g: &mut Value) {
    g["problemSha256"] = json!(digest(&bytes(&p["steps"][0]["witness"])));
    p["statement"] = g.clone();
}

#[test]
fn positive_real_policy_and_budget() {
    let (mut p, g, mut settings) = packet();
    let default = default_policy();
    assert_eq!(rules::RULES.len(), 31);
    assert_eq!(default["allowedRules"].as_array().unwrap().len(), 28);
    assert_eq!(run(&p, &g, &default).unwrap_err().status, Status::Rejected);
    for rule in [filter::PROBLEM, filter::OPTIMUM] {
        let mut partial = default.clone();
        partial["allowedRules"] = json!([rule]);
        assert_eq!(run(&p, &g, &partial).unwrap_err().status, Status::Rejected);
    }
    let receipt = run(&p, &g, &settings).unwrap();
    assert_eq!(receipt["statement"], g);
    assert_eq!(receipt["work"], 47);
    assert_eq!(
        receipt["registrySha256"],
        "e0f241e93319cd485a628d1780b74c73405eaa54db9f6868419639567b9450ef"
    );
    settings["limits"]["maxWork"] = json!(47);
    run(&p, &g, &settings).unwrap();
    for (name, limit) in [
        ("maxWork", 46),
        ("maxDimension", 1),
        ("maxSteps", 1),
        ("maxComponentBits", 1),
    ] {
        let mut limited = settings.clone();
        limited["limits"][name] = json!(limit);
        assert_eq!(
            run(&p, &g, &limited).unwrap_err().status,
            Status::ResourceLimit
        );
    }
    p["steps"][1]["witness"]["sign"] = json!("-1");
    p["steps"][1]["witness"]["a"] = json!(["1", "1"]);
    run(&p, &g, &settings).unwrap();
}

#[test]
fn filter_malformed_controls() {
    let (packet, g, policy) = packet();
    for (path, bad) in [
        ("/steps/0/witness/signs", json!([1])),
        ("/steps/0/witness/signs", json!(["1", "-1"])),
        ("/steps/0/witness/signs", json!(["1", "1"])),
        ("/steps/0/witness/rowMajor/0", json!("2/1")),
        ("/steps/0/witness/rows", json!(3)),
        ("/steps/1/witness/sign", json!(1)),
        ("/steps/1/witness/lower/0/sign", json!(-1)),
        ("/steps/1/witness/lower/0/box", json!([[1, "1"], [1, "1"]])),
        ("/steps/1/witness/lower/0/box", json!([[1, "1"], [0, "1"]])),
        ("/steps/1/witness/lower/0/box", json!([[2, "1"]])),
        ("/steps/1/witness/lower/0/box", json!([[1]])),
    ] {
        let mut p = packet.clone();
        *p.pointer_mut(path).unwrap() = bad;
        assert_eq!(
            run(&p, &g, &policy).unwrap_err().status,
            Status::InvalidInput,
            "{path}"
        );
    }
    let mut p = packet.clone();
    p["steps"][0]["witness"]["rows"] = json!(4097);
    assert_eq!(
        run(&p, &g, &policy).unwrap_err().status,
        Status::ResourceLimit
    );
    let mut goal = g.clone();
    goal["value"] = json!("2");
    assert_eq!(
        run(&packet, &goal, &policy).unwrap_err().status,
        Status::Rejected
    );
    goal["problemSha256"] = json!("A".repeat(64));
    assert_eq!(
        run(&packet, &goal, &policy).unwrap_err().status,
        Status::InvalidInput
    );
}

#[test]
fn filter_mathematical_controls() {
    let (packet, g, policy) = packet();
    for (path, bad) in [
        ("/steps/1/witness/a/0", json!("2")),
        ("/steps/1/witness/a/1", json!("-2")),
        ("/steps/1/witness/value", json!("0")),
        ("/steps/1/witness/lower", json!([])),
        ("/steps/1/witness/lower/0/sign", json!("1")),
        ("/steps/1/witness/lower/0/box", json!([])),
        ("/steps/1/witness/lower/0/box/0/1", json!("2")),
        ("/steps/1/witness/lower/0/box/0/1", json!("0")),
        // T-qI now has zero diagonal with nonzero cross term.
        ("/steps/1/witness/lower/0/box/0/1", json!("1/2")),
    ] {
        let mut p = packet.clone();
        *p.pointer_mut(path).unwrap() = bad;
        assert_eq!(
            run(&p, &g, &policy).unwrap_err().status,
            Status::Rejected,
            "{path}"
        );
    }
    let mut p = packet;
    p["steps"][1]["witness"]["boundary"] = json!("chebyshev");
    run(&p, &g, &policy).unwrap();
    p["steps"][1]["witness"]["a"][1] = json!("-2");
    assert_eq!(run(&p, &g, &policy).unwrap_err().status, Status::Rejected);
}

#[test]
fn singleton_sign_and_boundary_cases() {
    let (mut p, mut g, policy) = packet();
    p["steps"][0]["witness"]["signs"] = json!(["1"]);
    p["steps"][1]["witness"]["lower"] = json!([{"sign":"1","box":[[0,"1"]]}]);
    bind(&mut p, &mut g);
    run(&p, &g, &policy).unwrap();
    p["steps"][1]["witness"]["sign"] = json!("-1");
    assert_eq!(run(&p, &g, &policy).unwrap_err().status, Status::Rejected);

    // Nonnegative with a zero at the midpoint. The enclosure at finite
    // resolution cannot prove this via a global Lipschitz bound.
    p["steps"][0]["witness"] = json!({"kind":"positiveRealHingeV1","rows":1,"columns":3,
        "signs":["1"],"rowMajor":["0","0","0"]});
    p["steps"][1]["witness"] = json!({"a":["1","0","1"],"value":"0","sign":"1",
        "boundary":"chebyshev","lower":[{"sign":"1","box":[]}]});
    g["value"] = json!("0");
    bind(&mut p, &mut g);
    assert_eq!(
        run(&p, &g, &policy).unwrap_err().status,
        Status::ResourceLimit
    );
    p["steps"][1]["witness"]["boundary"] = json!("l1");
    run(&p, &g, &policy).unwrap();
}

#[test]
fn closed_filter_does_not_extend_conditional_language() {
    let (p, g, filter_policy) = packet();
    let mut conditional = default_conditional_policy();
    let conditional_goal = json!({"format":"riemann-encabulator/conditional-goal-v1",
        "antecedents":[],"consequent":g});
    let wrapped = json!({"format":"riemann-encabulator/conditional-proof-v1",
        "steps":[{"rule":"closedReplay","proof":String::from_utf8(bytes(&p)).unwrap()}]});
    let run_wrapped = |policy: &Value| {
        verify_conditional(&bytes(&wrapped), &bytes(&conditional_goal), &bytes(policy)).unwrap_err()
    };
    let denied = run_wrapped(&conditional);
    assert_eq!(denied.phase, "goal");
    assert_eq!(denied.status, Status::Unsupported);
    conditional["closedPolicy"] = filter_policy;
    assert_eq!(run_wrapped(&conditional).phase, "policy");
}
