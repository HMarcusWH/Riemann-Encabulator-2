use crate::arithmetic::{integer, Arithmetic};
use crate::wire::Limits;
use crate::Status;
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
