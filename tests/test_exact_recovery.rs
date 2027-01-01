use riemann_encabulator::elimination::{rank_with_certificate, rank_workspace_size, RankWorkspace};
use riemann_encabulator::observations::{
    blind_kernel_basis_into, check_blind_kernel_basis, observation_gram_into,
    observation_workspace_size, ObservationError,
};
use riemann_encabulator::recovery::{
    check_minimum_norm_recovery, check_recovery_noise, check_recovery_obstruction,
    minimum_norm_recovery_into, prepare_minimum_norm_recovery, recovery_workspace_size,
    stack_measurements_into, RecoveryError, RecoveryNoise, RecoveryNoiseVerdict, RecoveryOutcome,
    RecoveryOutput, RecoveryWorkspace,
};
use riemann_encabulator::solve::{prepare_linear_system, LinearSystem};
use riemann_encabulator::wide::{Rational128, Rational128Matrix};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn rational(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn fixture_values(encoded: &str) -> Vec<Rational128> {
    if encoded == "-" {
        return Vec::new();
    }
    encoded
        .split(',')
        .map(|field| match field.split_once('/') {
            Some((numerator, denominator)) => {
                rational(numerator.parse().unwrap(), denominator.parse().unwrap())
            }
            None => integer(field.parse().unwrap()),
        })
        .collect()
}

fn matrix(rows: usize, cols: usize, values: &[Rational128]) -> Rational128Matrix<'_> {
    Rational128Matrix::new(rows, cols, values).unwrap()
}

struct RankStorage {
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Rational128>,
}

impl RankStorage {
    fn new(rows: usize, cols: usize) -> Self {
        let need = rank_workspace_size(rows, cols).unwrap();
        Self {
            integers: vec![0; need.integers],
            indices: vec![0; need.indices],
            rationals: vec![Rational128::ZERO; need.rationals],
        }
    }

    fn workspace(&mut self) -> RankWorkspace<'_> {
        RankWorkspace {
            integers: &mut self.integers,
            indices: &mut self.indices,
            rationals: &mut self.rationals,
        }
    }
}

fn prepared<T>(measurements: Rational128Matrix<'_>, run: impl FnOnce(&LinearSystem<'_>) -> T) -> T {
    let transpose = measurements.transpose();
    let mut store = RankStorage::new(transpose.rows(), transpose.cols());
    let rank = rank_with_certificate(transpose, store.workspace()).unwrap();
    let mut work = vec![Rational128::ZERO; rank.rank() * rank.rank()];
    let mut rows = vec![0; rank.rank()];
    let system = prepare_linear_system(transpose, rank, &mut work, &mut rows).unwrap();
    run(&system)
}

fn recover(
    a: Rational128Matrix<'_>,
    target: &[Rational128],
    estimator: &mut [Rational128],
    coordinates: &mut [Rational128],
    obstruction: &mut [Rational128],
) -> RecoveryOutcome {
    prepared(a, |system| {
        let size = recovery_workspace_size(system.rank()).unwrap();
        minimum_norm_recovery_into(
            system,
            target,
            RecoveryOutput {
                estimator,
                range_coordinates: coordinates,
                obstruction,
            },
            RecoveryWorkspace {
                rationals: &mut vec![Rational128::ZERO; size.0],
                indices: &mut vec![0; size.1],
            },
        )
        .unwrap()
    })
}

#[test]
fn exact_stacked_recovery_can_have_large_verified_amplification() {
    let p = [1, 0].map(integer);
    let c = [integer(0), rational(1, 100)];
    let mut stacked = [integer(0); 4];
    let a = stack_measurements_into(matrix(1, 2, &p), matrix(1, 2, &c), &mut stacked).unwrap();
    let target = [0, 1].map(integer);
    let mut r = [integer(0); 2];
    let mut coordinates = [integer(0); 2];
    let RecoveryOutcome::Recovered(amplification) =
        recover(a, &target, &mut r, &mut coordinates, &mut [integer(0); 2])
    else {
        panic!("expected a minimum-norm estimator");
    };
    assert_eq!(r, [0, 100].map(integer));
    assert_eq!(coordinates, [0, 10_000].map(integer));
    assert_eq!(amplification.squared(), integer(10_000));
    assert_eq!(
        amplification.conditional_noise_squared(rational(1, 10)),
        Ok(integer(100))
    );
    assert_eq!(
        check_minimum_norm_recovery(a, &target, &r, &coordinates),
        Ok(Some(amplification))
    );

    let state = [3, 4].map(integer);
    let readings = [integer(3), rational(7, 50)];
    let noise = RecoveryNoise {
        state: &state,
        readings: &readings,
        radius: rational(1, 10),
    };
    assert_eq!(
        check_recovery_noise(a, &target, &r, noise),
        Ok(RecoveryNoiseVerdict::Verified {
            error_squared: integer(100),
            noise_squared: rational(1, 100),
            budget_squared: integer(100),
        })
    );
    assert_eq!(
        check_recovery_noise(
            a,
            &target,
            &r,
            RecoveryNoise {
                radius: rational(1, 20),
                ..noise
            }
        ),
        Ok(RecoveryNoiseVerdict::NoiseExceedsRadius {
            noise_squared: rational(1, 100)
        })
    );
    assert_eq!(
        check_recovery_noise(a, &target, &p, noise),
        Err(RecoveryError::EstimatorRejected)
    );
}

#[test]
fn duplicate_rows_require_actual_range_membership_for_minimal_norm() {
    let entries = [1, 1].map(integer);
    let a = matrix(2, 1, &entries);
    let target = [integer(1)];
    let mut r = [integer(0); 2];
    let mut coordinates = [integer(0)];
    let RecoveryOutcome::Recovered(amplification) =
        recover(a, &target, &mut r, &mut coordinates, &mut [integer(0)])
    else {
        panic!("expected a minimum-norm estimator");
    };
    assert_eq!(r, [rational(1, 2); 2]);
    assert_eq!(coordinates, [rational(1, 2)]);
    assert_eq!(amplification.squared(), rational(1, 2));
    assert_eq!(
        check_minimum_norm_recovery(a, &target, &[1, 0].map(integer), &[integer(1)]),
        Ok(None)
    );
}

#[test]
fn unrecoverable_targets_return_original_state_coordinate_obstructions() {
    let entries = [1, 0].map(integer);
    let a = matrix(1, 2, &entries);
    let target = [0, 1].map(integer);
    let mut obstruction = [integer(0); 2];
    assert_eq!(
        recover(
            a,
            &target,
            &mut [integer(0)],
            &mut [integer(0); 2],
            &mut obstruction
        ),
        RecoveryOutcome::Unrecoverable
    );
    assert_eq!(
        check_recovery_obstruction(a, &target, &obstruction),
        Ok(true)
    );
    assert_eq!(check_recovery_obstruction(a, &target, &entries), Ok(false));
    let empty = matrix(0, 2, &[]);
    assert_eq!(
        recover(
            empty,
            &target,
            &mut [],
            &mut [integer(0); 2],
            &mut obstruction
        ),
        RecoveryOutcome::Unrecoverable
    );
    assert_eq!(
        check_recovery_obstruction(empty, &target, &obstruction),
        Ok(true)
    );
    let RecoveryOutcome::Recovered(amplification) = recover(
        empty,
        &[integer(0); 2],
        &mut [],
        &mut [integer(0); 2],
        &mut obstruction,
    ) else {
        panic!("zero target is recoverable without measurements");
    };
    assert_eq!(amplification.squared(), integer(0));
}

#[test]
fn one_measurement_factor_rechecks_reachable_and_unreachable_targets() {
    let entries = [1, 0, 1, 0].map(integer);
    let a = matrix(2, 2, &entries);
    prepared(a, |system| {
        assert!(matches!(
            prepare_minimum_norm_recovery(system, &mut [], &mut [0]),
            Err(RecoveryError::InsufficientWorkspace)
        ));
        let mut gram = [integer(0)];
        let mut pivots = [0];
        let recovery = prepare_minimum_norm_recovery(system, &mut gram, &mut pivots).unwrap();
        let mut estimator = [integer(0); 2];
        let mut coordinates = [integer(0); 2];
        let mut obstruction = [integer(0); 2];
        assert_eq!(
            recovery.apply_into(
                &[integer(1), integer(0)],
                RecoveryOutput {
                    estimator: &mut estimator,
                    range_coordinates: &mut coordinates,
                    obstruction: &mut obstruction,
                },
                &mut [],
            ),
            Err(RecoveryError::InsufficientWorkspace)
        );
        for values in [[4, 0], [1, 1], [-2, 0]] {
            let target = values.map(integer);
            let outcome = recovery
                .apply_into(
                    &target,
                    RecoveryOutput {
                        estimator: &mut estimator,
                        range_coordinates: &mut coordinates,
                        obstruction: &mut obstruction,
                    },
                    &mut [integer(0)],
                )
                .unwrap();
            match outcome {
                RecoveryOutcome::Recovered(amplification) => {
                    assert_eq!(estimator, [rational(values[0], 2); 2]);
                    assert_eq!(
                        check_minimum_norm_recovery(a, &target, &estimator, &coordinates),
                        Ok(Some(amplification))
                    );
                }
                RecoveryOutcome::Unrecoverable => {
                    assert_eq!(values, [1, 1]);
                    assert_eq!(
                        check_recovery_obstruction(a, &target, &obstruction),
                        Ok(true)
                    );
                }
            }
        }
    });
}

#[test]
fn finite_prefix_blindness_is_distinct_from_cayley_hamilton_saturation() {
    let transition = [0, 1, 0, 0].map(integer);
    let row = [1, 0].map(integer);
    let t = matrix(2, 2, &transition);
    let o = matrix(1, 2, &row);
    let mut output = [integer(99); 4];
    let mut basis = [integer(99); 4];
    let mut rank = RankStorage::new(2, 2);
    let zero = observation_gram_into(t, o, 0, &mut output, &mut []).unwrap();
    let full = blind_kernel_basis_into(zero, &mut basis, rank.workspace()).unwrap();
    assert_eq!((full.basis().rows(), full.basis().cols()), (2, 2));
    assert!(!full.covers_all_powers());

    let first = observation_gram_into(t, o, 1, &mut output, &mut [integer(0); 4]).unwrap();
    let blind = blind_kernel_basis_into(first, &mut basis, rank.workspace()).unwrap();
    assert_eq!(blind.horizon(), 1);
    assert!(!blind.covers_all_powers());
    assert_eq!(blind.basis().get(0, 0), Some(integer(0)));
    assert_eq!(blind.basis().get(1, 0), Some(integer(1)));
    let scaled = [0, -5].map(integer);
    assert_eq!(
        check_blind_kernel_basis(first, matrix(2, 1, &scaled), rank.workspace()),
        Ok(true)
    );
    assert_eq!(
        check_blind_kernel_basis(first, matrix(2, 1, &row), rank.workspace()),
        Ok(false)
    );
    assert_eq!(
        check_blind_kernel_basis(first, matrix(2, 0, &[]), rank.workspace()),
        Ok(false)
    );

    let full = observation_gram_into(t, o, 2, &mut output, &mut [integer(0); 4]).unwrap();
    let blind = blind_kernel_basis_into(full, &mut basis, rank.workspace()).unwrap();
    assert_eq!((blind.basis().rows(), blind.basis().cols()), (2, 0));
    assert!(blind.covers_all_powers());
    assert_eq!(output, [1, 0, 0, 1].map(integer));
}

#[test]
fn streamed_gram_matches_explicit_stack_and_retains_blind_negative_mode() {
    let transition = [1, 2, -1, 0].map(integer);
    let rows = [1, 2, 0, 1].map(integer);
    let mut gram_output = [integer(0); 4];
    let gram = observation_gram_into(
        matrix(2, 2, &transition),
        matrix(2, 2, &rows),
        3,
        &mut gram_output,
        &mut [integer(0); 4],
    )
    .unwrap();
    // Explicit stack rows at j=0, 1, 2 independently multiplied by T.
    let explicit = [[1, 2], [0, 1], [-1, 2], [-1, 0], [-3, -2], [-1, -2]];
    for i in 0..2 {
        for j in 0..2 {
            let expected = explicit.iter().map(|r| r[i] * r[j]).sum();
            assert_eq!(gram.matrix().get(i, j), Some(integer(expected)));
        }
    }
    assert!(gram.covers_all_powers());

    let diagonal = [1, 0, 0, -1].map(integer);
    let sensor = [1, 0].map(integer);
    let flags = observation_gram_into(
        matrix(2, 2, &diagonal),
        matrix(1, 2, &sensor),
        2,
        &mut gram_output,
        &mut [integer(0); 4],
    )
    .unwrap();
    let mut result = [integer(0); 4];
    let blind =
        blind_kernel_basis_into(flags, &mut result, RankStorage::new(2, 2).workspace()).unwrap();
    assert!(blind.covers_all_powers());
    assert_eq!(blind.basis().get(0, 0), Some(integer(0)));
    assert_eq!(blind.basis().get(1, 0), Some(integer(1)));
}

#[test]
fn exact_zero_tails_stop_per_sensor_and_keep_the_requested_horizon() {
    let shift = [0, 1, 0, 0];
    let cycle = [0, 1, 1, 0];
    for (transition, rows, horizon, expected) in [
        (shift, [0, 0, 1, 2], 0, [0, 0, 0, 0]),
        (shift, [0, 0, 1, 2], 1, [1, 2, 2, 4]),
        (shift, [0, 0, 1, 2], 1024, [1, 2, 2, 5]),
        (cycle, [0, 0, 0, 0], 1024, [0, 0, 0, 0]),
        (cycle, [0, 0, 1, 2], 5, [11, 10, 10, 14]),
        ([0, 0, 0, 1], [1, 0, 0, 1], 7, [1, 0, 0, 7]),
    ] {
        let mut output = [integer(-1); 4];
        let gram = observation_gram_into(
            matrix(2, 2, &transition.map(integer)),
            matrix(2, 2, &rows.map(integer)),
            horizon,
            &mut output,
            &mut [integer(99); 5],
        )
        .unwrap();
        assert_eq!(gram.horizon(), horizon);
        assert_eq!(output, expected.map(integer));
    }
}

#[test]
fn empty_observations_and_failed_preflight_leave_caller_storage_safe() {
    let empty =
        observation_gram_into(matrix(0, 0, &[]), matrix(5, 0, &[]), 0, &mut [], &mut []).unwrap();
    assert!(empty.covers_all_powers());
    let identity = [1, 0, 0, 1].map(integer);
    let t = matrix(2, 2, &identity);
    let empty_sensor = matrix(0, 2, &[]);
    let mut output = [integer(99); 4];
    let gram = observation_gram_into(t, empty_sensor, 2, &mut output, &mut []).unwrap();
    assert!(gram.covers_all_powers());
    assert_eq!(output, [integer(0); 4]);
    assert!(matches!(
        observation_gram_into(
            t,
            matrix(2, 2, &identity),
            1,
            &mut output,
            &mut [integer(0); 3]
        ),
        Err(ObservationError::InsufficientWorkspace)
    ));
    assert_eq!(output, [integer(0); 4]);
    assert!(observation_workspace_size(usize::MAX, 0, 0).is_err());
}

#[test]
fn finite_observation_and_recovery_match_exact_reference() {
    for row in include_str!("fixtures/x08.tsv").lines() {
        if row.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = row.split('\t').collect();
        let [case, operation, arguments, expected] = fields.as_slice() else {
            panic!("invalid X08 fixture row {row}");
        };
        let arguments: Vec<_> = arguments.split(';').collect();
        let expected: Vec<_> = expected.split(';').collect();
        match (*operation, arguments.as_slice()) {
            ("gram" | "kernel", [order, sensors, horizon, transition, observation]) => {
                let n: usize = order.parse().unwrap();
                let m: usize = sensors.parse().unwrap();
                let h: usize = horizon.parse().unwrap();
                let transition = fixture_values(transition);
                let observation = fixture_values(observation);
                let size = observation_workspace_size(n, m, h).unwrap();
                let mut output = vec![Rational128::ZERO; size.gram];
                let gram = observation_gram_into(
                    matrix(n, n, &transition),
                    matrix(m, n, &observation),
                    h,
                    &mut output,
                    &mut vec![Rational128::ZERO; size.rows],
                )
                .unwrap();
                let values = fixture_values(expected[0]);
                assert_eq!(values.len(), n * n, "{case}");
                for (i, value) in values.iter().enumerate() {
                    assert_eq!(gram.matrix().get(i / n, i % n), Some(*value), "{case}");
                }
                let saturated: bool = expected.last().unwrap().parse().unwrap();
                assert_eq!(gram.horizon(), h, "{case}");
                assert_eq!(gram.covers_all_powers(), saturated, "{case}");

                if *operation == "kernel" {
                    let nullity: usize = expected[1].parse().unwrap();
                    let reference_basis = fixture_values(expected[2]);
                    let supplied = matrix(n, nullity, &reference_basis);
                    let mut rank = RankStorage::new(n, n);
                    assert_eq!(
                        check_blind_kernel_basis(gram, supplied, rank.workspace()),
                        Ok(true),
                        "{case}"
                    );
                    let mut result = vec![Rational128::ZERO; size.gram];
                    let blind =
                        blind_kernel_basis_into(gram, &mut result, rank.workspace()).unwrap();
                    assert_eq!(
                        (blind.basis().rows(), blind.basis().cols()),
                        (n, nullity),
                        "{case}"
                    );
                    assert_eq!(blind.horizon(), h, "{case}");
                    assert_eq!(blind.covers_all_powers(), saturated, "{case}");
                    assert_eq!(
                        check_blind_kernel_basis(gram, blind.basis(), rank.workspace()),
                        Ok(true),
                        "{case}"
                    );
                }
            }
            ("recovery", [measurements, states, entries, target]) => {
                let m: usize = measurements.parse().unwrap();
                let n: usize = states.parse().unwrap();
                let entries = fixture_values(entries);
                let a = matrix(m, n, &entries);
                let target = fixture_values(target);
                let mut estimator = vec![Rational128::ZERO; m];
                let mut coordinates = vec![Rational128::ZERO; n];
                let mut obstruction = vec![Rational128::ZERO; n];
                let outcome = recover(
                    a,
                    &target,
                    &mut estimator,
                    &mut coordinates,
                    &mut obstruction,
                );
                match (outcome, expected.as_slice()) {
                    (RecoveryOutcome::Recovered(amplification), ["recovered", values, squared]) => {
                        assert_eq!(estimator, fixture_values(values), "{case}");
                        assert_eq!(
                            amplification.squared(),
                            fixture_values(squared)[0],
                            "{case}"
                        );
                        assert_eq!(
                            check_minimum_norm_recovery(a, &target, &estimator, &coordinates),
                            Ok(Some(amplification)),
                            "{case}"
                        );
                    }
                    (RecoveryOutcome::Unrecoverable, ["unrecoverable", reference]) => {
                        assert_eq!(
                            check_recovery_obstruction(a, &target, &obstruction),
                            Ok(true),
                            "{case}"
                        );
                        assert_eq!(
                            check_recovery_obstruction(a, &target, &fixture_values(reference)),
                            Ok(true),
                            "{case}"
                        );
                    }
                    _ => panic!("unexpected X08 recovery outcome for {case}"),
                }
            }
            _ => panic!("invalid X08 fixture operation {operation}"),
        }
        println!("RUST_REFERENCE_CASE {case}: PASS");
    }
}

#[test]
fn a_short_horizon_can_already_have_the_persistent_kernel() {
    let transition = [1, 0, 0, 1].map(integer);
    let row = [1, 0].map(integer);
    let mut rank = RankStorage::new(2, 2);
    for h in [1, 2] {
        let mut output = [integer(0); 4];
        let mut basis = [integer(0); 4];
        let gram = observation_gram_into(
            matrix(2, 2, &transition),
            matrix(1, 2, &row),
            h,
            &mut output,
            &mut [integer(0); 4],
        )
        .unwrap();
        let k = blind_kernel_basis_into(gram, &mut basis, rank.workspace()).unwrap();
        assert_eq!(k.basis().cols(), 1);
        assert_eq!(k.basis().get(0, 0), Some(integer(0)));
        assert_ne!(k.basis().get(1, 0), Some(integer(0)));
        assert_eq!(gram.covers_all_powers(), h == 2);
        assert_eq!(k.covers_all_powers(), h == 2);
    }
}
