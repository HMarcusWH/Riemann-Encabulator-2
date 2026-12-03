use riemann_encabulator::elimination::{
    check_rank_certificate, determinant_2048_with_workspace, determinant_with_workspace,
    determinant_workspace_size, is_nonsingular_with_workspace, rank_with_certificate,
    rank_workspace_size, EliminationError, RankCertificate, RankRejection, RankVerdict,
    RankWorkspace, Scratch, Stage,
};
use riemann_encabulator::integer2048::Integer2048;
use riemann_encabulator::wide::{Rational128, Rational128Matrix};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn frac(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

#[test]
fn determinant_tracks_row_signs_and_original_row_scales() {
    let input = [Rational128::ZERO, frac(1, 2), frac(2, 3), frac(1, 5)];
    let matrix = Rational128Matrix::new(2, 2, &input).unwrap();
    let need = determinant_workspace_size(2).unwrap();
    let mut scratch = vec![0; need];
    let mut limbs = vec![Integer2048::ZERO; need];
    for view in [matrix, matrix.transpose()] {
        assert_eq!(
            determinant_with_workspace(view, &mut scratch),
            Ok(frac(-1, 3))
        );
        let wide = determinant_2048_with_workspace(view, &mut limbs).unwrap();
        assert_eq!(wide.to_string(), "-1/3");
        assert_eq!(wide.numerator().to_i128(), Some(-1));
        assert_eq!(wide.denominator().to_i128(), Some(3));
        assert_eq!(is_nonsingular_with_workspace(view, &mut scratch), Ok(true));
    }
}

#[test]
fn determinant_shape_and_empty_rank_conventions() {
    let empty = Rational128Matrix::new(0, 0, &[]).unwrap();
    assert_eq!(
        determinant_with_workspace(empty, &mut []),
        Ok(Rational128::ONE)
    );
    assert_eq!(is_nonsingular_with_workspace(empty, &mut []), Ok(true));
    let tall_empty = Rational128Matrix::new(usize::MAX, 0, &[]).unwrap();
    assert_eq!(
        determinant_with_workspace(tall_empty, &mut []),
        Err(EliminationError::NotSquare)
    );
    for rectangular in [tall_empty, tall_empty.transpose()] {
        let rank = rank_with_certificate(
            rectangular,
            RankWorkspace {
                integers: &mut [],
                indices: &mut [],
                rationals: &mut [],
            },
        )
        .unwrap();
        assert_eq!(rank.rank(), 0);
        assert_eq!(
            check_rank_certificate(rectangular, rank, &mut []),
            Ok(RankVerdict::Verified)
        );
    }
    assert_eq!(
        determinant_workspace_size(usize::MAX),
        Err(EliminationError::SizeOverflow)
    );
    assert_eq!(
        rank_workspace_size(usize::MAX, 1),
        Err(EliminationError::SizeOverflow)
    );
}

#[test]
fn rank_skeleton_checks_skipped_columns_in_original_coordinates() {
    let input = [0, 1, 2, 1, 0, 2, 4, 0, 0, -1, -2, 3].map(integer);
    let matrix = Rational128Matrix::new(3, 4, &input).unwrap();
    let needed = rank_workspace_size(3, 4).unwrap();
    let mut numbers = vec![0; needed.integers];
    let mut indices = vec![0; needed.indices];
    let mut rationals = vec![Rational128::ZERO; needed.rationals];
    let exact = rank_with_certificate(
        matrix,
        RankWorkspace {
            integers: &mut numbers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .unwrap();
    assert_eq!(exact.row_indices, &[0, 1]);
    assert_eq!(exact.column_indices, &[1, 3]);
    assert_eq!(exact.coefficients, &([0, 2, 0, 0].map(integer)));
    let mut minor = [Rational128::ZERO; 4];
    assert_eq!(
        check_rank_certificate(matrix, exact, &mut minor),
        Ok(RankVerdict::Verified)
    );
    let mut changed = input;
    changed[10] = integer(-1);
    let tampered = Rational128Matrix::new(3, 4, &changed).unwrap();
    assert_eq!(
        check_rank_certificate(tampered, exact, &mut minor),
        Ok(RankVerdict::Rejected(RankRejection::ColumnSpan {
            row: 2,
            column: 2
        },))
    );
}

#[test]
fn verifier_rejects_false_upper_and_lower_bounds() {
    let identity = [1, 0, 0, 1].map(integer);
    let zero = [Rational128::ZERO; 4];
    let dependencies = [Rational128::ZERO];
    let witness = RankCertificate {
        row_indices: &[0],
        column_indices: &[0],
        coefficients: &dependencies,
    };
    let mut scratch = [Rational128::ZERO];
    let identity = Rational128Matrix::new(2, 2, &identity).unwrap();
    assert_eq!(
        check_rank_certificate(identity, witness, &mut scratch),
        Ok(RankVerdict::Rejected(RankRejection::ColumnSpan {
            row: 1,
            column: 1
        },))
    );
    let zero = Rational128Matrix::new(2, 2, &zero).unwrap();
    assert_eq!(
        check_rank_certificate(zero, witness, &mut scratch),
        Ok(RankVerdict::Rejected(RankRejection::SingularMinor,))
    );
    let duplicate = RankCertificate {
        row_indices: &[0, 0],
        column_indices: &[0, 1],
        coefficients: &[],
    };
    assert_eq!(
        check_rank_certificate(identity, duplicate, &mut []),
        Ok(RankVerdict::Rejected(RankRejection::Indices,))
    );
    assert_eq!(
        check_rank_certificate(identity, witness, &mut []),
        Err(EliminationError::InsufficientWorkspace {
            scratch: Scratch::Rational,
            required: 1,
            available: 0
        },)
    );
}

#[test]
fn preflight_does_not_change_any_caller_scratch() {
    let entries = [1, 2, 2, 4].map(integer);
    let matrix = Rational128Matrix::new(2, 2, &entries).unwrap();
    let mut cells = [123; 4];
    let mut indices = [42; 4];
    let mut fractions = [integer(-123); 3];
    assert_eq!(
        rank_with_certificate(
            matrix,
            RankWorkspace {
                integers: &mut cells,
                indices: &mut indices,
                rationals: &mut fractions,
            }
        ),
        Err(EliminationError::InsufficientWorkspace {
            scratch: Scratch::Rational,
            required: 4,
            available: 3,
        })
    );
    assert_eq!(cells, [123; 4]);
    assert_eq!(indices, [42; 4]);
    assert_eq!(fractions, [integer(-123); 3]);
    assert_eq!(
        determinant_with_workspace(matrix, &mut cells),
        Err(EliminationError::InsufficientWorkspace {
            scratch: Scratch::Integer,
            required: 6,
            available: 4
        },)
    );
    assert_eq!(cells, [123; 4]);
    assert_eq!(
        determinant_with_workspace(matrix, &mut [0; 6]),
        Ok(Rational128::ZERO)
    );
}

#[test]
fn determinant_output_capacity_is_separate_from_rank() {
    let inverse_max = frac(1, i128::MAX);
    let input = [
        inverse_max,
        Rational128::ZERO,
        Rational128::ZERO,
        inverse_max,
    ];
    let matrix = Rational128Matrix::new(2, 2, &input).unwrap();
    assert_eq!(
        determinant_with_workspace(matrix, &mut [0; 6]),
        Err(EliminationError::Capacity(Stage::DeterminantRecovery),)
    );
    let mut limbs = [const { Integer2048::ZERO }; 6];
    let exact = determinant_2048_with_workspace(matrix, &mut limbs).unwrap();
    assert_eq!(exact.numerator(), &Integer2048::ONE);
    assert_eq!(exact.denominator().bits(), 254);
    assert_eq!(is_nonsingular_with_workspace(matrix, &mut [0; 4]), Ok(true));
    let mut indices = [0; 4];
    let mut scratch = [Rational128::ZERO; 4];
    let mut integers = [0; 4];
    let rank = rank_with_certificate(
        matrix,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut scratch,
        },
    )
    .unwrap();
    assert_eq!(rank.rank(), 2);
}

#[test]
fn wide_products_can_be_needed_for_a_small_exact_answer() {
    let n = 1_i128 << 100;
    let input = [n, n - 1, n + 1, n].map(integer);
    let matrix = Rational128Matrix::new(2, 2, &input).unwrap();
    assert_eq!(
        determinant_with_workspace(matrix, &mut [0; 6]),
        Err(EliminationError::Capacity(Stage::EliminationProduct),)
    );
    let mut limbs = [const { Integer2048::ZERO }; 6];
    assert_eq!(
        determinant_2048_with_workspace(matrix, &mut limbs)
            .unwrap()
            .to_string(),
        "1"
    );
    let min = Integer2048::from_i128(i128::MIN);
    assert!(min.is_negative());
    assert_eq!(min.to_i128(), Some(i128::MIN));
    assert_eq!(min.to_string(), i128::MIN.to_string());
}

#[test]
fn rational_back_substitution_does_not_square_a_single_large_pivot() {
    let input = [i128::MAX, i128::MAX].map(integer);
    let matrix = Rational128Matrix::new(1, 2, &input).unwrap();
    let mut integers = [0; 2];
    let mut indices = [0; 2];
    let mut rationals = [Rational128::ZERO; 2];
    let rank = rank_with_certificate(
        matrix,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .unwrap();
    assert_eq!(rank.rank(), 1);
    assert_eq!(rank.coefficients, &[Rational128::ONE]);
}
