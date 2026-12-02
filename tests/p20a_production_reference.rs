use riemann_encabulator::{
    elimination::{
        check_rank_certificate, determinant_2048_with_workspace, determinant_with_workspace,
        determinant_workspace_size, is_nonsingular_with_workspace, rank_with_certificate,
        rank_workspace_size, EliminationError, RankVerdict, RankWorkspace, Stage,
    },
    integer2048::Integer2048,
    wide::{Rational128, Rational128Matrix},
};

fn fraction(text: &str) -> Rational128 {
    let (numerator, denominator) = text.split_once('/').unwrap_or((text, "1"));
    Rational128::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn verify_rank(matrix: Rational128Matrix<'_>, expected: usize) {
    let need = rank_workspace_size(matrix.rows(), matrix.cols()).unwrap();
    let mut integers = vec![0; need.integers];
    let mut indices = vec![0; need.indices];
    let mut rationals = vec![Rational128::ZERO; need.rationals];
    let certificate = rank_with_certificate(
        matrix,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .unwrap();
    assert_eq!(certificate.rank(), expected);
    let mut independent_minor = vec![Rational128::ZERO; expected * expected];
    assert_eq!(
        check_rank_certificate(matrix, certificate, &mut independent_minor),
        Ok(RankVerdict::Verified)
    );
}

fn verify_square(
    matrix: Rational128Matrix<'_>,
    key: &str,
    determinant: &str,
    native: &str,
    rank: &str,
) {
    let need = determinant_workspace_size(matrix.rows()).unwrap();
    let mut integers = vec![0; need];
    let obtained = determinant_with_workspace(matrix, &mut integers);
    match native {
        "capacity" => assert!(matches!(obtained, Err(EliminationError::Capacity(_)))),
        "recovery-capacity" => assert_eq!(
            obtained,
            Err(EliminationError::Capacity(Stage::DeterminantRecovery))
        ),
        value => assert_eq!(obtained.unwrap().to_string(), value),
    }
    println!("RUST_REFERENCE_CASE REF-P20A-DET-NATIVE-{key}: PASS");
    let mut fixed = vec![Integer2048::ZERO; need];
    let checked = determinant_2048_with_workspace(matrix, &mut fixed).unwrap();
    assert_eq!(checked.to_string(), determinant);
    if key == "HILBERT-32" {
        assert_eq!(checked.numerator(), &Integer2048::ONE);
        assert_eq!(checked.denominator().bits(), 1966);
        assert_eq!(checked.denominator().to_i128(), None);
        assert_eq!(need, 1056);
    }
    println!("RUST_REFERENCE_CASE REF-P20A-DET-FIXED-{key}: PASS");
    if rank != "-" {
        assert_eq!(
            is_nonsingular_with_workspace(matrix, &mut integers),
            Ok(determinant != "0")
        );
        println!("RUST_REFERENCE_CASE REF-P20A-NONSINGULAR-{key}: PASS");
    }
}

#[test]
fn exact_fraction_determinants_and_rank() {
    for row in include_str!("fixtures/p20a-production.tsv").lines() {
        let fields = row.split('\t').collect::<Vec<_>>();
        let [name, rows, columns, values, rank, determinant, native] = fields[..] else {
            panic!("wrong matrix fixture field count");
        };
        let key = name.to_ascii_uppercase();
        let entries = if values == "-" {
            Vec::new()
        } else {
            values.split(',').map(fraction).collect()
        };
        let matrix =
            Rational128Matrix::new(rows.parse().unwrap(), columns.parse().unwrap(), &entries)
                .unwrap();
        if rank != "-" {
            verify_rank(matrix, rank.parse().unwrap());
            println!("RUST_REFERENCE_CASE REF-P20A-RANK-{key}: PASS");
        }
        if determinant != "-" {
            verify_square(matrix, &key, determinant, native, rank);
        }
    }
}

#[test]
fn integer2048_active_word_representation() {
    assert_eq!(Integer2048::BITS, 2048);
    assert_eq!(Integer2048::ZERO, Integer2048::from_i128(0));
    assert_eq!(Integer2048::ONE, Integer2048::from_i128(1));
    for row in include_str!("fixtures/p20a-integer2048.tsv").lines() {
        let fields = row.split('\t').collect::<Vec<_>>();
        let [number, bits, words] = fields[..] else {
            panic!("wrong integer fixture field count");
        };
        let native: i128 = number.parse().unwrap();
        let wide = Integer2048::from_i128(native);
        let expected = if words == "-" {
            Vec::new()
        } else {
            words
                .split(',')
                .map(|word| word.parse::<u64>().unwrap())
                .collect()
        };
        assert_eq!(wide.magnitude_words(), expected);
        assert_eq!(wide.bits(), bits.parse().unwrap());
        assert_eq!(wide.is_negative(), native < 0);
        assert_eq!(wide.is_zero(), native == 0);
        assert_eq!(wide.to_i128(), Some(native));
        assert_eq!(wide.to_string(), number);
    }
    println!("RUST_REFERENCE_CASE REF-P20A-INTEGER2048-REPRESENTATION: PASS");
}

#[test]
fn fixed_work_preflight_leaves_limbs_untouched() {
    let rows = [Rational128::ONE];
    let matrix = Rational128Matrix::new(1, 1, &rows).unwrap();
    let mut scratch = [Integer2048::ONE];
    assert_eq!(
        determinant_2048_with_workspace(matrix, &mut scratch),
        Err(EliminationError::InsufficientWorkspace {
            scratch: riemann_encabulator::elimination::Scratch::Integer,
            required: 2,
            available: 1,
        })
    );
    assert_eq!(scratch, [Integer2048::ONE]);
}

#[test]
fn nonsingularity_reports_shape_and_scratch_as_errors() {
    let data = [Rational128::ZERO; 2];
    let rectangle = Rational128Matrix::new(1, 2, &data).unwrap();
    let singular = Rational128Matrix::new(1, 1, &data[..1]).unwrap();
    assert_eq!(
        is_nonsingular_with_workspace(rectangle, &mut []),
        Err(EliminationError::NotSquare)
    );
    assert!(matches!(
        is_nonsingular_with_workspace(singular, &mut []),
        Err(EliminationError::InsufficientWorkspace { .. })
    ));
    assert_eq!(is_nonsingular_with_workspace(singular, &mut [1]), Ok(false));
}

#[test]
fn integer2048_narrowing_cannot_clamp_active_high_words() {
    let large = Rational128::from_i128(1_i128 << 100);
    let data = [large, Rational128::ZERO, Rational128::ZERO, large];
    let matrix = Rational128Matrix::new(2, 2, &data).unwrap();
    let mut scratch = [const { Integer2048::ZERO }; 6];
    let determinant = determinant_2048_with_workspace(matrix, &mut scratch).unwrap();
    let numerator = determinant.numerator();
    assert_eq!(numerator.to_i128(), None);
    assert_eq!(numerator.bits(), 201);
    assert_eq!(numerator.magnitude_words(), &[0, 0, 0, 256]);
    assert!(!numerator.is_negative());
}
