use riemann_encabulator::sparse_frequency::{
    check_sparse_frequency, find_duplicate_frequency, multiply_frequencies_into, FrequencyError,
    PrimeExponent, SparseFrequency,
};

fn term(prime: u64, exponent: i64) -> PrimeExponent {
    PrimeExponent { prime, exponent }
}

fn checked(terms: &[PrimeExponent]) -> SparseFrequency<'_> {
    check_sparse_frequency(terms, terms.len(), &mut 100).unwrap()
}

#[test]
fn exact_sparse_products_cancel_and_preserve_signed_exponents() {
    let a = [term(2, 3), term(3, -2), term(7, 1)];
    let b = [term(2, -3), term(5, 2), term(7, -2)];
    let expected = [term(3, -2), term(5, 2), term(7, -1)];
    let sentinel = term(97, 1);
    let mut output = [sentinel; 4];
    let product = multiply_frequencies_into(checked(&a), checked(&b), 3, &mut output).unwrap();
    assert_eq!(product.terms(), &expected);
    // Independently materialize small exact numerator and denominator values.
    let fraction = |terms: &[PrimeExponent]| {
        terms.iter().fold((1_u128, 1_u128), |(n, d), term| {
            let power = u128::from(term.prime).pow(term.exponent.unsigned_abs() as u32);
            if term.exponent > 0 {
                (n * power, d)
            } else {
                (n, d * power)
            }
        })
    };
    let ((an, ad), (bn, bd), (pn, pd)) = (fraction(&a), fraction(&b), fraction(product.terms()));
    assert_eq!(an * bn * pd, ad * bd * pn);
    assert_eq!(output[3], sentinel);

    let inverse = [term(2, -3), term(3, 2), term(7, -1)];
    assert_eq!(
        multiply_frequencies_into(checked(&a), checked(&inverse), 0, &mut []),
        Ok(checked(&[]))
    );
}

#[test]
fn deterministic_prime_and_canonical_validation() {
    assert_eq!(
        check_sparse_frequency(&[term(49, 1)], 1, &mut 0),
        Err(FrequencyError::TrialBudget)
    );
    assert_eq!(
        check_sparse_frequency(&[term(49, 1)], 1, &mut 3),
        Err(FrequencyError::NonPrime { index: 0 })
    );
    assert_eq!(
        check_sparse_frequency(&[term(1, 1)], 1, &mut 0),
        Err(FrequencyError::NonPrime { index: 0 })
    );
    assert_eq!(
        check_sparse_frequency(&[term(2, 1), term(2, -1)], 2, &mut 0),
        Err(FrequencyError::UnorderedPrime { index: 1 })
    );
    assert_eq!(
        check_sparse_frequency(&[term(3, 0)], 1, &mut 0),
        Err(FrequencyError::ZeroExponent { index: 0 })
    );
    let base = [term(97, i64::MIN)];
    let mut budget = 4;
    assert!(check_sparse_frequency(&base, 1, &mut budget).is_ok());
    assert_eq!(budget, 0);
}

#[test]
fn duplicate_frequency_budget_rejects_an_incomplete_scan() {
    let first = [term(2, -1), term(3, 2)];
    let other = [term(2, 1), term(3, -2)];
    let frequencies = [
        checked(&first),
        checked(&other),
        checked(&[]),
        checked(&first),
    ];
    assert_eq!(
        find_duplicate_frequency(&frequencies, 3),
        Err(FrequencyError::ComparisonBudget)
    );
    assert_eq!(find_duplicate_frequency(&frequencies, 4), Ok(Some((0, 3))));
    assert_eq!(find_duplicate_frequency(&frequencies[..3], 3), Ok(None));
}

#[test]
fn bounds_and_exponent_overflow_leave_output_untouched() {
    let a = [term(2, i64::MIN)];
    let b = [term(2, -1), term(3, 1)];
    let sentinel = [term(97, 1)];
    let mut output = sentinel;
    assert_eq!(
        multiply_frequencies_into(checked(&a), checked(&b), 2, &mut output),
        Err(FrequencyError::ExponentOverflow { prime: 2 })
    );
    assert_eq!(
        multiply_frequencies_into(checked(&[]), checked(&b), 1, &mut output),
        Err(FrequencyError::TermLimit {
            required: 2,
            maximum: 1
        })
    );
    assert_eq!(
        multiply_frequencies_into(checked(&[]), checked(&b), 2, &mut output),
        Err(FrequencyError::InsufficientWorkspace {
            required: 2,
            available: 1
        })
    );
    assert_eq!(output, sentinel);
}
