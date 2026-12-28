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
const TRIALS: usize = 32;

fn sample(mut f: impl FnMut()) -> u64 {
    let start = Instant::now();
    f();
    u64::try_from(start.elapsed().as_nanos()).unwrap()
}

fn stats(runs: Vec<u64>) -> Value {
    let mut sorted = runs.clone();
    sorted.sort();
    let n = sorted.len();
    json!({"samples_ns":runs,"median_ns":(sorted[n/2-1]+sorted[n/2])/2,
           "iqr_ns":sorted[3*n/4]-sorted[n/4]})
}

fn paired(mut a: impl FnMut(), mut b: impl FnMut()) -> (Value, Value) {
    a();
    b();
    let mut left = Vec::new();
    let mut right = Vec::new();
    for i in 0..TRIALS {
        if i % 2 == 0 {
            left.push(sample(&mut a));
            right.push(sample(&mut b));
        } else {
            right.push(sample(&mut b));
            left.push(sample(&mut a));
        }
    }
    (stats(left), stats(right))
}

fn solve(q: &Request) {
    black_box(Solver::solve_checked(black_box(q)).unwrap());
}

fn record(q: &Request, times: Value) -> Value {
    let first = Solver::solve_checked(q).unwrap();
    assert_eq!(first["objective_met"], true);
    let mut recheck = || Checker::check(black_box(q), black_box(&first)).unwrap();
    recheck();
    let checks = stats((0..TRIALS).map(|_| sample(&mut recheck)).collect());
    json!({"method":first["route"],"solve_with_replay_ns":times["median_ns"],
      "recheck_ns":checks["median_ns"],"solve":times,"check":checks,
      "output_bytes":serde_json::to_vec(&first).unwrap().len(),"conclusion":first["conclusion"]})
}

fn challenge(n: usize, shape: &str, mode: &str) -> Request {
    let mut v = question(n, 1, mode).as_json().clone();
    let labels = v["goal"]["variables"].clone();
    let block = &mut v["goal"]["blocks"][0];
    match shape {
        "diagonal" => (),
        "coupled_pairs" => {
            for j in (0..n).step_by(2) {
                block["columns"][j] = json!([[labels[j], "2/3"], [labels[j + 1], "-3/5"]]);
            }
        }
        "deficient" => {
            block["columns"][0] = block["columns"][1].clone();
        }
        "connected" => {
            for j in 1..n {
                block["columns"][j] = json!([[labels[j], "2"], [labels[j - 1], "-1"]]);
            }
            block["target"] = json!([[labels[n - 1], "1"]]);
        }
        _ => unreachable!(),
    }
    Request::parse(v).unwrap()
}

fn main() {
    let mut rows = vec![];
    for (n, shape) in [
        (8, "diagonal"),
        (64, "diagonal"),
        (256, "diagonal"),
        (64, "coupled_pairs"),
        (64, "deficient"),
        (64, "connected"),
    ] {
        let q = challenge(n, shape, "direct");
        let p = challenge(n, shape, "auto");
        let (a, b) = paired(|| solve(&q), || solve(&p));
        let direct = record(&q, a);
        let auto = record(&p, b);
        assert_eq!(direct["conclusion"], auto["conclusion"]);
        assert_eq!(direct["conclusion"]["member"], shape != "deficient");
        rows.push(json!({"size":n,"shape":shape,"direct":direct,"auto":auto}));
    }
    let batch = question(64, 12, "auto");
    let single: Vec<_> = (0..12)
        .map(|i| {
            let mut q = question(64, 1, "direct").as_json().clone();
            q["goal"]["blocks"][0]["target"] = batch.goal()["blocks"][0]["targets"][i].clone();
            Request::parse(q).unwrap()
        })
        .collect();
    let (a, b) = paired(|| single.iter().for_each(solve), || solve(&batch));
    let all = record(&batch, b);
    for (i, q) in single.iter().enumerate() {
        let x = Solver::solve_checked(q).unwrap();
        assert_eq!(x["conclusion"]["member"], all["conclusion"]["members"][i]);
    }
    let memory = std::fs::read_to_string("/proc/self/status")
        .ok()
        .and_then(|s| {
            s.lines()
                .find(|x| x.starts_with("VmHWM:"))?
                .split_whitespace()
                .nth(1)?
                .parse::<u64>()
                .ok()
        });
    println!(
        "{}",
        json!({"trials":TRIALS,"components":rows,"batch":all,"separate_ns":a["median_ns"],
               "separate":a,"process_peak_rss_kib":memory})
    );
}
