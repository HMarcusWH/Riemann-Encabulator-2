use crate::arithmetic::{integer, Arithmetic};
use crate::wire::Limits;
use crate::{canonical_bytes, default_policy, verify, Status, PROOF_FORMAT};
use serde_json::json;

#[test]
fn integer_shortcut_preserves_canonical_form_and_bounds() {
    let mut work = Arithmetic::new(Limits {
        bits: 4,
        digits: 2,
        ..Limits::DEFAULT
    });
    for text in ["0", "1", "-15", "15", "-7/3"] {
        assert_eq!(work.parse_scalar(&json!(text)).unwrap().to_string(), text);
    }
    for text in ["-0", "+1", "01", "-01", " 3", "2/1", "6/3", "1/0"] {
        assert_eq!(
            work.parse_scalar(&json!(text)).unwrap_err().status,
            Status::InvalidInput
        );
    }
    for text in ["16", "-16", "100", "16/2"] {
        assert_eq!(
            work.parse_scalar(&json!(text)).unwrap_err().status,
            Status::ResourceLimit
        );
    }
    assert_eq!(
        work.add(&integer(15), &integer(1)).unwrap_err().status,
        Status::ResourceLimit
    );
}

#[test]
fn zero_products_still_consume_each_operation() {
    let left = [integer(0), integer(2), integer(3)];
    let right = [integer(2), integer(3), integer(0)];
    let matrix = [vec![integer(1), integer(0)], vec![integer(0), integer(1)]];
    let factor = json!({"lower":[["1","0"],["0","1"]],"diagonal":["1","1"]});
    // Six dot operations, six parsed scalars, four LDL terms at three operations each.
    for budget in 1..=24 {
        let mut work = Arithmetic::new(Limits {
            work: budget,
            ..Limits::DEFAULT
        });
        let result = work.dot(&left, &right).and_then(|dot| {
            assert_eq!(dot, integer(6));
            work.ldl(&matrix, &factor, false)
        });
        assert_eq!(work.used(), budget);
        if budget < 24 {
            assert_eq!(result.unwrap_err().status, Status::ResourceLimit);
        } else {
            result.unwrap();
        }
    }
}

#[test]
fn zero_pivot_does_not_hide_an_oversized_ldl_product() {
    let mut work = Arithmetic::new(Limits {
        bits: 2,
        ..Limits::DEFAULT
    });
    let matrix = [vec![integer(0), integer(0)], vec![integer(0), integer(1)]];
    let factor = json!({"lower":[["1","0"],["3","1"]],"diagonal":["0","1"]});
    assert_eq!(
        work.ldl(&matrix, &factor, true).unwrap_err().status,
        Status::ResourceLimit
    );
}

#[test]
fn sparse_and_dense_minors_keep_each_elimination_charge() {
    let order = [0, 1, 2];
    for (rows, nonsingular) in [
        ([[0, 1, 0], [1, 0, 0], [0, 0, -3]], true),
        ([[1, 2, 3], [2, 5, 1], [3, 1, 4]], true),
        ([[1, 0, 0], [0, 1, 0], [1, 0, 0]], false),
    ] {
        let matrix = rows.map(|row| row.map(integer).to_vec());
        // Two rows at five operations each, then one row at three.
        for budget in 1..=13 {
            let mut work = Arithmetic::new(Limits {
                work: budget,
                ..Limits::DEFAULT
            });
            let result = work.nonsingular_minor(&matrix, &order, &order);
            assert_eq!(work.used(), budget);
            if budget == 13 {
                assert_eq!(result.unwrap(), nonsingular);
            } else {
                assert_eq!(result.unwrap_err().status, Status::ResourceLimit);
            }
        }
    }
}

#[test]
fn shifted_factor_preserves_full_work_and_both_off_diagonal_residuals() {
    for (size, width) in [(4, 1), (8, 3), (8, 4), (12, 12), (24, 24)] {
        let entry = |i: usize, k: usize| ((i + 2 * k) % 7) as i32 - 3;
        let gram = |i, j| (0..width).map(|k| entry(i, k) * entry(j, k)).sum::<i32>();
        let factor: Vec<Vec<_>> = (0..size)
            .map(|i| (0..width).map(|k| entry(i, k).to_string()).collect())
            .collect();
        let matrix: Vec<Vec<_>> = (0..size)
            .map(|i| {
                (0..size)
                    .map(|j| (gram(i, j) + if i == j { 4 } else { 0 }).to_string())
                    .collect()
            })
            .collect();
        let goal = json!({"type": "positiveDefinite", "matrix": matrix});
        let mut proof = json!({
            "format": PROOF_FORMAT, "statement": goal, "conclusion": "pd",
            "steps": [
                {"id":"m", "rule":"rationalSymmetricMatrix", "premises":[], "witness":matrix},
                {"id":"pd", "rule":"positiveByShiftedFactor", "premises":["m"],
                 "witness":{"shift":"4", "factor":factor}}
            ]
        });
        let replay = |document: &serde_json::Value, budget| {
            let mut policy = default_policy();
            policy["limits"]["maxWork"] = json!(budget);
            verify(
                &canonical_bytes(document).unwrap(),
                &canonical_bytes(&goal).unwrap(),
                &canonical_bytes(&policy).unwrap(),
            )
        };
        // Two graph steps, two matrices, shift and factor. Every ordered pair
        // costs a full dot and three residual operations, plus diagonal shifts.
        let parsed = 2 + 2 * size * size + 1 + size * width;
        let total = parsed + size * size * (2 * width + 3) + size + 2;
        assert_eq!(replay(&proof, total).unwrap()["work"], total);
        assert_eq!(
            replay(&proof, total - 1).unwrap_err().status,
            Status::ResourceLimit
        );
        let mut malformed = proof.clone();
        malformed["steps"][1]["witness"]["factor"][size - 1] = json!([]);
        assert_eq!(
            replay(&malformed, total).unwrap_err().status,
            Status::InvalidInput
        );
        let changed = json!((gram(0, 1) + 3).to_string());
        proof["steps"][0]["witness"][0][1] = changed.clone();
        proof["steps"][0]["witness"][1][0] = changed;
        let error = replay(&proof, total).unwrap_err();
        assert_eq!(error.status, Status::Rejected);
        assert_eq!(
            error.message,
            "shifted-factor residual violates the strict bound"
        );
    }
}
