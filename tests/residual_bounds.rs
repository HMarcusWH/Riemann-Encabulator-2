use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock},
    metric::{prepare_metric, PreparedMetric},
    residual_bounds::{
        check_data_error_bounds, checked_perturbed_energy_interval,
        checked_perturbed_optimum_interval, conditional_energy_interval,
        conditional_optimum_interval, conditional_true_lower, exact_energy, true_optimum_gap_upper,
        true_optimum_interval, verify_coercivity, CoercivityWorkspace, DataErrorBounds,
        EnergyBounds, EnergyProblem, NominalResidualBounds, ResidualBoundError, VerifiedCoercivity,
    },
    transport_budget::{
        verify_transport_budget, verify_transport_inverse, verify_transport_operator,
        TransportAllowances, TransportBudget, TransportSide,
    },
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

fn integer(value: i128) -> Q {
    Q::from_i128(value)
}
fn rational(text: &str) -> Q {
    let (a, b) = text.split_once('/').unwrap_or((text, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}
fn matrix(n: usize, data: &[Q]) -> Rational128Matrix<'_> {
    Rational128Matrix::new(n, n, data).unwrap()
}
fn fixture(id: &str) -> Vec<Q> {
    include_str!("fixtures/x07_residual_bounds.tsv")
        .lines()
        .find_map(|line| {
            let (key, values) = line.split_once('\t').unwrap();
            (key == id).then(|| values.split('\t').map(rational).collect())
        })
        .unwrap()
}

fn coercive(
    input: Rational128Matrix<'_>,
    lower: Q,
) -> Result<VerifiedCoercivity<'_>, ResidualBoundError> {
    let size = congruence_workspace_size(input.rows()).unwrap();
    verify_coercivity(
        input,
        lower,
        CoercivityWorkspace {
            shifted: &mut vec![Q::ZERO; size.lower],
            factors: CongruenceOutput {
                permutation: &mut vec![0; size.permutation],
                lower: &mut vec![Q::ZERO; size.lower],
                pivots: &mut vec![PivotBlock::Zero; size.pivots],
            },
            rank: RankWorkspace {
                integers: &mut vec![0; size.scratch.integers],
                indices: &mut vec![0; size.scratch.indices],
                rationals: &mut vec![Q::ZERO; size.scratch.rationals],
            },
        },
    )
}

fn with_metric<T>(
    input: Rational128Matrix<'_>,
    operation: impl FnOnce(PreparedMetric<'_>) -> T,
) -> T {
    let size = congruence_workspace_size(input.rows()).unwrap();
    operation(
        prepare_metric(
            input,
            CongruenceOutput {
                permutation: &mut vec![0; size.permutation],
                lower: &mut vec![Q::ZERO; size.lower],
                pivots: &mut vec![PivotBlock::Zero; size.pivots],
            },
            RankWorkspace {
                integers: &mut vec![0; size.scratch.integers],
                indices: &mut vec![0; size.scratch.indices],
                rationals: &mut vec![Q::ZERO; size.scratch.rationals],
            },
        )
        .unwrap(),
    )
}

#[test]
fn corrected_nonzero_true_gradient() {
    let id = "REF-X07-NOMINAL-GRADIENT";
    let result = fixture(id);
    let h = [Q::ONE];
    let nominal = EnergyProblem {
        matrix: matrix(1, &h),
        forcing: &[Q::ZERO],
        scalar: integer(2),
    };
    let actual = EnergyProblem {
        forcing: &[Q::ONE],
        ..nominal
    };
    let coefficients = [Q::ZERO];
    let bounds = NominalResidualBounds {
        data: DataErrorBounds {
            scalar: Q::ZERO,
            forcing: Q::ONE,
            operator: Q::ZERO,
        },
        coefficient_norm: Q::ZERO,
        nominal_gradient_norm: Q::ZERO,
    };
    let true_lower = coercive(actual.matrix, Q::ONE).unwrap();
    let expected = EnergyBounds {
        lower: result[0],
        upper: result[1],
    };
    assert_eq!(
        true_optimum_gap_upper(actual, true_lower, &coefficients),
        Ok(Q::ONE)
    );
    assert_eq!(
        true_optimum_interval(actual, true_lower, &coefficients),
        Ok(expected)
    );
    assert_eq!(
        conditional_optimum_interval(nominal, &coefficients, bounds, Q::ONE),
        Ok(expected)
    );
    assert_eq!(
        checked_perturbed_optimum_interval(actual, nominal, true_lower, &coefficients, bounds),
        Ok(expected)
    );
    assert_eq!(conditional_true_lower(true_lower, Q::ZERO), Ok(Q::ONE));
    assert_eq!(
        conditional_true_lower(true_lower, Q::ONE),
        Err(ResidualBoundError::NotCoercive)
    );
    assert_eq!(
        checked_perturbed_optimum_interval(
            actual,
            nominal,
            true_lower,
            &coefficients,
            NominalResidualBounds {
                data: DataErrorBounds {
                    forcing: Q::ZERO,
                    ..bounds.data
                },
                ..bounds
            }
        ),
        Err(ResidualBoundError::InsufficientAllowance)
    );
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn full_operator_allowance_and_true_energy() {
    let id = "REF-X07-TRUE-PERTURBATION";
    let result = fixture(id);
    let hat = [2, 0, 0, 3].map(integer);
    let truth = [2, 1, 1, 3].map(integer);
    let nominal = EnergyProblem {
        matrix: matrix(2, &hat),
        forcing: &[Q::ONE, Q::ONE],
        scalar: integer(4),
    };
    let actual = EnergyProblem {
        matrix: matrix(2, &truth),
        forcing: &[Q::ONE, integer(2)],
        scalar: integer(3),
    };
    let data = DataErrorBounds {
        scalar: Q::ONE,
        forcing: Q::ONE,
        operator: integer(2),
    };
    let c = [Q::ONE, Q::ZERO];
    let bounds = NominalResidualBounds {
        data,
        coefficient_norm: Q::ONE,
        nominal_gradient_norm: integer(2),
    };
    let coercivity = coercive(actual.matrix, Q::ONE).unwrap();
    assert_eq!(exact_energy(actual, &c), Ok(result[2]));
    let actual_interval = true_optimum_interval(actual, coercivity, &c).unwrap();
    assert_eq!(
        actual_interval,
        EnergyBounds {
            lower: result[1],
            upper: result[2]
        }
    );
    assert!((actual_interval.lower..=actual_interval.upper).contains(&result[0]));
    assert!(check_data_error_bounds(actual, nominal, data).unwrap());
    assert!(!check_data_error_bounds(
        actual,
        nominal,
        DataErrorBounds {
            operator: Q::ONE,
            ..data
        }
    )
    .unwrap());
    assert_eq!(
        checked_perturbed_energy_interval(actual, nominal, &c, data, Q::ONE),
        Ok(EnergyBounds {
            lower: result[3],
            upper: result[4]
        })
    );
    assert_eq!(
        checked_perturbed_optimum_interval(actual, nominal, coercivity, &c, bounds),
        Ok(EnergyBounds {
            lower: result[5],
            upper: result[4]
        })
    );
    assert_eq!(
        conditional_energy_interval(nominal, &c, data, Q::ZERO),
        Err(ResidualBoundError::InsufficientAllowance)
    );
    assert_eq!(
        conditional_optimum_interval(
            nominal,
            &c,
            NominalResidualBounds {
                nominal_gradient_norm: Q::ONE,
                ..bounds
            },
            Q::ONE
        ),
        Err(ResidualBoundError::InsufficientAllowance)
    );
    let candidate_id = "REF-X07-CANDIDATE-INTERVAL";
    let candidate_expected = fixture(candidate_id);
    assert_eq!(exact_energy(actual, &c), Ok(candidate_expected[0]));
    assert_eq!(
        checked_perturbed_energy_interval(actual, nominal, &c, data, Q::ONE),
        Ok(EnergyBounds {
            lower: candidate_expected[1],
            upper: candidate_expected[2],
        })
    );
    println!("RUST_REFERENCE_CASE {candidate_id}: PASS");
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn shared_product_matches_separate_fractional_energy_and_gap() {
    let entries = [2, 1, 1, 3].map(integer);
    let problem = EnergyProblem {
        matrix: matrix(2, &entries).transpose(),
        forcing: &[rational("1/2"), rational("1/3")],
        scalar: integer(-3),
    };
    let proof = coercive(problem.matrix, Q::ONE).unwrap();
    let candidate = [rational("1/2"), rational("-1/3")];
    let upper = exact_energy(problem, &candidate).unwrap();
    let gap = true_optimum_gap_upper(problem, proof, &candidate).unwrap();
    assert_eq!((upper, gap), (rational("-25/9"), rational("13/18")));
    assert_eq!(
        true_optimum_interval(problem, proof, &candidate),
        Ok(EnergyBounds {
            lower: upper.checked_sub(gap).unwrap(),
            upper
        })
    );
    let bounds = NominalResidualBounds {
        data: DataErrorBounds {
            scalar: Q::ZERO,
            forcing: Q::ZERO,
            operator: Q::ZERO,
        },
        coefficient_norm: Q::ONE,
        nominal_gradient_norm: Q::ONE,
    };
    assert_eq!(
        conditional_optimum_interval(problem, &candidate, bounds, Q::ONE),
        Ok(EnergyBounds {
            lower: rational("-34/9"),
            upper
        })
    );
}

#[test]
fn optimum_intervals_keep_preflight_and_gradient_failure_precedence() {
    let original = matrix(1, &[Q::ONE]);
    let proof = coercive(original, Q::ONE).unwrap();
    let huge = integer(i128::MAX);
    let problem = EnergyProblem {
        matrix: original,
        forcing: &[huge],
        scalar: Q::ZERO,
    };
    let other = [integer(2)];
    let wrong = EnergyProblem {
        matrix: matrix(1, &other),
        ..problem
    };
    assert_eq!(
        true_optimum_interval(wrong, proof, &[]),
        Err(ResidualBoundError::Arithmetic(WideError::DimensionMismatch))
    );
    assert_eq!(
        true_optimum_interval(wrong, proof, &[huge]),
        Err(ResidualBoundError::MismatchedInput)
    );
    let bounds = NominalResidualBounds {
        data: DataErrorBounds {
            scalar: Q::ZERO,
            forcing: Q::ZERO,
            operator: Q::ZERO,
        },
        coefficient_norm: Q::ONE,
        nominal_gradient_norm: integer(-1),
    };
    // At zero the energy fits, so the negative bound precedes gradient
    // overflow. At one the energy itself fails before that validation.
    assert_eq!(
        conditional_optimum_interval(problem, &[Q::ZERO], bounds, Q::ONE),
        Err(ResidualBoundError::Arithmetic(WideError::InvalidDomain))
    );
    assert_eq!(
        conditional_optimum_interval(problem, &[Q::ONE], bounds, Q::ONE),
        Err(ResidualBoundError::Arithmetic(WideError::Overflow))
    );
    assert_eq!(
        true_optimum_interval(problem, proof, &[Q::ZERO]),
        Err(ResidualBoundError::Arithmetic(WideError::Overflow))
    );
}

#[test]
fn zero_dimensional_negative_lower_is_preserved() {
    let id = "REF-X07-ZERO-DIMENSION";
    let result = fixture(id);
    let original = matrix(0, &[]);
    let problem = EnergyProblem {
        matrix: original,
        forcing: &[],
        scalar: integer(-3),
    };
    assert_eq!(
        true_optimum_interval(problem, coercive(original, Q::ONE).unwrap(), &[]),
        Ok(EnergyBounds {
            lower: result[0],
            upper: result[1]
        })
    );
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn reject_wrong_and_noncoercive_matrix() {
    let h = [Q::ONE];
    let original = matrix(1, &h);
    let proof = coercive(original, Q::ONE).unwrap();
    assert!(matches!(
        coercive(original, integer(2)),
        Err(ResidualBoundError::NotCoercive)
    ));
    assert!(matches!(
        coercive(original, Q::ZERO),
        Err(ResidualBoundError::Arithmetic(WideError::InvalidDomain))
    ));
    let other = [integer(2)];
    let problem = EnergyProblem {
        matrix: matrix(1, &other),
        forcing: &[Q::ZERO],
        scalar: Q::ZERO,
    };
    assert_eq!(
        true_optimum_gap_upper(problem, proof, &[Q::ZERO]),
        Err(ResidualBoundError::MismatchedInput)
    );
    let nonsym = [1, 1, 0, 1].map(integer);
    assert!(matches!(
        coercive(matrix(2, &nonsym), Q::ONE),
        Err(ResidualBoundError::Arithmetic(WideError::InvalidDomain))
    ));
}

fn transport_sides<'a>(
    operator: Rational128Matrix<'a>,
    before: &'a [Q; 1],
) -> (TransportSide<'a>, TransportSide<'a>, TransportAllowances) {
    const TWO: Q = Q::from_i128(2);
    let left = TransportSide {
        operator,
        force: &[TWO],
        direct: Q::ONE,
        vector: before,
        shift: integer(-2),
    };
    let right = TransportSide {
        force: &[Q::ONE],
        direct: integer(3),
        vector: &[TWO],
        ..left
    };
    let allowances = TransportAllowances {
        base_force_norm: integer(2),
        force_difference: Q::ONE,
        direct_difference: integer(2),
        base_metric_norm: integer(3),
        metric_difference: Q::ONE,
    };
    (left, right, allowances)
}

#[test]
fn verified_three_channel_transport_with_negative_shift() {
    let id = "REF-X07-TRANSPORT-THREE";
    let result = fixture(id);
    let inverse = [Q::new(-1, 2).unwrap()];
    let norm = Q::new(1, 2).unwrap();
    let verified =
        verify_transport_inverse(matrix(1, &[integer(-2)]), matrix(1, &inverse), norm).unwrap();
    let before = [Q::new(3, 2).unwrap()];
    let (left, right, allowances) = transport_sides(verified.original(), &before);
    with_metric(matrix(1, &[integer(4)]), |metric| {
        let result_budget =
            verify_transport_budget(left, right, verified, metric, allowances, &mut [Q::ZERO])
                .unwrap();
        assert_eq!(
            result_budget,
            TransportBudget {
                forcing: result[0],
                direct: result[1],
                metric_shift: result[2],
                total: result[3]
            }
        );
        assert!(result[4] <= result_budget.total);
    });
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn reject_mismatched_inverse_shift_and_omitted_channels() {
    let inverse = [Q::new(-1, 2).unwrap()];
    let norm = Q::new(1, 2).unwrap();
    let verified = verify_transport_operator(matrix(1, &inverse), norm).unwrap();
    assert!(matches!(
        verify_transport_operator(matrix(1, &inverse), Q::ZERO),
        Err(ResidualBoundError::InsufficientAllowance)
    ));
    assert!(matches!(
        verify_transport_inverse(matrix(1, &[integer(-4)]), matrix(1, &inverse), norm),
        Err(ResidualBoundError::MismatchedInput)
    ));
    let before = [Q::new(3, 2).unwrap()];
    let (left, right, allowances) = transport_sides(verified.original(), &before);
    let other = [norm];
    with_metric(matrix(1, &[integer(4)]), |metric| {
        for changed in [
            TransportSide {
                operator: matrix(1, &other),
                ..right
            },
            TransportSide {
                shift: integer(2),
                ..right
            },
        ] {
            assert_eq!(
                verify_transport_budget(
                    left,
                    changed,
                    verified,
                    metric,
                    allowances,
                    &mut [Q::ZERO]
                ),
                Err(ResidualBoundError::MismatchedInput)
            );
        }
        for incomplete in [
            TransportAllowances {
                force_difference: Q::ZERO,
                ..allowances
            },
            TransportAllowances {
                direct_difference: Q::ZERO,
                ..allowances
            },
            TransportAllowances {
                metric_difference: norm,
                ..allowances
            },
        ] {
            assert_eq!(
                verify_transport_budget(left, right, verified, metric, incomplete, &mut [Q::ZERO]),
                Err(ResidualBoundError::InsufficientAllowance)
            );
        }
        assert_eq!(
            verify_transport_budget(
                left,
                right,
                verified,
                metric,
                TransportAllowances {
                    base_force_norm: integer(-1),
                    ..allowances
                },
                &mut [Q::ZERO]
            ),
            Err(ResidualBoundError::Arithmetic(WideError::InvalidDomain))
        );
    });
}
