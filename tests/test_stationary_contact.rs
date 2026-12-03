use riemann_encabulator::contact::{
    check_inherited_first_jet, check_mixed_polarization, check_stationary_response,
    stationary_curvature_into, stationary_curvature_workspace_size, ContactError, ContactRejection,
    StationaryJet,
};
use riemann_encabulator::elimination::{rank_with_certificate, RankWorkspace, RankWorkspaceSize};
use riemann_encabulator::inertia::{
    congruence_workspace_size, symmetric_congruence_into, CongruenceCertificate, CongruenceOutput,
    PivotBlock,
};
use riemann_encabulator::moment_jets::{
    check_riesz_step, RieszChannels, RieszContext, RieszEndpoint, RieszLedger,
};
use riemann_encabulator::schur_jets::{schur_series_into, SchurSeries, SchurSeriesWorkspace};
use riemann_encabulator::solve::{prepare_linear_system, LinearSystem};
use riemann_encabulator::wide::{Rational128, Rational128Matrix};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn rational(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn reference_values(encoded: &str) -> Vec<Rational128> {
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

fn square(n: usize, values: &[Rational128]) -> Rational128Matrix<'_> {
    Rational128Matrix::new(n, n, values).unwrap()
}

struct RankStorage {
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Rational128>,
}

impl RankStorage {
    fn new(size: RankWorkspaceSize) -> Self {
        Self {
            integers: vec![0; size.integers],
            indices: vec![0; size.indices],
            rationals: vec![Rational128::ZERO; size.rationals],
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

fn prepared<T>(
    base: Rational128Matrix<'_>,
    run: impl FnOnce(&LinearSystem<'_>, CongruenceCertificate<'_>, &mut RankStorage) -> T,
) -> T {
    let n = base.rows();
    let size = congruence_workspace_size(n).unwrap();
    let mut rank_storage = RankStorage::new(size.scratch);
    let rank = rank_with_certificate(base, rank_storage.workspace()).unwrap();
    let mut factor = vec![Rational128::ZERO; n * n];
    let mut rows = vec![0; n];
    let system = prepare_linear_system(base, rank, &mut factor, &mut rows).unwrap();
    let mut other_rank = RankStorage::new(size.scratch);
    let mut perm = vec![0; size.permutation];
    let mut lower = vec![Rational128::ZERO; size.lower];
    let mut pivots = vec![PivotBlock::Zero; size.pivots];
    let congruence = symmetric_congruence_into(
        base,
        CongruenceOutput {
            permutation: &mut perm,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        other_rank.workspace(),
    )
    .unwrap();
    run(&system, congruence.certificate(), &mut other_rank)
}

#[test]
fn nonunit_mode_curvature_and_original_coordinate_response_match_schur_series() {
    let a0 = [0, 0, 0, 2].map(integer);
    let a1 = [0, 1, 1, 0].map(integer);
    let a2 = [integer(0); 4];
    let mode = [2, 0].map(integer);
    let base = square(2, &a0);
    let jet = StationaryJet {
        first: square(2, &a1),
        second: square(2, &a2),
        mode: &mode,
    };
    prepared(base, |system, cert, rank| {
        let mut response = [integer(99); 2];
        let curvature = stationary_curvature_into(
            system,
            jet,
            cert,
            &mut response,
            &mut [integer(0); 6],
            rank.workspace(),
        )
        .unwrap();
        assert_eq!(response, [0, -1].map(integer));
        assert_eq!(curvature.mode_squared, integer(4));
        assert_eq!(curvature.response_cost, integer(2));
        assert_eq!(curvature.fixed_second, integer(0));
        assert_eq!(curvature.numerator, integer(-4));
        assert_eq!(curvature.normalized, integer(-1));
        assert_eq!(
            check_stationary_response(base, jet, cert, &response, rank.workspace()),
            Ok(curvature)
        );
        assert_eq!(
            check_stationary_response(base, jet, cert, &[2, -1].map(integer), rank.workspace()),
            Err(ContactError::Rejected(
                ContactRejection::NonperpendicularResponse
            ))
        );
        assert_eq!(
            check_stationary_response(base, jet, cert, &[0, -2].map(integer), rank.workspace()),
            Err(ContactError::Rejected(
                ContactRejection::IncompatibleResponse
            ))
        );
        assert_eq!(
            stationary_curvature_into(
                system,
                jet,
                cert,
                &mut response,
                &mut [integer(0); 5],
                rank.workspace()
            ),
            Err(ContactError::InsufficientWorkspace)
        );
        assert_eq!(response, [0, -1].map(integer));

        let constant = [integer(2)];
        let zero = [integer(0)];
        let forms = [square(1, &constant), square(1, &zero), square(1, &zero)];
        let couplings = [0, 1, 0].map(integer);
        let scalars = [integer(0); 3];
        let mut optimized = [integer(0); 3];
        schur_series_into(
            SchurSeries {
                matrices: &forms,
                couplings: &couplings,
                scalars: &scalars,
            },
            &mut [integer(0); 3],
            &mut optimized,
            SchurSeriesWorkspace {
                factor: &mut [integer(0)],
                permutation: &mut [0],
                vector: &mut [integer(0)],
            },
        )
        .unwrap();
        assert_eq!(optimized, [integer(0), integer(0), rational(-1, 2)]);
        assert_eq!(
            optimized[2].checked_mul(integer(2)),
            Ok(curvature.normalized)
        );
    });
}

#[test]
fn canonical_projection_corrects_the_nonorthogonal_particular_solution() {
    let a0 = [1, -1, -1, 1].map(integer);
    let a1 = [1, 0, 0, -1].map(integer);
    let a2 = [2, 0, 0, 2].map(integer);
    let mode = [1, 1].map(integer);
    let base = square(2, &a0);
    let jet = StationaryJet {
        first: square(2, &a1),
        second: square(2, &a2),
        mode: &mode,
    };
    prepared(base, |system, cert, rank| {
        let mut response = [integer(0); 2];
        let result = stationary_curvature_into(
            system,
            jet,
            cert,
            &mut response,
            &mut [integer(0); 6],
            rank.workspace(),
        )
        .unwrap();
        assert_eq!(response, [rational(-1, 2), rational(1, 2)]);
        assert_eq!(
            (
                result.fixed_second,
                result.response_cost,
                result.numerator,
                result.normalized
            ),
            (integer(4), integer(1), integer(2), integer(1))
        );
    });
}

#[test]
fn stationary_contact_requires_the_actual_simple_psd_kernel_and_zero_first_variation() {
    let a0 = [0, 0, 0, 2].map(integer);
    let a1 = [1, 0, 0, 0].map(integer);
    let a2 = [integer(0); 4];
    let mode = [1, 0].map(integer);
    let jet = StationaryJet {
        first: square(2, &a1),
        second: square(2, &a2),
        mode: &mode,
    };
    let base = square(2, &a0);
    let zero = [integer(0); 2];
    prepared(base, |_, cert, rank| {
        assert_eq!(
            check_stationary_response(base, jet, cert, &zero, rank.workspace()),
            Err(ContactError::Rejected(ContactRejection::Nonstationary))
        );
        assert_eq!(
            check_stationary_response(
                base,
                StationaryJet { mode: &zero, ..jet },
                cert,
                &zero,
                rank.workspace()
            ),
            Err(ContactError::Rejected(ContactRejection::ZeroMode))
        );
        let outside = [0, 1].map(integer);
        assert_eq!(
            check_stationary_response(
                base,
                StationaryJet {
                    mode: &outside,
                    ..jet
                },
                cert,
                &zero,
                rank.workspace()
            ),
            Err(ContactError::Rejected(ContactRejection::NotKernelMode))
        );
        assert_eq!(
            check_stationary_response(square(2, &a2), jet, cert, &zero, rank.workspace()),
            Err(ContactError::Rejected(ContactRejection::BaseCertificate))
        );
    });
    let multiple = square(2, &a2);
    prepared(multiple, |_, cert, rank| {
        assert_eq!(
            check_stationary_response(multiple, jet, cert, &zero, rank.workspace()),
            Err(ContactError::Rejected(ContactRejection::NonSimpleKernel))
        );
    });
    let indefinite = [0, 0, 0, -2].map(integer);
    let indefinite = square(2, &indefinite);
    prepared(indefinite, |_, cert, rank| {
        assert_eq!(
            check_stationary_response(indefinite, jet, cert, &zero, rank.workspace()),
            Err(ContactError::Rejected(
                ContactRejection::NotPositiveSemidefinite
            ))
        );
    });
}

#[test]
fn inherited_jet_checks_the_complete_kernel_and_mixed_pairings() {
    let a0 = [0, 0, 0, 0, 0, 0, 0, 0, 3].map(integer);
    let first = [0, 1, 0, 1, 0, 0, 0, 0, 0].map(integer);
    let interior = [0, 0, 1, 0, 0, 1, 1, 1, 0].map(integer);
    let kernel = [1, 0, 0, 1, 0, 0].map(integer);
    let incomplete = [1, 0, 0].map(integer);
    let basis = Rational128Matrix::new(3, 2, &kernel).unwrap();
    let partial = Rational128Matrix::new(3, 1, &incomplete).unwrap();
    let first = square(3, &first);
    let inside = square(3, &interior);
    prepared(square(3, &a0), |system, _, _| {
        let mut work = [integer(0); 6];
        let mut inds = [0; 2];
        assert_eq!(
            check_inherited_first_jet(system, first, basis, &mut work, &mut inds),
            Ok(false)
        );
        assert_eq!(
            check_inherited_first_jet(system, inside, basis, &mut work, &mut inds),
            Ok(true)
        );
        assert_eq!(
            check_inherited_first_jet(system, inside, partial, &mut work, &mut inds),
            Ok(false)
        );
        let u = [1, 0, 0].map(integer);
        let v = [0, 1, 0].map(integer);
        assert_eq!(
            check_mixed_polarization(first, &u, &v, integer(1), &mut work),
            Ok(true)
        );
        assert_eq!(
            check_mixed_polarization(first, &u, &v, integer(4), &mut work),
            Ok(false)
        );
    });
}

#[test]
fn zero_stationary_curvature_coexists_with_exact_cubic_crossing() {
    let zero = [integer(0)];
    let mode = [integer(1)];
    let base = square(1, &zero);
    let jet = StationaryJet {
        first: base,
        second: base,
        mode: &mode,
    };
    prepared(base, |system, cert, rank| {
        let result = stationary_curvature_into(
            system,
            jet,
            cert,
            &mut [integer(99)],
            &mut [integer(0); 3],
            rank.workspace(),
        )
        .unwrap();
        assert_eq!(result.normalized, integer(0));
    });
    let empty = square(0, &[]);
    let forms = [empty; 4];
    let mut optimized = [integer(0); 4];
    schur_series_into(
        SchurSeries {
            matrices: &forms,
            couplings: &[],
            scalars: &[0, 0, 0, -1].map(integer),
        },
        &mut [],
        &mut optimized,
        SchurSeriesWorkspace {
            factor: &mut [],
            permutation: &mut [],
            vector: &mut [],
        },
    )
    .unwrap();
    assert_eq!(optimized, [0, 0, 0, -1].map(integer));
}

#[test]
fn supplied_finite_endpoint_uses_the_shared_signed_riesz_ledger() {
    let coordinates = [integer(1)];
    let context = RieszContext {
        aperture: integer(2),
        cutoff: 0,
        coordinates: &coordinates,
        source: b"fixture",
        channels: RieszChannels {
            archimedean_diagonal: integer(1),
            archimedean_off_diagonal: integer(2),
            scalar_correction: integer(3),
        },
    };
    let previous = RieszLedger {
        context,
        order: 0,
        pole_prime: integer(6),
        total: integer(0),
    };
    let next = RieszLedger {
        context,
        order: 1,
        pole_prime: integer(8),
        total: integer(2),
    };
    let endpoint = RieszEndpoint {
        derivative_order: 1,
        factor: integer(-1),
        jet: integer(2),
    };
    assert_eq!(check_riesz_step(previous, next, endpoint), Ok(true));
    assert_eq!(
        check_riesz_step(
            previous,
            next,
            RieszEndpoint {
                factor: integer(0),
                ..endpoint
            }
        ),
        Ok(false)
    );
}

#[test]
fn finite_stationary_contact_matches_exact_reference() {
    for row in include_str!("fixtures/x13.tsv").lines() {
        if row.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = row.split('\t').collect();
        let [case, operation, arguments, expected] = fields.as_slice() else {
            panic!("invalid X13 fixture row {row}");
        };
        let arguments: Vec<_> = arguments.split(';').collect();
        match (*operation, arguments.as_slice()) {
            ("curvature", [base, first, second, mode]) => {
                let base_values = reference_values(base);
                let base = square(2, &base_values);
                let first = reference_values(first);
                let second = reference_values(second);
                let mode = reference_values(mode);
                let expected = reference_values(expected);
                let jet = StationaryJet {
                    first: square(2, &first),
                    second: square(2, &second),
                    mode: &mode,
                };
                prepared(base, |system, cert, rank| {
                    let mut response = [Rational128::ZERO; 2];
                    let required = stationary_curvature_workspace_size(2).unwrap();
                    let mut scratch = vec![Rational128::ZERO; required];
                    let curvature = stationary_curvature_into(
                        system,
                        jet,
                        cert,
                        &mut response,
                        &mut scratch,
                        rank.workspace(),
                    )
                    .unwrap();
                    assert_eq!(response.as_slice(), &expected[..2], "{case}");
                    assert_eq!(
                        &[
                            curvature.mode_squared,
                            curvature.fixed_second,
                            curvature.response_cost,
                            curvature.numerator,
                            curvature.normalized,
                        ],
                        &expected[2..],
                        "{case}"
                    );
                    assert_eq!(
                        check_stationary_response(
                            base,
                            jet,
                            cert,
                            &expected[..2],
                            rank.workspace()
                        ),
                        Ok(curvature),
                        "{case}"
                    );
                });
            }
            ("first-jet", [order, base, first, basis]) => {
                let n: usize = order.parse().unwrap();
                let base_values = reference_values(base);
                let first_values = reference_values(first);
                let basis_values = reference_values(basis);
                let base = square(n, &base_values);
                let first = square(n, &first_values);
                let basis =
                    Rational128Matrix::new(n, basis_values.len() / n, &basis_values).unwrap();
                prepared(base, |system, _, _| {
                    let d = n - system.rank();
                    let expected: bool = expected.parse().unwrap();
                    assert_eq!(
                        check_inherited_first_jet(
                            system,
                            first,
                            basis,
                            &mut vec![Rational128::ZERO; n * d],
                            &mut vec![0; d],
                        ),
                        Ok(expected),
                        "{case}"
                    );
                });
            }
            ("polarization", [form, u, v, supplied]) => {
                let form = reference_values(form);
                let u = reference_values(u);
                let v = reference_values(v);
                let supplied = reference_values(supplied);
                let expected: bool = expected.parse().unwrap();
                assert_eq!(
                    check_mixed_polarization(
                        square(u.len(), &form),
                        &u,
                        &v,
                        supplied[0],
                        &mut vec![Rational128::ZERO; u.len()],
                    ),
                    Ok(expected),
                    "{case}"
                );
            }
            _ => panic!("invalid X13 fixture operation {operation}"),
        }
        println!("RUST_REFERENCE_CASE {case}: PASS");
    }
}
