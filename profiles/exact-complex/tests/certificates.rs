use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{CongruenceCertificate, PivotBlock},
    residual_bounds::DataErrorBounds,
    signed_spectral::SpectralAtom,
};
use riemann_encabulator_exact_complex::{
    certificates::{
        check_data_error_bounds, check_eigenbasis, check_ground_level, check_least_squares,
        check_metric_least_squares, disk_support_bound, exact_energy, negative_gram_witness_into,
        signed_gram_energy, DiskSupport, Eigenbasis, EnergyProblem, LeastSquaresClaim,
        PositiveMetric,
    },
    inertia::Inertia,
    linear::{solve_into, ComplexLinearError},
    matrix::ComplexMatrix,
    signed_pick::{
        check_signed_pick_gram, check_signed_pick_inertia, signed_pick_gram_into,
        PickInertiaCertificate, RealPoleTable,
    },
    GaussianRational as G, HermitianMatrix, Rational128 as Q, WideError,
};

fn q(value: i128) -> Q {
    Q::from_i128(value)
}

fn z(a: i128, b: i128) -> G {
    G::new(q(a), q(b))
}

#[test]
fn signed_gram_witness_replays_a_complex_exact_negative_energy() {
    let x = [G::ONE, G::I];
    let y = [G::I, G::ONE];
    let mut witness = [G::ONE; 2];
    let energy = negative_gram_witness_into(&x, &y, q(2), &mut witness).unwrap();
    assert_eq!(energy, Some(q(-32)));
    assert_eq!(witness, [z(0, 2), z(2, 0)]);
    assert_eq!(signed_gram_energy(&x, &y, q(2), &witness), Ok(q(-32)));
    assert_eq!(
        negative_gram_witness_into(&x, &x, q(2), &mut witness),
        Ok(None)
    );
    assert_eq!(witness, [z(0, 2), z(2, 0)]);
    assert_eq!(signed_gram_energy(&x, &y, q(2), &x), Ok(q(8)));
}

#[test]
fn metric_fit_uses_the_actual_metric_and_original_complex_residual() {
    let h = [z(2, 0), G::ZERO, G::ZERO, z(3, 0)];
    let form = HermitianMatrix::new(2, &h).unwrap();
    let mut real = [Q::ZERO; 16];
    let real_form = form.realification_into(&mut real).unwrap();
    let mut lower = [Q::ZERO; 16];
    for i in 0..4 {
        lower[5 * i] = Q::ONE;
    }
    let certificate = CongruenceCertificate {
        permutation: &[0, 1, 2, 3],
        lower: &lower,
        pivots: &[
            PivotBlock::Scalar(q(2)),
            PivotBlock::Scalar(q(3)),
            PivotBlock::Scalar(q(2)),
            PivotBlock::Scalar(q(3)),
        ],
    };
    let mut rationals = [Q::ZERO; 16];
    let mut integers = [0; 16];
    let mut indices = [0; 8];
    let metric = PositiveMetric::from_congruence(
        form,
        real_form,
        certificate,
        RankWorkspace {
            rationals: &mut rationals,
            integers: &mut integers,
            indices: &mut indices,
        },
    )
    .unwrap()
    .unwrap();

    let matrix = ComplexMatrix::new(2, 1, &[G::ONE; 2]).unwrap();
    let target = [z(1, 4), z(1, -1)];
    let claim = LeastSquaresClaim {
        coefficients: &[z(1, 1)],
        residual: &[z(0, 3), z(0, -2)],
        residual_energy: q(30),
    };
    let mut scratch = [G::ONE; 2];
    assert!(check_metric_least_squares(matrix, &target, metric, claim, &mut scratch).unwrap());
    assert!(!check_least_squares(
        matrix,
        &target,
        LeastSquaresClaim {
            residual_energy: q(13),
            ..claim
        },
    )
    .unwrap());
    let mut short = [G::I];
    assert_eq!(
        check_metric_least_squares(matrix, &target, metric, claim, &mut short),
        Err(WideError::DimensionMismatch),
    );
    assert_eq!(short, [G::I]);
}

#[test]
fn energy_checks_the_full_hermitian_perturbation() {
    let diagonal = [z(2, 0), G::ZERO, G::ZERO, z(3, 0)];
    let perturbed = [z(2, 0), G::I, z(0, -1), z(3, 0)];
    let nominal = EnergyProblem {
        form: HermitianMatrix::new(2, &diagonal).unwrap(),
        forcing: &[G::I, G::ONE],
        scalar: Q::ONE,
    };
    let actual = EnergyProblem {
        form: HermitianMatrix::new(2, &perturbed).unwrap(),
        ..nominal
    };
    let bounds = DataErrorBounds {
        scalar: Q::ZERO,
        forcing: Q::ZERO,
        operator: Q::ONE,
    };
    assert_eq!(exact_energy(nominal, &[G::I, G::ONE]), Ok(q(2)));
    assert_eq!(exact_energy(actual, &[G::I, G::ONE]), Ok(q(4)));
    assert!(!check_data_error_bounds(actual, nominal, bounds).unwrap());
    assert!(check_data_error_bounds(
        actual,
        nominal,
        DataErrorBounds {
            operator: q(2),
            ..bounds
        }
    )
    .unwrap());
}

#[test]
fn ground_claim_requires_the_complete_complex_eigenbasis() {
    let entries = [z(2, 0), G::I, z(0, -1), z(2, 0)];
    let form = HermitianMatrix::new(2, &entries).unwrap();
    let basis_entries = [z(0, -1), G::I, G::ONE, G::ONE];
    let complete = Eigenbasis {
        vectors: ComplexMatrix::new(2, 2, &basis_entries).unwrap(),
        eigenvalues: &[q(1), q(3)],
    };
    let mut scratch = [G::ZERO; 2];
    assert!(check_eigenbasis(form, complete, &mut scratch).unwrap());
    assert!(check_ground_level(form, complete, Q::ONE, 1, &mut scratch).unwrap());
    assert!(!check_ground_level(form, complete, q(3), 1, &mut scratch).unwrap());
    assert!(!check_eigenbasis(
        form,
        Eigenbasis {
            eigenvalues: &[q(3), q(1)],
            ..complete
        },
        &mut scratch,
    )
    .unwrap());
    let partial = [z(0, -1), G::ONE];
    let incomplete = Eigenbasis {
        vectors: ComplexMatrix::new(2, 1, &partial).unwrap(),
        eigenvalues: &[Q::ONE],
    };
    assert!(!check_ground_level(form, incomplete, Q::ONE, 1, &mut scratch).unwrap());
}

#[test]
fn complex_disk_support_keeps_the_positive_part_guard() {
    assert_eq!(
        disk_support_bound(z(1, 1), G::ZERO, z(1, -1), q(2), q(2)),
        Ok(DiskSupport {
            gap_squared: q(4),
            support_squared: q(4),
        })
    );
    assert_eq!(
        disk_support_bound(G::ZERO, G::ZERO, G::ONE, Q::ONE, q(-2)),
        Ok(DiskSupport {
            gap_squared: Q::ZERO,
            support_squared: Q::ONE,
        })
    );
    assert_eq!(
        disk_support_bound(z(1, 1), G::ZERO, z(1, -1), Q::ONE, q(2)),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn signed_pick_conjugate_sample_uses_the_exact_derivative_branch() {
    let atoms = [SpectralAtom {
        pole: Q::ZERO,
        residue: q(2),
    }];
    let table = RealPoleTable::new(&atoms).unwrap();
    let samples = [G::I, z(0, -1)];
    let mut values = [G::ZERO; 4];
    let mut scratch = [G::ZERO; 2];
    let gram = signed_pick_gram_into(&table, &samples, &mut values, &mut scratch).unwrap();
    assert!(check_signed_pick_gram(&table, &samples, gram).unwrap());
    assert_eq!(gram.as_matrix().get(0, 1), Some(z(-2, 0)));
    let fake_data = [z(2, 0), z(2, 0), z(2, 0), z(2, 0)];
    let fake = HermitianMatrix::new(2, &fake_data).unwrap();
    assert!(!check_signed_pick_gram(&table, &samples, fake).unwrap());

    let mut real = [Q::ZERO; 16];
    let realification = gram.realification_into(&mut real).unwrap();
    let lower = [1, 0, 0, 0, 0, 1, 0, 0, -1, 0, 1, 0, 0, -1, 0, 1].map(q);
    let congruence = CongruenceCertificate {
        permutation: &[0, 2, 1, 3],
        lower: &lower,
        pivots: &[
            PivotBlock::Scalar(q(2)),
            PivotBlock::Scalar(q(2)),
            PivotBlock::Zero,
            PivotBlock::Zero,
        ],
    };
    let mut rationals = [Q::ZERO; 16];
    let mut integers = [0; 16];
    let mut indices = [0; 8];
    let inertia = check_signed_pick_inertia(
        &table,
        &samples,
        PickInertiaCertificate {
            gram,
            realification,
            congruence,
        },
        RankWorkspace {
            rationals: &mut rationals,
            integers: &mut integers,
            indices: &mut indices,
        },
    )
    .unwrap();
    assert_eq!(
        inertia,
        Some(Inertia {
            positive: 1,
            negative: 0,
            zero: 1
        })
    );

    let mut untouched = [G::I; 4];
    assert!(matches!(
        signed_pick_gram_into(&table, &samples, &mut untouched, &mut scratch[..1]),
        Err(WideError::DimensionMismatch)
    ));
    assert!(matches!(
        signed_pick_gram_into(&table, &[G::ZERO, G::I], &mut untouched, &mut scratch),
        Err(WideError::DivisionByZero)
    ));
    assert_eq!(untouched, [G::I; 4]);
}

#[test]
fn solve_preflight_preserves_outputs_at_insufficient_capacity() {
    let matrix = ComplexMatrix::new(1, 1, &[G::I]).unwrap();
    let mut solution = [G::I];
    let mut witness = [G::ONE];
    let result = solve_into(
        matrix,
        &[G::I],
        &mut solution,
        &mut witness,
        RankWorkspace {
            integers: &mut [],
            indices: &mut [],
            rationals: &mut [],
        },
    );
    assert_eq!(
        result,
        Err(ComplexLinearError::Arithmetic(WideError::DimensionMismatch))
    );
    assert_eq!(solution, [G::I]);
    assert_eq!(witness, [G::ONE]);
}
