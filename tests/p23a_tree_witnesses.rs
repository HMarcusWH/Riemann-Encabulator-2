//! Exact controls and exhaustive small-tree references for P23a.

use riemann_encabulator::{
    charges::{charge_branch_into, check_charge_branch, ChargeError, ChargeNode},
    rational::Rational as Q,
    tree::Node,
    tree_construct::{check_high_path, check_stopping_cover, high_path_into, stopping_cover_into},
    Error,
};

fn q(value: i64) -> Q {
    Q::from_integer(value)
}

fn sample(cost: i64, left: i64, right: i64) -> [Node; 3] {
    [
        Node::Fork {
            cost: q(cost),
            left: 1,
            right: 2,
        },
        Node::Leaf(q(left)),
        Node::Leaf(q(right)),
    ]
}

#[test]
fn finite_stopping_covers_accept_equality_and_delayed_leaves() {
    let nodes = sample(3, 3, 3);
    let mut scratch = [7; 3];
    let mut out = [9; 3];
    assert_eq!(
        stopping_cover_into(&nodes, q(3), 0, &mut scratch, &mut out),
        Ok(Some(1))
    );
    assert_eq!(out, [0, 9, 9]);
    assert_eq!(
        stopping_cover_into(&nodes, q(3), usize::MAX, &mut scratch, &mut out),
        Ok(Some(2))
    );
    assert_eq!(out, [1, 2, 9]);
    assert_eq!(
        check_stopping_cover(&nodes, q(3), usize::MAX, &[2, 1], &mut scratch),
        Ok(true)
    );
    for rejected in [
        &[][..],
        &[1],
        &[0, 1],
        &[0, 1, 2],
        &[1, 1],
        &[1, usize::MAX],
    ] {
        assert_eq!(
            check_stopping_cover(&nodes, q(3), 0, rejected, &mut scratch),
            Ok(false)
        );
    }
    assert_eq!(
        check_stopping_cover(&nodes, q(3), 1, &[0], &mut scratch),
        Ok(false)
    );
    assert_eq!(
        stopping_cover_into(&[Node::Leaf(q(-3))], q(-3), usize::MAX, &mut [0], &mut out),
        Ok(Some(1))
    );
    assert_eq!(out[0], 0);
}

#[test]
fn strict_path_checks_every_real_edge_and_cost() {
    let nodes = sample(-3, 1, 1);
    let mut scratch = [7; 3];
    let mut values = [Q::ZERO; 3];
    let mut out = [9; 3];
    assert_eq!(
        high_path_into(&nodes, Q::ZERO, 0, &mut scratch, &mut values, &mut out),
        Ok(None)
    );
    assert_eq!(out, [9; 3]);
    assert_eq!(
        high_path_into(&nodes, Q::ZERO, 1, &mut scratch, &mut values, &mut out),
        Ok(Some(2))
    );
    assert_eq!(out, [0, 1, 9]);
    assert_eq!(
        check_high_path(&nodes, Q::ZERO, 1, &[0, 2], &mut scratch),
        Ok(true)
    );
    for rejected in [&[][..], &[0], &[2], &[0, 1, 2], &[0, usize::MAX], &[0, 0]] {
        assert_eq!(
            check_high_path(&nodes, Q::ZERO, 1, rejected, &mut scratch),
            Ok(false)
        );
    }
    assert_eq!(
        check_high_path(&nodes, q(-3), 0, &[0, 1], &mut scratch),
        Ok(false)
    );
    assert_eq!(
        check_high_path(&nodes, q(1), 1, &[0, 1], &mut scratch),
        Ok(false)
    );
    assert_eq!(
        check_high_path(&[Node::Leaf(q(-1))], q(-2), usize::MAX, &[0], &mut [0]),
        Ok(true)
    );
    assert_eq!(
        high_path_into(
            &sample(0, 1, 2),
            Q::ZERO,
            1,
            &mut scratch,
            &mut values,
            &mut out,
        ),
        Ok(Some(2))
    );
    assert_eq!(out, [0, 2, 9]);
    let swapped = [
        Node::Fork {
            cost: q(2),
            left: 2,
            right: 1,
        },
        Node::Leaf(Q::ONE),
        Node::Leaf(Q::ONE),
    ];
    assert_eq!(
        high_path_into(&swapped, Q::ZERO, 0, &mut scratch, &mut values, &mut out),
        Ok(Some(2))
    );
    assert_eq!(out, [0, 2, 9]);
}

#[test]
fn observation_output_is_atomic_and_uses_bottleneck_thresholds() {
    // At limit four the leaves constitute a complete cut of maximum cost
    // four. Its sum is eight, while the parent would yield a sum of five.
    let nodes = sample(5, 4, 4);
    let mut scratch = [7; 3];
    let mut values = [Q::ZERO; 3];
    let mut out = [9; 3];
    assert_eq!(
        stopping_cover_into(&nodes, q(4), 0, &mut scratch, &mut out),
        Ok(Some(2))
    );
    assert_eq!(out, [1, 2, 9]);

    out.fill(9);
    assert_eq!(
        stopping_cover_into(&nodes, q(4), 0, &mut scratch, &mut out[..1]),
        Err(Error::DimensionMismatch)
    );
    assert_eq!(
        stopping_cover_into(&nodes, q(3), 0, &mut scratch, &mut out),
        Ok(None)
    );
    assert_eq!(
        high_path_into(&nodes, q(3), 0, &mut scratch, &mut values, &mut out[..1]),
        Err(Error::DimensionMismatch)
    );
    assert_eq!(
        high_path_into(&nodes, q(3), 0, &mut scratch, &mut values[..1], &mut out),
        Err(Error::DimensionMismatch)
    );
    assert_eq!(
        stopping_cover_into(&nodes, q(4), 0, &mut scratch[..1], &mut out),
        Err(Error::DimensionMismatch)
    );
    assert_eq!(out, [9; 3]);
}

#[test]
fn malformed_flat_topologies_invalidate_both_kinds_of_tree() {
    let malformed = [
        [Some([1, 1]), None, None],
        [Some([1, 2]), Some([1, 2]), None],
        [Some([1, 2]), Some([0, 2]), None],
        [Some([1, usize::MAX]), None, None],
        [None, None, None],
    ];
    let mut out = [9; 3];
    let mut scratch = [7; 3];
    let mut values = [Q::ZERO; 3];
    let mut totals = [0; 3];
    for shape in malformed {
        let nodes = shape.map(|entry| match entry {
            Some([left, right]) => Node::Fork {
                cost: Q::ONE,
                left,
                right,
            },
            None => Node::Leaf(Q::ONE),
        });
        let charges = shape.map(|entry| match entry {
            Some([left, right]) => ChargeNode::Fork { left, right },
            None => ChargeNode::Leaf(1),
        });
        assert_eq!(
            stopping_cover_into(&nodes, Q::ONE, 0, &mut scratch, &mut out),
            Err(Error::InvalidDomain)
        );
        assert_eq!(
            high_path_into(&nodes, Q::ZERO, 0, &mut scratch, &mut values, &mut out),
            Err(Error::InvalidDomain)
        );
        assert_eq!(
            check_stopping_cover(&nodes, Q::ONE, 0, &[0], &mut scratch),
            Err(Error::InvalidDomain)
        );
        assert_eq!(
            check_high_path(&nodes, Q::ZERO, 0, &[0], &mut scratch),
            Err(Error::InvalidDomain)
        );
        assert_eq!(
            charge_branch_into(&charges, 0, 0, &mut scratch, &mut totals, &mut out),
            Err(ChargeError::Tree(Error::InvalidDomain))
        );
        assert_eq!(
            check_charge_branch(&charges, 0, 0, &[0], &mut scratch, &mut totals),
            Err(ChargeError::Tree(Error::InvalidDomain))
        );
        assert_eq!(out, [9; 3]);
    }
    assert_eq!(
        stopping_cover_into(&[], Q::ONE, 0, &mut [], &mut out),
        Err(Error::InvalidDomain)
    );
    assert_eq!(
        charge_branch_into(&[], 0, 0, &mut [], &mut [], &mut out),
        Err(ChargeError::Tree(Error::InvalidDomain))
    );
}

#[test]
fn charges_include_the_initial_exponent_and_handle_signed_extremes() {
    let mut scratch = [0];
    let mut totals = [0];
    let mut out = [9];
    let cases = [
        (3, 1, 2, true),
        (3, 1, 0, false),
        (-3, -1, 2, false),
        (-3, -1, 0, true),
        (i128::MIN, i128::MIN, 0, true),
        (i128::MIN, -(1_i128 << 126), 1, true),
        (i128::MIN, i128::MIN, 1, false),
        (i128::MIN, -1, 127, true),
        (i128::MIN, -1, 128, false),
        (i128::MIN, 0, usize::MAX, true),
        (i128::MAX, 1, 127, true),
        (i128::MAX, 1, usize::MAX, true),
        (i128::MAX, 0, usize::MAX, false),
        (0, 0, usize::MAX, true),
        (0, -1, usize::MAX, false),
    ];
    for (threshold, leaf, exponent, passes) in cases {
        out.fill(9);
        let nodes = [ChargeNode::Leaf(leaf)];
        assert_eq!(
            check_charge_branch(&nodes, threshold, exponent, &[0], &mut scratch, &mut totals),
            Ok(passes)
        );
        let outcome = charge_branch_into(
            &nodes,
            threshold,
            exponent,
            &mut scratch,
            &mut totals,
            &mut out,
        );
        assert_eq!(
            outcome,
            if passes {
                Ok(1)
            } else {
                Err(ChargeError::InitialPremise)
            }
        );
        assert_eq!(out[0], if passes { 0 } else { 9 });
    }
}

#[test]
fn charge_branch_checks_signed_totals_edges_and_capacity() {
    let mut nodes = [
        ChargeNode::Fork { left: 1, right: 2 },
        ChargeNode::Leaf(-5),
        ChargeNode::Leaf(-1),
    ];
    let mut scratch = [0; 3];
    let mut totals = [0; 3];
    let mut out = [9; 3];
    assert_eq!(
        charge_branch_into(&nodes, -6, 0, &mut scratch, &mut totals, &mut out),
        Ok(2)
    );
    assert_eq!(out, [0, 2, 9]);
    for rejected in [&[][..], &[0], &[1], &[0, 1], &[0, 2, 1], &[0, usize::MAX]] {
        assert_eq!(
            check_charge_branch(&nodes, -6, 0, rejected, &mut scratch, &mut totals),
            Ok(false)
        );
    }
    nodes[1] = ChargeNode::Leaf(2);
    nodes[2] = ChargeNode::Leaf(2);
    assert_eq!(
        charge_branch_into(&nodes, 5, usize::MAX, &mut scratch, &mut totals, &mut out),
        Ok(2)
    );
    assert_eq!(out, [0, 1, 9]);
    assert_eq!(
        check_charge_branch(&nodes, 5, usize::MAX, &out[..2], &mut scratch, &mut totals),
        Ok(true)
    );
    out.fill(9);
    assert_eq!(
        charge_branch_into(&nodes, 2, 0, &mut scratch, &mut totals, &mut out[..1]),
        Err(ChargeError::Tree(Error::DimensionMismatch))
    );
    assert_eq!(
        charge_branch_into(&nodes, 2, 0, &mut scratch, &mut totals[..1], &mut out),
        Err(ChargeError::Tree(Error::DimensionMismatch))
    );
    for (extreme, adjustment) in [(i128::MIN, -1), (i128::MAX, 1)] {
        nodes[1] = ChargeNode::Leaf(extreme);
        nodes[2] = ChargeNode::Leaf(adjustment);
        assert_eq!(
            charge_branch_into(&nodes, 0, 0, &mut scratch, &mut totals, &mut out),
            Err(ChargeError::TotalOverflow)
        );
        assert_eq!(
            check_charge_branch(&nodes, 0, 0, &[0, 2], &mut scratch, &mut totals),
            Err(ChargeError::TotalOverflow)
        );
    }
    assert_eq!(out, [9; 3]);
}

#[test]
fn long_trees_use_caller_storage_at_excessive_depth_and_scale() {
    const FORKS: usize = 4_096;
    let mut observation = Vec::new();
    let mut charges = Vec::new();
    for index in 0..FORKS {
        let left = index + 1;
        let right = index + 1 + FORKS;
        observation.push(Node::Fork {
            cost: q(-1),
            left,
            right,
        });
        charges.push(ChargeNode::Fork { left, right });
    }
    observation.resize(2 * FORKS + 1, Node::Leaf(Q::ONE));
    charges.resize(2 * FORKS + 1, ChargeNode::Leaf(1));
    let count = observation.len();
    let mut scratch = vec![0; count];
    let mut totals = vec![0; count];
    let mut values = vec![Q::ZERO; count];
    let mut out = vec![usize::MAX; FORKS + 1];
    assert_eq!(
        stopping_cover_into(&observation, Q::ONE, usize::MAX, &mut scratch, &mut out),
        Ok(Some(FORKS + 1))
    );
    assert!(check_stopping_cover(&observation, Q::ONE, usize::MAX, &out, &mut scratch).unwrap());
    assert_eq!(
        high_path_into(
            &observation,
            Q::ZERO,
            usize::MAX,
            &mut scratch,
            &mut values,
            &mut out,
        ),
        Ok(Some(FORKS + 1))
    );
    assert!(check_high_path(&observation, Q::ZERO, usize::MAX, &out, &mut scratch).unwrap());
    assert_eq!(
        charge_branch_into(
            &charges,
            i128::MAX,
            usize::MAX,
            &mut scratch,
            &mut totals,
            &mut out
        ),
        Ok(FORKS + 1)
    );
    assert!(check_charge_branch(
        &charges,
        i128::MAX,
        usize::MAX,
        &out,
        &mut scratch,
        &mut totals,
    )
    .unwrap());
}

#[test]
fn observation_witnesses_agree_with_enumerated_paths_and_cuts() {
    // The oracle receives explicit root-to-leaf paths. It counts intersections
    // against every subset and never uses the production minimax recurrence.
    type ReferenceTree<'a> = (&'a [Option<[usize; 2]>], &'a [&'a [usize]]);
    let cases: [ReferenceTree<'_>; 3] = [
        (&[None], &[&[0]]),
        (&[Some([1, 2]), None, None], &[&[0, 1], &[0, 2]]),
        (
            &[Some([1, 2]), None, Some([3, 4]), None, None],
            &[&[0, 1], &[0, 2, 3], &[0, 2, 4]],
        ),
    ];
    let costs = [q(-1), Q::ZERO, Q::new(1, 2).unwrap()];
    let limits = [q(-2), costs[0], costs[1], costs[2], Q::ONE];
    let mut compared = 0;
    for (shape, paths) in cases {
        let n = shape.len();
        let mut scratch = vec![0; n];
        let mut values = vec![Q::ZERO; n];
        let mut out = vec![n; n];
        let mut candidate = Vec::with_capacity(n);
        for mut digits in 0..3_usize.pow(n as u32) {
            let cost: Vec<_> = (0..n)
                .map(|_| {
                    let value = costs[digits % 3];
                    digits /= 3;
                    value
                })
                .collect();
            let nodes: Vec<_> = shape
                .iter()
                .zip(&cost)
                .map(|(node, &cost)| match *node {
                    Some([left, right]) => Node::Fork { cost, left, right },
                    None => Node::Leaf(cost),
                })
                .collect();
            for delay in 0..5 {
                let eligible = |index: usize| {
                    shape[index].is_none()
                        || paths.iter().any(|path| {
                            path.iter()
                                .position(|i| *i == index)
                                .is_some_and(|depth| delay <= depth)
                        })
                };
                for limit in limits {
                    let mut has_cover = false;
                    for subset in 0..(1_usize << n) {
                        candidate.clear();
                        candidate.extend((0..n).filter(|i| subset & (1 << i) != 0));
                        let acceptable = candidate.iter().all(|&i| eligible(i) && cost[i] <= limit)
                            && paths.iter().all(|path| {
                                path.iter().filter(|&&i| candidate.contains(&i)).count() == 1
                            });
                        assert_eq!(
                            check_stopping_cover(&nodes, limit, delay, &candidate, &mut scratch),
                            Ok(acceptable),
                        );
                        has_cover |= acceptable;
                    }
                    let mut is_high = false;
                    for path in paths {
                        let strict = path.iter().all(|&i| !eligible(i) || cost[i] > limit);
                        assert_eq!(
                            check_high_path(&nodes, limit, delay, path, &mut scratch),
                            Ok(strict)
                        );
                        is_high |= strict;
                    }
                    let cover =
                        stopping_cover_into(&nodes, limit, delay, &mut scratch, &mut out).unwrap();
                    assert_eq!(cover.is_some(), has_cover);
                    if let Some(count) = cover {
                        let chosen = &out[..count];
                        assert!(chosen.iter().all(|&i| eligible(i) && cost[i] <= limit));
                        assert!(paths.iter().all(|path| {
                            path.iter().filter(|i| chosen.contains(i)).count() == 1
                        }));
                    }
                    let path =
                        high_path_into(&nodes, limit, delay, &mut scratch, &mut values, &mut out)
                            .unwrap();
                    assert_eq!(path.is_some(), is_high);
                    if let Some(count) = path {
                        let branch = &out[..count];
                        assert!(paths.contains(&branch));
                        assert!(branch.iter().all(|&i| !eligible(i) || cost[i] > limit));
                    }
                    assert_ne!(has_cover, is_high);
                    compared += 1;
                }
            }
        }
    }
    assert_eq!(compared, 6_825);
}

#[test]
fn charge_witnesses_agree_with_direct_sums_and_scaled_inequalities() {
    const PATHS: [[usize; 3]; 4] = [[0, 1, 3], [0, 1, 4], [0, 2, 5], [0, 2, 6]];
    let mut scratch = [0; 7];
    let mut totals = [0; 7];
    let mut out = [9; 3];
    let mut observed = 0;
    for mut ordinal in 0..625 {
        let [a, b, c, d] = core::array::from_fn(|_| {
            let leaf = ordinal % 5 - 2;
            ordinal /= 5;
            leaf
        });
        let nodes = [
            ChargeNode::Fork { left: 1, right: 2 },
            ChargeNode::Fork { left: 3, right: 4 },
            ChargeNode::Fork { left: 5, right: 6 },
            ChargeNode::Leaf(a),
            ChargeNode::Leaf(b),
            ChargeNode::Leaf(c),
            ChargeNode::Leaf(d),
        ];
        let direct_totals = [a + b + c + d, a + b, c + d, a, b, c, d];
        for exponent in 0..4 {
            for threshold in -10..=10 {
                let mut any_path = false;
                let direct = |path: &[usize]| {
                    path.iter().enumerate().all(|(depth, &index)| {
                        threshold <= (1_i128 << (exponent + depth)) * direct_totals[index]
                    })
                };
                for path in PATHS {
                    let valid = direct(&path);
                    assert_eq!(
                        check_charge_branch(
                            &nodes,
                            threshold,
                            exponent,
                            &path,
                            &mut scratch,
                            &mut totals
                        ),
                        Ok(valid),
                    );
                    any_path |= valid;
                }
                assert_eq!(
                    any_path,
                    threshold <= (1_i128 << exponent) * direct_totals[0]
                );
                out.fill(9);
                let actual = charge_branch_into(
                    &nodes,
                    threshold,
                    exponent,
                    &mut scratch,
                    &mut totals,
                    &mut out,
                );
                if any_path {
                    assert_eq!(actual, Ok(3));
                    assert!(PATHS.contains(&out) && direct(&out));
                } else {
                    assert_eq!(actual, Err(ChargeError::InitialPremise));
                    assert_eq!(out, [9; 3]);
                }
                observed += 1;
            }
        }
    }
    assert_eq!(observed, 52_500);
}

fn fixture_cost(value: &str) -> Q {
    if let Some((numerator, denominator)) = value.split_once('/') {
        Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
    } else {
        q(value.parse().unwrap())
    }
}

fn fixture_witness(value: &str) -> Vec<usize> {
    value
        .split(',')
        .map(|index| index.parse().unwrap())
        .collect()
}

#[test]
fn exact_p23a_fixtures() {
    for row in include_str!("fixtures/p23a.tsv").lines() {
        let fields: Vec<_> = row.split('|').collect();
        let [id, family, inputs, expected] = fields.as_slice() else {
            panic!("bad P23a row {row}");
        };
        let inputs: Vec<_> = inputs.split(',').collect();
        let mut scratch = [0; 5];
        let mut out = [usize::MAX; 5];
        if *family == "CHARGE" {
            let [first, second, third, threshold, exponent] = inputs.as_slice() else {
                panic!("bad charge inputs {id}");
            };
            let nodes = [
                ChargeNode::Fork { left: 1, right: 2 },
                ChargeNode::Fork { left: 3, right: 4 },
                ChargeNode::Leaf(third.parse().unwrap()),
                ChargeNode::Leaf(first.parse().unwrap()),
                ChargeNode::Leaf(second.parse().unwrap()),
            ];
            let threshold = threshold.parse().unwrap();
            let exponent = exponent.parse().unwrap();
            let mut totals = [0; 5];
            let result = charge_branch_into(
                &nodes,
                threshold,
                exponent,
                &mut scratch,
                &mut totals,
                &mut out,
            );
            match *expected {
                "overflow" => assert_eq!(result, Err(ChargeError::TotalOverflow), "{id}"),
                "initial-premise" => assert_eq!(result, Err(ChargeError::InitialPremise), "{id}"),
                value => {
                    let witness = &out[..result.unwrap()];
                    assert_eq!(witness, fixture_witness(value).as_slice(), "{id}");
                    assert!(
                        check_charge_branch(
                            &nodes,
                            threshold,
                            exponent,
                            witness,
                            &mut scratch,
                            &mut totals,
                        )
                        .unwrap(),
                        "{id}"
                    );
                }
            }
        } else {
            let [root, left, right, first, second, delay, limit] = inputs.as_slice() else {
                panic!("bad observation inputs {id}");
            };
            let nodes = [
                Node::Fork {
                    cost: fixture_cost(root),
                    left: 1,
                    right: 2,
                },
                Node::Fork {
                    cost: fixture_cost(left),
                    left: 3,
                    right: 4,
                },
                Node::Leaf(fixture_cost(right)),
                Node::Leaf(fixture_cost(first)),
                Node::Leaf(fixture_cost(second)),
            ];
            let delay = delay.parse().unwrap();
            let limit = fixture_cost(limit);
            type Check = fn(&[Node], Q, usize, &[usize], &mut [usize]) -> Result<bool, Error>;
            let (count, check): (_, Check) = match *family {
                "COVER" => (
                    stopping_cover_into(&nodes, limit, delay, &mut scratch, &mut out).unwrap(),
                    check_stopping_cover,
                ),
                "PATH" => {
                    let mut values = [q(0); 5];
                    (
                        high_path_into(&nodes, limit, delay, &mut scratch, &mut values, &mut out)
                            .unwrap(),
                        check_high_path,
                    )
                }
                _ => panic!("unknown P23a fixture family {family}"),
            };
            if *expected == "absent" {
                assert_eq!(count, None, "{id}");
                assert_eq!(out, [usize::MAX; 5], "{id}");
            } else {
                let witness = &out[..count.unwrap()];
                assert_eq!(witness, fixture_witness(expected).as_slice(), "{id}");
                assert!(
                    check(&nodes, limit, delay, witness, &mut scratch).unwrap(),
                    "{id}"
                );
            }
        }
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}
