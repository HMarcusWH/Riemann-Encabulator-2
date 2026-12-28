//! Repeatable, in-process comparison. Excludes parsing and subprocess startup.
use riemann_encabulator_solver::{Checker, Request, Solver};
use serde_json::{json, Value};
use std::hint::black_box;
use std::time::Instant;

fn question(n: usize, count: usize, mode: &str) -> Request {
    let labels: Vec<_> = (0..n).map(|i| format!("v{i:03}")).collect();
    let mut block = json!({"id":"boundary","columns":labels.iter().map(|s|json!([[s,"2"]])).collect::<Vec<_>>()});
    let goals: Vec<_> = (0..count).map(|i| json!([[labels[i % n], "1"]])).collect();
    let kind = if count == 1 {
        block["target"] = goals[0].clone();
        "relation.member"
    } else {
        block["targets"] = json!(goals);
        "relation.batch"
    };
    Request::parse(json!({
        "goal":{"format":"encabulator/solver-goal-v1","kind":kind,"variables":labels,"blocks":[block],"ring":"Q"},
        "mode":mode,
        "objective":{"scope":"finite_dictionary","conclusion":{"decided":true},"allowed_assumptions":[]},
        "limits":{"max_bits":1024,"max_attempts":2,"construct_work":100000000,"replay_work":100000000}
    })).unwrap()
}
fn median(mut op: impl FnMut()) -> u128 {
    op();
    let mut runs = [0; 11];
    for run in &mut runs {
        let start = Instant::now();
        op();
        *run = start.elapsed().as_nanos();
    }
    runs.sort();
    runs[runs.len() / 2]
}
fn bench(q: &Request) -> Value {
    let first = Solver::solve_checked(q).unwrap();
    assert_eq!(first["objective_met"], true);
    let dur = median(|| {
        black_box(Solver::solve_checked(black_box(q)).unwrap());
    });
    let check = median(|| Checker::check(black_box(q), black_box(&first)).unwrap());
    json!({"method":first["route"],"solve_with_replay_ns":dur,"recheck_ns":check,
      "output_bytes":serde_json::to_vec(&first).unwrap().len(),"conclusion":first["conclusion"]})
}
fn main() {
    let mut rows = vec![];
    for n in [8, 64, 256] {
        let direct = bench(&question(n, 1, "direct"));
        let auto = bench(&question(n, 1, "auto"));
        assert_eq!(direct["conclusion"], auto["conclusion"]);
        rows.push(json!({"size":n,"direct":direct,"auto":auto}));
    }
    let batch = question(64, 12, "auto");
    let single: Vec<_> = (0..12)
        .map(|i| {
            let mut q = question(64, 1, "direct").as_json().clone();
            q["goal"]["blocks"][0]["target"] = batch.goal()["blocks"][0]["targets"][i].clone();
            Request::parse(q).unwrap()
        })
        .collect();
    let all = bench(&batch);
    for (i, q) in single.iter().enumerate() {
        let a = Solver::solve_checked(q).unwrap();
        assert_eq!(a["conclusion"]["member"], all["conclusion"]["members"][i]);
    }
    let separate = median(|| {
        for q in &single {
            black_box(Solver::solve_checked(black_box(q)).unwrap());
        }
    });
    println!(
        "{}",
        json!({"trials":11,"components":rows,"batch":all,"separate_ns":separate})
    );
}
