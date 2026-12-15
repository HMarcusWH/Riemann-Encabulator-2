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
    assert_eq!(rules::RULES.len(), 32);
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
        "306ce6fc4e14c96e5cf1ca138809e75905e1977d1078d94d1e080d3c6ece2b08"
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

fn bounds_packet() -> (Value, Value, Value) {
    // At a1=-1 the optimum is 1. Both signs have a single endpoint contact.
    let (mut p, g, _) = packet();
    let goal = json!({"type":filter::BOUNDS, "problemSha256":g["problemSha256"],
                       "lower":"1", "upper":"1"});
    p["statement"] = goal.clone();
    p["steps"][1]["rule"] = json!(filter::BOUNDS);
    p["steps"][1]["witness"] = json!({
        "sign":"1","value":"1","upper":"1","a":["1","-1"],
        "boundary":{"kind":"bernsteinV1","left":0,"right":1,"square":["1"],"residual":["1"],"tree":"0"},
        "lower":[
            {"sign":"-1","box":[[1,"1"]],"value":"1","contacts":[["-1","1"]]},
            {"sign":"1","box":[[0,"1"]],"value":"1","contacts":[["1","1"]]}]
    });
    (p, goal, bounds_policy())
}

#[test]
fn interval_is_explicit_and_never_promoted_to_an_optimum() {
    let (p, g, policy) = bounds_packet();
    let (old_p, old_g, old_policy) = packet();
    let receipt = run(&p, &g, &policy).unwrap();
    assert_eq!(receipt["statement"], g);
    for denied in [default_policy(), old_policy] {
        assert_eq!(run(&p, &g, &denied).unwrap_err().status, Status::Rejected);
    }
    assert_eq!(
        run(&old_p, &old_g, &policy).unwrap_err().status,
        Status::Rejected
    );
    assert_eq!(
        run(&p, &old_g, &policy).unwrap_err().status,
        Status::Rejected
    );
    let work = receipt["work"].as_u64().unwrap();
    let mut limited = policy.clone();
    limited["limits"]["maxWork"] = json!(work);
    run(&p, &g, &limited).unwrap();
    limited["limits"]["maxWork"] = json!(work - 1);
    assert_eq!(
        run(&p, &g, &limited).unwrap_err().status,
        Status::ResourceLimit
    );
    let mut changed = g.clone();
    changed["lower"] = json!("0");
    assert_eq!(
        run(&p, &changed, &policy).unwrap_err().status,
        Status::Rejected
    );
    let mut changed = g.clone();
    changed["upper"] = json!("2");
    assert_eq!(
        run(&p, &changed, &policy).unwrap_err().status,
        Status::Rejected
    );

    let sequent = json!({"format":"riemann-encabulator/conditional-goal-v1",
                         "antecedents":[],"consequent":g});
    let mut conditional = default_conditional_policy();
    let denied = |settings: &Value| {
        verify_conditional(&bytes(&p), &bytes(&sequent), &bytes(settings)).unwrap_err()
    };
    assert_eq!(denied(&conditional).phase, "goal");
    conditional["closedPolicy"] = policy;
    assert_eq!(denied(&conditional).phase, "policy");
}

#[test]
fn different_sign_values_use_the_smaller_lower_endpoint() {
    let (mut p, mut g, policy) = bounds_packet();
    // A strict interval [1/2, 2]. The first box moments are [2, -1].
    let w = &mut p["steps"][1]["witness"];
    w["a"] = json!(["1", "0"]);
    w["boundary"]["right"] = json!(0);
    w["boundary"]["residual"] = json!(["1", "0"]);
    w["value"] = json!("1/2");
    w["upper"] = json!("2");
    w["lower"][0]["value"] = json!("1/2");
    w["lower"][0]["contacts"] = json!([["-1", "5/4"], ["1", "1/4"]]);
    g["lower"] = json!("1/2");
    g["upper"] = json!("2");
    bind(&mut p, &mut g);
    let receipt = run(&p, &g, &policy).unwrap();
    assert_eq!(receipt["statement"], g);
    for invalid in ["0", "1", "-1", "3"] {
        p["steps"][1]["witness"]["value"] = json!(invalid);
        g["lower"] = json!(invalid);
        bind(&mut p, &mut g);
        assert_eq!(run(&p, &g, &policy).unwrap_err().status, Status::Rejected);
    }
}

#[test]
fn malformed_contact_and_subdivision_controls() {
    let (packet, g, policy) = bounds_packet();
    for (path, bad, expected) in [
        ("/sign", json!("-1"), Status::Rejected),
        ("/lower/0/sign", json!("1"), Status::Rejected),
        ("/lower", json!([]), Status::Rejected),
        ("/lower/1/box/0/1", json!("1/2"), Status::Rejected),
        ("/lower/0/contacts", json!([]), Status::Rejected),
        (
            "/lower/0/contacts",
            json!([["-1", "1/2"], ["-1", "1/2"]]),
            Status::Rejected,
        ),
        (
            "/lower/0/contacts",
            json!([["-1", "1", "1"]]),
            Status::InvalidInput,
        ),
        (
            "/lower/0/contacts",
            json!([["-1", "1"], ["0", "1"], ["1", "1"]]),
            Status::InvalidInput,
        ),
        ("/lower/0/contacts/0/0", json!("-2"), Status::Rejected),
        ("/lower/0/contacts/0/1", json!("0"), Status::Rejected),
        ("/lower/0/contacts/0/1", json!("-1"), Status::Rejected),
        ("/lower/0/contacts/0/1", json!("1/1"), Status::InvalidInput),
        ("/a/0", json!("0"), Status::Rejected),
        ("/boundary/left", json!(1), Status::InvalidInput),
        (
            "/boundary/right",
            json!(1_000_000_000),
            Status::InvalidInput,
        ),
        ("/boundary/square", json!([]), Status::InvalidInput),
        ("/boundary/square", json!(["0"]), Status::InvalidInput),
        ("/boundary/residual", json!(["-1"]), Status::Rejected),
        (
            "/boundary/residual",
            json!(["1", "0"]),
            Status::InvalidInput,
        ),
        ("/boundary/tree", json!("10"), Status::InvalidInput),
        ("/boundary/tree", json!("00"), Status::InvalidInput),
        ("/boundary/tree", json!("12"), Status::InvalidInput),
        ("/boundary/tree", json!(""), Status::InvalidInput),
        (
            "/boundary/tree",
            json!("0".repeat(4096)),
            Status::ResourceLimit,
        ),
        (
            "/boundary/tree",
            json!("1".repeat(31) + &"0".repeat(32)),
            Status::ResourceLimit,
        ),
    ] {
        let mut p = packet.clone();
        *p["steps"][1]["witness"].pointer_mut(path).unwrap() = bad;
        assert_eq!(run(&p, &g, &policy).unwrap_err().status, expected, "{path}");
    }
}

#[test]
fn middle_zero_by_square_or_subdivision() {
    let (mut p, mut g, policy) = bounds_packet();
    p["steps"][0]["witness"] = json!({"kind":"positiveRealHingeV1", "rows":1,"columns":3,
        "rowMajor":["1","0","-1"],"signs":["1"]});
    // 1+T2(x)=2x^2. The signed box is exactly T_j(0) for j=0,1,2.
    p["steps"][1]["witness"] = json!({
        "sign":"1","value":"0","upper":"0","a":["1","0","1"],
        "boundary":{"kind":"bernsteinV1","left":0,"right":0,"square":["0","1"],"residual":["2"],"tree":"0"},
        "lower":[{"sign":"1","box":[[0,"1"]],"value":"0","contacts":[["0","1"]]}]
    });
    g["upper"] = json!("0");
    g["lower"] = json!("0");
    bind(&mut p, &mut g);
    run(&p, &g, &policy).unwrap();
    let boundary = &mut p["steps"][1]["witness"]["boundary"];
    boundary["square"] = json!(["1"]);
    boundary["residual"] = json!(["0", "0", "2"]);
    assert_eq!(run(&p, &g, &policy).unwrap_err().status, Status::Rejected);
    p["steps"][1]["witness"]["boundary"]["tree"] = json!("100");
    run(&p, &g, &policy).unwrap();
    // The factorization still matches but 1+2T2(x) is negative at 0.
    p["steps"][1]["witness"]["a"][2] = json!("2");
    p["steps"][1]["witness"]["boundary"]["residual"] = json!(["-1", "0", "4"]);
    assert_eq!(run(&p, &g, &policy).unwrap_err().status, Status::Rejected);
}

#[test]
fn bernstein_coefficients_obey_component_caps_even_on_identity_products() {
    let (mut p, mut g, mut policy) = bounds_packet();
    p["steps"][0]["witness"] = json!({"kind":"positiveRealHingeV1", "rows":1,"columns":2,
        "rowMajor":["0","0"],"signs":["1"]});
    p["steps"][1]["witness"] = json!({
        "sign":"1","value":"0","upper":"0","a":["1","1"],
        "boundary":{"kind":"bernsteinV1","left":0,"right":0,"square":["1"],"residual":["1","1"],"tree":"0"},
        "lower":[{"sign":"1","box":[],"value":"0","contacts":[]}]
    });
    g["upper"] = json!("0");
    g["lower"] = json!("0");
    bind(&mut p, &mut g);
    // Input components fit one bit, but 1+x becomes 2t on [0,1].
    policy["limits"]["maxComponentBits"] = json!(1);
    assert_eq!(
        run(&p, &g, &policy).unwrap_err().status,
        Status::ResourceLimit
    );
    policy["limits"]["maxComponentBits"] = json!(2);
    assert_eq!(run(&p, &g, &policy).unwrap()["work"], 50);
}

#[test]
fn wire_indices_have_the_same_range_on_native_and_wasi() {
    let overflow = json!(u64::from(u32::MAX) + 1);
    let (packet, goal, mut policy) = bounds_packet();
    for field in ["rows", "columns"] {
        let (mut p, mut g) = (packet.clone(), goal.clone());
        p["steps"][0]["witness"][field] = json!(u32::MAX);
        bind(&mut p, &mut g);
        assert_eq!(
            run(&p, &g, &policy).unwrap_err().status,
            Status::ResourceLimit
        );
        p["steps"][0]["witness"][field] = overflow.clone();
        bind(&mut p, &mut g);
        assert_eq!(
            run(&p, &g, &policy).unwrap_err().status,
            Status::InvalidInput
        );
    }
    for path in ["/boundary/left", "/lower/0/box/0/0"] {
        let mut p = packet.clone();
        *p["steps"][1]["witness"].pointer_mut(path).unwrap() = overflow.clone();
        let err = run(&p, &goal, &policy).unwrap_err();
        assert_eq!(err.status, Status::InvalidInput);
        assert_eq!(err.message, "index exceeds 32 bits");
    }
    policy["limits"]["maxWork"] = overflow;
    let err = run(&packet, &goal, &policy).unwrap_err();
    assert_eq!(err.status, Status::InvalidInput);
    assert_eq!(err.phase, "policy");
    assert_eq!(err.message, "index exceeds 32 bits");
}
