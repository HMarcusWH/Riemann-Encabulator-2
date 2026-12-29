use riemann_encabulator::{
    elimination::{RankCertificate, RankWorkspace},
    inertia::{CongruenceCertificate, PivotBlock},
};
use riemann_encabulator_exact_complex::{
    inertia::{check_hermitian_inertia, Inertia},
    laplace::{LaplaceBasis, LaplaceNode, LaplaceNodes},
    linear::{
        check_inconsistency, check_krylov_span, check_solution, is_cyclic_with_workspace,
        prepare_solve, solve_into, solve_workspace_size, KrylovCertificate, KrylovStart,
        SolveOutcome,
    },
    matrix::{
        check_conjugate_pair_coordinates, conjugate_pair_map_into, ComplexMatrix, SymmetricMatrix,
    },
    poles::{
        check_complex_pole_jets, complex_pole_jets_into, group_complex_poles_into, ComplexPoleTerm,
        GroupedComplexPoles,
    },
    GaussianRational as G, HermitianMatrix, Rational128 as Q, WideError,
};

fn z(a: i128, b: i128) -> G {
    G::new(Q::from_i128(a), Q::from_i128(b))
}

fn fraction(a: i128, b: i128, denominator: i128) -> G {
    G::new(
        Q::new(a, denominator).unwrap(),
        Q::new(b, denominator).unwrap(),
    )
}

#[test]
fn rectangular_realification_preserves_complex_orientation() {
    let source = [z(1, 2), z(3, -4)];
    let matrix = ComplexMatrix::new(1, 2, &source).unwrap();
    let mut real = [Q::ZERO; 8];
    let actual = matrix.realification_into(&mut real).unwrap();
    assert_eq!((actual.rows(), actual.cols()), (2, 4));
    assert_eq!(real, [1, 3, -2, 4, 2, -4, 1, 3].map(Q::from_i128));
    let mut transformed = [G::ZERO; 2];
    matrix.transpose_into(&mut transformed).unwrap();
    assert_eq!(transformed, source);
    matrix.adjoint_into(&mut transformed).unwrap();
    assert_eq!(transformed, [z(1, -2), z(3, 4)]);
    let impossible = [z(1, i128::MIN)];
    let mut untouched = [Q::ONE; 4];
    assert!(matches!(
        ComplexMatrix::new(1, 1, &impossible)
            .unwrap()
            .realification_into(&mut untouched),
        Err(WideError::Overflow)
    ));
    assert_eq!(untouched, [Q::ONE; 4]);
}

#[test]
fn prepared_rhs_batches_keep_the_original_equations() {
    let needed = solve_workspace_size(2, 2).unwrap();
    for singular in [false, true] {
        let entries = [G::I, G::ONE, G::ZERO, if singular { G::ZERO } else { G::I }];
        let matrix = ComplexMatrix::new(2, 2, &entries).unwrap();
        for count in [1, 16, 64] {
            let mut integers = vec![0; needed.integers];
            let mut indices = vec![0; needed.indices];
            let mut rationals = vec![Q::ZERO; needed.rationals];
            let mut prepared = prepare_solve(
                matrix,
                RankWorkspace {
                    integers: &mut integers,
                    indices: &mut indices,
                    rationals: &mut rationals,
                },
            )
            .unwrap();
            let mut x = [G::ONE; 2];
            let mut y = [G::ONE; 2];
            assert!(prepared.solve_into(&[], &mut x, &mut y).is_err());
            for i in 0..count {
                let rhs = [z(i, 2 - i), z(0, i % 2)];
                let (old_x, old_y) = (x, y);
                let outcome = prepared.solve_into(&rhs, &mut x, &mut y).unwrap();
                if singular && i % 2 == 1 {
                    assert_eq!(outcome, SolveOutcome::Inconsistent);
                    assert!(check_inconsistency(matrix, &rhs, &y).unwrap());
                    assert_eq!(x, old_x);
                } else {
                    assert_eq!(outcome, SolveOutcome::Consistent);
                    assert!(check_solution(matrix, &rhs, &x).unwrap());
                    assert_eq!(y, old_y);
                }
            }
        }
    }
}

#[test]
fn original_coordinate_solution_and_left_obstruction_can_be_replayed() {
    let entries = [z(1, 1), z(2, -1), z(0, -1), z(3, 0)];
    let matrix = ComplexMatrix::new(2, 2, &entries).unwrap();
    let rhs = [z(1, 8), z(-2, 4)];
    let mut solution = [G::ZERO; 2];
    let mut witness = [G::I; 2];
    let needed = solve_workspace_size(2, 2).unwrap();
    let mut integers = vec![0; needed.integers];
    let mut indices = vec![0; needed.indices];
    let mut rationals = vec![Q::ZERO; needed.rationals];
    let status = solve_into(
        matrix,
        &rhs,
        &mut solution,
        &mut witness,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .unwrap();
    assert_eq!(status, SolveOutcome::Consistent);
    assert_eq!(solution, [z(2, 1), z(-1, 2)]);
    assert_eq!(witness, [G::I; 2]);
    assert!(check_solution(matrix, &rhs, &solution).unwrap());
    assert!(!check_solution(matrix, &[z(2, 8), z(-2, 4)], &solution).unwrap());

    let entries = [G::ONE, G::I];
    let matrix = ComplexMatrix::new(2, 1, &entries).unwrap();
    let mut solution = [G::I];
    let rhs = [G::ONE, G::ONE];
    let status = solve_into(
        matrix,
        &rhs,
        &mut solution,
        &mut witness,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .unwrap();
    assert_eq!(status, SolveOutcome::Inconsistent);
    assert_eq!(solution, [G::I]);
    assert!(check_inconsistency(matrix, &rhs, &witness).unwrap());
    assert!(check_inconsistency(matrix, &rhs, &[G::I, G::ONE]).unwrap());
    assert!(!check_inconsistency(matrix, &rhs, &[z(0, -1), G::ONE]).unwrap());
    assert!(!check_inconsistency(matrix, &rhs, &[G::ZERO; 2]).unwrap());
}

#[test]
fn determinant_checks_distinguish_the_two_krylov_starts() {
    let entries = [G::ZERO, G::I, G::ZERO, G::ZERO];
    let matrix = ComplexMatrix::new(2, 2, &entries).unwrap();
    let seed = [G::ZERO, G::ONE];
    let mut powers = [G::ZERO; 4];
    let mut complex = [G::ZERO; 4];
    let mut real = [Q::ZERO; 16];
    let mut integer = [0; 16];
    assert!(is_cyclic_with_workspace(
        matrix,
        &seed,
        KrylovStart::Vector,
        &mut powers,
        &mut complex,
        &mut real,
        &mut integer,
    )
    .unwrap());
    assert_eq!(powers, [G::ZERO, G::I, G::ONE, G::ZERO]);
    assert!(!is_cyclic_with_workspace(
        matrix,
        &seed,
        KrylovStart::Image,
        &mut powers,
        &mut complex,
        &mut real,
        &mut integer,
    )
    .unwrap());

    let first = [G::I, G::ZERO];
    let mut certificate = KrylovCertificate {
        basis: ComplexMatrix::new(2, 1, &first).unwrap(),
        closing_relation: &[G::ZERO],
        realified_rank: RankCertificate {
            row_indices: &[0, 2],
            column_indices: &[0, 1],
            coefficients: &[],
        },
    };
    let mut minor = [Q::ZERO; 4];
    assert!(check_krylov_span(
        matrix,
        &seed,
        KrylovStart::Image,
        certificate,
        &mut complex,
        &mut real,
        &mut minor,
    )
    .unwrap());
    assert!(!check_krylov_span(
        matrix,
        &seed,
        KrylovStart::Vector,
        certificate,
        &mut complex,
        &mut real,
        &mut minor,
    )
    .unwrap());
    certificate.closing_relation = &[G::ONE];
    assert!(!check_krylov_span(
        matrix,
        &seed,
        KrylovStart::Image,
        certificate,
        &mut complex,
        &mut real,
        &mut minor,
    )
    .unwrap());
}

#[test]
fn gram_and_symmetric_pullback_check_original_entries_and_pairing() {
    let samples = [G::ONE, G::I, G::I, z(2, 1)];
    let matrix = ComplexMatrix::new(2, 2, &samples).unwrap();
    let mut values = [G::ZERO; 4];
    assert!(matrix
        .check_gram(matrix.gram_into(&mut values).unwrap())
        .unwrap());
    assert_eq!(values, [z(2, 0), z(1, -1), z(1, 1), z(6, 0)]);
    let wrong = [z(2, 0), z(1, 1), z(1, -1), z(6, 0)];
    assert!(!matrix
        .check_gram(HermitianMatrix::new(2, &wrong).unwrap())
        .unwrap());

    let identity = [G::ONE, G::ZERO, G::ZERO, G::ONE];
    let symmetric = SymmetricMatrix::new(2, &identity).unwrap();
    let hermitian = HermitianMatrix::new(2, &identity).unwrap();
    let mut transform = [G::ZERO; 4];
    let transform = conjugate_pair_map_into(0, 1, &mut transform).unwrap();
    let mut real_coordinates = [G::ZERO; 2];
    transform
        .apply_into(&[z(1, 2), z(1, -2)], &mut real_coordinates)
        .unwrap();
    assert_eq!(real_coordinates, [G::ONE, z(2, 0)]);
    let coordinates = [Q::ONE, Q::from_i128(2)];
    assert!(check_conjugate_pair_coordinates(0, &[z(1, 2), z(1, -2)], &coordinates).unwrap());
    assert!(!check_conjugate_pair_coordinates(0, &[z(1, 2), z(1, 2)], &coordinates).unwrap());
    let mut transposed = [G::ZERO; 4];
    let mut adjoint = [G::ZERO; 4];
    let mut scratch = [G::ZERO; 2];
    let bilinear = symmetric
        .pullback_into(transform, &mut transposed, &mut scratch)
        .unwrap();
    assert!(symmetric
        .check_pullback(transform, bilinear, &mut scratch)
        .unwrap());
    let sesquilinear = hermitian
        .pullback_into(transform, &mut adjoint, &mut scratch)
        .unwrap();
    assert!(hermitian
        .check_pullback(transform, sesquilinear, &mut scratch)
        .unwrap());
    let half = fraction(1, 0, 2);
    assert_eq!(transposed, [G::ZERO, half, half, G::ZERO]);
    assert_eq!(adjoint, [half, G::ZERO, G::ZERO, half]);
    assert!(!symmetric
        .check_pullback(
            transform,
            SymmetricMatrix::new(2, &adjoint).unwrap(),
            &mut scratch,
        )
        .unwrap());
}

#[test]
fn laplace_gram_uses_conjugation_and_tracks_the_factorial_convention() {
    let nodes = [
        LaplaceNode {
            frequency: z(1, 1),
            multiplicity: 1,
        },
        LaplaceNode {
            frequency: z(2, -1),
            multiplicity: 1,
        },
    ];
    let laplace = LaplaceNodes::new(&nodes).unwrap();
    let mut output = [G::ZERO; 4];
    let gram = laplace
        .gram_into(LaplaceBasis::Monomial, &mut output)
        .unwrap();
    assert!(laplace.check_gram(LaplaceBasis::Monomial, gram).unwrap());
    assert_eq!(
        output,
        [
            fraction(1, 0, 2),
            fraction(3, 2, 13),
            fraction(3, -2, 13),
            fraction(1, 0, 4)
        ]
    );

    // The independently expanded 2x2 determinant is 1/8 - 1/13.
    assert_eq!(laplace.determinant(LaplaceBasis::Monomial), Q::new(5, 104));
    let nodes = [LaplaceNode {
        frequency: z(1, 1),
        multiplicity: 3,
    }];
    let laplace = LaplaceNodes::new(&nodes).unwrap();
    let mut output = [G::ZERO; 9];
    let gram = laplace
        .gram_into(LaplaceBasis::FactorialNormalized, &mut output)
        .unwrap();
    assert!(laplace
        .check_gram(LaplaceBasis::FactorialNormalized, gram)
        .unwrap());
    assert!(!laplace.check_gram(LaplaceBasis::Monomial, gram).unwrap());
    assert_eq!(gram.as_matrix().get(2, 2), Some(fraction(3, 0, 16)));
    assert_eq!(laplace.determinant(LaplaceBasis::Monomial), Q::new(1, 128));
    assert_eq!(
        laplace.determinant(LaplaceBasis::FactorialNormalized),
        Q::new(1, 512)
    );
    assert!(LaplaceNodes::new(&[nodes[0], nodes[0]]).is_err());
    assert!(LaplaceNodes::new(&[LaplaceNode {
        frequency: G::I,
        multiplicity: 1
    }])
    .is_err());
}

#[test]
fn complex_pole_jets_handle_higher_orders_cancellations_and_signs() {
    let original = ComplexPoleTerm {
        pole: G::I,
        order: 2,
        coefficient: G::ONE,
    };
    let cancellation = ComplexPoleTerm {
        coefficient: z(-1, 0),
        ..original
    };
    let center = z(1, 1);
    let mut output = [G::ZERO; 4];
    let terms = [original];
    let grouped = GroupedComplexPoles::new(&terms).unwrap();
    complex_pole_jets_into(grouped, center, &mut output).unwrap();
    assert_eq!(output, [G::ONE, z(-2, 0), z(3, 0), z(-4, 0)]);
    let mut scratch = [G::ZERO; 4];
    assert!(check_complex_pole_jets(grouped, center, &output, &mut scratch).unwrap());
    output[2] = G::ZERO;
    assert!(!check_complex_pole_jets(grouped, center, &output, &mut scratch).unwrap());
    assert_eq!(
        complex_pole_jets_into(grouped, G::I, &mut output),
        Err(WideError::DivisionByZero)
    );

    let nonreal = ComplexPoleTerm {
        pole: G::ZERO,
        order: 1,
        coefficient: G::ONE,
    };
    let mut grouped_buffer = [original; 3];
    let grouped =
        group_complex_poles_into(&[original, cancellation, nonreal], &mut grouped_buffer).unwrap();
    assert_eq!(grouped.terms(), &[nonreal]);
    complex_pole_jets_into(grouped, G::I, &mut output).unwrap();
    assert_eq!(output, [z(0, -1), G::ONE, G::I, z(-1, 0)]);
}

#[test]
fn hermitian_inertia_is_bound_to_the_actual_realification() {
    let source = [z(-2, 0)];
    let form = HermitianMatrix::new(1, &source).unwrap();
    let mut real = [Q::ZERO; 4];
    let actual = form.realification_into(&mut real).unwrap();
    let lower = [Q::ONE, Q::ZERO, Q::ZERO, Q::ONE];
    let pivots = [PivotBlock::Scalar(Q::from_i128(-2)); 2];
    let certificate = CongruenceCertificate {
        permutation: &[0, 1],
        lower: &lower,
        pivots: &pivots,
    };
    let mut rationals = [Q::ZERO; 4];
    let mut integers = [0; 4];
    let mut indices = [0; 4];
    let mut verify = |candidate| {
        check_hermitian_inertia(
            form,
            candidate,
            certificate,
            RankWorkspace {
                rationals: &mut rationals,
                integers: &mut integers,
                indices: &mut indices,
            },
        )
    };
    assert_eq!(
        verify(actual).unwrap(),
        Some(Inertia {
            positive: 0,
            negative: 1,
            zero: 0
        })
    );
    let substituted =
        riemann_encabulator_exact_complex::Rational128Matrix::new(2, 2, &lower).unwrap();
    assert_eq!(verify(substituted).unwrap(), None);
}

#[test]
fn indexed_complex_pole_grouping_preserves_first_seen_keys_and_cancellation() {
    use riemann_encabulator_exact_complex::poles::group_complex_poles_indexed_into;
    let pole = |key, order, value| ComplexPoleTerm {
        pole: z(key, 0),
        order,
        coefficient: z(value, 0),
    };
    let terms = [
        pole(8, 2, 5),
        pole(-1, 1, 3),
        pole(2, 1, 9),
        pole(8, 2, -5),
        pole(-1, 1, -1),
        pole(2, 2, 1),
    ];
    let mut simple = [pole(0, 0, 0); 6];
    let mut indexed = simple;
    let actual = group_complex_poles_indexed_into(&terms, &mut indexed, &mut [0; 6]).unwrap();
    let expected = group_complex_poles_into(&terms, &mut simple).unwrap();
    assert_eq!(actual.terms(), expected.terms());
    assert_eq!(
        actual.terms(),
        [pole(-1, 1, 2), pole(2, 1, 9), pole(2, 2, 1)]
    );
}

#[test]
#[ignore = "measure prepared setup, solve-only and direct residual checks in release mode"]
fn measure_prepared_complex() {
    use std::{hint::black_box, time::Instant};
    let size = solve_workspace_size(4, 4).unwrap();
    let mut integers = vec![0; size.integers];
    let mut indices = vec![0; size.indices];
    let mut rationals = vec![Q::ZERO; size.rationals];
    let mut a = [G::ZERO; 16];
    for i in 0..4 {
        a[i * 5] = G::I;
        if i > 0 {
            a[i * 4 + i - 1] = G::ONE;
        }
    }
    for singular in [false, true] {
        if singular {
            a[12..].fill(G::ZERO);
        }
        let matrix = ComplexMatrix::new(4, 4, &a).unwrap();
        for n in [1, 16, 64] {
            let rhs: Vec<_> = (0..n)
                .map(|i| [z(1, i), z(i, -1), G::ONE, z(i % 2, 0)])
                .collect();
            let mut out = vec![([G::ZERO; 4], [G::ZERO; 4], SolveOutcome::Consistent); n as usize];
            let setup = Instant::now();
            let mut prepared = prepare_solve(
                black_box(matrix),
                RankWorkspace {
                    integers: &mut integers,
                    indices: &mut indices,
                    rationals: &mut rationals,
                },
            )
            .unwrap();
            let setup = setup.elapsed();
            let solve = Instant::now();
            for (b, (x, y, status)) in rhs.iter().zip(&mut out) {
                *status = prepared.solve_into(black_box(b), x, y).unwrap();
            }
            let solve = solve.elapsed();
            let check = Instant::now();
            for (b, (x, y, status)) in rhs.iter().zip(&out) {
                assert!(match status {
                    SolveOutcome::Consistent => check_solution(matrix, b, x),
                    SolveOutcome::Inconsistent => check_inconsistency(matrix, b, y),
                }
                .unwrap());
            }
            let check = check.elapsed();
            let repeated = Instant::now();
            for (b, (x, y, status)) in rhs.iter().zip(&out) {
                let mut sol = [G::ZERO; 4];
                let mut obs = [G::ZERO; 4];
                let direct = solve_into(
                    black_box(matrix),
                    b,
                    &mut sol,
                    &mut obs,
                    RankWorkspace {
                        integers: &mut integers,
                        indices: &mut indices,
                        rationals: &mut rationals,
                    },
                )
                .unwrap();
                assert_eq!((direct, sol, obs), (*status, *x, *y));
            }
            eprintln!("singular={singular}, n={n}, setup={setup:?}, solve={solve:?}, replay={check:?}, repeated={:?}", repeated.elapsed());
        }
    }
}
