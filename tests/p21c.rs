use riemann_encabulator::{
    canonical_response::{canonical_workspace_size, CanonicalWorkspace},
    elimination::{
        determinant_with_workspace, determinant_workspace_size, rank_with_certificate,
        rank_workspace_size, RankWorkspace,
    },
    inertia::{
        congruence_workspace_size, symmetric_congruence_into, CongruenceCertificate,
        CongruenceOutput, Inertia, InertiaError, PivotBlock,
    },
    schur_classify::{
        check_regular_shell_ledger, check_shell_classification, classify_psd_shell,
        regular_shell_ledger, regular_shell_workspace_size, RegularShellEntry, ShellBranch,
        ShellClassification, ShellError, ShellEvidence, ShellOutput,
    },
    solve::{prepare_linear_system, LinearSystem},
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn reference(id: &str) -> Vec<&'static str> {
    let line = include_str!("fixtures/p21c.tsv")
        .lines()
        .find(|line| line.split('|').next() == Some(id))
        .unwrap();
    line.split('|').skip(1).collect()
}

fn comma_separated<T: ToString>(values: impl IntoIterator<Item = T>) -> String {
    values
        .into_iter()
        .map(|value| value.to_string())
        .collect::<Vec<_>>()
        .join(",")
}

const fn q(value: i128) -> Q {
    Q::from_i128(value)
}

const fn inertia(positive: usize, negative: usize, zero: usize) -> Inertia {
    Inertia {
        positive,
        negative,
        zero,
    }
}

fn matrix(order: usize, entries: &[Q]) -> Matrix<'_> {
    Matrix::new(order, order, entries).unwrap()
}

struct Scratch {
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Q>,
}

impl Scratch {
    fn new(order: usize) -> Self {
        let size = rank_workspace_size(order, order).unwrap();
        Self {
            integers: vec![0; size.integers],
            indices: vec![0; size.indices],
            rationals: vec![Q::ZERO; size.rationals],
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

fn with_congruence<T>(
    a: Matrix<'_>,
    check: impl FnOnce(CongruenceCertificate<'_>, Inertia) -> T,
) -> T {
    let order = a.rows();
    let needed = congruence_workspace_size(order).unwrap();
    let mut lower = vec![Q::ZERO; needed.lower];
    let mut permutation = vec![0; needed.permutation];
    let mut pivots = vec![PivotBlock::Zero; needed.pivots];
    let certified = symmetric_congruence_into(
        a,
        CongruenceOutput {
            permutation: &mut permutation,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        Scratch::new(order).workspace(),
    )
    .unwrap();
    check(certified.certificate(), certified.inertia())
}

fn with_predecessor(
    a: Matrix<'_>,
    check: impl FnOnce(&LinearSystem<'_>, CongruenceCertificate<'_>),
) {
    let mut scratch = Scratch::new(a.rows());
    let rank = rank_with_certificate(a, scratch.workspace()).unwrap();
    let mut rationals = vec![Q::ZERO; rank.rank().pow(2)];
    let mut indices = vec![0; rank.rank()];
    let system = prepare_linear_system(a, rank, &mut rationals, &mut indices).unwrap();
    with_congruence(a, |certificate, _| check(&system, certificate));
}

struct ShellWitnesses {
    response: Vec<Q>,
    coordinates: Vec<Q>,
    obstruction: Vec<Q>,
    negative: Vec<Q>,
}

impl ShellWitnesses {
    fn new(order: usize, rank: usize) -> Self {
        Self {
            response: vec![q(99); order],
            coordinates: vec![q(99); rank],
            obstruction: vec![q(99); order],
            negative: vec![q(99); order + 1],
        }
    }

    fn output(&mut self) -> ShellOutput<'_> {
        ShellOutput {
            response: &mut self.response,
            range_coordinates: &mut self.coordinates,
            obstruction: &mut self.obstruction,
            negative_witness: &mut self.negative,
        }
    }

    fn evidence(&self, classification: ShellClassification) -> ShellEvidence<'_> {
        match classification.branch {
            ShellBranch::Compatible { scalar } => ShellEvidence::Compatible {
                response: &self.response,
                range_coordinates: &self.coordinates,
                scalar,
                negative_witness: classification
                    .negative_energy
                    .map(|_| self.negative.as_slice()),
            },
            ShellBranch::Resonant => ShellEvidence::Resonant {
                obstruction: &self.obstruction,
                negative_witness: &self.negative,
            },
        }
    }
}

fn construct(
    system: &LinearSystem<'_>,
    full: Matrix<'_>,
    coupling: &[Q],
    certificate: CongruenceCertificate<'_>,
    output: &mut ShellWitnesses,
) -> Result<ShellClassification, ShellError> {
    let order = coupling.len();
    let (rational_count, index_count) = canonical_workspace_size(order, system.rank()).unwrap();
    classify_psd_shell(
        system,
        full,
        coupling,
        certificate,
        Scratch::new(order).workspace(),
        output.output(),
        CanonicalWorkspace {
            rationals: &mut vec![Q::ZERO; rational_count],
            indices: &mut vec![0; index_count],
        },
    )
}

fn verify(
    system: &LinearSystem<'_>,
    full: Matrix<'_>,
    coupling: &[Q],
    certificate: CongruenceCertificate<'_>,
    evidence: ShellEvidence<'_>,
) -> Result<Option<ShellClassification>, ShellError> {
    check_shell_classification(
        system,
        full,
        coupling,
        certificate,
        Scratch::new(coupling.len()).workspace(),
        evidence,
    )
}

#[test]
fn scalar_shells_match_principal_minors_and_independent_congruence() {
    let mut totals = [0; 4];
    for a in 0..=3 {
        with_predecessor(matrix(1, &[q(a)]), |system, certificate| {
            for b in -4..=4 {
                for c in -4..=4 {
                    let entries = [a, b, b, c].map(q);
                    let full = matrix(2, &entries);
                    let coupling = [q(b)];
                    let mut output = ShellWitnesses::new(1, system.rank());
                    let classification =
                        construct(system, full, &coupling, certificate, &mut output).unwrap();
                    let is_psd = c >= 0 && a * c >= b * b;
                    assert_eq!(classification.inertia.negative == 0, is_psd);
                    assert_eq!(
                        classification.inertia,
                        with_congruence(full, |_, expected| expected),
                    );
                    assert_eq!(
                        verify(
                            system,
                            full,
                            &coupling,
                            certificate,
                            output.evidence(classification)
                        ),
                        Ok(Some(classification)),
                    );
                    let energy = classification.negative_energy;
                    if let Some(value) = energy {
                        assert!(value < Q::ZERO);
                        assert_eq!(full.quadratic(&output.negative), Ok(value));
                    }
                    match classification.branch {
                        ShellBranch::Resonant => {
                            assert_eq!(a, 0);
                            assert_ne!(b, 0);
                            assert_eq!(output.response, [q(99)]);
                            totals[0] += 1;
                        }
                        ShellBranch::Compatible { scalar } => {
                            let expected = if a == 0 {
                                q(c)
                            } else {
                                Q::new(a * c - b * b, a).unwrap()
                            };
                            assert_eq!(scalar, expected);
                            assert_eq!(output.obstruction, [q(99)]);
                            if scalar < Q::ZERO {
                                assert_eq!(energy, Some(scalar));
                                totals[1] += 1;
                            } else {
                                assert_eq!(energy, None);
                                assert_eq!(output.negative, [q(99); 2]);
                                totals[2] += 1;
                                totals[3] += usize::from(scalar == Q::ZERO);
                            }
                        }
                    }
                }
            }
        });
    }
    let expected = reference("REF-P21C-SCALAR-CLASSIFICATION");
    assert_eq!(expected, [comma_separated(totals)]);
    println!("RUST_REFERENCE_CASE REF-P21C-SCALAR-CLASSIFICATION: PASS");
}

#[test]
fn singular_predecessor_proves_zero_positive_negative_and_resonant_shells() {
    let a = [2, 0, 0, 0].map(q);
    with_predecessor(matrix(2, &a), |system, certificate| {
        for (coupling, terminal, expected_branch, expected_inertia) in [
            (
                [q(4), q(0)],
                q(8),
                ShellBranch::Compatible { scalar: q(0) },
                inertia(1, 0, 2),
            ),
            (
                [q(4), q(0)],
                q(9),
                ShellBranch::Compatible { scalar: q(1) },
                inertia(2, 0, 1),
            ),
            (
                [q(4), q(0)],
                q(0),
                ShellBranch::Compatible { scalar: q(-8) },
                inertia(1, 1, 1),
            ),
            ([q(4), q(1)], q(9), ShellBranch::Resonant, inertia(2, 1, 0)),
        ] {
            let [b, d] = coupling;
            let entries = [q(2), q(0), b, q(0), q(0), d, b, d, terminal];
            let full = matrix(3, &entries);
            let mut output = ShellWitnesses::new(2, system.rank());
            let classification =
                construct(system, full, &coupling, certificate, &mut output).unwrap();
            assert_eq!(classification.branch, expected_branch);
            assert_eq!(classification.inertia, expected_inertia);
            assert_eq!(
                classification.inertia,
                with_congruence(full, |_, expected| expected)
            );
            assert_eq!(
                verify(
                    system,
                    full,
                    &coupling,
                    certificate,
                    output.evidence(classification)
                ),
                Ok(Some(classification)),
            );
            if expected_branch == ShellBranch::Resonant {
                assert_eq!(
                    verify(
                        system,
                        full,
                        &coupling,
                        certificate,
                        ShellEvidence::Resonant {
                            obstruction: &[q(1), q(0)],
                            negative_witness: &output.negative,
                        }
                    ),
                    Ok(None),
                );
            }
            if classification.negative_energy.is_some() {
                let evidence = match output.evidence(classification) {
                    ShellEvidence::Compatible {
                        response,
                        range_coordinates,
                        scalar,
                        ..
                    } => ShellEvidence::Compatible {
                        response,
                        range_coordinates,
                        scalar,
                        negative_witness: Some(&[Q::ZERO; 3]),
                    },
                    ShellEvidence::Resonant { obstruction, .. } => ShellEvidence::Resonant {
                        obstruction,
                        negative_witness: &[Q::ZERO; 3],
                    },
                };
                assert_eq!(
                    verify(system, full, &coupling, certificate, evidence),
                    Ok(None)
                );
            }
        }
    });
}

#[test]
fn forged_factors_wrong_target_and_noncanonical_responses_are_rejected() {
    with_predecessor(matrix(1, &[q(-1)]), |system, certificate| {
        let entries = [-1, 0, 0, 1].map(q);
        let full = matrix(2, &entries);
        let mut output = ShellWitnesses::new(1, 1);
        assert_eq!(
            construct(system, full, &[q(0)], certificate, &mut output),
            Err(ShellError::PsdPremiseFailed(inertia(0, 1, 0))),
        );
        let positive_forgery = CongruenceCertificate {
            pivots: &[PivotBlock::Scalar(Q::ONE)],
            ..certificate
        };
        assert!(matches!(
            construct(system, full, &[q(0)], positive_forgery, &mut output),
            Err(ShellError::Inertia(InertiaError::Rejected(_))),
        ));
        let evidence = ShellEvidence::Compatible {
            response: &[q(0)],
            range_coordinates: &[q(0)],
            scalar: q(1),
            negative_witness: None,
        };
        assert!(matches!(
            verify(system, full, &[q(0)], positive_forgery, evidence),
            Err(ShellError::Inertia(InertiaError::Rejected(_))),
        ));
        assert_eq!(output.negative, [q(99); 2]);
    });

    let a = [2, 0, 0, 0].map(q);
    with_predecessor(matrix(2, &a), |system, certificate| {
        let entries = [2, 0, 4, 0, 0, 0, 4, 0, 8].map(q);
        let full = matrix(3, &entries);
        let mut wrong_block = entries;
        wrong_block[0] = q(3);
        let mut asymmetric = entries;
        asymmetric[6] = q(3);
        let coupling = [q(4), q(0)];
        let mut output = ShellWitnesses::new(2, 1);
        let classification = construct(system, full, &coupling, certificate, &mut output).unwrap();
        assert_eq!(output.response, [q(2), q(0)]);
        for wrong in [wrong_block, asymmetric] {
            assert!(matches!(
                verify(
                    system,
                    matrix(3, &wrong),
                    &coupling,
                    certificate,
                    output.evidence(classification)
                ),
                Err(ShellError::Solve(_)),
            ));
        }
        for (response, scalar) in [([q(2), q(7)], q(0)), ([q(2), q(0)], q(1))] {
            assert_eq!(
                verify(
                    system,
                    full,
                    &coupling,
                    certificate,
                    ShellEvidence::Compatible {
                        response: &response,
                        range_coordinates: &output.coordinates,
                        scalar,
                        negative_witness: None,
                    }
                ),
                Ok(None),
            );
        }
    });
}

#[test]
fn empty_predecessor_reduces_to_the_actual_scalar() {
    with_predecessor(matrix(0, &[]), |system, certificate| {
        for (scalar, expected) in [
            (q(-2), inertia(0, 1, 0)),
            (q(0), inertia(0, 0, 1)),
            (q(3), inertia(1, 0, 0)),
        ] {
            let entries = [scalar];
            let full = matrix(1, &entries);
            let mut output = ShellWitnesses::new(0, 0);
            let classification = construct(system, full, &[], certificate, &mut output).unwrap();
            assert_eq!(classification.inertia, expected);
            assert_eq!(classification.branch, ShellBranch::Compatible { scalar });
            assert_eq!(
                verify(
                    system,
                    full,
                    &[],
                    certificate,
                    output.evidence(classification)
                ),
                Ok(Some(classification)),
            );
        }
    });
}

const EMPTY: RegularShellEntry = RegularShellEntry {
    scalar: Q::ZERO,
    determinant: Q::ONE,
    inertia: inertia(0, 0, 0),
};

#[test]
fn regular_ledger_matches_independent_prefix_determinants_and_inertia() {
    let entries = [2, 4, 2, 4, 5, 1, 2, 1, -6].map(q);
    let full = matrix(3, &entries);
    let mut output = [EMPTY; 3];
    let mut scratch = [Q::ZERO; 12];
    regular_shell_ledger(full, &mut output, &mut scratch).unwrap();
    let expected = reference("REF-P21C-REGULAR-LEDGER");
    let inertias = output.map(|entry| {
        let value = entry.inertia;
        comma_separated([value.positive, value.negative, value.zero])
    });
    assert_eq!(
        expected,
        [
            comma_separated(output.map(|entry| entry.scalar)),
            comma_separated(output.map(|entry| entry.determinant)),
            inertias.join(";"),
        ]
    );
    println!("RUST_REFERENCE_CASE REF-P21C-REGULAR-LEDGER: PASS");
    for order in 1..=3 {
        let mut entries = Vec::new();
        for i in 0..order {
            entries.extend((0..order).map(|j| full.get(i, j).unwrap()));
        }
        let prefix = matrix(order, &entries);
        let mut determinant_scratch = vec![0; determinant_workspace_size(order).unwrap()];
        assert_eq!(
            determinant_with_workspace(prefix, &mut determinant_scratch),
            Ok(output[order - 1].determinant),
        );
        assert_eq!(
            with_congruence(prefix, |_, expected| expected),
            output[order - 1].inertia,
        );
    }
    assert_eq!(
        check_regular_shell_ledger(full, &output, &mut scratch),
        Ok(true)
    );
    output[2].inertia = inertia(3, 0, 0);
    assert_eq!(
        check_regular_shell_ledger(full, &output, &mut scratch),
        Ok(false)
    );
    assert_eq!(
        check_regular_shell_ledger(full, &output[..2], &mut scratch),
        Ok(false)
    );
}

#[test]
fn singular_prefix_and_overflow_leave_the_ledger_untouched() {
    let mut output = [EMPTY; 3];
    let mut scratch = [Q::ZERO; 12];
    for (entries, size, singular) in [
        (&[0, 1, 1, 0][..], 2, 1),
        (&[2, 0, 0, 0, 0, 1, 0, 1, 0][..], 3, 2),
    ] {
        let entries: Vec<_> = entries.iter().copied().map(q).collect();
        let full = matrix(size, &entries);
        assert_eq!(with_congruence(full, |_, found| found.zero), 0);
        assert_eq!(
            regular_shell_ledger(full, &mut output[..size], &mut scratch),
            Err(ShellError::SingularPrefix { order: singular }),
        );
        assert_eq!(output, [EMPTY; 3]);
    }
    let overflow = [q(i128::MAX), q(0), q(0), q(2)];
    assert_eq!(
        regular_shell_ledger(matrix(2, &overflow), &mut output[..2], &mut scratch),
        Err(ShellError::Arithmetic(WideError::Overflow)),
    );
    assert_eq!(output, [EMPTY; 3]);
    let identity = [q(1), q(0), q(0), q(1)];
    assert_eq!(
        regular_shell_ledger(matrix(2, &identity), &mut output[..2], &mut scratch[..5]),
        Err(ShellError::DimensionMismatch),
    );
    let asymmetric = [q(1), q(1), q(0), q(1)];
    assert_eq!(
        regular_shell_ledger(matrix(2, &asymmetric), &mut output[..2], &mut scratch),
        Err(ShellError::NotSymmetric),
    );
    assert_eq!(
        regular_shell_ledger(matrix(0, &[]), &mut [], &mut []),
        Ok(())
    );
    assert_eq!(output, [EMPTY; 3]);
}

#[test]
fn paper_xxvi_frame_ratios_use_the_actual_gram_determinants() {
    let mut frame = [EMPTY; 2];
    let mut gram = [EMPTY; 2];
    let mut physical = [EMPTY; 2];
    let mut scratch = vec![Q::ZERO; regular_shell_workspace_size(2).unwrap()];
    regular_shell_ledger(matrix(2, &[8, 0, 0, -75].map(q)), &mut frame, &mut scratch).unwrap();
    regular_shell_ledger(matrix(2, &[4, 0, 0, 25].map(q)), &mut gram, &mut scratch).unwrap();
    regular_shell_ledger(
        matrix(2, &[2, 0, 0, -3].map(q)),
        &mut physical,
        &mut scratch,
    )
    .unwrap();
    assert_eq!(frame.map(|entry| entry.determinant), [q(8), q(-600)]);
    assert_eq!(gram.map(|entry| entry.determinant), [q(4), q(100)]);
    assert_eq!(gram[1].inertia, inertia(2, 0, 0));
    let corrected = frame[1]
        .determinant
        .checked_mul(gram[0].determinant)
        .unwrap()
        .checked_div(
            frame[0]
                .determinant
                .checked_mul(gram[1].determinant)
                .unwrap(),
        )
        .unwrap();
    assert_eq!(frame[1].scalar, q(-75));
    assert_eq!(corrected, physical[1].scalar);
    assert_eq!(corrected, q(-3));
}
