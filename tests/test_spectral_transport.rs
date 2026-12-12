use riemann_encabulator::elimination::{rank_workspace_size, RankWorkspace};
use riemann_encabulator::inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::{prepare_metric, PreparedMetric};
use riemann_encabulator::projection::{project_into, projection_workspace_size};
use riemann_encabulator::spectral_transport::{
    check_below_spectrum_response, check_complementary_transport, check_rank_one_transport,
    check_self_adjoint_operator, check_spectral_inventory, check_transport_determinants,
    check_transport_resolvent, evaluate_transport_residues, grouped_transport_residues_into,
    normalized_affine_transfer, prepare_eigenspace_projection, project_eigenspace_into,
    transport_resolvent_into, Eigenspace, GroupedResidue, RankOneTransportInput,
    SpectralProjectionWorkspace, TransportError, TransportRejection, TransportResolvent,
};
use riemann_encabulator::wide::{Rational128, Rational128Matrix, WideError};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn rational(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn reference(identity: &str, observed: &[Rational128]) {
    let rows = include_str!("fixtures/x11_production.tsv");
    let expected: Vec<_> = rows
        .lines()
        .find_map(|row| row.split_once('\t').filter(|(id, _)| *id == identity))
        .unwrap()
        .1
        .split(',')
        .map(|value| {
            let (n, d) = value.split_once('/').unwrap_or((value, "1"));
            rational(n.parse().unwrap(), d.parse().unwrap())
        })
        .collect();
    assert_eq!(observed, expected);
    println!("RUST_REFERENCE_CASE {identity}: PASS");
}

fn matrix(rows: usize, cols: usize, entries: &[Rational128]) -> Rational128Matrix<'_> {
    Rational128Matrix::new(rows, cols, entries).unwrap()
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
            rationals: vec![integer(0); need.rationals],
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

fn with_metric<T>(
    n: usize,
    entries: &[Rational128],
    run: impl FnOnce(PreparedMetric<'_>) -> T,
) -> T {
    let size = congruence_workspace_size(n).unwrap();
    let mut perm = vec![0; size.permutation];
    let mut lower = vec![integer(0); size.lower];
    let mut pivots = vec![PivotBlock::Zero; size.pivots];
    let mut rank = RankStorage::new(n, n);
    let metric = prepare_metric(
        matrix(n, n, entries),
        CongruenceOutput {
            permutation: &mut perm,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        rank.workspace(),
    )
    .unwrap();
    run(metric)
}

struct ProjectionStorage {
    rank: RankStorage,
    gram: Vec<Rational128>,
    permutation: Vec<usize>,
    vectors: Vec<Rational128>,
}

impl ProjectionStorage {
    fn new(n: usize, rank: usize) -> Self {
        let size = projection_workspace_size(n, rank).unwrap();
        Self {
            rank: RankStorage::new(n, rank),
            gram: vec![integer(0); size.gram],
            permutation: vec![0; size.permutation],
            vectors: vec![integer(0); size.apply.max(size.prepare)],
        }
    }

    fn workspace(&mut self) -> SpectralProjectionWorkspace<'_> {
        SpectralProjectionWorkspace {
            rank: self.rank.workspace(),
            gram: &mut self.gram,
            permutation: &mut self.permutation,
            vectors: &mut self.vectors,
        }
    }
}

fn empty_residue() -> GroupedResidue {
    GroupedResidue {
        level: integer(0),
        multiplicity: 0,
        value: integer(0),
        input_visible: false,
        output_visible: false,
    }
}

#[test]
fn repeated_eigenspace_uses_the_full_metric_projector_and_keeps_invisible_poles() {
    let a = [1, 0, 0, 0, 2, 0, 0, 0, 4].map(integer);
    let b = [2, 0, 0, 0, 2, 0, 0, 0, 4].map(integer);
    let ge = [2, 0, 0, 0, 3, 0, 0, 0, 7].map(integer);
    let gf = [3, 0, 0, 0, 5, 0, 0, 0, 11].map(integer);
    let d = [2, 0, 0, 0, 3, 0, 0, 0, 5].map(integer);
    let adjoint = [
        integer(3),
        integer(0),
        integer(0),
        integer(0),
        integer(5),
        integer(0),
        integer(0),
        integer(0),
        rational(55, 7),
    ];
    let g = [1, 0, 0].map(integer);
    let f = [2, 0, 0].map(integer);
    let h = [1, 0, 0].map(integer);
    with_metric(3, &ge, |ge| {
        with_metric(3, &gf, |gf| {
            let domain = check_self_adjoint_operator(matrix(3, 3, &a), ge).unwrap();
            let codomain = check_self_adjoint_operator(matrix(3, 3, &b), gf).unwrap();
            let data = RankOneTransportInput {
                domain,
                codomain,
                map: matrix(3, 3, &d),
                adjoint: matrix(3, 3, &adjoint),
                generator: &g,
                source: &f,
                transported_source: &h,
            };
            let transport = check_rank_one_transport(data, &mut [0; 9]).unwrap();
            assert_eq!(transport.defect_rank(), 1);
            reference(
                "REF-X11-ORIGINAL-DEFECT",
                &[integer(transport.defect_rank() as i128)],
            );
            assert!(matches!(
                check_rank_one_transport(
                    RankOneTransportInput {
                        adjoint: matrix(3, 3, &d),
                        ..data
                    },
                    &mut [0; 9]
                ),
                Err(TransportError::Rejected(TransportRejection::MapAdjoint))
            ));
            assert!(matches!(
                check_rank_one_transport(
                    RankOneTransportInput {
                        transported_source: &[integer(0); 3],
                        ..data
                    },
                    &mut [0; 9]
                ),
                Err(TransportError::Rejected(
                    TransportRejection::TransportedSource { column: 0 }
                ))
            ));
            assert!(matches!(
                check_rank_one_transport(
                    RankOneTransportInput {
                        generator: &[-1, 0, 0].map(integer),
                        ..data
                    },
                    &mut [0; 9]
                ),
                Err(TransportError::Rejected(
                    TransportRejection::OrientedDefect { row: 0, column: 0 }
                ))
            ));

            let b2 = [0, 1, 1, 1, 0, 0].map(integer);
            let b4 = [0, 0, 1].map(integer);
            // The first listed vector misses the source. The whole eigenspace does not.
            let levels = [
                Eigenspace {
                    level: integer(2),
                    basis: matrix(3, 2, &b2),
                },
                Eigenspace {
                    level: integer(4),
                    basis: matrix(3, 1, &b4),
                },
            ];
            let mut rank = RankStorage::new(3, 3);
            let spectrum = check_spectral_inventory(codomain, &levels, rank.workspace()).unwrap();
            let multiplicities: Vec<_> = spectrum
                .levels()
                .iter()
                .map(|level| integer(level.basis.cols() as i128))
                .collect();
            reference("REF-X11-COMPLETE-TIED-SPACE", &multiplicities);
            assert!(matches!(
                check_spectral_inventory(codomain, &levels[..1], rank.workspace()),
                Err(TransportError::Rejected(
                    TransportRejection::IncompleteSpectrum
                ))
            ));
            let duplicate = [
                levels[0],
                Eigenspace {
                    level: integer(2),
                    ..levels[1]
                },
            ];
            assert!(matches!(
                check_spectral_inventory(codomain, &duplicate, rank.workspace()),
                Err(TransportError::Rejected(TransportRejection::DuplicateLevel))
            ));
            let one_vector = [0, 1, 0].map(integer);
            let incomplete = [
                Eigenspace {
                    basis: matrix(3, 1, &one_vector),
                    ..levels[0]
                },
                levels[1],
            ];
            assert!(matches!(
                check_spectral_inventory(codomain, &incomplete, rank.workspace()),
                Err(TransportError::Rejected(
                    TransportRejection::IncompleteSpectrum
                ))
            ));

            let mut projection = [integer(0); 3];
            let mut work = ProjectionStorage::new(3, 2);
            project_eigenspace_into(spectrum, 0, &g, &mut projection, work.workspace()).unwrap();
            assert_eq!(projection, g);
            let prepared = prepare_eigenspace_projection(
                spectrum,
                0,
                work.rank.workspace(),
                &mut work.gram,
                &mut work.permutation,
                &mut work.vectors,
            )
            .unwrap();
            for target in [[1, 3, 2], [-2, 5, -1]] {
                let input = target.map(integer);
                project_into(&prepared, &input, &mut projection, &mut work.vectors).unwrap();
                assert_eq!(projection, [target[0], target[1], 0].map(integer));
            }
            let mut output = [empty_residue(); 2];
            let residues = grouped_transport_residues_into(
                transport,
                spectrum,
                &mut output,
                &mut projection,
                work.workspace(),
            )
            .unwrap();
            assert_eq!(
                residues.groups(),
                &[
                    GroupedResidue {
                        level: integer(2),
                        multiplicity: 2,
                        value: integer(1),
                        input_visible: true,
                        output_visible: true
                    },
                    GroupedResidue {
                        level: integer(4),
                        multiplicity: 1,
                        value: integer(0),
                        input_visible: false,
                        output_visible: false
                    },
                ]
            );
            let expected_values: Vec<_> =
                residues.groups().iter().map(|group| group.value).collect();
            reference("REF-X11-COMPLETE-RESIDUES", &expected_values);
            assert_eq!(
                evaluate_transport_residues(residues, integer(0)),
                Ok(rational(1, 2))
            );
            let mut response = [integer(9); 3];
            let strict = transport_resolvent_into(
                transport,
                integer(0),
                &mut response,
                &mut [integer(0); 9],
                &mut [0; 12],
                &mut [0; 3],
            )
            .unwrap();
            assert_eq!(response, [rational(1, 2), integer(0), integer(0)]);
            assert_eq!(strict.source_response, rational(1, 2));
            reference(
                "REF-X11-STRICT-RESOLVENT",
                &[
                    strict.source_response,
                    strict.domain_determinant,
                    strict.codomain_determinant,
                ],
            );
            assert_eq!(
                evaluate_transport_residues(residues, integer(4)),
                Err(TransportError::AtPole)
            );
            assert_eq!(
                check_below_spectrum_response(
                    transport,
                    spectrum,
                    integer(0),
                    &[rational(1, 2), integer(0), integer(0)],
                    &mut [integer(0); 9],
                    &mut [0; 12]
                ),
                Ok(TransportResolvent {
                    source_response: rational(1, 2),
                    domain_determinant: integer(8),
                    codomain_determinant: integer(16)
                })
            );
            assert_eq!(
                check_below_spectrum_response(
                    transport,
                    spectrum,
                    integer(3),
                    &[-1, 0, 0].map(integer),
                    &mut [integer(0); 9],
                    &mut [0; 12]
                ),
                Err(TransportError::Rejected(
                    TransportRejection::NotBelowSpectrum
                ))
            );
            assert_eq!(
                check_transport_resolvent(
                    transport,
                    integer(4),
                    &[integer(0); 3],
                    &mut [integer(0); 9],
                    &mut [0; 12]
                ),
                Err(TransportError::AtPole)
            );
        })
    });
}

#[test]
fn actual_self_adjointness_can_require_a_nonidentity_physical_metric() {
    let a = [1, 0, 0, 4].map(integer);
    let b = [2, 2, 0, 4].map(integer);
    let ge = [2, 0, 0, 7].map(integer);
    let gf = [3, -3, -3, 8].map(integer);
    let d = [1, 1, 0, 1].map(integer);
    let adjoint = [rational(3, 2), rational(-3, 2), integer(0), rational(5, 7)];
    let g = [1, 0].map(integer);
    let h = [1, -1].map(integer);
    with_metric(2, &ge, |me| {
        with_metric(2, &gf, |mf| {
            let domain = check_self_adjoint_operator(matrix(2, 2, &a), me).unwrap();
            let codomain = check_self_adjoint_operator(matrix(2, 2, &b), mf).unwrap();
            assert!(matches!(
                check_self_adjoint_operator(matrix(2, 2, &b), me),
                Err(TransportError::Rejected(TransportRejection::NotSelfAdjoint))
            ));
            let transport = check_rank_one_transport(
                RankOneTransportInput {
                    domain,
                    codomain,
                    map: matrix(2, 2, &d),
                    adjoint: matrix(2, 2, &adjoint),
                    generator: &g,
                    source: &g,
                    transported_source: &h,
                },
                &mut [0; 4],
            )
            .unwrap();
            let e4 = [1, 1].map(integer);
            let levels = [
                Eigenspace {
                    level: integer(2),
                    basis: matrix(2, 1, &g),
                },
                Eigenspace {
                    level: integer(4),
                    basis: matrix(2, 1, &e4),
                },
            ];
            let spectrum =
                check_spectral_inventory(codomain, &levels, RankStorage::new(2, 2).workspace())
                    .unwrap();
            let mut projected = [integer(0); 2];
            let mut work = ProjectionStorage::new(2, 1);
            project_eigenspace_into(spectrum, 0, &e4, &mut projected, work.workspace()).unwrap();
            assert_eq!(projected, [integer(0); 2]);
            let wrong = [integer(0); 2];
            assert_eq!(
                check_transport_resolvent(
                    transport,
                    integer(0),
                    &wrong,
                    &mut [integer(0); 4],
                    &mut [0; 6]
                ),
                Err(TransportError::Rejected(
                    TransportRejection::ResolventResponse
                ))
            );
            let stale_basis = [0, 1].map(integer);
            let stale_levels = [
                Eigenspace {
                    level: integer(1),
                    ..levels[0]
                },
                Eigenspace {
                    basis: matrix(2, 1, &stale_basis),
                    ..levels[1]
                },
            ];
            let stale =
                check_spectral_inventory(domain, &stale_levels, RankStorage::new(2, 2).workspace())
                    .unwrap();
            assert!(matches!(
                grouped_transport_residues_into(
                    transport,
                    stale,
                    &mut [empty_residue(); 2],
                    &mut projected,
                    work.workspace()
                ),
                Err(TransportError::Rejected(TransportRejection::StaleSpectrum))
            ));
        })
    });
}

#[test]
fn zero_residue_resolves_actual_one_sided_visibility_channels() {
    let a = [2, 0, 0, 3].map(integer);
    let b = [2, 0, 0, 4].map(integer);
    let identity = [1, 0, 0, 1].map(integer);
    let e1 = [1, 0].map(integer);
    let e2 = [0, 1].map(integer);
    with_metric(2, &identity, |metric| {
        let domain = check_self_adjoint_operator(matrix(2, 2, &a), metric).unwrap();
        let codomain = check_self_adjoint_operator(matrix(2, 2, &b), metric).unwrap();
        let levels = [
            Eigenspace {
                level: integer(2),
                basis: matrix(2, 1, &e1),
            },
            Eigenspace {
                level: integer(4),
                basis: matrix(2, 1, &e2),
            },
        ];
        let spectrum =
            check_spectral_inventory(codomain, &levels, RankStorage::new(2, 2).workspace())
                .unwrap();
        let cases = [
            ([1, -1, 0, 1], [1, 1], [0, 1], [0, 1], (true, false)),
            ([1, 0, 1, 1], [0, 1], [2, 1], [1, 1], (false, true)),
        ];
        for (d, g, f, h, visible) in cases {
            let d = d.map(integer);
            let g = g.map(integer);
            let f = f.map(integer);
            let h = h.map(integer);
            let map = matrix(2, 2, &d);
            let transport = check_rank_one_transport(
                RankOneTransportInput {
                    domain,
                    codomain,
                    map,
                    adjoint: map.transpose(),
                    generator: &g,
                    source: &f,
                    transported_source: &h,
                },
                &mut [0; 4],
            )
            .unwrap();
            let mut output = [empty_residue(); 2];
            let residues = grouped_transport_residues_into(
                transport,
                spectrum,
                &mut output,
                &mut [integer(0); 2],
                ProjectionStorage::new(2, 1).workspace(),
            )
            .unwrap();
            let first = residues.groups()[0];
            assert_eq!(first.value, integer(0));
            assert_eq!((first.input_visible, first.output_visible), visible);
            assert_eq!(residues.groups()[1].value, integer(1));
        }
        let nonnormal = [0, -1, 0, 0].map(integer);
        assert!(matches!(
            check_self_adjoint_operator(matrix(2, 2, &nonnormal), metric),
            Err(TransportError::Rejected(TransportRejection::NotSelfAdjoint))
        ));
    });
}

#[test]
fn bordered_determinant_proves_the_identity_at_a_visible_tie() {
    let one = [integer(1)];
    let two = [integer(2)];
    with_metric(1, &one, |metric| {
        let domain = check_self_adjoint_operator(matrix(1, 1, &one), metric).unwrap();
        let codomain = check_self_adjoint_operator(matrix(1, 1, &two), metric).unwrap();
        let d = matrix(1, 1, &one);
        let transport = check_rank_one_transport(
            RankOneTransportInput {
                domain,
                codomain,
                map: d,
                adjoint: d,
                generator: &one,
                source: &one,
                transported_source: &one,
            },
            &mut [0],
        )
        .unwrap();
        assert_eq!(
            check_transport_resolvent(transport, integer(2), &one, &mut [integer(0)], &mut [0; 2]),
            Err(TransportError::AtPole)
        );
        for shift in [0, 2] {
            let result = check_transport_determinants(
                transport,
                integer(shift),
                &mut [integer(0); 4],
                &mut [0; 6],
            )
            .unwrap();
            reference(
                &format!("REF-X11-BORDERED-{shift}"),
                &[result.domain, result.codomain, result.adjugate_contraction],
            );
        }
    });
}

#[test]
fn normalized_affine_relation_checks_actual_denominator_free_vector_premise() {
    let delta = [2, 4].map(integer);
    let correction = [-1, -2].map(integer);
    let functional = [1, -1].map(integer);
    let result = normalized_affine_transfer(2, &delta, &correction, &functional)
        .unwrap()
        .unwrap();
    reference(
        "REF-X11-NORMALIZED-COEFFICIENTS",
        &[result.alpha, result.gamma],
    );
    // Adding (1,1) leaves the scalar pairing unchanged but breaks collinearity.
    let false_correction = [0, -1].map(integer);
    assert_eq!(
        normalized_affine_transfer(2, &delta, &false_correction, &functional),
        Ok(None)
    );
    assert_eq!(
        normalized_affine_transfer(0, &delta, &correction, &functional),
        Err(TransportError::Arithmetic(WideError::InvalidDomain))
    );
}

#[test]
fn empty_transport_and_zero_rank_defect_have_explicit_conventions() {
    with_metric(0, &[], |metric| {
        let empty = matrix(0, 0, &[]);
        let operator = check_self_adjoint_operator(empty, metric).unwrap();
        let transport = check_rank_one_transport(
            RankOneTransportInput {
                domain: operator,
                codomain: operator,
                map: empty,
                adjoint: empty,
                generator: &[],
                source: &[],
                transported_source: &[],
            },
            &mut [],
        )
        .unwrap();
        assert_eq!(transport.defect_rank(), 0);
        let spectrum =
            check_spectral_inventory(operator, &[], RankStorage::new(0, 0).workspace()).unwrap();
        let groups = grouped_transport_residues_into(
            transport,
            spectrum,
            &mut [],
            &mut [],
            ProjectionStorage::new(0, 0).workspace(),
        )
        .unwrap();
        assert_eq!(
            evaluate_transport_residues(groups, integer(0)),
            Ok(integer(0))
        );
        assert_eq!(
            check_transport_resolvent(transport, integer(1), &[], &mut [], &mut []),
            Ok(TransportResolvent {
                source_response: integer(0),
                domain_determinant: integer(1),
                codomain_determinant: integer(1)
            })
        );
        assert_eq!(
            check_below_spectrum_response(transport, spectrum, integer(1), &[], &mut [], &mut []),
            Err(TransportError::Rejected(
                TransportRejection::NotBelowSpectrum
            ))
        );
    });
}

#[test]
fn complementary_response_preserves_the_physical_dual_source_normalization() {
    let a = [integer(1)];
    let b = [integer(2)];
    let ge = [integer(3)];
    let gf = [integer(5)];
    let d = [integer(2)];
    let adjoint = [rational(10, 3)];
    let reverse_g = [rational(-2, 3)];
    let reverse_source = [integer(5)];
    let reverse_h = [rational(3, 2)];
    with_metric(1, &ge, |ge| {
        with_metric(1, &gf, |gf| {
            let domain = check_self_adjoint_operator(matrix(1, 1, &a), ge).unwrap();
            let codomain = check_self_adjoint_operator(matrix(1, 1, &b), gf).unwrap();
            let d = matrix(1, 1, &d);
            let adjoint = matrix(1, 1, &adjoint);
            let forward = check_rank_one_transport(
                RankOneTransportInput {
                    domain,
                    codomain,
                    map: d,
                    adjoint,
                    generator: &a,
                    source: &b,
                    transported_source: &a,
                },
                &mut [0],
            )
            .unwrap();
            let reverse_data = RankOneTransportInput {
                domain: codomain,
                codomain: domain,
                map: adjoint,
                adjoint: d,
                generator: &reverse_g,
                source: &reverse_source,
                transported_source: &reverse_h,
            };
            let reverse = check_rank_one_transport(reverse_data, &mut [0]).unwrap();
            assert_eq!(check_complementary_transport(forward, reverse), Ok(true));
            let result = check_transport_resolvent(
                reverse,
                integer(0),
                &reverse_g,
                &mut [integer(0)],
                &mut [0; 2],
            )
            .unwrap();
            reference(
                "REF-X11-COMPLEMENTARY-RESPONSE",
                &[
                    result.source_response,
                    result.domain_determinant,
                    result.codomain_determinant,
                ],
            );
            let altered_g = [rational(-4, 3)];
            let altered_f = [rational(5, 2)];
            let altered_h = [rational(3, 4)];
            let rescaled = check_rank_one_transport(
                RankOneTransportInput {
                    generator: &altered_g,
                    source: &altered_f,
                    transported_source: &altered_h,
                    ..reverse_data
                },
                &mut [0],
            )
            .unwrap();
            assert_eq!(check_complementary_transport(forward, rescaled), Ok(false));
        })
    });
}
