use riemann_encabulator::{
    elimination::RankWorkspace,
    ground::{
        check_first_birth, check_ground, check_kernel_step, check_negative_complement,
        check_negative_two_plane, metric_normalized_shell_scalar, ComplementLine, GroundClaim,
        KernelStep,
    },
    inertia::{CongruenceCertificate, CongruenceOutput, InertiaError, PivotBlock},
    metric::{prepare_metric, MetricError},
    spectral_bounds::{
        bracket_eigenvalue, bracket_eigenvalues_into, check_shifted_inertia, shifted_inertia,
        spectral_workspace_size, EigenvaluePosition, EigenvalueTie, SpectralBoundError,
        SpectralPencil, SpectralWorkspace,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

const fn q(value: i128) -> Q {
    Q::from_i128(value)
}

fn matrix(rows: usize, cols: usize, entries: &[Q]) -> Matrix<'_> {
    Matrix::new(rows, cols, entries).unwrap()
}

fn square(order: usize, entries: &[Q]) -> Matrix<'_> {
    matrix(order, order, entries)
}

fn reference(identity: &str, observed: &[Q]) {
    let rows = include_str!("fixtures/x10_production.tsv");
    let expected: Vec<_> = rows
        .lines()
        .find_map(|row| row.split_once('\t').filter(|(id, _)| *id == identity))
        .unwrap()
        .1
        .split(',')
        .map(|value| {
            let (n, d) = value.split_once('/').unwrap_or((value, "1"));
            Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
        })
        .collect();
    assert_eq!(observed, expected);
    println!("RUST_REFERENCE_CASE {identity}: PASS");
}

struct Scratch {
    shifted: Vec<Q>,
    lower: Vec<Q>,
    permutation: Vec<usize>,
    pivots: Vec<PivotBlock>,
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Q>,
}

impl Scratch {
    fn new(order: usize) -> Self {
        let size = spectral_workspace_size(order).unwrap();
        let factor = size.congruence;
        Self {
            shifted: vec![Q::ZERO; size.shifted],
            lower: vec![Q::ZERO; factor.lower],
            permutation: vec![0; factor.permutation],
            pivots: vec![PivotBlock::Zero; factor.pivots],
            integers: vec![0; factor.scratch.integers],
            indices: vec![0; factor.scratch.indices],
            rationals: vec![Q::ZERO; factor.scratch.rationals],
        }
    }

    fn work(&mut self) -> SpectralWorkspace<'_> {
        SpectralWorkspace {
            shifted: &mut self.shifted,
            factors: CongruenceOutput {
                permutation: &mut self.permutation,
                lower: &mut self.lower,
                pivots: &mut self.pivots,
            },
            rank: RankWorkspace {
                integers: &mut self.integers,
                indices: &mut self.indices,
                rationals: &mut self.rationals,
            },
        }
    }
}

fn with_pencil<T>(
    order: usize,
    form: &[Q],
    metric: &[Q],
    action: impl FnOnce(SpectralPencil<'_>) -> T,
) -> T {
    let mut storage = Scratch::new(order);
    let work = storage.work();
    let metric = prepare_metric(square(order, metric), work.factors, work.rank).unwrap();
    action(SpectralPencil::new(square(order, form), metric).unwrap())
}

#[test]
fn ground_requires_actual_positivity_eigenvector_and_complete_tied_kernel() {
    let form = [-4, -2, 0, -2, -6, 0, 0, 0, 3].map(q);
    let gram = [2, 1, 0, 1, 3, 0, 0, 0, 1].map(q);
    with_pencil(3, &form, &gram, |pencil| {
        let mut scratch = Scratch::new(3);
        let vector = [1, -1, 0].map(q);
        let basis = [1, 1, 0, 2, 0, 0].map(q);
        let claim = GroundClaim {
            level: q(-2),
            vector: &vector,
            kernel: matrix(3, 2, &basis),
        };
        let certified = check_ground(pencil, claim, &mut scratch.work())
            .unwrap()
            .unwrap();
        assert_eq!(certified.evidence().level, q(-2));
        assert_eq!(certified.multiplicity(), 2);
        let tied = bracket_eigenvalue(pencil, 2, q(-4), q(0), 5, &mut scratch.work()).unwrap();
        assert_eq!((tied.lower, tied.upper, tied.iterations), (q(-2), q(-2), 1));
        assert_eq!(tied.tie, Some(EigenvalueTie { first: 1, last: 2 }));

        for (lower, upper) in [(-8, 8), (-2, 3), (-3, 4)] {
            let ranks = [1, 1, 2, 3];
            for budget in [0, 1, 5, 8] {
                let expected = ranks.map(|index| {
                    bracket_eigenvalue(
                        pencil,
                        index,
                        q(lower),
                        q(upper),
                        budget,
                        &mut scratch.work(),
                    )
                    .unwrap()
                });
                let mut actual = [tied; 4];
                bracket_eigenvalues_into(
                    pencil,
                    &ranks,
                    q(lower),
                    q(upper),
                    budget,
                    &mut actual,
                    &mut scratch.work(),
                )
                .unwrap();
                assert_eq!(actual, expected);
            }
        }
        let mut at_endpoint = [tied; 2];
        bracket_eigenvalues_into(
            pencil,
            &[1, 2],
            q(-2),
            q(-2),
            8,
            &mut at_endpoint,
            &mut scratch.work(),
        )
        .unwrap();
        assert_eq!(at_endpoint.map(|slot| slot.iterations), [0; 2]);
        assert_eq!(at_endpoint.map(|slot| slot.tie), [tied.tie; 2]);
        assert_eq!(
            bracket_eigenvalues_into(
                pencil,
                &[2, 1],
                q(-2),
                q(3),
                8,
                &mut at_endpoint,
                &mut scratch.work(),
            ),
            Err(SpectralBoundError::InvalidIndex)
        );

        let dependent = [1, 2, 0, 0, 0, 0].map(q);
        let outside = [1, 1, 0, 0, 0, 2].map(q);
        let incomplete = [1, 0, 0].map(q);
        let zero = [Q::ZERO; 3];
        let high = [q(0), q(0), q(1)];
        for invalid in [
            GroundClaim {
                kernel: matrix(3, 2, &dependent),
                ..claim
            },
            GroundClaim {
                kernel: matrix(3, 2, &outside),
                ..claim
            },
            GroundClaim {
                kernel: matrix(3, 1, &incomplete),
                ..claim
            },
            GroundClaim {
                vector: &zero,
                ..claim
            },
            GroundClaim {
                vector: &high,
                kernel: matrix(3, 1, &high),
                level: q(3),
            },
        ] {
            assert!(check_ground(pencil, invalid, &mut scratch.work())
                .unwrap()
                .is_none());
        }
        reference(
            "REF-X10-TIED-GROUND",
            &[
                certified.evidence().level,
                q(certified.multiplicity() as i128),
            ],
        );
    });
}

#[test]
fn bracket_irrational_levels_without_approximating_inertia() {
    let form = [1, 1, 1, -1].map(q);
    let gram = [1, 0, 0, 1].map(q);
    with_pencil(2, &form, &gram, |pencil| {
        let mut storage = Scratch::new(2);
        let mut work = storage.work();
        let bracket = bracket_eigenvalue(pencil, 2, q(1), q(2), 8, &mut work).unwrap();
        assert_eq!(bracket.iterations, 8);
        assert_eq!(bracket.tie, None);
        assert_eq!(bracket.upper.checked_sub(bracket.lower), Q::new(1, 256));
        assert!(bracket.lower.checked_mul(bracket.lower).unwrap() < q(2));
        assert!(bracket.upper.checked_mul(bracket.upper).unwrap() > q(2));
        let negative = bracket_eigenvalue(pencil, 1, q(-2), q(-1), 8, &mut work).unwrap();
        assert_eq!(negative.lower.checked_neg(), Ok(bracket.upper));
        assert_eq!(negative.upper.checked_neg(), Ok(bracket.lower));
        let initial = bracket_eigenvalue(pencil, 2, q(1), q(2), 0, &mut work).unwrap();
        assert_eq!(
            (initial.lower, initial.upper, initial.iterations),
            (q(1), q(2), 0)
        );
        for (lower, upper) in [(2, 3), (0, 1), (2, 1), (1, 1)] {
            assert_eq!(
                bracket_eigenvalue(pencil, 2, q(lower), q(upper), 3, &mut work),
                Err(SpectralBoundError::InvalidBracket)
            );
        }
        assert_eq!(
            bracket_eigenvalue(pencil, 0, q(-2), q(2), 3, &mut work),
            Err(SpectralBoundError::InvalidIndex)
        );
        reference(
            "REF-X10-IRRATIONAL-BRACKET",
            &[bracket.lower, bracket.upper, negative.lower, negative.upper],
        );
    });
}

#[test]
fn actual_shift_rejects_forged_inertia_and_handles_endpoint_ties() {
    let form = [2, 0, 0, 1].map(q);
    let gram = [1, 0, 0, 1].map(q);
    with_pencil(2, &form, &gram, |pencil| {
        let mut storage = Scratch::new(2);
        let mut work = storage.work();
        let good = CongruenceCertificate {
            permutation: &[0, 1],
            lower: &gram,
            pivots: &[PivotBlock::Scalar(Q::ONE), PivotBlock::Zero],
        };
        let checked = shifted_inertia(pencil, q(1), &mut work).unwrap();
        assert_eq!(
            checked.position(1),
            Ok(EigenvaluePosition::Equal(EigenvalueTie {
                first: 1,
                last: 1
            }))
        );
        assert_eq!(checked.position(2), Ok(EigenvaluePosition::Above));
        let equal_endpoint = bracket_eigenvalue(pencil, 2, q(0), q(2), 8, &mut work).unwrap();
        assert_eq!(
            (
                equal_endpoint.lower,
                equal_endpoint.upper,
                equal_endpoint.iterations
            ),
            (q(2), q(2), 0)
        );
        let work = storage.work();
        assert_eq!(
            check_shifted_inertia(pencil, q(1), good, work.shifted, work.rank),
            Ok(checked)
        );
        let forged = CongruenceCertificate {
            pivots: &[PivotBlock::Scalar(q(2)), PivotBlock::Zero],
            ..good
        };
        let work = storage.work();
        assert!(matches!(
            check_shifted_inertia(pencil, q(1), forged, work.shifted, work.rank),
            Err(SpectralBoundError::Inertia(InertiaError::Rejected(_)))
        ));
        let mut work = storage.work();
        work.shifted = &mut [];
        assert_eq!(
            shifted_inertia(pencil, q(0), &mut work),
            Err(SpectralBoundError::DimensionMismatch)
        );
    });

    with_pencil(0, &[], &[], |pencil| {
        let mut work = Scratch::new(0);
        assert_eq!(
            bracket_eigenvalue(pencil, 1, q(0), q(1), 1, &mut work.work()),
            Err(SpectralBoundError::InvalidIndex)
        );
    });
    let mut storage = Scratch::new(1);
    let work = storage.work();
    assert!(matches!(
        prepare_metric(square(1, &[q(0)]), work.factors, work.rank),
        Err(MetricError::NotPositiveDefinite)
    ));
}

#[test]
fn first_birth_distinguishes_eigenline_and_form_orthogonal_complements() {
    let form = [-10, 0, 0, 1].map(q);
    let gram = [1, 0, 0, 1].map(q);
    with_pencil(1, &[q(1)], &[q(1)], |old| {
        with_pencil(2, &form, &gram, |new| {
            let mut storage = Scratch::new(2);
            let mut work = storage.work();
            let vector = [q(1), q(2)];
            let embed = [q(0), q(1)];
            let birth = check_first_birth(old, new, matrix(2, 1, &embed), &vector, &mut work)
                .unwrap()
                .unwrap();
            assert_eq!(birth.witness_energy(), q(-6));
            assert_eq!(birth.negative_index(), 1);
            let euclidean = [q(-2), q(1)];
            assert_eq!(new.form().quadratic(&euclidean), Ok(q(-39)));
            let mislabeled = ComplementLine::MetricEigenline {
                vector: &vector,
                level: q(-10),
            };
            assert!(!check_negative_complement(
                new,
                mislabeled,
                matrix(2, 1, &euclidean),
                &mut work
            )
            .unwrap());
            let actual_form = [q(1), q(5)];
            assert!(check_negative_complement(
                new,
                ComplementLine::FormOrthogonal { vector: &vector },
                matrix(2, 1, &actual_form),
                &mut work,
            )
            .unwrap());
            let eigenvector = [q(1), q(0)];
            assert!(check_negative_complement(
                new,
                ComplementLine::MetricEigenline {
                    vector: &eigenvector,
                    level: q(-10)
                },
                matrix(2, 1, &embed),
                &mut work,
            )
            .unwrap());
            assert!(!check_negative_complement(
                new,
                ComplementLine::MetricEigenline {
                    vector: &eigenvector,
                    level: q(-10)
                },
                matrix(2, 0, &[]),
                &mut work,
            )
            .unwrap());
            assert!(
                check_first_birth(old, new, matrix(2, 1, &embed), &embed, &mut work)
                    .unwrap()
                    .is_none()
            );
            reference(
                "REF-X10-ONE-SHELL-BIRTH",
                &[birth.witness_energy(), q(birth.negative_index() as i128)],
            );
            reference(
                "REF-X10-FORM-COMPLEMENT",
                &[
                    new.form().quadratic(&euclidean).unwrap(),
                    new.form().quadratic(&actual_form).unwrap(),
                ],
            );
        });
    });
}

#[test]
fn nonorthonormal_metrics_require_actual_restriction_and_physical_orthogonality() {
    let form = [-2, -1, -1, 2].map(q);
    let gram = [2, 1, 1, 2].map(q);
    let e = [q(-1), q(2)];
    let v = [q(1), q(0)];
    with_pencil(1, &[q(10)], &[q(6)], |old| {
        with_pencil(2, &form, &gram, |new| {
            let mut storage = Scratch::new(2);
            let mut work = storage.work();
            assert!(check_first_birth(old, new, matrix(2, 1, &e), &v, &mut work)
                .unwrap()
                .is_some());
            let line = ComplementLine::MetricEigenline {
                vector: &v,
                level: q(-1),
            };
            assert!(check_negative_complement(new, line, matrix(2, 1, &e), &mut work).unwrap());
            assert!(
                !check_negative_complement(new, line, matrix(2, 1, &[q(0), q(1)]), &mut work)
                    .unwrap()
            );
            with_pencil(1, &[q(10)], &[q(5)], |wrong_metric| {
                assert!(
                    check_first_birth(wrong_metric, new, matrix(2, 1, &e), &v, &mut work)
                        .unwrap()
                        .is_none()
                );
            });
        });
    });
}

#[test]
fn later_negative_directions_cannot_inherit_the_first_birth_cap() {
    let old_form = [-10, 0, 0, 1].map(q);
    let old_gram = [1, 0, 0, 1].map(q);
    let form = [-10, 0, 0, 0, 1, 0, 0, 0, -7].map(q);
    let gram = [1, 0, 0, 0, 1, 0, 0, 0, 1].map(q);
    with_pencil(2, &old_form, &old_gram, |old| {
        with_pencil(3, &form, &gram, |new| {
            let mut storage = Scratch::new(3);
            let mut work = storage.work();
            let embedding = [1, 0, 0, 1, 0, 0].map(q);
            let v = [1, 0, 0].map(q);
            assert!(
                check_first_birth(old, new, matrix(3, 2, &embedding), &v, &mut work)
                    .unwrap()
                    .is_none()
            );
            let basis = [0, 0, 1, 0, 0, 1].map(q);
            assert!(!check_negative_complement(
                new,
                ComplementLine::MetricEigenline {
                    vector: &v,
                    level: q(-10)
                },
                matrix(3, 2, &basis),
                &mut work
            )
            .unwrap());
        });
    });
}

#[test]
fn nested_psd_steps_recheck_the_full_inherited_kernel() {
    let old_form = [0, 0, 0, 2].map(q);
    let old_gram = [1, 0, 0, 1].map(q);
    let good = [0, 0, 0, 0, 2, 1, 0, 1, 1].map(q);
    let bad = [0, 0, 1, 0, 2, 1, 1, 1, 1].map(q);
    let gram = [1, 0, 0, 0, 1, 0, 0, 0, 1].map(q);
    let embedding = [1, 0, 0, 1, 0, 0].map(q);
    with_pencil(2, &old_form, &old_gram, |old| {
        let mut storage = Scratch::new(3);
        for (form, expected) in [
            (
                good,
                Some(KernelStep {
                    inherited: 1,
                    successor_nullity: 1,
                }),
            ),
            (bad, None),
        ] {
            with_pencil(3, &form, &gram, |new| {
                let observed = check_kernel_step(
                    old,
                    new,
                    matrix(3, 2, &embedding),
                    matrix(2, 1, &[q(1), q(0)]),
                    &mut storage.work(),
                )
                .unwrap();
                assert_eq!(observed, expected);
                if let Some(step) = observed {
                    reference(
                        "REF-X10-KERNEL-RETENTION",
                        &[q(step.inherited as i128), q(step.successor_nullity as i128)],
                    );
                }
                assert_eq!(
                    check_kernel_step(
                        old,
                        new,
                        matrix(3, 2, &embedding),
                        matrix(2, 1, &[q(0), q(1)]),
                        &mut storage.work()
                    ),
                    Ok(None),
                );
            });
        }
    });
}

#[test]
fn joint_plane_margin_pays_for_all_actual_cross_pairings() {
    let form = [-2, 0, 0, 0, -3, 0, 0, 0, 1].map(q);
    let gram = [2, 0, 0, 0, 1, 0, 0, 0, 1].map(q);
    with_pencil(3, &form, &gram, |pencil| {
        let basis = [1, 1, 0, 1, 0, 0].map(q);
        let mut scratch = [Q::ZERO; 6];
        let plane = check_negative_two_plane(pencil, matrix(3, 2, &basis), q(1), &mut scratch)
            .unwrap()
            .unwrap();
        assert_eq!(
            (plane.margin, plane.metric_cross, plane.form_cross),
            (q(1), q(2), q(-2))
        );
        assert_eq!(
            check_negative_two_plane(pencil, matrix(3, 2, &basis), q(2), &mut scratch),
            Ok(None)
        );
        let dependent = [1, 1, 0, 0, 0, 0].map(q);
        assert_eq!(
            check_negative_two_plane(pencil, matrix(3, 2, &dependent), q(1), &mut scratch),
            Ok(None)
        );
        reference(
            "REF-X10-NEGATIVE-PLANE-MARGIN",
            &[plane.margin, plane.metric_cross, plane.form_cross],
        );
    });
    with_pencil(2, &[-1, 0, 0, 1].map(q), &[1, 0, 0, 1].map(q), |pencil| {
        let columns = [2, -2, 1, 1].map(q);
        assert!(pencil.form().quadratic(&[q(2), q(1)]).unwrap() < Q::ZERO);
        assert!(pencil.form().quadratic(&[q(-2), q(1)]).unwrap() < Q::ZERO);
        assert_eq!(
            check_negative_two_plane(
                pencil,
                matrix(2, 2, &columns),
                Q::new(1, 10).unwrap(),
                &mut [Q::ZERO; 4]
            ),
            Ok(None)
        );
    });
}

#[test]
fn normalized_shell_scalar_checks_nesting_and_the_gram_determinant_ratio() {
    let mut storage = Scratch::new(2);
    let mut work = storage.work();
    let embedding = [1, 0].map(q);
    with_pencil(1, &[q(8)], &[q(4)], |old| {
        with_pencil(2, &[8, 0, 0, -75].map(q), &[4, 0, 0, 25].map(q), |new| {
            let shell =
                metric_normalized_shell_scalar(old, new, matrix(2, 1, &embedding), &mut work)
                    .unwrap()
                    .unwrap();
            reference("REF-X10-NORMALIZED-SHELL", &[shell]);
            assert_eq!(
                metric_normalized_shell_scalar(old, new, matrix(2, 1, &[q(0), q(1)]), &mut work),
                Ok(None)
            );
        });
    });
    with_pencil(1, &[q(0)], &[q(1)], |old| {
        with_pencil(2, &[0, 1, 1, 0].map(q), &[1, 0, 0, 1].map(q), |new| {
            assert_eq!(
                metric_normalized_shell_scalar(old, new, matrix(2, 1, &embedding), &mut work),
                Err(SpectralBoundError::SingularPredecessor)
            );
        });
    });
}

#[test]
fn shifts_report_checked_capacity_failures_and_accept_order_zero_predecessor() {
    with_pencil(1, &[q(i128::MIN)], &[q(1)], |pencil| {
        let mut scratch = Scratch::new(1);
        assert_eq!(
            shifted_inertia(pencil, q(1), &mut scratch.work()),
            Err(SpectralBoundError::Arithmetic(WideError::Overflow))
        );
    });
    with_pencil(0, &[], &[], |old| {
        with_pencil(1, &[q(-2)], &[q(3)], |new| {
            let mut scratch = Scratch::new(1);
            let v = [q(1)];
            assert!(
                check_first_birth(old, new, matrix(1, 0, &[]), &v, &mut scratch.work())
                    .unwrap()
                    .is_some()
            );
            assert_eq!(
                metric_normalized_shell_scalar(old, new, matrix(1, 0, &[]), &mut scratch.work()),
                Ok(Some(Q::new(-2, 3).unwrap()))
            );
        });
    });
}

#[test]
fn shifted_counts_match_an_independent_nonunitary_pencil_family() {
    let r = [[2, 1, -1], [0, 3, 1], [0, 0, 1]];
    let transformed = |levels: [i128; 3]| {
        std::array::from_fn::<_, 9, _>(|position| {
            let (i, j) = (position / 3, position % 3);
            q((0..3).map(|k| r[k][i] * levels[k] * r[k][j]).sum())
        })
    };
    let metric = transformed([1, 1, 1]);
    let possible = [-2, -1, 0, 3];
    let mut covered = 0;
    let mut positive_total = 0;
    for mut ordinal in 0..64 {
        let known: [i128; 3] = std::array::from_fn(|_| {
            let level = possible[ordinal % 4];
            ordinal /= 4;
            level
        });
        let form = transformed(known);
        with_pencil(3, &form, &metric, |pencil| {
            let mut work = Scratch::new(3);
            for numerator in [-5, -4, -2, 0, 2, 6, 9] {
                let threshold = Q::new(numerator, 2).unwrap();
                let counts = shifted_inertia(pencil, threshold, &mut work.work())
                    .unwrap()
                    .inertia();
                assert_eq!(
                    counts.positive,
                    known.iter().filter(|&&level| 2 * level > numerator).count()
                );
                assert_eq!(
                    counts.negative,
                    known.iter().filter(|&&level| 2 * level < numerator).count()
                );
                assert_eq!(
                    counts.zero,
                    known
                        .iter()
                        .filter(|&&level| 2 * level == numerator)
                        .count()
                );
                covered += 1;
                positive_total += counts.positive;
            }
        });
    }
    reference(
        "REF-X10-NONUNITARY-INERTIA",
        &[q(covered), q(positive_total as i128)],
    );
}
