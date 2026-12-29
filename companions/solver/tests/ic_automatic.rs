use riemann_encabulator_solver::ic::{solve, truncation, validate};
use serde_json::{json, Value};

fn problem(cells: Value, bands: Value) -> Value {
    json!({"kind":"causal_complex", "assembly":"completion", "objective":"compression",
           "cells":cells, "bands":bands})
}

fn check_selection(q: &Value, selected: Value) -> Value {
    validate(q).unwrap();
    let answer = solve(q).unwrap();
    assert_eq!(answer["conclusion"]["status"], "certified");
    assert_eq!(answer["witness"]["selected"], selected);
    assert_eq!(answer["conclusion"]["selected"], selected);
    let prefix = truncation(q, 8).unwrap();
    assert_eq!(prefix["selected"], selected);
    prefix
}

#[test]
fn nonleading_three_by_three_block_and_both_chain_maps() {
    // In pivot-first order D = [[(1-z)A, zA], [zA[:2], F]]. The entries
    // and all two-row minors of A have magnitude > 1, but det A = 1.
    // Every other row or column is even at the origin.
    let q = problem(
        json!([[0, 2, 4], [0, 4, 1]]),
        json!([
            [
                ["0", "2", "0", "4", "6", "0"],
                ["2", "0", "2", "0", "0", "3"],
                ["0", "8", "0", "10", "12", "0"],
                ["2", "0", "3", "0", "0", "2"],
                ["3", "0", "2", "0", "0", "6"]
            ],
            [
                ["2", "0", "2", "0", "0", "3"],
                ["-2", "2", "-2", "2", "3", "-3"],
                ["2", "0", "3", "0", "0", "2"],
                ["-2", "2", "-3", "3", "2", "-2"],
                ["-3", "3", "-2", "2", "6", "-6"]
            ]
        ]),
    );
    let r = check_selection(&q, json!({"rows":[1,3,4], "columns":[0,2,5]}));
    // Inverse A⁻¹/(1-z), corrections -zI/(1-z) and its first two rows,
    // and Schur complement F - z² A[:2]/(1-z).
    for k in 0..8 {
        assert_eq!(
            r["inverse"][k],
            json!([["14", "-6", "-5"], ["-6", "3", "2"], ["-5", "2", "2"]])
        );
        let d = if k == 0 { "0" } else { "-1" };
        assert_eq!(
            r["inclusion_correction"][k],
            json!([[d, "0", "0"], ["0", d, "0"], ["0", "0", d]])
        );
        assert_eq!(
            r["projection_correction"][k],
            json!([[d, "0", "0"], ["0", d, "0"]])
        );
        let expected = match k {
            0 => json!([["2", "4", "6"], ["8", "10", "12"]]),
            1 => json!([["0", "0", "0"], ["0", "0", "0"]]),
            _ => json!([["-2", "-2", "-3"], ["-2", "-3", "-2"]]),
        };
        assert_eq!(r["reduced"][k], expected);
    }
}

#[test]
fn direct_sum_requires_a_polynomial_unit_even_at_late_lags() {
    let mut bands = vec![[["0"; 2]; 2]; 7];
    bands[0] = [["2", "3"], ["3", "4"]];
    bands[6] = [["3", "2"], ["4", "3"]]; // determinant -1 + z^12
    let mut q = problem(json!([[0, 2, 2]]), json!(bands));
    let pick = json!({"rows":[0,1], "columns":[0,1]});
    check_selection(&q, pick.clone());
    q["assembly"] = json!("direct_sum");
    let answer = solve(&q).unwrap();
    assert_eq!(answer["witness"], json!({"selected":null}));
    assert_eq!(answer["conclusion"]["status"], "unknown");
    assert!(truncation(&q, 2).is_err());
    q["bands"][6] = json!([["0", "2"], ["0", "3"]]); // determinant -1 exactly
    let r = check_selection(&q, pick);
    assert_eq!(r["inverse"][6], json!([["-3", "2"], ["0", "0"]]));

    // Both scalar units and the first block need infinite inverses.
    q["cells"] = json!([[0, 4, 2]]);
    q["bands"] = json!([
        [["1", "0", "2", "3"], ["0", "1", "3", "4"]],
        [["1", "0", "0", "0"], ["0", "1", "0", "0"]]
    ]);
    check_selection(&q, json!({"rows":[0,1], "columns":[2,3]}));
}

#[test]
fn lexicographic_block_order_and_scalar_swap_precedence() {
    // Both [0,3] and [1,2] give units in each rectangular example.
    let mut q = problem(
        json!([[0, 4, 2]]),
        json!([[["2", "6", "7", "3"], ["3", "7", "8", "4"]]]),
    );
    check_selection(&q, json!({"rows":[0,1], "columns":[0,3]}));
    q["cells"] = json!([[0, 2, 4]]);
    q["bands"] = json!([[["2", "3"], ["6", "7"], ["7", "8"], ["3", "4"]]]);
    check_selection(&q, json!({"rows":[0,3], "columns":[0,1]}));

    let q = problem(
        json!([[0, 3, 3]]),
        json!([[["2", "3", "0"], ["3", "4", "0"], ["0", "0", "-1"]]]),
    );
    let r = check_selection(&q, json!([2, 2]));
    assert_eq!(r["reduced"][0], json!([["4", "3"], ["3", "2"]]));
}

#[test]
fn exact_large_minors_and_unsuccessful_search() {
    let t = u64::MAX;
    let q = problem(
        json!([[0, 2, 2]]),
        json!([[
            [(t - 2).to_string(), (t - 1).to_string()],
            [(t - 1).to_string(), t.to_string()]
        ]]),
    );
    check_selection(&q, json!({"rows":[0,1], "columns":[0,1]}));
    let q = problem(json!([[0, 2, 2]]), json!([[["2", "3"], ["4", "5"]]]));
    let answer = solve(&q).unwrap();
    assert_eq!(
        answer["conclusion"],
        json!({"status":"unknown", "compression":false,
             "obstruction":null, "convergence":null, "selected":null})
    );
    assert_eq!(answer["witness"], json!({"selected":null}));
    assert!(truncation(&q, 1).is_err());
}

#[test]
fn largest_allowed_block_and_one_beyond_the_bound() {
    // A single cycle has two full permutation terms. Each proper minor
    // has at most one term, which cannot be a unit here.
    fn cycle(diagonal: &[i32], next: &[i32]) -> Value {
        let n = diagonal.len();
        let mut a = vec![vec!["0".to_owned(); n]; n];
        for i in 0..n {
            a[i][i] = diagonal[i].to_string();
            a[i][(i + 1) % n] = next[i].to_string();
        }
        json!([a])
    }

    // det = 5264 - 5265
    let q = problem(
        json!([[0, 6, 6]]),
        cycle(&[2, 2, 2, 2, 7, 47], &[3, 3, 3, 3, 5, 13]),
    );
    check_selection(&q, json!({"rows":[0,1,2,3,4,5], "columns":[0,1,2,3,4,5]}));

    // det = 29888 - 29889, but the only unit minor has size seven.
    let q = problem(
        json!([[0, 6, 6], [0, 1, 1]]),
        cycle(&[2, 2, 2, 2, 2, 2, 467], &[3, 3, 3, 3, 3, 3, -41]),
    );
    check_selection(
        &q,
        json!({"rows":[0,1,2,3,4,5,6],"columns":[0,1,2,3,4,5,6]}),
    );
    let large = problem(json!([[0, 8, 8]]), cycle(&[2; 8], &[3; 8]));
    assert!(solve(&large).is_err());
}
