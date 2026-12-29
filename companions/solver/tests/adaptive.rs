use riemann_encabulator_solver::{composition::run, Composer};
use serde_json::{json, Value as V};

fn panels() -> V {
    let mut q: V = serde_json::from_str(include_str!("../examples/composition.json")).unwrap();
    q["policy"]["version"] = json!(2);
    q["policy"]["preferred_strategies"] = json!(["direct"]);
    q["objects"]["panels"]["variables"] = json!(["u", "a", "b", "c", "d", "e"]);
    // Deliberately reverse row labels. The verifier uses canonical row order.
    let rows = (0..5)
        .map(|i| {
            let mut a = vec!["0"; 6];
            a[0] = "257";
            a[1 + i] = "1";
            json!({"id":format!("r{}",4-i),"coefficients":a,"rhs":(i+1).to_string()})
        })
        .collect::<Vec<_>>();
    q["objects"]["panels"]["rows"] = json!(rows);
    q
}

fn replay(q: &V, result: &V) -> V {
    Composer::check(q, &result["candidate"]).unwrap()["conclusion"]["member"].clone()
}

#[test]
fn exact_cost_and_refusal_boundary() {
    // 1 attempt, compile 1+6+2*5+10+5, supports 6+5+2*10, five divisions.
    // Rechecking recompiles once and visits every term and row.
    let mut q = panels();
    q["limits"]["construct_work"] = json!(69);
    q["limits"]["max_attempts"] = json!(1);
    assert_eq!(Composer::solve(&q).unwrap()["status"], "open");
    let result = run("solve_adaptive", &q).unwrap();
    assert_eq!(run("adaptive", &q).unwrap(), result);
    assert_eq!(result["trace"][0]["rank"], 5);
    assert_eq!(result["trace"][0]["route"], "private_pivots");
    assert_eq!(
        result["work"],
        json!({"attempts":1,"construct":69,"replay":47})
    );
    assert_eq!(replay(&q, &result), true);
    let mut bad = result["candidate"].clone();
    bad["nodes"][0]["evidence"]["leaf"]["certificate"]["solution"][0][1] = json!("99");
    assert!(Composer::check(&q, &bad).is_err());
    q["limits"]["construct_work"] = json!(68);
    let short = Composer::solve_adaptive(&q).unwrap();
    assert_eq!(short["work"]["construct"], 68);
    assert_eq!(short["checkpoint"]["work"], short["work"]);
    assert_eq!(short["status"], "open");
    q["limits"]["construct_work"] = json!(69);
    q["limits"]["replay_work"] = json!(46);
    let short = Composer::solve_adaptive(&q).unwrap();
    assert_eq!(short["status"], "open");
    assert_eq!(short["trace"][0]["skip"], "reserve");
}

#[test]
fn true_rank_and_zero_row_obstructions() {
    let mut q = panels();
    q["limits"]["construct_work"] = json!(80);
    q["objects"]["panels"]["rows"][2]["coefficients"] = json!(vec!["0"; 6]);
    for target in ["1", "0"] {
        q["objects"]["panels"]["rows"][2]["rhs"] = json!(target);
        let result = Composer::solve_adaptive(&q).unwrap();
        assert_eq!(result["trace"][0]["rank"], 4);
        assert_eq!(replay(&q, &result), target == "0");
    }
}

#[test]
fn failed_chart_preserves_direct_and_charges_attempt() {
    let mut q = panels();
    for row in q["objects"]["panels"]["rows"].as_array_mut().unwrap() {
        row["coefficients"] = json!(["1", "0", "0", "0", "0", "0"]);
        row["rhs"] = json!("257");
    }
    let direct = Composer::solve(&q).unwrap();
    let result = Composer::solve_adaptive(&q).unwrap();
    assert_eq!(result["candidate"], direct["candidate"]);
    assert_eq!(replay(&q, &result), true);
    assert_eq!(result["trace"][0]["rank_bounds"], json!([0, 5]));
    assert_eq!(result["trace"][0]["fallback"], "uncertified_rank");
    assert_eq!(result["work"]["attempts"], 2);
    assert_eq!(
        result["work"]["construct"],
        direct["work"]["construct"].as_u64().unwrap() + 22
    );
    assert_eq!(result["work"]["replay"], direct["work"]["replay"]);
    q["limits"]["max_attempts"] = json!(1);
    let one = Composer::solve_adaptive(&q).unwrap();
    assert_eq!(one["candidate"], direct["candidate"]);
    assert_eq!(one["work"], direct["work"]);
    q["limits"]["max_attempts"] = json!(2);
    q["limits"]["max_result_bytes"] = json!(serde_json::to_vec(&direct).unwrap().len() + 1);
    // Both solvers must bind the tightened request, including its new digest.
    assert_eq!(Composer::solve_adaptive(&q), Composer::solve(&q));
}

#[test]
fn dense_full_rank_and_exhausted_elimination() {
    let mut q = panels();
    q["objects"]["panels"]["variables"] = json!(["x", "y", "u", "a", "b", "c", "d", "e"]);
    for row in q["objects"]["panels"]["rows"].as_array_mut().unwrap() {
        row["coefficients"]
            .as_array_mut()
            .unwrap()
            .splice(0..0, [json!("1"), json!("1")]);
    }
    q["limits"]["construct_work"] = json!(110);
    let result = Composer::solve_adaptive(&q).unwrap();
    assert_eq!(result["trace"][0]["rank"], 5);
    assert_eq!(result["trace"][0]["fallback"], "dense");
    assert_eq!(result["status"], "open");
    // A one-row system has a tiny admission estimate compared with the
    // actual elimination cost. Every failed attempt still hits its ledger.
    let mut tiny = panels();
    tiny["objects"]["panels"]["rows"]
        .as_array_mut()
        .unwrap()
        .truncate(1);
    tiny["limits"]["construct_work"] = json!(20);
    let result = Composer::solve_adaptive(&tiny).unwrap();
    assert_eq!(result["trace"][0]["direct_admitted"], true);
    assert_eq!(result["work"]["attempts"], 1);
    assert_eq!(result["work"]["construct"], 20);
    assert_eq!(result["status"], "open");
}

#[test]
fn compact_witness_or_growth_refusal() {
    let mut q = panels();
    let direct = Composer::solve(&q).unwrap();
    let result = Composer::solve_adaptive(&q).unwrap();
    assert_eq!(result["trace"][0]["route"], "private_pivots");
    assert_eq!(replay(&q, &result), true);
    assert_eq!(result["work"]["replay"], 94);
    assert!(result["candidate"].to_string().len() < direct["candidate"].to_string().len());
    for (i, row) in q["objects"]["panels"]["rows"]
        .as_array_mut()
        .unwrap()
        .iter_mut()
        .enumerate()
    {
        row["coefficients"][i + 1] = json!("1/1208925819614629174706176");
        row["rhs"] = json!("1208925819614629174706176");
    }
    let result = Composer::solve_adaptive(&q).unwrap();
    assert_eq!(result["trace"][0]["fallback"], "bit_growth");
    assert_eq!(result["trace"][0]["bit_growth"], 80);
    assert_eq!(replay(&q, &result), true);
    assert_eq!(
        result["candidate"],
        Composer::solve(&q).unwrap()["candidate"]
    );
}

#[test]
fn respects_forced_joint_policy_and_legacy_results() {
    let mut q = panels();
    q["objective"]["required_rule"] = json!("same_coefficients_v1");
    assert_eq!(Composer::solve_adaptive(&q), Composer::solve(&q));
    q["policy"]["version"] = json!(1);
    assert!(Composer::solve_adaptive(&q).is_err());
    assert_eq!(
        Composer::solve(&q).unwrap()["candidate"]["strategy"],
        "joint"
    );
}
