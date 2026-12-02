use riemann_encabulator::{
    elimination::RankWorkspace,
    energy_bounds::{
        allocation, balanced_tradeoff, bipolar_transfer, check_horizon_transfer,
        disk_support_bound, moment_interpolate, norm_ratio, power_guard_holds, terminal_barrier,
        weighted_jensen, BudgetIdentity, HorizonBudget, SampleMode, Tradeoff,
    },
    inertia::{CongruenceOutput, PivotBlock},
    metric::prepare_metric,
    survivor::{PopulationCounts, TransferCell},
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn num(n: i128) -> Q {
    Q::from_i128(n)
}

#[test]
fn exact_power_moment_controls() {
    for w in 0..=4 {
        for x in 0_i128..=7 {
            for y in 0_i128..=7 {
                let weights = [num(w), Q::ONE];
                let data = [num(x), num(y)];
                for p in 1..=6 {
                    let result =
                        weighted_jensen(&weights, &data, SampleMode::Nonnegative, p).unwrap();
                    assert_eq!(result.first_moment, num(w * x + y));
                    assert_eq!(
                        result.power_moment,
                        num(w * x.pow(p as u32) + y.pow(p as u32))
                    );
                    assert!(result.inequality.within_budget);
                }
                assert!(
                    moment_interpolate(&weights, &data, [1, 2, 4])
                        .unwrap()
                        .inequality
                        .within_budget
                );
            }
        }
    }
    let signed = [num(-2), Q::ONE];
    assert_eq!(
        weighted_jensen(&[Q::ONE; 2], &signed, SampleMode::Nonnegative, 2),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        weighted_jensen(&[Q::ONE; 2], &signed, SampleMode::NegativePart, 2)
            .unwrap()
            .power_moment,
        num(4)
    );
    assert_eq!(
        weighted_jensen(&[Q::ZERO; 2], &signed, SampleMode::PositivePart, 100)
            .unwrap()
            .inequality
            .budget,
        Q::ZERO
    );
    assert_eq!(
        moment_interpolate(&[num(-1)], &[Q::ONE], [1, 2, 3]),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn disk_positive_part_and_zero_window() {
    let bound = disk_support_bound(Q::ZERO, Q::ZERO, Q::ONE, Q::ONE, num(-2)).unwrap();
    assert_eq!((bound.value, bound.budget), (Q::ZERO, Q::ONE));
    let bound = disk_support_bound(num(-1), Q::ZERO, num(-2), Q::ONE, num(2)).unwrap();
    assert_eq!((bound.value, bound.budget), (num(4), num(4)));
    assert_eq!(
        disk_support_bound(num(2), Q::ZERO, Q::ONE, Q::ONE, Q::ZERO),
        Err(WideError::InvalidDomain)
    );
    let bound = terminal_barrier(num(5), num(2), num(3), Q::ONE, num(9)).unwrap();
    assert_eq!((bound.value, bound.budget), (num(9), num(9)));
    assert!(
        terminal_barrier(num(5), num(6), Q::ZERO, Q::ZERO, Q::ONE)
            .unwrap()
            .within_budget
    );
    assert_eq!(
        terminal_barrier(num(5), num(2), Q::ZERO, Q::ZERO, Q::ONE),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn norm_offset_and_allocation_use_actual_metric() {
    let weights = [num(2), Q::ONE, Q::ONE, num(3)];
    let gram = Matrix::new(2, 2, &weights).unwrap();
    let (mut li, mut perm, mut blocks) = ([Q::ZERO; 4], [0; 2], [PivotBlock::Zero; 2]);
    let metric = prepare_metric(
        gram,
        CongruenceOutput {
            permutation: &mut perm,
            lower: &mut li,
            pivots: &mut blocks,
        },
        RankWorkspace {
            integers: &mut [0; 4],
            indices: &mut [0; 4],
            rationals: &mut [Q::ZERO; 4],
        },
    )
    .unwrap();
    let s = [Q::ONE, Q::ZERO];
    let b = [Q::ONE, Q::ONE];
    let f = [num(2), Q::ONE];
    let data = norm_ratio(metric, &f, &s, &b, num(8), num(2)).unwrap();
    assert_eq!(data.source_norm_squared, num(2));
    assert_eq!(data.total_norm_squared, num(15));
    assert_eq!(data.signed_offset_energy, num(-1));
    assert!(data.total_ratio.within_budget && data.offset_ratio.within_budget);
    let allocation = allocation(metric, &f, &s, &b, num(-1), num(2)).unwrap();
    assert_eq!(allocation.upper.budget, num(22));
    assert_eq!(allocation.larger_term_lower, Q::new(13, 4).unwrap());
    assert_eq!(
        norm_ratio(metric, &f, &s, &b, num(8), Q::ONE),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        norm_ratio(metric, &b, &s, &b, num(8), num(2)),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn fractional_tradeoffs_need_a_verified_additive_premise() {
    let input = Tradeoff {
        point: Q::new(1, 4).unwrap(),
        radius: Q::ONE,
        amplitude: num(2),
        coefficient: Q::ONE,
        force: num(4),
        residual: Q::new(1, 2).unwrap(),
        orders: [1, 3],
        denominator: 2,
    };
    assert_eq!(power_guard_holds(input, 3), Ok(true));
    assert_eq!(
        balanced_tradeoff(input, Q::new(1, 2).unwrap(), 3),
        Ok(Some(Q::new(1, 2).unwrap()))
    );
    assert_eq!(
        balanced_tradeoff(
            Tradeoff {
                residual: Q::ZERO,
                ..input
            },
            Q::new(1, 2).unwrap(),
            3
        ),
        Ok(None)
    );
    assert_eq!(
        balanced_tradeoff(input, input.point, 3),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(power_guard_holds(input, 2), Err(WideError::Overflow));
    let fake = Tradeoff {
        point: Q::new(1, 2).unwrap(),
        ..input
    };
    assert_eq!(power_guard_holds(fake, 3), Ok(false));
}

#[test]
fn shared_survivor_allowances_and_exact_horizon() {
    let cell = TransferCell {
        counts: PopulationCounts {
            original: 3,
            removed: 1,
            positive: 1,
            negative: 1,
        },
        reference_mass: Q::ONE,
        raw_charge: 1,
        removed_charge: 1,
        height: Q::ONE,
        weight: Q::ONE,
    };
    let bound = bipolar_transfer(&[cell]).unwrap();
    assert_eq!(
        (bound.shared_discrepancy, bound.shared_removal),
        (num(4), num(2))
    );
    assert_eq!((bound.energy.value, bound.energy.budget), (Q::ONE, num(6)));
    let identity = BudgetIdentity {
        source: 1,
        horizon: 2,
        index: 3,
        metric: 4,
    };
    let left = HorizonBudget {
        identity,
        displacement: num(3),
        rate: Q::ONE,
    };
    let right = HorizonBudget {
        displacement: num(2),
        ..left
    };
    assert_eq!(check_horizon_transfer(left, right), Ok(true));
    let moved = HorizonBudget {
        identity: BudgetIdentity {
            index: 5,
            ..identity
        },
        ..right
    };
    assert_eq!(
        check_horizon_transfer(left, moved),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn exact_zero_terms_do_not_need_unused_large_powers_or_magnitudes() {
    let zero = weighted_jensen(
        &[Q::ZERO],
        &[Q::from_i128(i128::MIN)],
        SampleMode::NegativePart,
        2,
    )
    .unwrap();
    assert_eq!(zero.inequality.value, Q::ZERO);
    let valid = Tradeoff {
        point: num(2),
        radius: num(2),
        amplitude: Q::ONE,
        coefficient: Q::ONE,
        force: Q::ZERO,
        residual: num(2),
        orders: [1, 127],
        denominator: 1,
    };
    assert_eq!(power_guard_holds(valid, 127), Ok(true));
    assert_eq!(balanced_tradeoff(valid, num(2), 127), Ok(Some(Q::ONE)));
}

#[test]
fn jensen_constant_zero_avoids_unused_mass_power() {
    let result = weighted_jensen(
        &[Q::from_i128(i128::MAX)],
        &[Q::ZERO],
        SampleMode::Nonnegative,
        3,
    )
    .unwrap();
    assert_eq!(
        (result.inequality.value, result.inequality.budget),
        (Q::ZERO, Q::ZERO)
    );
}

#[test]
fn young_checks_conjugacy_and_signed_exact_roots() {
    use riemann_encabulator::energy_bounds::{selected_young, SelectedPower};

    let left = SelectedPower {
        observation: num(-4),
        mode: SampleMode::NegativePart,
        root: num(2),
        numerator: 3,
        denominator: 2,
    };
    let right = SelectedPower {
        observation: num(2),
        mode: SampleMode::PositivePart,
        root: num(2),
        numerator: 3,
        denominator: 1,
    };
    let result = selected_young(left, right, 3).unwrap();
    assert_eq!((result.value, result.budget), (num(8), num(8)));
    assert_eq!(
        selected_young(
            left,
            SelectedPower {
                root: Q::ONE,
                ..right
            },
            3
        ),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(selected_young(left, left, 3), Err(WideError::InvalidDomain));
}
