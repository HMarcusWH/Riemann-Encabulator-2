use riemann_encabulator_finite_combinatorics::{
    sphere::{SphereBudget, SpherePlan},
    threshold_determinant, Rational128 as Q,
};
use std::str::FromStr;

const THRESHOLD_CASES: &str = include_str!("fixtures/threshold.tsv");
const SPHERE_CASES: &str = include_str!("fixtures/sphere.tsv");
const SPHERE_HEADER: &str = concat!(
    "case\tdimension\talphabet\tmax_ratio\tmodulus\tentries\ttransitions\tbits\t",
    "norm\tcount\tlower\ttable\tdigits\tencodings"
);

fn number<T: FromStr>(text: &str) -> T
where
    T::Err: core::fmt::Debug,
{
    text.parse().expect("invalid S13 fixture number")
}

fn vector<T>(text: &str, parse: impl FnMut(&str) -> T) -> Vec<T> {
    if text == "-" {
        return Vec::new();
    }
    text.split(',').map(parse).collect()
}

fn rational(text: &str) -> Q {
    let (numerator, denominator) = text.split_once('/').unwrap_or((text, "1"));
    Q::new(number(numerator), number(denominator)).expect("invalid S13 fixture rational")
}

#[test]
fn threshold_determinants_match_independent_fixture() {
    let mut cases = THRESHOLD_CASES.lines();
    assert_eq!(cases.next(), Some("case\tx\ty\tdeterminant"));
    let mut checked = 0;
    for line in cases {
        let cells = line.split('\t').collect::<Vec<_>>();
        let [id, x, y, determinant] = cells.as_slice() else {
            panic!("invalid S13 threshold fixture row");
        };
        let x = vector(x, rational);
        let y = vector(y, rational);
        assert_eq!(
            threshold_determinant(&x, &y),
            Ok(number(determinant)),
            "{id}"
        );
        checked += 1;
    }
    assert_eq!(checked, 1476);
}

#[test]
fn sphere_tables_and_all_selected_ranks_match_independent_fixture() {
    let mut cases = SPHERE_CASES.lines();
    assert_eq!(cases.next(), Some(SPHERE_HEADER));
    let mut checked = 0;
    for line in cases {
        let cells = line.split('\t').collect::<Vec<_>>();
        let [id, dimension, alphabet, ratio, modulus, entries, transitions, bits, result @ ..] =
            cells.as_slice()
        else {
            panic!("missing S13 sphere inputs");
        };
        let [norm, count, lower, table, digits, encodings] = result else {
            panic!("invalid S13 sphere result");
        };
        let dimension = number(dimension);
        let budget = SphereBudget {
            table_entries: number(entries),
            transition_checks: number(transitions),
            count_bits: number(bits),
        };
        let plan = SpherePlan::new(
            dimension,
            number(alphabet),
            number(ratio),
            number(modulus),
            budget,
        )
        .expect("independent sphere fixture should be in profile");
        assert_eq!(plan.cost(), budget, "{id}");
        assert_eq!(plan.pigeonhole_lower_bound(), number(lower), "{id}");

        let expected = vector(table, number);
        let mut candidate = vec![u128::MAX; budget.table_entries];
        let constructed = plan.construct(&mut candidate).expect("construct sphere");
        assert_eq!(constructed.counts(), expected.as_slice(), "{id}");
        assert_eq!(constructed.squared_norm(), number(norm), "{id}");
        assert_eq!(constructed.cardinality(), number(count), "{id}");
        let verified = plan
            .verify_counts(&expected)
            .expect("verify independently enumerated table")
            .expect("independently enumerated table should verify");
        assert_eq!(verified.squared_norm(), number(norm), "{id}");
        assert_eq!(verified.cardinality(), number(count), "{id}");

        let digits = vector(digits, number::<usize>);
        let encodings = vector(encodings, number::<u128>);
        assert_eq!(encodings.len() as u128, verified.cardinality(), "{id}");
        assert_eq!(digits.len(), dimension * encodings.len(), "{id}");
        let mut actual = vec![usize::MAX; dimension];
        for (rank, (expected_digits, expected_encoding)) in
            digits.chunks_exact(dimension).zip(encodings).enumerate()
        {
            assert_eq!(
                verified.member_into(rank as u128, &mut actual),
                Ok(expected_encoding),
                "{id} rank {rank}",
            );
            assert_eq!(actual.as_slice(), expected_digits, "{id} rank {rank}");
        }
        checked += 1;
    }
    assert_eq!(checked, 32);
}
