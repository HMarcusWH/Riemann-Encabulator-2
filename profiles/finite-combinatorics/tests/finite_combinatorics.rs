use riemann_encabulator_finite_combinatorics::{
    sphere::{SphereBudget, SphereError, SpherePlan},
    threshold_determinant, Rational128 as Q, WideError,
};

const BUDGET: SphereBudget = SphereBudget {
    table_entries: 5_000,
    transition_checks: 20_000,
    count_bits: 32,
};

fn determinant(entries: &[Vec<i32>]) -> i32 {
    if entries.is_empty() {
        return 1;
    }
    let mut total = 0;
    for (column, &first) in entries[0].iter().enumerate() {
        let minor = entries[1..]
            .iter()
            .map(|row| {
                row[..column]
                    .iter()
                    .chain(&row[column + 1..])
                    .copied()
                    .collect()
            })
            .collect::<Vec<_>>();
        let sign = if column % 2 == 0 { 1 } else { -1 };
        total += sign * first * determinant(&minor);
    }
    total
}

fn sorted_lists(order: u32) -> Vec<Vec<Q>> {
    (0..4usize.pow(order))
        .map(|mut index| {
            (0..order)
                .map(|_| {
                    let digit = index % 4;
                    index /= 4;
                    Q::new(digit as i128 - 1, 2).unwrap()
                })
                .collect::<Vec<_>>()
        })
        .filter(|list| list.windows(2).all(|p| p[0] >= p[1]))
        .collect()
}

#[test]
fn sorted_threshold_determinant_matches_the_explicit_matrix() {
    for order in 0..=4 {
        let lists = sorted_lists(order);
        for x in &lists {
            for y in &lists {
                let entries = x
                    .iter()
                    .map(|left| y.iter().map(|right| i32::from(right < left)).collect())
                    .collect::<Vec<_>>();
                assert_eq!(
                    threshold_determinant(x, y).map(i32::from),
                    Ok(determinant(&entries))
                );
            }
        }
    }
    assert_eq!(
        threshold_determinant(&[Q::ONE], &[]),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        threshold_determinant(&[Q::ZERO, Q::ONE], &[Q::ZERO, Q::ZERO]),
        Err(WideError::InvalidDomain),
    );
    assert_eq!(
        threshold_determinant(&[Q::ZERO, Q::ZERO], &[Q::ZERO, Q::ONE]),
        Err(WideError::InvalidDomain),
    );
}

fn enumerate_box(dimension: usize, alphabet: usize) -> Vec<Vec<Vec<usize>>> {
    let mut buckets = vec![vec![]; 1 + dimension * (alphabet - 1).pow(2)];
    for mut index in 0..alphabet.pow(dimension as u32) {
        let mut member = vec![0; dimension];
        for coordinate in member.iter_mut().rev() {
            *coordinate = index % alphabet;
            index /= alphabet;
        }
        let norm = member
            .iter()
            .map(|coordinate| coordinate * coordinate)
            .sum::<usize>();
        buckets[norm].push(member);
    }
    buckets
}

#[test]
fn sphere_bucket_counts_and_unranking_match_complete_small_boxes() {
    for dimension in 1..=4 {
        for alphabet in 1..=4 {
            let radix = (3 * alphabet) as u128;
            let modulus = radix.pow(dimension as u32);
            let plan = SpherePlan::new(dimension, alphabet, 3, modulus, BUDGET).unwrap();
            let mut workspace = vec![u128::MAX; plan.cost().table_entries];
            let sphere = plan.construct(&mut workspace).unwrap();
            let checked = plan.verify_counts(sphere.counts()).unwrap().unwrap();
            let buckets = enumerate_box(dimension, alphabet);
            for (norm, bucket) in buckets.iter().enumerate() {
                assert_eq!(checked.bucket_count(norm), Some(bucket.len() as u128));
            }
            assert_eq!(checked.bucket_count(buckets.len()), None);

            let largest = buckets.iter().map(Vec::len).max().unwrap();
            let (norm, expected) = buckets
                .iter()
                .enumerate()
                .find(|(_, bucket)| bucket.len() == largest)
                .unwrap();
            assert_eq!(checked.squared_norm(), norm);
            assert_eq!(checked.cardinality(), largest as u128);
            assert!(checked.cardinality() >= plan.pigeonhole_lower_bound());

            let mut encodings = Vec::new();
            let mut output = vec![usize::MAX; dimension];
            for (rank, member) in expected.iter().enumerate() {
                let code = checked.member_into(rank as u128, &mut output).unwrap();
                let direct = member
                    .iter()
                    .rev()
                    .enumerate()
                    .map(|(i, &digit)| (digit as u128) * radix.pow(i as u32))
                    .sum::<u128>();
                assert_eq!(&output, member);
                assert_eq!(code, direct);
                assert!(code < modulus);
                encodings.push(code);
            }
            assert!(encodings.windows(2).all(|p| p[0] < p[1]));
            for &u in &encodings {
                for &v in &encodings {
                    for &w in &encodings {
                        for (i, j) in [(1, 2), (1, 3), (2, 3)] {
                            if j * v % modulus == (i * w + (j - i) * u) % modulus {
                                assert_eq!((u, v), (v, w));
                            }
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn sphere_rejects_bad_domains_resources_and_any_forged_table_entry() {
    assert_eq!(
        SpherePlan::new(0, 3, 2, 36, BUDGET),
        Err(SphereError::InvalidParameters)
    );
    assert_eq!(
        SpherePlan::new(2, 3, 2, 35, BUDGET),
        Err(SphereError::ModulusTooSmall {
            required: 36,
            supplied: 35
        })
    );
    assert_eq!(
        SpherePlan::new(2, 2, u128::MAX, u128::MAX, BUDGET),
        Err(SphereError::Capacity)
    );
    assert_eq!(
        SpherePlan::new(usize::MAX, 1, 1, 1, BUDGET),
        Err(SphereError::Capacity)
    );

    let plan = SpherePlan::new(2, 3, 2, 36, BUDGET).unwrap();
    let required = plan.cost();
    for smaller in [
        SphereBudget {
            table_entries: required.table_entries - 1,
            ..required
        },
        SphereBudget {
            transition_checks: required.transition_checks - 1,
            ..required
        },
        SphereBudget {
            count_bits: required.count_bits - 1,
            ..required
        },
    ] {
        assert_eq!(
            SpherePlan::new(2, 3, 2, 36, smaller),
            Err(SphereError::BudgetExceeded { required }),
        );
    }
    let mut short = [37];
    assert!(matches!(
        plan.construct(&mut short),
        Err(SphereError::Shape { .. })
    ));
    assert_eq!(short, [37]);

    let mut counts = vec![0; required.table_entries];
    let sphere = plan.construct(&mut counts).unwrap();
    let mut member = [usize::MAX; 2];
    assert_eq!(
        sphere.member_into(sphere.cardinality(), &mut member),
        Err(SphereError::RankOutOfRange)
    );
    assert!(matches!(
        sphere.member_into(0, &mut member[..1]),
        Err(SphereError::Shape { .. })
    ));
    assert_eq!(member, [usize::MAX; 2]);

    for cell in 0..counts.len() {
        counts[cell] += 1;
        assert!(plan.verify_counts(&counts).unwrap().is_none());
        counts[cell] -= 1;
    }
}

#[test]
fn replay_checks_perfect_squares_and_gaps_at_the_alphabet_edges() {
    let budget = SphereBudget {
        table_entries: usize::MAX,
        transition_checks: usize::MAX,
        count_bits: 128,
    };
    for build in [SpherePlan::new, SpherePlan::new_packed] {
        assert_eq!(
            build(1, 0, 1, 1, budget),
            Err(SphereError::InvalidParameters)
        );
        assert_eq!(
            build(1, usize::MAX, 1, u128::MAX, budget),
            Err(SphereError::Capacity)
        );
        for alphabet in [1, 2, 128] {
            let plan = build(1, alphabet, 1, alphabet as u128, budget).unwrap();
            let mut table = vec![0; plan.cost().table_entries];
            plan.construct(&mut table).unwrap();
            let verified = plan.verify_counts(&table).unwrap().unwrap();
            let max = (alphabet - 1).pow(2);
            for sum in 0..=max {
                assert_eq!(
                    verified.bucket_count(sum),
                    Some(u128::from(sum.isqrt().pow(2) == sum))
                );
            }
            for offset in [0, max / 2, max] {
                let cell = table.len() - 1 - offset;
                table[cell] ^= 1;
                assert!(plan.verify_counts(&table).unwrap().is_none());
                table[cell] ^= 1;
            }
        }
    }
}

#[test]
fn sphere_handles_singleton_and_vacuous_ratio_domain() {
    let plan = SpherePlan::new(3, 1, 1, 1, BUDGET).unwrap();
    let mut counts = [0; 4];
    let sphere = plan.construct(&mut counts).unwrap();
    assert_eq!(sphere.cardinality(), 1);
    assert_eq!(sphere.squared_norm(), 0);
    let mut member = [usize::MAX; 3];
    assert_eq!(sphere.member_into(0, &mut member), Ok(0));
    assert_eq!(member, [0; 3]);
}

#[test]
fn packed_sphere_matches_dense_counts_and_checks_unreachable_suffixes() {
    let ceiling = SphereBudget {
        table_entries: usize::MAX,
        transition_checks: usize::MAX,
        count_bits: 128,
    };
    let dense = SpherePlan::new(4, 4, 2, 4096, ceiling).unwrap();
    let packed = SpherePlan::new_packed(4, 4, 2, 4096, ceiling).unwrap();
    assert_eq!(
        (dense.cost().table_entries, packed.cost().table_entries),
        (185, 95)
    );
    let mut dense_table = vec![0; dense.cost().table_entries];
    let mut packed_table = vec![0; packed.cost().table_entries];
    dense.construct(&mut dense_table).unwrap();
    packed.construct(&mut packed_table).unwrap();
    let all = dense.verify_counts(&dense_table).unwrap().unwrap();
    let compact = packed.verify_counts(&packed_table).unwrap().unwrap();
    assert_eq!(
        (all.squared_norm(), all.cardinality()),
        (compact.squared_norm(), compact.cardinality())
    );
    for rank in 0..all.cardinality() {
        let (mut original, mut sliced) = ([0; 4], [0; 4]);
        assert_eq!(
            all.member_into(rank, &mut original),
            compact.member_into(rank, &mut sliced)
        );
        assert_eq!(original, sliced);
    }
    dense_table[37 + 10] = 1;
    assert!(dense.verify_counts(&dense_table).unwrap().is_none());
    packed_table[2] += 1;
    assert!(packed.verify_counts(&packed_table).unwrap().is_none());
}
