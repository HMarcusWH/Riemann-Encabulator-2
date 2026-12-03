use riemann_encabulator::calibration::{
    two_shell_bound, weighted_two_shell_bound, TwoShellSample, WeightedTwoShellSample,
};
use riemann_encabulator::selector::{
    opposed_product, positive_square_change, signed_selector_comparison,
    weighted_opposed_remainder, weighted_selector_distance, Bound, Failure, Polarity,
};
use riemann_encabulator::survivor::{
    conservation_terms, finite_transfer_budget, PopulationCounts, TransferCell,
};
use riemann_encabulator::wide::{Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;
const ONE: Rational128 = Rational128::ONE;
const OVERFLOW: Failure = Failure::Arithmetic(WideError::Overflow);
const POLARITIES: [(Polarity, i128); 2] = [(Polarity::Positive, 1), (Polarity::Negative, -1)];

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn fraction(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn check_bound(result: Bound, value: Rational128, budget: Rational128) {
    assert_eq!(result.value, value);
    assert_eq!(result.budget, budget);
    assert!(result.within_budget);
}

#[test]
fn selector_matches_direct_energy_and_distance() {
    let grid = [-4_i128, -1, 0, 3];
    let weight_numerators = [-2_i128, 5];
    let weights = weight_numerators.map(|n| fraction(n, 4));
    let nonnegative_weights = weight_numerators.map(|n| fraction(n.abs(), 4));
    for (polarity, sign) in POLARITIES {
        for a in grid {
            for b in grid {
                for c in grid {
                    for d in grid {
                        let (u, v) = ([a, b], [c, d]);
                        let max_height = [a.abs().max(c.abs()), b.abs().max(d.abs())];
                        let left = u.map(|n| fraction(n, 2));
                        let right = v.map(|n| fraction(n, 2));
                        let heights = max_height.map(|n| fraction(n, 2));
                        let lu = u.map(|n| (sign * n).max(0));
                        let lv = v.map(|n| (sign * n).max(0));
                        let change = (0..2)
                            .map(|i| weight_numerators[i] * (lu[i].pow(2) - lv[i].pow(2)))
                            .sum();
                        let budget = (0..2)
                            .map(|i| {
                                2 * weight_numerators[i].abs() * max_height[i] * (u[i] - v[i]).abs()
                            })
                            .sum();
                        let compared =
                            signed_selector_comparison(&weights, &left, &right, &heights, polarity)
                                .unwrap();
                        assert_eq!(compared.change, fraction(change, 16));
                        assert_eq!(compared.budget, fraction(budget, 16));
                        assert!(compared.within_budget);

                        let contracted = (0..2)
                            .map(|i| weight_numerators[i].abs() * (lu[i] - lv[i]).pow(2))
                            .sum();
                        let raw = (0..2)
                            .map(|i| weight_numerators[i].abs() * (u[i] - v[i]).pow(2))
                            .sum();
                        check_bound(
                            weighted_selector_distance(
                                &nonnegative_weights,
                                &left,
                                &right,
                                polarity,
                            )
                            .unwrap(),
                            fraction(contracted, 16),
                            fraction(raw, 16),
                        );
                    }
                }
            }
        }
    }
}

#[test]
fn selector_validates_premises_and_reports_capacity() {
    let polarity = Polarity::Positive;
    assert_eq!(Polarity::try_from(0), Err(Failure::Polarity));
    assert_eq!(
        signed_selector_comparison(&[ONE], &[], &[ONE], &[ONE], polarity),
        Err(Failure::Shape)
    );
    assert_eq!(
        signed_selector_comparison(&[ZERO], &[integer(2)], &[ONE], &[ONE], polarity),
        Err(Failure::Height)
    );
    assert_eq!(
        positive_square_change(ZERO, ZERO, integer(-1)),
        Err(Failure::Height)
    );
    assert_eq!(
        weighted_selector_distance(&[integer(-1)], &[integer(-1)], &[ONE], polarity),
        Err(Failure::NegativeWeight)
    );
    assert_eq!(
        weighted_opposed_remainder(&[integer(-1)], &[ONE], &[integer(-1)], polarity),
        Err(Failure::NegativeWeight)
    );
    let min = integer(i128::MIN);
    assert_eq!(
        signed_selector_comparison(&[min], &[ZERO], &[fraction(-1, 2)], &[ONE], polarity),
        Err(OVERFLOW)
    );
    assert_eq!(
        positive_square_change(min, ZERO, integer(i128::MAX)),
        Err(Failure::Height)
    );
    assert_eq!(
        opposed_product(integer(i128::MAX), ONE, polarity),
        Err(OVERFLOW)
    );
    let large: i128 = 1 << 65;
    let factored =
        positive_square_change(integer(large + 1), integer(large), integer(large + 1)).unwrap();
    assert_eq!(factored.change, integer(2 * large + 1));
    assert_eq!(factored.budget, integer(2 * large + 2));
    assert!(factored.within_budget);
    check_bound(
        weighted_selector_distance(&[ZERO], &[min], &[ONE], Polarity::Negative).unwrap(),
        ZERO,
        ZERO,
    );
    check_bound(
        weighted_selector_distance(&[], &[], &[], polarity).unwrap(),
        ZERO,
        ZERO,
    );
    check_bound(
        weighted_opposed_remainder(&[], &[], &[], polarity).unwrap(),
        ZERO,
        ZERO,
    );
    let empty = signed_selector_comparison(&[], &[], &[], &[], polarity).unwrap();
    assert_eq!(
        (empty.change, empty.budget, empty.within_budget),
        (ZERO, ZERO, true)
    );
}

#[test]
fn opposed_cost_and_remainder_match_all_quadrants() {
    for (polarity, sign) in POLARITIES {
        for even in -4_i128..=4 {
            for odd in -4_i128..=4 {
                let a = fraction(even, 2);
                let b = fraction(odd, 2);
                let charge = sign * (even - odd);
                let discrepancy = even + odd;
                let selected_square = charge.max(0).pow(2);
                let cost = (selected_square - discrepancy.pow(2)).max(0);
                let expected_remainder = selected_square - cost;
                let output = opposed_product(a, b, polarity).unwrap();
                assert_eq!(output.charge, fraction(charge, 2));
                assert_eq!(output.discrepancy, fraction(discrepancy, 2));
                assert_eq!(output.cost, fraction(cost, 4));
                check_bound(
                    output.remainder,
                    fraction(expected_remainder, 4),
                    fraction(discrepancy.pow(2), 4),
                );
                check_bound(
                    weighted_opposed_remainder(&[fraction(3, 5)], &[a], &[b], polarity).unwrap(),
                    fraction(3 * expected_remainder, 20),
                    fraction(3 * discrepancy.pow(2), 20),
                );
            }
        }
    }
    let balanced = opposed_product(ONE, integer(-1), Polarity::Positive).unwrap();
    assert_eq!(balanced.cost, integer(4));
    assert_eq!(balanced.discrepancy, ZERO);
    check_bound(balanced.remainder, ZERO, ZERO);
    assert_eq!(
        opposed_product(ONE, integer(-1), Polarity::Negative)
            .unwrap()
            .cost,
        ZERO
    );
}

#[test]
fn survivor_transfer_matches_enumerated_label_partitions() {
    for count in 0..=5 {
        for signs in 0..(1 << count) {
            for removed in 0..(1 << count) {
                let labels = (0..count).map(|id| {
                    let sign = if signs & (1 << id) == 0 { -1_i128 } else { 1 };
                    (sign, removed & (1 << id) != 0)
                });
                let raw_charge = labels.clone().map(|(sign, _)| sign).sum::<i128>();
                let discarded: Vec<_> = labels.clone().filter(|&(_, gone)| gone).collect();
                let survivor_signs: Vec<_> = labels
                    .filter_map(|(sign, gone)| (!gone).then_some(sign))
                    .collect();
                let removed_count = discarded.len();
                let removed_charge = discarded.iter().map(|&(sign, _)| sign).sum::<i128>();
                let survivor_charge = survivor_signs.iter().sum::<i128>();
                let positive = survivor_signs.iter().filter(|&&sign| sign == 1).count();
                let negative = survivor_signs.iter().filter(|&&sign| sign == -1).count();
                let counts = PopulationCounts {
                    original: count as u128,
                    removed: removed_count as u128,
                    positive: positive as u128,
                    negative: negative as u128,
                };
                // The exact mass falls a half below the supplied count.
                let mass = fraction(2 * count as i128 - 1, 2);
                let centered = conservation_terms(counts, mass).unwrap();
                let center_numerator = 2 * survivor_signs.len() as i128 - 1;
                let even = 4 * positive as i128 - center_numerator;
                let odd = 4 * negative as i128 - center_numerator;
                assert_eq!(centered.center, fraction(center_numerator, 4));
                assert_eq!(centered.even_deviation, fraction(even, 4));
                assert_eq!(centered.odd_deviation, fraction(odd, 4));
                assert_eq!(centered.survivor_charge, integer(survivor_charge));
                assert_eq!(centered.discrepancy, fraction(1, 2));

                let height = raw_charge.abs().max(survivor_charge.abs());
                let sample = TransferCell {
                    counts,
                    reference_mass: mass,
                    raw_charge,
                    removed_charge,
                    height: integer(height),
                    weight: fraction(3, 2),
                };
                for (polarity, sign) in POLARITIES {
                    let output = finite_transfer_budget(&[sample], polarity).unwrap();
                    let selected_raw = (sign * raw_charge).max(0);
                    let selected_survivor = (sign * survivor_charge).max(0);
                    let cost_numerator = 3 * (4 * selected_survivor.pow(2) - 1).max(0);
                    let removal = 3 * height * removed_charge.abs();
                    assert_eq!(output.opposed_cost, fraction(cost_numerator, 8));
                    assert_eq!(output.discrepancy_budget, fraction(3, 8));
                    assert_eq!(output.removal_budget, integer(removal));
                    check_bound(
                        output.raw_energy,
                        fraction(3 * selected_raw.pow(2), 2),
                        fraction(cost_numerator + 3 + 8 * removal, 8),
                    );
                }
            }
        }
    }
}

#[test]
fn local_removal_cost_survives_cancellation_and_checks_counts() {
    let first = TransferCell {
        counts: PopulationCounts {
            original: 8,
            removed: 2,
            positive: 5,
            negative: 1,
        },
        reference_mass: integer(6),
        raw_charge: 6,
        removed_charge: 2,
        height: integer(6),
        weight: fraction(1, 2),
    };
    let second = TransferCell {
        counts: PopulationCounts {
            original: 6,
            removed: 2,
            positive: 1,
            negative: 3,
        },
        reference_mass: integer(5),
        raw_charge: -4,
        removed_charge: -2,
        height: integer(4),
        weight: integer(3),
    };
    let polarity = Polarity::Positive;
    let positive = finite_transfer_budget(&[first, second], polarity).unwrap();
    let negative = finite_transfer_budget(&[first, second], Polarity::Negative).unwrap();
    assert_eq!(positive.removal_budget, integer(60));
    assert_eq!(negative.removal_budget, integer(60));
    assert_eq!(positive.discrepancy_budget, integer(5));
    assert_eq!(positive.opposed_cost, integer(6));
    assert_eq!(negative.opposed_cost, integer(9));
    check_bound(positive.raw_energy, integer(18), integer(71));
    check_bound(negative.raw_energy, integer(48), integer(74));
    check_bound(
        finite_transfer_budget(&[], polarity).unwrap().raw_energy,
        ZERO,
        ZERO,
    );

    let missing_partner = PopulationCounts {
        removed: 1,
        ..first.counts
    };
    assert_eq!(
        finite_transfer_budget(
            &[TransferCell {
                counts: missing_partner,
                ..first
            }],
            polarity
        ),
        Err(Failure::CountConservation),
    );
    assert_eq!(
        finite_transfer_budget(
            &[TransferCell {
                raw_charge: 5,
                removed_charge: 1,
                ..first
            }],
            polarity
        ),
        Err(Failure::ChargeConservation),
    );
    assert_eq!(
        finite_transfer_budget(
            &[TransferCell {
                raw_charge: 4,
                ..first
            }],
            polarity
        ),
        Err(Failure::ChargeConservation),
    );
    assert_eq!(
        finite_transfer_budget(
            &[TransferCell {
                height: integer(5),
                weight: ZERO,
                ..first
            }],
            polarity
        ),
        Err(Failure::Height),
    );
    assert_eq!(
        finite_transfer_budget(
            &[TransferCell {
                weight: integer(-1),
                ..first
            }],
            polarity
        ),
        Err(Failure::NegativeWeight),
    );
    assert_eq!(
        conservation_terms(
            PopulationCounts {
                original: u128::MAX,
                positive: u128::MAX,
                removed: 0,
                negative: 0
            },
            ZERO
        ),
        Err(OVERFLOW),
    );
    let balanced = TransferCell {
        counts: PopulationCounts {
            original: 2,
            removed: 0,
            positive: 2,
            negative: 0,
        },
        reference_mass: integer(2),
        raw_charge: 2,
        removed_charge: 0,
        height: integer(2),
        weight: ONE,
    };
    let bound = finite_transfer_budget(&[balanced], polarity).unwrap();
    assert_eq!(bound.discrepancy_budget, ZERO);
    assert_eq!(bound.opposed_cost, integer(4));
    check_bound(bound.raw_energy, integer(4), integer(4));
}

#[test]
fn two_shell_matches_direct_coordinate_expansion() {
    let vectors = [[[1_i128, 0], [0, 2]], [[-1, 2], [2, -4]], [[-2, 1], [1, 2]]];
    for [[a, b], [c, d]] in vectors {
        let calibrators = [[a, b], [c, d]].map(|coordinate| coordinate.map(|n| fraction(n, 2)));
        let determinant_squared = (a * d - b * c).pow(2);
        let trace = a * a + b * b + c * c + d * d;
        for x in -2_i128..=2 {
            for y in -2_i128..=2 {
                for f in -2_i128..=2 {
                    for u in -1_i128..=1 {
                        for v in -1_i128..=1 {
                            let expected_target = determinant_squared * f.pow(2);
                            let residual = (a * f - x * u).pow(2)
                                + (b * f - y * u).pow(2)
                                + (c * f - x * v).pow(2)
                                + (d * f - y * v).pow(2);
                            let sample = TwoShellSample {
                                vector: [fraction(x, 2), fraction(y, 2)],
                                f: fraction(f, 2),
                                coefficients: [fraction(u, 2), fraction(v, 2)],
                            };
                            check_bound(
                                two_shell_bound(calibrators, sample).unwrap(),
                                fraction(expected_target, 64),
                                fraction(trace * residual, 64),
                            );
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn weighted_calibration_retains_vacuous_and_zero_cases() {
    let calibrators = [[ONE, ZERO], [ZERO, ONE]];
    let sample = TwoShellSample {
        vector: [ONE, ZERO],
        f: integer(2),
        coefficients: [integer(2), ZERO],
    };
    let zero_comparison = TwoShellSample {
        vector: [ZERO, ZERO],
        f: ONE,
        coefficients: [ONE, ONE],
    };
    let first = WeightedTwoShellSample {
        weight: fraction(1, 2),
        sample,
    };
    let second = WeightedTwoShellSample {
        weight: integer(3),
        sample: zero_comparison,
    };
    check_bound(
        weighted_two_shell_bound(calibrators, &[first, second]).unwrap(),
        integer(5),
        integer(16),
    );
    check_bound(
        two_shell_bound([[ONE, ZERO], [integer(2), ZERO]], sample).unwrap(),
        ZERO,
        integer(80),
    );
    check_bound(
        weighted_two_shell_bound(calibrators, &[]).unwrap(),
        ZERO,
        ZERO,
    );
    let huge = integer(i128::MAX);
    check_bound(
        weighted_two_shell_bound(
            [[huge, huge]; 2],
            &[WeightedTwoShellSample {
                weight: ZERO,
                sample,
            }],
        )
        .unwrap(),
        ZERO,
        ZERO,
    );
    assert_eq!(
        weighted_two_shell_bound(
            calibrators,
            &[WeightedTwoShellSample {
                weight: integer(-1),
                sample
            }]
        ),
        Err(Failure::NegativeWeight)
    );
    assert_eq!(
        two_shell_bound([[huge, ZERO], [ZERO, huge]], sample),
        Err(OVERFLOW)
    );
}
