use riemann_encabulator::{
    observations::{
        check_krylov_span, krylov_span_into, krylov_workspace_size, KrylovCertificate,
        KrylovOutput, KrylovSpan, KrylovStart, KrylovWorkspace, ObservationError,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn q(input: &str) -> Q {
    let (n, d) = input.split_once('/').unwrap_or((input, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn values(input: &str) -> Vec<Q> {
    if input == "-" {
        Vec::new()
    } else {
        input.split(',').map(q).collect()
    }
}

fn matrix(rows: usize, columns: usize, values: &[Q]) -> Matrix<'_> {
    Matrix::new(rows, columns, values).unwrap()
}

fn with_span<T>(
    k: Matrix<'_>,
    e: &[Q],
    start: KrylovStart,
    run: impl FnOnce(KrylovSpan<'_>) -> T,
) -> T {
    let need = krylov_workspace_size(k.rows()).unwrap();
    let mut basis = vec![q("91"); need.square];
    let mut gram = vec![q("92"); need.square];
    let mut relation = vec![q("93"); need.vector];
    let mut pivots = vec![usize::MAX; need.vector];
    let mut rationals = vec![q("94"); need.rational_scratch];
    let mut indices = vec![usize::MAX; need.vector];
    run(krylov_span_into(
        k,
        e,
        start,
        KrylovOutput {
            basis_columns: &mut basis,
            gram: &mut gram,
            relation: &mut relation,
            pivot_rows: &mut pivots,
        },
        KrylovWorkspace {
            rationals: &mut rationals,
            indices: &mut indices,
        },
    )
    .unwrap())
}

fn verified(
    k: Matrix<'_>,
    e: &[Q],
    start: KrylovStart,
    certificate: KrylovCertificate<'_>,
) -> bool {
    let rank = certificate.basis.cols();
    let mut rationals = vec![Q::ZERO; rank * rank];
    let mut indices = vec![usize::MAX; rank];
    check_krylov_span(
        k,
        e,
        start,
        certificate,
        KrylovWorkspace {
            rationals: &mut rationals,
            indices: &mut indices,
        },
    )
    .unwrap()
    .is_some()
}

#[test]
fn s08_fraction_krylov_cases() {
    for line in include_str!("data/s08.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [key, order, matrix_entries, initial, start, rank, basis, gram, relation] =
            fields.as_slice()
        else {
            panic!("bad S08 fixture");
        };
        let n: usize = order.parse().unwrap();
        let data = values(matrix_entries);
        let k = matrix(n, n, &data);
        let initial = values(initial);
        let start = match *start {
            "V" => KrylovStart::Vector,
            "I" => KrylovStart::Image,
            _ => panic!("wrong start"),
        };
        with_span(k, &initial, start, |span| {
            let r = rank.parse().unwrap();
            assert_eq!(span.rank(), r, "{key}");
            assert_eq!(span.start(), start, "{key}");
            assert_eq!(span.is_cyclic(), n == r, "{key}");
            let cert = span.certificate();
            let expected_basis = values(basis);
            let expected_gram = values(gram);
            assert_eq!((cert.basis.rows(), cert.basis.cols()), (n, r), "{key}");
            assert_eq!((cert.gram.rows(), cert.gram.cols()), (r, r), "{key}");
            for col in 0..r {
                for row in 0..n {
                    assert_eq!(
                        cert.basis.get(row, col),
                        Some(expected_basis[col * n + row]),
                        "{key}"
                    );
                }
                for row in 0..r {
                    assert_eq!(
                        cert.gram.get(row, col),
                        Some(expected_gram[row * r + col]),
                        "{key}"
                    );
                }
            }
            assert_eq!(cert.relation, values(relation), "{key}");
            assert!(verified(k, &initial, start, cert), "{key}");
        });
        println!("RUST_REFERENCE_CASE {key}: PASS");
    }
}

#[test]
fn singular_nilpotent_shift_distinguishes_starting_powers() {
    let data = [Q::ZERO, Q::ONE, Q::ZERO, Q::ZERO];
    let k = matrix(2, 2, &data);
    let e = [Q::ZERO, Q::ONE];
    with_span(k, &e, KrylovStart::Vector, |span| {
        assert!(span.is_cyclic());
        assert_eq!(span.rank(), 2);
        let cert = span.certificate();
        assert_eq!(cert.basis.get(1, 0), Some(Q::ONE));
        assert_eq!(cert.basis.get(0, 1), Some(Q::ONE));
        assert!(!verified(k, &e, KrylovStart::Image, cert));
        assert!(!verified(k.transpose(), &e, KrylovStart::Vector, cert));
    });
    with_span(k, &e, KrylovStart::Image, |span| {
        assert!(!span.is_cyclic());
        assert_eq!(span.rank(), 1);
        assert_eq!(span.certificate().relation, &[Q::ZERO]);
        assert_eq!(span.certificate().basis.get(0, 0), Some(Q::ONE));
    });
}

#[test]
fn repeated_eigenvalue_jordan_block_can_be_cyclic() {
    let data = [q("2"), Q::ONE, Q::ZERO, q("2")];
    let k = matrix(2, 2, &data);
    let e = [Q::ZERO, Q::ONE];
    for start in [KrylovStart::Vector, KrylovStart::Image] {
        with_span(k, &e, start, |span| {
            assert!(span.is_cyclic());
            assert_eq!(span.certificate().relation, &[q("-4"), q("4")]);
        });
    }
}

#[test]
fn early_arrest_avoids_unneeded_higher_power_overflow() {
    let mut data = [Q::ZERO; 16];
    let large = Q::from_i128(1 << 80);
    data[0] = large;
    let k = matrix(4, 4, &data);
    let e = [Q::ONE, Q::ZERO, Q::ZERO, Q::ZERO];
    assert_eq!(large.checked_mul(large), Err(WideError::Overflow));
    with_span(k, &e, KrylovStart::Vector, |span| {
        assert_eq!(span.rank(), 1);
        assert_eq!(span.certificate().gram.get(0, 0), Some(Q::ONE));
        assert_eq!(span.certificate().relation, &[large]);
    });
    with_span(k, &[Q::ZERO; 4], KrylovStart::Image, |span| {
        assert_eq!(span.rank(), 0);
        assert!(!span.is_cyclic());
    });
}

#[test]
fn checker_rejects_bad_gram_minor_and_closing_relation() {
    let data = [q("2"), Q::ZERO, Q::ZERO, q("3")];
    let k = matrix(2, 2, &data);
    let e = [Q::ONE, Q::ONE];
    with_span(k, &e, KrylovStart::Vector, |span| {
        let cert = span.certificate();
        assert_eq!(cert.relation, &[q("-6"), q("5")]);
        let bad_gram = [q("2"), q("5"), q("4"), q("13")];
        for forged in [
            KrylovCertificate {
                gram: matrix(2, 2, &bad_gram),
                ..cert
            },
            KrylovCertificate {
                pivot_rows: &[0, 0],
                ..cert
            },
            KrylovCertificate {
                relation: &[q("-5"), q("5")],
                ..cert
            },
        ] {
            assert!(!verified(k, &e, KrylovStart::Vector, forged));
        }
    });
}

#[test]
fn checker_rejects_incomplete_dependent_or_unrelated_invariant_bases() {
    let e = [Q::ONE, Q::ZERO];
    let identity_data = [Q::ONE, Q::ZERO, Q::ZERO, Q::ONE];
    let identity = matrix(2, 2, &identity_data);
    let forged = KrylovCertificate {
        basis: identity,
        gram: identity,
        relation: &[Q::ZERO, Q::ONE],
        pivot_rows: &[0, 1],
    };
    // Both columns form an invariant basis, but the second column is not
    // the next generated iterate of the supplied start.
    assert!(!verified(identity, &e, KrylovStart::Vector, forged));

    let repeated = [Q::ONE, Q::ONE, Q::ZERO, Q::ZERO];
    let dependent = KrylovCertificate {
        basis: matrix(2, 2, &repeated),
        gram: matrix(2, 2, &[Q::ONE; 4]),
        relation: &[Q::ONE, Q::ZERO],
        pivot_rows: &[0, 1],
    };
    // Here all iterate equations and the Gram hold; independence fails.
    assert!(!verified(identity, &e, KrylovStart::Vector, dependent));

    let shift_data = [Q::ZERO, Q::ZERO, Q::ONE, Q::ZERO];
    let shift = matrix(2, 2, &shift_data);
    let incomplete = KrylovCertificate {
        basis: matrix(2, 1, &e),
        gram: matrix(1, 1, &[Q::ONE]),
        relation: &[Q::ZERO],
        pivot_rows: &[0],
    };
    assert!(!verified(shift, &e, KrylovStart::Vector, incomplete));
    let missing = KrylovCertificate {
        basis: matrix(2, 0, &[]),
        gram: matrix(0, 0, &[]),
        relation: &[],
        pivot_rows: &[],
    };
    assert!(!verified(identity, &e, KrylovStart::Vector, missing));
}

#[test]
fn shape_and_workspace_checks_precede_writes() {
    let data = [Q::ONE, Q::ZERO, Q::ZERO, Q::ONE];
    let k = matrix(2, 2, &data);
    let e = [Q::ONE, Q::ZERO];
    let mut basis = [q("10"); 4];
    let mut gram = [q("10"); 4];
    let mut relation = [q("10"); 2];
    let mut pivots = [usize::MAX; 2];
    let mut rationals = [q("10"); 9];
    let mut indices = [usize::MAX; 2];
    for (input, failure) in [
        (&e[..1], ObservationError::DimensionMismatch),
        (&e, ObservationError::InsufficientWorkspace),
    ] {
        assert!(matches!(
            krylov_span_into(
                k,
                input,
                KrylovStart::Vector,
                KrylovOutput {
                    basis_columns: &mut basis,
                    gram: &mut gram,
                    relation: &mut relation,
                    pivot_rows: &mut pivots,
                },
                KrylovWorkspace {
                    rationals: &mut rationals,
                    indices: &mut indices,
                },
            ),
            Err(error) if error == failure
        ));
    }
    assert_eq!(basis, [q("10"); 4]);
    assert_eq!(gram, [q("10"); 4]);
    assert_eq!(relation, [q("10"); 2]);
    assert_eq!(rationals, [q("10"); 9]);
    assert_eq!(pivots, [usize::MAX; 2]);
    assert_eq!(indices, [usize::MAX; 2]);
    assert_eq!(
        krylov_workspace_size(usize::MAX),
        Err(ObservationError::Arithmetic(WideError::Overflow))
    );
}

#[test]
fn compact_krylov_workspace_requires_verified_closure_at_the_cap() {
    fn rank_with_one_slot(data: &[Q; 9], initial: &[Q; 3]) -> Result<usize, ObservationError> {
        krylov_span_into(
            matrix(3, 3, data),
            initial,
            KrylovStart::Vector,
            KrylovOutput {
                basis_columns: &mut [Q::ZERO; 3],
                gram: &mut [Q::ZERO],
                relation: &mut [Q::ZERO],
                pivot_rows: &mut [0],
            },
            KrylovWorkspace {
                rationals: &mut [Q::ZERO; 7],
                indices: &mut [0],
            },
        )
        .map(KrylovSpan::rank)
    }
    let initial = [Q::ONE, Q::ZERO, Q::ZERO];
    let closes = [2, 0, 0, 0, 1, 0, 0, 0, 1].map(Q::from_i128);
    let next_visible = [0, 0, 0, 1, 0, 0, 0, 1, 0].map(Q::from_i128);
    assert_eq!(rank_with_one_slot(&closes, &initial), Ok(1));
    assert_eq!(rank_with_one_slot(&closes, &[Q::ZERO; 3]), Ok(0));
    assert_eq!(
        rank_with_one_slot(&next_visible, &initial),
        Err(ObservationError::InsufficientWorkspace)
    );
}
