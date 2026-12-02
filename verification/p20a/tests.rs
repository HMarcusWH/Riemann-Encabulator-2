use super::*;
use checker::{check_rank_certificate, Certificate, Rejection, Verdict};
use integer::{Error, Word, MAX_WORDS};
use matrix::Failure;

fn value(text: &str) -> Rational {
    parse_fraction(text).unwrap()
}

fn values(texts: &[&str]) -> Vec<Rational> {
    texts.iter().map(|text| value(text)).collect()
}

fn checked(matrix: Matrix<'_>, certificate: &Certificate) -> Result<Verdict, Failure> {
    check_rank_certificate(
        matrix,
        certificate,
        &mut vec![fraction::zero(); certificate.rows.len().pow(2)],
    )
}

fn skipped() -> Vec<Rational> {
    values(&["0", "1", "2", "1", "0", "2", "4", "0", "0", "-1", "-2", "3"])
}

#[test]
fn worked_row_order_clearing_sign_and_dependency_order() {
    assert_eq!(
        run_case("swap\t2\t2\t0,1/2,2/3,1/5").unwrap(),
        "swap\t-1/3\t2\t1,0\t0,1\t-"
    );
    let entries = skipped();
    let matrix = Matrix::new(3, 4, &entries).unwrap();
    let certificate = producer::rank_with_certificate(matrix).unwrap();
    assert_eq!(certificate.rows, [0, 1]);
    assert_eq!(certificate.columns, [1, 3]);
    assert_eq!(certificate.coefficients, values(&["0", "2", "0", "0"]));
    assert_eq!(checked(matrix, &certificate), Ok(Verdict::Verified));
    assert_eq!(producer::determinant(matrix), Err(Failure::NotSquare));
}

#[test]
fn rejects_a_false_upper_bound_even_with_a_good_minor() {
    let identity = values(&["1", "0", "0", "1"]);
    let matrix = Matrix::new(2, 2, &identity).unwrap();
    let certificate = Certificate {
        rows: vec![0],
        columns: vec![0],
        coefficients: vec![value("0")],
    };
    assert_eq!(
        checked(matrix, &certificate),
        Ok(Verdict::Rejected(Rejection::ColumnSpan {
            row: 1,
            column: 1
        }))
    );

    let mut entries = skipped();
    let matrix = Matrix::new(3, 4, &entries).unwrap();
    let certificate = producer::rank_with_certificate(matrix).unwrap();
    entries[10] = value("-1");
    let changed = Matrix::new(3, 4, &entries).unwrap();
    assert_eq!(
        checked(changed, &certificate),
        Ok(Verdict::Rejected(Rejection::ColumnSpan {
            row: 2,
            column: 2
        }))
    );
}

#[test]
fn rejects_a_false_lower_bound_even_with_valid_span() {
    let entries = values(&["0", "0", "0", "0"]);
    let matrix = Matrix::new(2, 2, &entries).unwrap();
    let certificate = Certificate {
        rows: vec![0],
        columns: vec![0],
        coefficients: vec![value("0")],
    };
    assert_eq!(
        checked(matrix, &certificate),
        Ok(Verdict::Rejected(Rejection::SingularMinor))
    );
    assert_eq!(producer::determinant(matrix), Ok(value("0")));
    assert_eq!(
        producer::rank_with_certificate(matrix),
        Ok(Certificate::default())
    );

    let entries = values(&["0", "1"]);
    let matrix = Matrix::new(1, 2, &entries).unwrap();
    assert_eq!(
        checked(matrix, &Certificate::default()),
        Ok(Verdict::Rejected(Rejection::ColumnSpan {
            row: 0,
            column: 1
        }))
    );
}

#[test]
fn validates_rank_indices_coefficient_extent_and_canonical_values() {
    let entries = skipped();
    let matrix = Matrix::new(3, 4, &entries).unwrap();
    let actual = producer::rank_with_certificate(matrix).unwrap();
    let mut changed = actual.clone();
    changed.rows = vec![0; 4];
    changed.columns = vec![0; 4];
    assert_eq!(
        checked(matrix, &changed),
        Ok(Verdict::Rejected(Rejection::Rank))
    );
    changed = actual.clone();
    changed.columns = vec![1, 1];
    assert_eq!(
        checked(matrix, &changed),
        Ok(Verdict::Rejected(Rejection::Indices))
    );
    changed = actual.clone();
    changed.rows[1] = 3;
    assert_eq!(
        checked(matrix, &changed),
        Ok(Verdict::Rejected(Rejection::Indices))
    );
    changed = actual.clone();
    changed.coefficients.pop();
    assert_eq!(
        checked(matrix, &changed),
        Ok(Verdict::Rejected(Rejection::CoefficientShape))
    );
    changed = actual;
    changed.coefficients[0] = value("0/2");
    assert_eq!(
        checked(matrix, &changed),
        Ok(Verdict::Rejected(Rejection::NoncanonicalCoefficient(0)))
    );
    assert!(matches!(
        Matrix::new(1, 1, &[value("1/-2")]),
        Err(Failure::NoncanonicalInput(0))
    ));
}

#[test]
fn validates_matrix_extent_and_handles_empty_axes_without_allocating_for_them() {
    assert!(matches!(
        Matrix::new(usize::MAX, 2, &[]),
        Err(Failure::SizeOverflow)
    ));
    assert!(matches!(Matrix::new(1, 1, &[]), Err(Failure::Shape)));
    assert_eq!(
        producer::determinant(Matrix::new(0, 0, &[]).unwrap()),
        Ok(value("1"))
    );
    for (rows, columns) in [(0, usize::MAX), (usize::MAX, 0)] {
        let matrix = Matrix::new(rows, columns, &[]).unwrap();
        assert_eq!(
            producer::rank_with_certificate(matrix),
            Ok(Certificate::default())
        );
    }
}

fn large_power(word: usize) -> Int {
    let mut digits = [0; MAX_WORDS];
    digits[word] = 1;
    Int::from_magnitude(&digits, false).unwrap()
}

#[test]
fn rank_does_not_need_the_unrepresentable_determinant_denominator() {
    let diagonal = Rational {
        numerator: Int::one(),
        denominator: large_power(MAX_WORDS - 2),
    };
    let entries = [
        diagonal.clone(),
        fraction::zero(),
        fraction::zero(),
        diagonal,
    ];
    let matrix = Matrix::new(2, 2, &entries).unwrap();
    let certificate = producer::rank_with_certificate(matrix).unwrap();
    assert_eq!(certificate.rows, [0, 1]);
    assert_eq!(certificate.columns, [0, 1]);
    assert!(certificate.coefficients.is_empty());
    assert_eq!(
        producer::determinant(matrix),
        Err(Failure::Arithmetic(Error::Overflow))
    );
}

#[test]
fn small_determinant_can_need_unrepresentable_temporary_products() {
    for (n, affordable) in [
        (large_power(MAX_WORDS / 4), true),
        (large_power(MAX_WORDS / 2), false),
    ] {
        let left = n.sub(&Int::one()).unwrap();
        let right = n.add(&Int::one()).unwrap();
        let entries = [n.clone(), left, right, n].map(|numerator| Rational {
            numerator,
            denominator: Int::one(),
        });
        let matrix = Matrix::new(2, 2, &entries).unwrap();
        let result = producer::determinant(matrix);
        if affordable {
            assert_eq!(result, Ok(value("1")));
        } else {
            assert_eq!(
                result,
                Err(Failure::Elimination("Bareiss product: Overflow".into()))
            );
        }
    }
}

#[test]
fn separately_reports_checker_scratch_and_arithmetic_failures() {
    let entries = skipped();
    let matrix = Matrix::new(3, 4, &entries).unwrap();
    let certificate = producer::rank_with_certificate(matrix).unwrap();
    let before = vec![value("42"); 3];
    let mut scratch = before.clone();
    assert_eq!(
        check_rank_certificate(matrix, &certificate, &mut scratch),
        Err(Failure::VerificationScratch {
            required: 4,
            available: 3
        })
    );
    assert_eq!(scratch, before);

    let largest = Rational {
        numerator: Int::from_magnitude(&[Word::MAX; MAX_WORDS], false).unwrap(),
        denominator: Int::one(),
    };
    let entries = [largest, value("0")];
    let matrix = Matrix::new(1, 2, &entries).unwrap();
    let certificate = Certificate {
        rows: vec![0],
        columns: vec![0],
        coefficients: vec![value("2")],
    };
    assert_eq!(
        checked(matrix, &certificate),
        Err(Failure::Arithmetic(Error::Overflow))
    );
}
