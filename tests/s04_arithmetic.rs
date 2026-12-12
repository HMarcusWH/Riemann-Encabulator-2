//! Public finite inverse and symbolic prime-log reference fixtures.

use riemann_encabulator::{
    dirichlet::{dirichlet_inverse, verify_inverse, DivisorPairs},
    prime_hyperbola::{weighted_prime_hyperbola, PrimeHyperbolaOutput, PrimeHyperbolaWorkspace},
    prime_log::{
        conditional_twist_weight, prime_table_into, symbolic_log, symbolic_mangoldt, symbolic_ramp,
        PrimeLog, PrimeLogError, PrimeLogLimits, PrimeLogTerm, PrimeRampPrefix, PrimeRampStream,
    },
    wide::{Rational128 as Q, WideError},
};

const LIMITS: PrimeLogLimits = PrimeLogLimits {
    max_index: 128,
    max_terms: 32,
    max_steps: 20_000,
};
const SLOT: PrimeLogTerm = PrimeLogTerm::EMPTY_SLOT;

fn ratio(value: &str) -> Q {
    let (a, b) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}

fn list<T>(values: &str, parse: impl FnMut(&str) -> T) -> Vec<T> {
    if values == "-" {
        return Vec::new();
    }
    values.split(',').map(parse).collect()
}

fn term(prime: usize, coefficient: Q) -> PrimeLogTerm {
    PrimeLogTerm { prime, coefficient }
}

fn terms(values: &str) -> Vec<PrimeLogTerm> {
    list(values, |value| {
        let (p, c) = value.split_once('=').unwrap();
        term(p.parse().unwrap(), ratio(c))
    })
}

#[test]
fn reusable_divisor_sieve_preserves_replay_order_and_capacity() {
    let horizon = 64;
    let (offsets_len, divisors_len) = DivisorPairs::workspace_size(horizon).unwrap();
    let mut offsets = vec![99; offsets_len];
    let mut divisors = vec![99; divisors_len];
    assert_eq!(
        DivisorPairs::prepare(horizon, &mut offsets, &mut divisors[..divisors_len - 1]).err(),
        Some(WideError::DimensionMismatch)
    );
    assert!(offsets.iter().chain(&divisors).all(|&x| x == 99));
    assert_eq!(
        DivisorPairs::workspace_size(usize::MAX),
        Err(WideError::Overflow)
    );
    let table = DivisorPairs::prepare(horizon, &mut offsets, &mut divisors).unwrap();
    for mut function in [
        [Q::ONE; 64],
        std::array::from_fn(|i| Q::from_i128((i % 5) as i128 - 2)),
    ] {
        function[0] = Q::ONE;
        let mut inverse = [Q::ZERO; 64];
        dirichlet_inverse(&function, &mut inverse).unwrap();
        assert_eq!(table.verify_inverse(&function, &inverse), Ok(true));
        inverse[48] = inverse[48].checked_add(Q::ONE).unwrap();
        assert_eq!(table.verify_inverse(&function, &inverse), Ok(false));
    }
    let mut function = [Q::ZERO; 64];
    let mut candidate = [Q::ZERO; 64];
    function[0] = Q::ONE;
    function[1] = Q::from_i128(i128::MAX);
    candidate[0] = Q::ONE;
    candidate[1] = Q::from_i128(-i128::MAX);
    assert_eq!(
        verify_inverse(&function, &candidate),
        Err(WideError::Overflow)
    );
    assert_eq!(
        table.verify_inverse(&function, &candidate),
        Err(WideError::Overflow)
    );
    let empty = DivisorPairs::prepare(0, &mut offsets, &mut divisors).unwrap();
    assert_eq!(empty.verify_inverse(&[], &[]), Ok(true));
}

#[test]
fn zero_weights_still_charge_every_prime_power_and_convolution_visit() {
    let mut primes = [0];
    let table = prime_table_into(&mut [false; 2], &mut primes, LIMITS).unwrap();
    // Six setup steps, one triple and one visit each for p, its power, c and d.
    for weight in [Q::ZERO, ratio("1/11")] {
        let evaluate = |max_steps| {
            weighted_prime_hyperbola(
                &[weight; 2],
                table,
                PrimeLogLimits {
                    max_steps,
                    ..LIMITS
                },
                PrimeHyperbolaWorkspace {
                    mobius: &mut [0],
                    triple_coefficients: &mut [0],
                },
                PrimeHyperbolaOutput {
                    direct: &mut [SLOT],
                    short: &mut [SLOT],
                    triple: &mut [SLOT],
                },
            )
            .map(|result| result.direct.terms().len())
        };
        assert_eq!(evaluate(10), Err(PrimeLogError::WorkLimit));
        assert_eq!(evaluate(11), Ok(usize::from(weight != Q::ZERO)));
    }
}

#[test]
fn reusable_prime_table_matches_direct_logs_and_bounds_work() {
    let mut primes = [0; 16];
    let table = prime_table_into(&mut [false; 16], &mut primes, LIMITS).unwrap();
    let (mut direct, mut reused) = ([SLOT; 8], [SLOT; 8]);
    for n in 1..=128 {
        assert_eq!(
            symbolic_log(n, LIMITS, &mut direct),
            table.logarithm_into(n, LIMITS, &mut reused)
        );
    }
    let budget = |max_steps| PrimeLogLimits {
        max_steps,
        ..LIMITS
    };
    assert_eq!(
        table.logarithm_into(127, budget(5), &mut reused),
        Err(PrimeLogError::WorkLimit)
    );
    assert_eq!(
        symbolic_log(127, budget(6), &mut direct),
        Err(PrimeLogError::WorkLimit)
    );
    assert_eq!(
        table
            .logarithm_into(127, budget(6), &mut reused)
            .unwrap()
            .terms(),
        &[term(127, Q::ONE)]
    );
    assert_eq!(
        table
            .logarithm_into(121, LIMITS, &mut reused)
            .unwrap()
            .terms(),
        &[term(11, Q::from_i128(2))]
    );
    let mut small = [0; 3];
    let small = prime_table_into(&mut [false; 3], &mut small, LIMITS).unwrap();
    assert_eq!(
        small.logarithm_into(16, LIMITS, &mut reused),
        Err(PrimeLogError::IndexLimit)
    );
    assert_eq!(
        table.logarithm_into(0, LIMITS, &mut reused),
        Err(WideError::InvalidDomain.into())
    );
    let cap = PrimeLogLimits {
        max_terms: 1,
        ..LIMITS
    };
    assert_eq!(
        table.logarithm_into(6, cap, &mut reused),
        Err(PrimeLogError::TermLimit)
    );
}

#[test]
fn s04_shared_exact_fixtures() {
    let mut ids = std::collections::BTreeSet::new();
    let mut prime_marks = [false; 24];
    let mut prime_keys = [0; 24];
    let table = prime_table_into(&mut prime_marks, &mut prime_keys, LIMITS).unwrap();
    assert_eq!(table.primes(), &[2, 3, 5, 7, 11, 13, 17, 19, 23]);
    let mut prefixes = [PrimeRampPrefix::EMPTY; 9];
    let mut staged = prefixes;
    let mut stream = PrimeRampStream::new(table, &mut prefixes).unwrap();
    for line in include_str!("fixtures/s04.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, op, args, expected] = fields.as_slice() else {
            panic!("invalid S04 fixture");
        };
        assert!(ids.insert(*id), "duplicate {id}");
        let mut out = [SLOT; 24];
        match *op {
            "inverse" => {
                let f = list(args, ratio);
                let mut inverse = vec![Q::ZERO; f.len()];
                dirichlet_inverse(&f, &mut inverse).unwrap();
                assert_eq!(inverse, list(expected, ratio), "{id}");
                assert_eq!(verify_inverse(&f, &inverse), Ok(true), "{id}");
                if let Some(last) = inverse.last_mut() {
                    *last = last.checked_add(Q::ONE).unwrap();
                    assert_eq!(verify_inverse(&f, &inverse), Ok(false), "{id}");
                }
            }
            "log" => {
                let n = args.parse().unwrap();
                let (log, lambda) = expected.split_once(';').unwrap();
                assert_eq!(
                    symbolic_log(n, LIMITS, &mut out).unwrap().terms(),
                    terms(log),
                    "{id}"
                );
                assert_eq!(
                    symbolic_mangoldt(n, LIMITS, &mut out).unwrap().terms(),
                    terms(lambda),
                    "{id}"
                );
                let mut recovered = std::collections::BTreeMap::new();
                for d in (1..=n).filter(|d| n % d == 0) {
                    for term in symbolic_mangoldt(d, LIMITS, &mut out).unwrap().terms() {
                        let coefficient = recovered.entry(term.prime).or_insert(Q::ZERO);
                        *coefficient = coefficient.checked_add(term.coefficient).unwrap();
                    }
                }
                assert_eq!(
                    recovered
                        .into_iter()
                        .map(|(p, q)| term(p, q))
                        .collect::<Vec<_>>(),
                    terms(log),
                    "{id}"
                );
            }
            "ramp" => {
                let point = ratio(args);
                assert_eq!(
                    symbolic_ramp(point, table, LIMITS, &mut out)
                        .unwrap()
                        .terms(),
                    terms(expected),
                    "{id}"
                );
                assert_eq!(
                    stream
                        .query(point, LIMITS, &mut staged, &mut out)
                        .unwrap()
                        .terms(),
                    terms(expected),
                    "{id}"
                );
            }
            "hyperbola" => {
                let weights = list(args, ratio);
                let mut mu = vec![0; weights.len() / 2];
                let mut coefficients = vec![0; mu.len()];
                let mut short = out;
                let mut triple = out;
                let result = weighted_prime_hyperbola(
                    &weights,
                    table,
                    LIMITS,
                    PrimeHyperbolaWorkspace {
                        mobius: &mut mu,
                        triple_coefficients: &mut coefficients,
                    },
                    PrimeHyperbolaOutput {
                        direct: &mut out,
                        short: &mut short,
                        triple: &mut triple,
                    },
                )
                .unwrap();
                let fields: Vec<_> = expected.split(';').collect();
                assert_eq!(result.outer_limit, fields[0].parse().unwrap(), "{id}");
                assert_eq!(result.cutoff, fields[1].parse().unwrap(), "{id}");
                assert_eq!(result.direct.terms(), terms(fields[2]), "{id}");
                assert_eq!(result.short.terms(), terms(fields[3]), "{id}");
                assert_eq!(result.triple.terms(), terms(fields[4]), "{id}");
            }
            _ => panic!("unknown S04 operation {op}"),
        }
        println!("RUST_REFERENCE_CASE REF-{id}: PASS");
    }
    assert_eq!(ids.len(), 124);
}

#[test]
fn s04_canonical_linear_forms_and_twist_boundaries() {
    let invalid = WideError::InvalidDomain.into();
    let mut out = [SLOT; 3];
    let left = [term(2, Q::ONE), term(5, Q::new(1, 2).unwrap())];
    let right = [term(2, Q::from_i128(-1)), term(3, Q::ONE)];
    let left = PrimeLog::new(&left, LIMITS).unwrap();
    let right = PrimeLog::new(&right, LIMITS).unwrap();
    let added = left.add_into(right, LIMITS, &mut out).unwrap();
    assert_eq!(
        added.terms(),
        &[term(3, Q::ONE), term(5, Q::new(1, 2).unwrap())]
    );
    assert_eq!(
        left.scale_into(Q::ZERO, LIMITS, &mut []).unwrap().terms(),
        &[]
    );
    let scaled = left.scale_into(Q::from_i128(-2), LIMITS, &mut out).unwrap();
    assert_eq!(
        scaled.terms(),
        &[term(2, Q::from_i128(-2)), term(5, Q::from_i128(-1))]
    );
    for invalid_terms in [
        [term(4, Q::ONE), term(5, Q::ONE)],
        [term(3, Q::ONE), term(3, Q::ONE)],
        [term(5, Q::ONE), term(3, Q::ONE)],
        [term(3, Q::ZERO), term(5, Q::ONE)],
    ] {
        assert_eq!(PrimeLog::new(&invalid_terms, LIMITS), Err(invalid));
    }
    assert!(conditional_twist_weight(2, 2, 0, None, LIMITS, &mut out)
        .unwrap()
        .is_none());
    assert_eq!(
        conditional_twist_weight(2, 2, 0, Some(true), LIMITS, &mut out)
            .unwrap()
            .unwrap()
            .terms(),
        &[term(2, Q::ONE)]
    );
    assert!(
        conditional_twist_weight(2, 2, -1, Some(true), LIMITS, &mut out)
            .unwrap()
            .unwrap()
            .terms()
            .is_empty()
    );
    assert_eq!(
        conditional_twist_weight(2, 3, -1, Some(true), LIMITS, &mut out)
            .unwrap()
            .unwrap()
            .terms(),
        &[term(2, Q::from_i128(2))]
    );
    assert!(
        conditional_twist_weight(2, 3, -1, Some(false), LIMITS, &mut out)
            .unwrap()
            .unwrap()
            .terms()
            .is_empty()
    );
    assert_eq!(
        conditional_twist_weight(4, 2, 0, Some(true), LIMITS, &mut out),
        Err(invalid)
    );
    assert_eq!(
        conditional_twist_weight(2, usize::MAX, 0, Some(true), LIMITS, &mut out),
        Err(PrimeLogError::IndexLimit)
    );
}

#[test]
fn s04_exact_resource_limits_and_retry() {
    let invalid = WideError::InvalidDomain.into();
    let mut inverse = [Q::ONE; 2];
    assert_eq!(
        dirichlet_inverse(&[Q::ZERO; 2], &mut inverse),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        dirichlet_inverse(&[Q::ONE], &mut inverse),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(inverse, [Q::ONE; 2]);
    assert_eq!(
        verify_inverse(&[Q::ZERO; 2], &inverse),
        Err(WideError::InvalidDomain)
    );
    let mut out = [SLOT; 4];
    assert_eq!(symbolic_log(0, LIMITS, &mut out), Err(invalid));
    assert_eq!(
        symbolic_log(129, LIMITS, &mut out),
        Err(PrimeLogError::IndexLimit)
    );
    assert_eq!(
        symbolic_log(
            29,
            PrimeLogLimits {
                max_steps: 0,
                ..LIMITS
            },
            &mut out
        ),
        Err(PrimeLogError::WorkLimit)
    );
    assert_eq!(
        symbolic_log(
            15,
            PrimeLogLimits {
                max_terms: 1,
                ..LIMITS
            },
            &mut out
        ),
        Err(PrimeLogError::TermLimit)
    );
    assert_eq!(
        symbolic_log(15, LIMITS, &mut out[..1]),
        Err(WideError::DimensionMismatch.into())
    );

    let mut marks = [true; 9];
    let mut keys = [0; 9];
    assert_eq!(
        prime_table_into(
            &mut marks,
            &mut keys,
            PrimeLogLimits {
                max_steps: 0,
                ..LIMITS
            }
        )
        .err(),
        Some(PrimeLogError::WorkLimit)
    );
    assert_eq!(marks, [true; 9]);
    let table = prime_table_into(&mut marks, &mut keys, LIMITS).unwrap();
    let mut state = [PrimeRampPrefix::EMPTY; 4];
    let mut staged = state;
    let mut stream = PrimeRampStream::new(table, &mut state).unwrap();
    assert_eq!(
        stream
            .query(Q::from_i128(2), LIMITS, &mut staged, &mut [])
            .unwrap()
            .terms(),
        &[]
    );
    assert_eq!(
        stream.query(
            Q::from_i128(9),
            PrimeLogLimits {
                max_terms: 1,
                ..LIMITS
            },
            &mut staged,
            &mut out
        ),
        Err(PrimeLogError::TermLimit)
    );
    let retried = stream
        .query(Q::from_i128(3), LIMITS, &mut staged, &mut out)
        .unwrap();
    assert_eq!(retried.terms(), &[term(2, Q::new(1, 2).unwrap())]);
    assert_eq!(
        stream.query(Q::from_i128(2), LIMITS, &mut staged, &mut out),
        Err(invalid)
    );

    let mut mu = [99; 2];
    let mut triple_coefficients = [99; 2];
    let mut short = out;
    let mut triple = out;
    let result = weighted_prime_hyperbola(
        &[Q::ONE; 4],
        table,
        PrimeLogLimits {
            max_steps: 0,
            ..LIMITS
        },
        PrimeHyperbolaWorkspace {
            mobius: &mut mu,
            triple_coefficients: &mut triple_coefficients,
        },
        PrimeHyperbolaOutput {
            direct: &mut out,
            short: &mut short,
            triple: &mut triple,
        },
    );
    assert_eq!(result, Err(PrimeLogError::WorkLimit));
    assert_eq!(mu, [99; 2]);
    assert_eq!(triple_coefficients, [99; 2]);
}
