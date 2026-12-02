use riemann_encabulator::{
    elimination::RankWorkspace,
    ground::{check_ground, GroundClaim},
    inertia::{CongruenceOutput, PivotBlock},
    metric::prepare_metric,
    spectral_bounds::{SpectralBoundError, SpectralPencil, SpectralWorkspace},
    spectral_source::{
        centered_parity_gap_source, one_negative_level, parity_gap_source, shifted_gram_radius,
        CenteredParityMaps, ParityGap, ParityTransport, ShiftedGramClaim, ShiftedGramRadius,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

const fn q(value: i128) -> Q {
    Q::from_i128(value)
}

fn matrix(rows: usize, cols: usize, entries: &[Q]) -> Matrix<'_> {
    Matrix::new(rows, cols, entries).unwrap()
}

fn exact_case(id: &str, observed: &[Q]) {
    let (_, values) = include_str!("fixtures/s06.tsv")
        .lines()
        .filter_map(|line| line.split_once('|'))
        .find(|(case, _)| *case == id)
        .unwrap();
    let expected: Vec<_> = values.split('|').collect();
    assert_eq!(observed.len(), expected.len());
    for (value, wanted) in observed.iter().zip(expected) {
        assert_eq!(value.to_string(), wanted, "{id}");
    }
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

fn parity_values(result: ParityGap) -> [Q; 6] {
    [
        result.gap,
        result.transported_squared,
        result.source,
        result.fourth_moment,
        result.lower_bound,
        result.source_pairing,
    ]
}

fn radius_values(result: ShiftedGramRadius) -> [Q; 7] {
    [
        result.response_pairing,
        result.response_metric_squared,
        result.predecessor_energy,
        result.shell_energy,
        result.coupling,
        result.sharp_squared,
        result.loose_squared,
    ]
}

struct Scratch {
    shifted: [Q; 9],
    lower: [Q; 9],
    permutation: [usize; 3],
    pivots: [PivotBlock; 3],
    integers: [i128; 12],
    indices: [usize; 6],
    rationals: [Q; 9],
}

impl Scratch {
    fn new() -> Self {
        Self {
            shifted: [Q::ZERO; 9],
            lower: [Q::ZERO; 9],
            permutation: [0; 3],
            pivots: [PivotBlock::Zero; 3],
            integers: [0; 12],
            indices: [0; 6],
            rationals: [Q::ZERO; 9],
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
    let mut scratch = Scratch::new();
    let work = scratch.work();
    let metric = prepare_metric(matrix(order, order, metric), work.factors, work.rank).unwrap();
    action(SpectralPencil::new(matrix(order, order, form), metric).unwrap())
}

#[test]
fn repeated_negative_level_uses_the_actual_metric_source_relation() {
    let form = [-4, 0, 0, 0, -6, 0, 0, 0, 2].map(q);
    let gram = [2, 0, 0, 0, 3, 0, 0, 0, 1].map(q);
    let mut scratch = Scratch::new();
    with_pencil(3, &form, &gram, |pencil| {
        let basis = [1, 0, 0, 1, 0, 0].map(q);
        let vector = [1, 0, 0].map(q);
        let claim = GroundClaim {
            level: q(-2),
            vector: &vector,
            kernel: matrix(3, 2, &basis),
        };
        let ground = check_ground(pencil, claim, &mut scratch.work())
            .unwrap()
            .unwrap();
        let input = [1, 2, 1].map(q);
        let source = [1, 2, 5].map(q);
        let checked = one_negative_level(ground, q(-3), &input, &source, &mut scratch.work())
            .unwrap()
            .unwrap();
        exact_case(
            "REF-S06-NEGATIVE-REPEATED",
            &[
                checked.level,
                q(i128::try_from(checked.multiplicity).unwrap()),
                checked.source_pairing,
                checked.lower_bound,
                checked.source_energy,
            ],
        );
        let at_level = one_negative_level(
            ground,
            q(-2),
            &input,
            &[0, 0, 4].map(q),
            &mut scratch.work(),
        )
        .unwrap()
        .unwrap();
        exact_case(
            "REF-S06-NEGATIVE-AT-LEVEL",
            &[
                at_level.level,
                q(i128::try_from(at_level.multiplicity).unwrap()),
                at_level.source_pairing,
                at_level.lower_bound,
                at_level.source_energy,
            ],
        );
        assert_eq!(
            one_negative_level(ground, q(-1), &input, &source, &mut scratch.work()),
            Ok(None)
        );
        assert_eq!(
            one_negative_level(ground, q(-3), &input[1..], &source, &mut scratch.work()),
            Err(SpectralBoundError::DimensionMismatch)
        );
        // This is the dual source Gg rather than g itself.
        assert_eq!(
            one_negative_level(
                ground,
                q(-3),
                &input,
                &[2, 6, 5].map(q),
                &mut scratch.work()
            ),
            Ok(None)
        );
    });
}

#[test]
fn a_true_ground_with_a_second_negative_level_fails_the_whole_premise() {
    let form = [-3, 0, 0, 0, -2, 0, 0, 0, 1].map(q);
    let gram = [1, 0, 0, 0, 1, 0, 0, 0, 1].map(q);
    with_pencil(3, &form, &gram, |pencil| {
        let vector = [1, 0, 0].map(q);
        let mut scratch = Scratch::new();
        let ground = check_ground(
            pencil,
            GroundClaim {
                level: q(-3),
                vector: &vector,
                kernel: matrix(3, 1, &vector),
            },
            &mut scratch.work(),
        )
        .unwrap()
        .unwrap();
        // At the second negative level, alpha = nu gives a zero left side
        // and a strictly negative source energy.
        let second = [0, 1, 0].map(q);
        assert_eq!(pencil.form().quadratic(&second), Ok(q(-2)));
        assert_eq!(
            one_negative_level(ground, q(-3), &second, &second, &mut scratch.work()),
            Ok(None)
        );
        assert_eq!(
            one_negative_level(
                ground,
                q(-3),
                &[Q::ZERO; 3],
                &[Q::ZERO; 3],
                &mut scratch.work()
            ),
            Ok(None)
        );
    });
}

#[test]
fn parity_gap_checks_the_whole_floor_and_the_full_oriented_transport() {
    let form = [-2, 0, 0, 3].map(q);
    let gram = [1, 0, 0, 1].map(q);
    let other_form = [2, 0, 0, 12].map(q);
    let other_gram = [2, 0, 0, 3].map(q);
    with_pencil(2, &form, &gram, |selected| {
        with_pencil(2, &other_form, &other_gram, |opposite| {
            let mut scratch = Scratch::new();
            let vector = [1, 0].map(q);
            let ground = check_ground(
                selected,
                GroundClaim {
                    level: q(-2),
                    vector: &vector,
                    kernel: matrix(2, 1, &vector),
                },
                &mut scratch.work(),
            )
            .unwrap()
            .unwrap();
            let map = [1, 0, 0, 0].map(q);
            let source = [3, 0].map(q);
            let moments = [2, 0].map(q);
            let transport = ParityTransport {
                map: matrix(2, 2, &map),
                selected_operator: matrix(2, 2, &form),
                generator: &vector,
                source: &source,
                fourth_moment: &moments,
            };
            let checked = parity_gap_source(ground, opposite, q(1), transport, &mut scratch.work())
                .unwrap()
                .unwrap();
            exact_case("REF-S06-PARITY-EXACT-FLOOR", &parity_values(checked));
            let weaker =
                parity_gap_source(ground, opposite, Q::ZERO, transport, &mut scratch.work())
                    .unwrap()
                    .unwrap();
            exact_case("REF-S06-PARITY-LOWER-FLOOR", &parity_values(weaker));
            for floor in [q(2), q(-2), q(-3)] {
                assert_eq!(
                    parity_gap_source(ground, opposite, floor, transport, &mut scratch.work()),
                    Ok(None)
                );
            }
            let wrong_operator = [-2, 0, 0, 7].map(q);
            let wrong_source = [3, 7].map(q);
            let wrong_moment = [2, 7].map(q);
            let wrong_sign = [-3, 0].map(q);
            let zero_map = [Q::ZERO; 4];
            let zero = [Q::ZERO; 2];
            for wrong in [
                ParityTransport {
                    selected_operator: matrix(2, 2, &wrong_operator),
                    ..transport
                },
                ParityTransport {
                    source: &wrong_source,
                    ..transport
                },
                ParityTransport {
                    source: &wrong_sign,
                    ..transport
                },
                ParityTransport {
                    fourth_moment: &wrong_moment,
                    ..transport
                },
                ParityTransport {
                    map: matrix(2, 2, &zero_map),
                    source: &zero,
                    fourth_moment: &zero,
                    ..transport
                },
            ] {
                assert_eq!(
                    parity_gap_source(ground, opposite, q(1), wrong, &mut scratch.work()),
                    Ok(None)
                );
            }
        });
    });
}

#[test]
fn centered_bounds_check_complete_physical_frames_and_fourth_moment() {
    with_pencil(1, &[q(-140)], &[q(70)], |selected| {
        with_pencil(1, &[q(40)], &[q(40)], |opposite| {
            let mut scratch = Scratch::new();
            let mut centered = [Q::ZERO; 5];
            let one = [Q::ONE];
            let ground = check_ground(
                selected,
                GroundClaim {
                    level: q(-2),
                    vector: &one,
                    kernel: matrix(1, 1, &one),
                },
                &mut scratch.work(),
            )
            .unwrap()
            .unwrap();
            let action = [q(-2)];
            let generator = [Q::new(3, 5).unwrap()];
            let source = [q(5)];
            let moment = [q(24)];
            let transport = ParityTransport {
                map: matrix(1, 1, &one),
                selected_operator: matrix(1, 1, &action),
                generator: &generator,
                source: &source,
                fourth_moment: &moment,
            };
            let even = [1, -4, 6, -4, 1].map(q);
            let odd = [-2, 4, 0, -4, 2].map(q);
            let maps = CenteredParityMaps {
                even: matrix(5, 1, &even),
                odd: matrix(5, 1, &odd),
            };
            let checked = centered_parity_gap_source(
                ground,
                opposite,
                q(1),
                transport,
                maps,
                &mut centered,
                &mut scratch.work(),
            )
            .unwrap()
            .unwrap();
            let mut observed = parity_values(checked.parity).to_vec();
            observed.extend([
                checked.norm_squared,
                checked.bound_squared,
                checked.source_squared,
            ]);
            exact_case("REF-S06-CENTERED-STRICT", &observed);
            assert_eq!(centered, even);
            let nonstrict = centered_parity_gap_source(
                ground,
                opposite,
                q(-2),
                transport,
                maps,
                &mut centered,
                &mut scratch.work(),
            )
            .unwrap()
            .unwrap();
            let mut observed = parity_values(nonstrict.parity).to_vec();
            observed.extend([
                nonstrict.norm_squared,
                nonstrict.bound_squared,
                nonstrict.source_squared,
            ]);
            exact_case("REF-S06-CENTERED-AT-LEVEL", &observed);
            assert_eq!(
                centered_parity_gap_source(
                    ground,
                    opposite,
                    q(1),
                    transport,
                    maps,
                    &mut centered[..4],
                    &mut scratch.work(),
                ),
                Err(SpectralBoundError::DimensionMismatch)
            );
            let reversed = [2, -4, 0, 4, -2].map(q);
            let invalid = CenteredParityMaps {
                odd: matrix(5, 1, &reversed),
                ..maps
            };
            assert_eq!(
                centered_parity_gap_source(
                    ground,
                    opposite,
                    q(1),
                    transport,
                    invalid,
                    &mut centered,
                    &mut scratch.work(),
                ),
                Ok(None)
            );
            let zero_sum_but_wrong_moment = [-1, 4, -6, 4, -1].map(q);
            let invalid = CenteredParityMaps {
                even: matrix(5, 1, &zero_sum_but_wrong_moment),
                ..maps
            };
            assert_eq!(
                centered_parity_gap_source(
                    ground,
                    opposite,
                    q(1),
                    transport,
                    invalid,
                    &mut centered,
                    &mut scratch.work(),
                ),
                Ok(None)
            );
        });
    });
}

#[test]
fn sharp_gram_radius_keeps_the_shift_and_rejects_the_loose_countermodel() {
    with_pencil(1, &[q(2)], &[q(1)], |predecessor| {
        let mut scratch = Scratch::new();
        let entries = [2, 2, 2, 2].map(q);
        let force = [q(3)];
        let response = [Q::ONE];
        let claim = ShiftedGramClaim {
            predecessor,
            shift: q(-1),
            force: &force,
            response: &response,
            full: matrix(2, 2, &entries),
            center: q(3),
            point: q(1),
            claimed_squared_radius: Some(q(4)),
        };
        let result = shifted_gram_radius(claim, &mut scratch.work())
            .unwrap()
            .unwrap();
        exact_case("REF-S06-RADIUS-SHARP", &radius_values(result));
        let too_large = Q::new(9, 4).unwrap();
        assert!(too_large.checked_mul(too_large).unwrap() < result.loose_squared);
        let indefinite = [q(2), too_large, too_large, q(2)];
        let other_predecessor = [1, 2, 2, 4].map(q);
        let wrong_force = [q(4)];
        let wrong_response = [q(0)];
        let asymmetric = [2, 2, 1, 2].map(q);
        for invalid in [
            ShiftedGramClaim {
                full: matrix(2, 2, &indefinite),
                point: Q::new(3, 4).unwrap(),
                ..claim
            },
            ShiftedGramClaim {
                claimed_squared_radius: Some(q(6)),
                ..claim
            },
            ShiftedGramClaim {
                claimed_squared_radius: Some(q(-1)),
                ..claim
            },
            ShiftedGramClaim {
                full: matrix(2, 2, &other_predecessor),
                ..claim
            },
            ShiftedGramClaim {
                full: matrix(2, 2, &asymmetric),
                ..claim
            },
            ShiftedGramClaim {
                shift: Q::ZERO,
                ..claim
            },
            ShiftedGramClaim {
                point: q(2),
                ..claim
            },
            ShiftedGramClaim {
                force: &wrong_force,
                ..claim
            },
            ShiftedGramClaim {
                response: &wrong_response,
                ..claim
            },
        ] {
            assert_eq!(shifted_gram_radius(invalid, &mut scratch.work()), Ok(None));
        }
    });
}

#[test]
fn shifted_radius_checks_nonidentity_metric_and_empty_predecessor() {
    with_pencil(1, &[q(2)], &[q(2)], |predecessor| {
        let mut scratch = Scratch::new();
        let force = [q(4)];
        let response = [q(1)];
        let entries = [2, 0, 0, 0].map(q);
        let claim = ShiftedGramClaim {
            predecessor,
            shift: q(-1),
            force: &force,
            response: &response,
            full: matrix(2, 2, &entries),
            center: Q::ONE,
            point: Q::ONE,
            claimed_squared_radius: Some(Q::ZERO),
        };
        let result = shifted_gram_radius(claim, &mut scratch.work())
            .unwrap()
            .unwrap();
        exact_case("REF-S06-RADIUS-METRIC", &radius_values(result));
    });
    with_pencil(0, &[], &[], |predecessor| {
        let mut scratch = Scratch::new();
        let entries = [q(2)];
        let claim = ShiftedGramClaim {
            predecessor,
            shift: q(-1),
            force: &[],
            response: &[],
            full: matrix(1, 1, &entries),
            center: Q::ONE,
            point: Q::ONE,
            claimed_squared_radius: None,
        };
        let result = shifted_gram_radius(claim, &mut scratch.work())
            .unwrap()
            .unwrap();
        exact_case("REF-S06-RADIUS-EMPTY", &radius_values(result));
    });
}
