//! Public signed product-kernel decomposition and approximation controls.

use riemann_encabulator::{
    hankel::{
        check_hankel_decomposition, CompensatedPolynomialEnergy, ProductCutoffs,
        ProductKernelLedger, ProductRegionTerms,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn ratio(value: &str) -> Q {
    let (numerator, denominator) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn list<T>(values: &str, parse: impl FnMut(&str) -> T) -> Vec<T> {
    if values == "-" {
        return Vec::new();
    }
    values.split(',').map(parse).collect()
}

fn region(value: &str) -> ProductRegionTerms {
    let fields: Vec<_> = value.split(',').collect();
    ProductRegionTerms {
        pair_count: fields[0].parse().unwrap(),
        full: ratio(fields[1]),
        alias: ratio(fields[2]),
        rank_one: ratio(fields[3]),
    }
}

fn ledger_fixture(id: &str, args: &[&str], expected: &str) {
    let [labels, v, u, coefficient, k, r, low, corner, polynomial @ ..] = args else {
        panic!("malformed Hankel fixture {id}");
    };
    let labels: Vec<u128> = list(labels, |x| x.parse().unwrap());
    let (v, u, k, r) = (
        list(v, ratio),
        list(u, ratio),
        list(k, ratio),
        list(r, ratio),
    );
    let n = labels.len();
    let full = Matrix::new(n, n, &k).unwrap();
    let alias = Matrix::new(n, n, &r).unwrap();
    let cutoffs = ProductCutoffs::new(low.parse().unwrap(), corner.parse().unwrap()).unwrap();
    let expected: Vec<_> = expected.split(';').collect();
    let header = list(expected[0], ratio);

    for (full, alias) in [(full, alias), (full.transpose(), alias.transpose())] {
        let verified =
            check_hankel_decomposition(&labels, &v, &u, ratio(coefficient), full, alias, cutoffs)
                .unwrap()
                .unwrap();
        let ledger = verified.ledger();
        assert_eq!(
            ledger,
            ProductKernelLedger {
                full_energy: header[0],
                rank_one: header[1],
                alias_diagonal: header[2],
                alias_off_diagonal: header[3],
                low: region(expected[1]),
                balanced: region(expected[2]),
                corner: region(expected[3]),
                corner_compensation: header[4],
            },
            "{id}"
        );
        assert_eq!(
            ledger.low.pair_count + ledger.balanced.pair_count + ledger.corner.pair_count,
            n * n
        );
        if let [nodes, coefficients, delta] = polynomial {
            let nodes = list(nodes, ratio);
            let coefficients = list(coefficients, ratio);
            let mut moments = vec![Q::ZERO; coefficients.len()];
            let actual = verified
                .check_alias_polynomial(&nodes, &coefficients, ratio(delta), &mut moments)
                .unwrap();
            if expected[4] == "None" {
                assert_eq!(actual, None, "{id}");
                continue;
            }
            let values = list(expected[4], ratio);
            assert_eq!(
                actual,
                Some(CompensatedPolynomialEnergy {
                    polynomial_alias: values[0],
                    approximate_full: values[1],
                    error_bound: values[2],
                }),
                "{id}"
            );
        }
    }
}

#[test]
fn x18_shared_exact_dense_oracle() {
    let mut ids = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/x18.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, "decomposition", args, expected] = fields.as_slice() else {
            panic!("malformed X18 reference fixture");
        };
        assert!(ids.insert(*id), "duplicate case {id}");
        let args: Vec<_> = args.split(';').collect();
        ledger_fixture(id, &args, expected);
        println!("RUST_REFERENCE_CASE REF-{id}: PASS");
    }
    assert_eq!(ids.len(), 14);
}

#[test]
fn x18_validates_all_entries_and_exact_mask_domain() {
    assert_eq!(ProductCutoffs::new(4, 4), Err(WideError::InvalidDomain));
    assert_eq!(ProductCutoffs::new(5, 4), Err(WideError::InvalidDomain));
    let cutoffs = ProductCutoffs::new(1, 4).unwrap();
    let complete = [Q::ONE; 4];
    let full = Matrix::new(2, 2, &complete).unwrap();
    let zeros = [Q::ZERO; 4];
    let alias = Matrix::new(2, 2, &zeros).unwrap();
    for labels in [[1, 1], [0, 2], [2, 1]] {
        assert_eq!(
            check_hankel_decomposition(
                &labels,
                &[Q::ONE; 2],
                &[Q::ONE; 2],
                Q::ONE,
                full,
                alias,
                cutoffs
            )
            .err(),
            Some(WideError::InvalidDomain)
        );
    }
    assert_eq!(
        check_hankel_decomposition(
            &[1, 2],
            &[Q::ONE; 2],
            &[Q::ONE; 2],
            Q::from_i128(-1),
            full,
            alias,
            cutoffs
        )
        .err(),
        Some(WideError::InvalidDomain)
    );
    assert_eq!(
        check_hankel_decomposition(&[1], &[Q::ONE], &[Q::ONE], Q::ONE, full, alias, cutoffs).err(),
        Some(WideError::DimensionMismatch)
    );

    let forged = [Q::ONE, Q::ONE, Q::ONE, Q::from_i128(2)];
    let forged = Matrix::new(2, 2, &forged).unwrap();
    assert!(check_hankel_decomposition(
        &[1, 2],
        &[Q::ONE, Q::ZERO],
        &[Q::ONE; 2],
        Q::ONE,
        forged,
        alias,
        cutoffs,
    )
    .unwrap()
    .is_none());
}

#[test]
fn x18_checks_overflow_and_polynomial_scratch() {
    let cutoffs = ProductCutoffs::new(1, 4).unwrap();
    let zero = [Q::ZERO];
    let matrix = Matrix::new(1, 1, &zero).unwrap();
    assert_eq!(
        check_hankel_decomposition(&[u128::MAX], &zero, &zero, Q::ZERO, matrix, matrix, cutoffs)
            .err(),
        Some(WideError::Overflow)
    );
    assert_eq!(
        check_hankel_decomposition(
            &[1],
            &[Q::ONE],
            &[Q::from_i128(i128::MAX)],
            Q::ONE,
            matrix,
            matrix,
            cutoffs
        )
        .err(),
        Some(WideError::Overflow)
    );
    let verified = check_hankel_decomposition(&[1], &zero, &zero, Q::ZERO, matrix, matrix, cutoffs)
        .unwrap()
        .unwrap();
    let mut scratch = [Q::ONE];
    assert_eq!(
        verified.check_alias_polynomial(&zero, &[], Q::ZERO, &mut scratch),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(scratch, [Q::ONE]);
    assert_eq!(
        verified.check_alias_polynomial(&zero, &[], Q::from_i128(-1), &mut []),
        Err(WideError::InvalidDomain)
    );
}
