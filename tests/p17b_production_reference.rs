//! Public codimension-one completion against the independent dense oracle.

use riemann_encabulator::{
    completion::{
        check_completion, check_zero_sum_restriction, completion_vector_into, Completion,
        CompletionRankBound, NonzeroPairing, Restriction,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn rational(value: &str) -> Q {
    let (a, b) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}

fn values(raw: &str) -> Vec<Q> {
    raw.split(',').map(rational).collect()
}

#[test]
fn p17b_shared_exact_reference() {
    let mut ids = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/p17b-production.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, "completion", args, expected] = fields.as_slice() else {
            panic!("invalid completion fixture");
        };
        assert!(ids.insert(*id), "duplicate {id}");
        let args: Vec<_> = args.split(';').collect();
        let [n, pivot, entries, probe] = args.as_slice() else {
            panic!("invalid completion case");
        };
        let (n, pivot) = (n.parse().unwrap(), pivot.parse().unwrap());
        let (entries, probe) = (values(entries), values(probe));
        let matrix = Matrix::new(n, n, &entries).unwrap();
        let restriction = check_zero_sum_restriction(matrix, pivot).unwrap();
        let mut output = vec![Q::ZERO; n];
        let mut scratch = vec![Q::ZERO; n];
        let actual = completion_vector_into(matrix, pivot, &mut output, &mut scratch).unwrap();
        let rows: Vec<_> = expected.split(';').collect();
        match rows.as_slice() {
            ["Nonmatching", pair] => {
                let pair: Vec<_> = pair.split(',').collect();
                let expected = NonzeroPairing {
                    row: pair[0].parse().unwrap(),
                    column: pair[1].parse().unwrap(),
                    value: rational(pair[2]),
                };
                assert_eq!(restriction, Restriction::Nonzero(expected), "{id}");
                assert_eq!(actual, Completion::Nonmatching(expected), "{id}");
            }
            ["Complete", coefficients, rank, energy] => {
                let expected = values(coefficients);
                let rank = match *rank {
                    "0" => CompletionRankBound::Zero,
                    "1" => CompletionRankBound::One,
                    "2" => CompletionRankBound::AtMostTwo,
                    _ => panic!("invalid fixture rank"),
                };
                let Completion::Complete(proof) = actual else {
                    panic!("{id} expected completion");
                };
                assert_eq!(restriction, Restriction::Vanishes, "{id}");
                assert_eq!(proof.vector(), expected, "{id}");
                assert_eq!(proof.rank_bound(), rank, "{id}");
                assert_eq!(proof.quadratic(&probe), Ok(rational(energy)), "{id}");
                assert_eq!(
                    check_completion(matrix, &expected)
                        .unwrap()
                        .unwrap()
                        .rank_bound(),
                    rank,
                    "{id}"
                );
            }
            _ => panic!("invalid completion fixture expectation"),
        }
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
    assert_eq!(ids.len(), 8);
}
