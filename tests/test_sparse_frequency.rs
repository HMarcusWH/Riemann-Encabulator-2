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

fn fixture_key(encoded: &str) -> Vec<PrimeExponent> {
    if encoded == "-" {
        return Vec::new();
    }
    encoded
        .split(',')
        .map(|pair| {
            let (base, power) = pair.split_once(':').unwrap();
            term(base.parse().unwrap(), power.parse().unwrap())
        })
        .collect()
}

fn fixture_indices(encoded: &str) -> (usize, usize) {
    let (a, b) = encoded.split_once(',').unwrap();
    (a.parse().unwrap(), b.parse().unwrap())
}

fn fixture_error(encoded: &str) -> FrequencyError {
    let (error, fields) = encoded.split_once(':').unwrap_or((encoded, ""));
    match error {
        "TERM_LIMIT" => {
            let (required, maximum) = fixture_indices(fields);
            FrequencyError::TermLimit { required, maximum }
        }
        "ZERO_EXPONENT" => FrequencyError::ZeroExponent {
            index: fields.parse().unwrap(),
        },
        "UNORDERED_PRIME" => FrequencyError::UnorderedPrime {
            index: fields.parse().unwrap(),
        },
        "NON_PRIME" => FrequencyError::NonPrime {
            index: fields.parse().unwrap(),
        },
        "TRIAL_BUDGET" => FrequencyError::TrialBudget,
        "COMPARISON_BUDGET" => FrequencyError::ComparisonBudget,
        "WORKSPACE" => {
            let (required, available) = fixture_indices(fields);
            FrequencyError::InsufficientWorkspace {
                required,
                available,
            }
        }
        _ => panic!("unknown sparse-frequency error {encoded}"),
    }
}

#[test]
fn x12_sparse_frequency_shared_exact_reference() {
    let mut ids = std::collections::BTreeSet::new();
    for row in include_str!("fixtures/x12_sparse_frequency.tsv").lines() {
        if row.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = row.split('\t').collect();
        let [id, operation, arguments, expected] = fields.as_slice() else {
            panic!("malformed sparse-frequency fixture");
        };
        assert!(ids.insert(*id), "duplicate case {id}");
        let args: Vec<_> = arguments.split(';').collect();
        match (*operation, args.as_slice()) {
            ("V", [key, maximum, budget]) => {
                let key = fixture_key(key);
                let mut budget = budget.parse().unwrap();
                let (result, remaining) = expected.split_once(';').unwrap();
                let actual = check_sparse_frequency(&key, maximum.parse().unwrap(), &mut budget);
                if result == "OK" {
                    assert_eq!(actual.unwrap().terms(), key.as_slice(), "{id}");
                } else {
                    assert_eq!(actual, Err(fixture_error(result)), "{id}");
                }
                assert_eq!(budget, remaining.parse::<usize>().unwrap(), "{id}");
            }
            ("P", [left, right, maximum, capacity]) => {
                let left = fixture_key(left);
                let right = fixture_key(right);
                let sentinel = term(101, -11);
                let mut output = vec![sentinel; capacity.parse().unwrap()];
                let actual = multiply_frequencies_into(
                    checked(&left),
                    checked(&right),
                    maximum.parse().unwrap(),
                    &mut output,
                );
                let written = if let Some(encoded) = expected.strip_prefix("OK:") {
                    let result = actual.unwrap().terms();
                    assert_eq!(result, fixture_key(encoded).as_slice(), "{id}");
                    result.len()
                } else {
                    assert_eq!(actual, Err(fixture_error(expected)), "{id}");
                    0
                };
                assert!(
                    output[written..].iter().all(|&value| value == sentinel),
                    "{id}"
                );
            }
            ("D", [keys, budget]) => {
                let storage: Vec<_> = if *keys == "~" {
                    Vec::new()
                } else {
                    keys.split('/').map(fixture_key).collect()
                };
                let keys: Vec<_> = storage.iter().map(|key| checked(key)).collect();
                let actual = find_duplicate_frequency(&keys, budget.parse().unwrap());
                let expected = if let Some(pair) = expected.strip_prefix("PAIR:") {
                    Ok(Some(fixture_indices(pair)))
                } else if *expected == "NONE" {
                    Ok(None)
                } else {
                    Err(fixture_error(expected))
                };
                assert_eq!(actual, expected, "{id}");
            }
            _ => panic!("unknown sparse-frequency fixture operation {id}"),
        }
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
    assert_eq!(ids.len(), 76);
}

#[test]
fn indexed_duplicate_lookup_preserves_the_original_first_pair_and_cutoff() {
    let keys = (1..=64)
        .map(|exponent| [term(2, exponent)])
        .collect::<Vec<_>>();
    let mut keys = keys.iter().map(|key| checked(key)).collect::<Vec<_>>();
    assert_eq!(find_duplicate_frequency(&keys, 2016), Ok(None));
    assert_eq!(
        find_duplicate_frequency(&keys, 2015),
        Err(FrequencyError::ComparisonBudget)
    );
    keys[41] = keys[35];
    keys[52] = keys[0];
    let needed = 41 * 40 / 2 + 35 + 1;
    assert_eq!(find_duplicate_frequency(&keys, needed), Ok(Some((35, 41))));
    assert_eq!(
        find_duplicate_frequency(&keys, needed - 1),
        Err(FrequencyError::ComparisonBudget)
    );
}
