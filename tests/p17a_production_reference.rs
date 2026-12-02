//! Public Gram witnesses against the independent dense rational fixtures.

use riemann_encabulator::{
    gram_witness::{GramEntries, SignedBlock, Witness},
    wide::Rational128 as Q,
};

fn rational(value: &str) -> Q {
    let (a, b) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}

fn vector(raw: &str) -> Vec<Q> {
    if raw == "-" {
        Vec::new()
    } else {
        raw.split(',').map(rational).collect()
    }
}

#[test]
fn p17a_shared_exact_reference() {
    let mut ids = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/p17a-production.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, "gram", args, expected] = fields.as_slice() else {
            panic!("invalid Gram fixture");
        };
        assert!(ids.insert(*id), "duplicate {id}");
        let args: Vec<_> = args.split(';').collect();
        let [x, y, weight, vector_at] = args.as_slice() else {
            panic!("invalid Gram input");
        };
        let (x, y, vector_at) = (vector(x), vector(y), vector(vector_at));
        let block = SignedBlock::new(&x, &y, rational(weight)).unwrap();
        let mut direction = vec![Q::ZERO; x.len()];
        let (summary, coordinates) = expected.split_once(';').unwrap();
        let summary = vector(summary);
        let actual = block.witness_into(&mut direction).unwrap();
        assert_eq!(
            actual,
            Witness {
                gram: GramEntries {
                    aa: summary[0],
                    ab: summary[1],
                    bb: summary[2]
                },
                determinant: summary[3],
                energy: summary[4],
                strict_negative: summary[5] == Q::ONE,
            },
            "{id}"
        );
        assert_eq!(direction, vector(coordinates), "{id}");
        assert!(block.check_witness(actual, &direction).is_ok(), "{id}");
        assert_eq!(block.energy(&vector_at), Ok(summary[6]), "{id}");
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
    assert_eq!(ids.len(), 8);
}
