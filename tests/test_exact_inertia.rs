use riemann_encabulator::elimination::{EliminationError, RankWorkspace, Stage};
use riemann_encabulator::inertia::{
    check_congruence, congruence_workspace_size, inertia_from_certificate,
    symmetric_congruence_into, CongruenceCertificate, CongruenceOutput, CongruenceRejection,
    CongruenceScratch, CongruenceVerdict, Inertia, InertiaError, PivotBlock,
};
use riemann_encabulator::wide::{Rational128, Rational128Matrix, WideError};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn rational(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

struct Scratch {
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Rational128>,
}

impl Scratch {
    fn new(n: usize) -> Self {
        let need = congruence_workspace_size(n).unwrap().scratch;
        Self {
            integers: vec![0; need.integers],
            indices: vec![0; need.indices],
            rationals: vec![Rational128::ZERO; need.rationals],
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

fn evaluate(matrix: Rational128Matrix<'_>) -> Result<Inertia, InertiaError> {
    let n = matrix.rows();
    let needed = congruence_workspace_size(n).unwrap();
    let mut scratch = Scratch::new(n);
    let mut lower = vec![Rational128::ZERO; needed.lower];
    let mut permutation = vec![0; needed.permutation];
    let mut pivots = vec![PivotBlock::Zero; needed.pivots];
    let certified = symmetric_congruence_into(
        matrix,
        CongruenceOutput {
            permutation: &mut permutation,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        scratch.workspace(),
    )?;
    Ok(certified.inertia())
}

fn inertia(positive: usize, negative: usize, zero: usize) -> Inertia {
    Inertia {
        positive,
        negative,
        zero,
    }
}

fn sign_changes(descending: &[i128]) -> usize {
    let coefficients = descending.iter().copied().filter(|&value| value != 0);
    let mut changes = 0;
    let mut previous = 0;
    for value in coefficients {
        changes += usize::from(previous != 0 && value.signum() != previous);
        previous = value.signum();
    }
    changes
}

fn characteristic_inertia([a, b, c, d, e, f]: [i128; 6]) -> Inertia {
    // These are the characteristic coefficients, grouped by the sizes of
    // principal minors. All roots are real since the matrix is symmetric.
    let trace = a + d + f;
    let second = a * d - b * b + a * f - c * c + d * f - e * e;
    let determinant = a * d * f + 2 * b * c * e - a * e * e - d * c * c - f * b * b;
    // Descartes gives the exact positive and negative root counts when all
    // roots are real. Removing a zero root changes neither variation count.
    let positive = sign_changes(&[1, -trace, second, -determinant]);
    let negative = sign_changes(&[-1, -trace, -second, -determinant]);
    inertia(positive, negative, 3 - positive - negative)
}

#[test]
fn exhaustive_symmetric_three_by_three_matches_characteristic_signs() {
    for code in 0_i128..3_i128.pow(6) {
        let mut place = 1;
        let upper = std::array::from_fn(|_| {
            let value = (code / place) % 3 - 1;
            place *= 3;
            value
        });
        let [a, b, c, d, e, f] = upper;
        let entries = [a, b, c, b, d, e, c, e, f].map(integer);
        let matrix = Rational128Matrix::new(3, 3, &entries).unwrap();
        assert_eq!(
            evaluate(matrix),
            Ok(characteristic_inertia(upper)),
            "{upper:?}"
        );
    }
}

#[test]
fn exact_inertia_survives_rational_change_of_basis_and_partial_nullity() {
    // An invertible Vandermonde change of coordinates, independently applied
    // to diag(3/2, -1/3, 0, 7/4, -2/3).
    let nodes = [-2_i128, -1, 0, 1, 2];
    let weights = [
        rational(3, 2),
        rational(-1, 3),
        integer(0),
        rational(7, 4),
        rational(-2, 3),
    ];
    let entries: [_; 25] = std::array::from_fn(|position| {
        let power = ((position / 5) + (position % 5)) as u32;
        nodes
            .iter()
            .zip(weights)
            .fold(Rational128::ZERO, |sum, (&node, weight)| {
                sum.checked_add(weight.checked_mul(integer(node.pow(power))).unwrap())
                    .unwrap()
            })
    });
    let matrix = Rational128Matrix::new(5, 5, &entries).unwrap();
    assert_eq!(evaluate(matrix.transpose()), Ok(inertia(2, 2, 1)));
}

#[test]
fn off_diagonal_pivot_uses_original_coordinates_and_checker_rejects_forgeries() {
    let entries = [0, 0, 2, 0, 0, 3, 2, 3, 0].map(integer);
    let matrix = Rational128Matrix::new(3, 3, &entries).unwrap();
    let mut perm = [0; 3];
    let mut lower = [Rational128::ZERO; 9];
    let mut pivots = [PivotBlock::Zero; 3];
    let mut scratch = Scratch::new(3);
    let certified = symmetric_congruence_into(
        matrix,
        CongruenceOutput {
            permutation: &mut perm,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        scratch.workspace(),
    )
    .unwrap();
    let certificate = certified.certificate();
    let actual = certified.inertia();
    let encoded = format!("{},{},{}", actual.positive, actual.negative, actual.zero);
    assert_eq!(
        include_str!("fixtures/p21b.tsv").trim_end(),
        format!("REF-P21B-PAIR-AND-NULL|{encoded}")
    );
    println!("RUST_REFERENCE_CASE REF-P21B-PAIR-AND-NULL: PASS");
    assert_eq!(certificate.permutation, &[0, 2, 1]);
    assert_eq!(
        certificate.pivots,
        &[
            PivotBlock::ZeroDiagonalPair(integer(2)),
            PivotBlock::PairContinuation,
            PivotBlock::Zero
        ]
    );
    assert_eq!(
        inertia_from_certificate(matrix, certificate, scratch.workspace()),
        Ok(inertia(1, 1, 1))
    );

    let mut corrupted = [Rational128::ZERO; 9];
    corrupted.copy_from_slice(certificate.lower);
    corrupted[6] = Rational128::ZERO;
    let bad_lower = CongruenceCertificate {
        lower: &corrupted,
        ..certificate
    };
    assert_eq!(
        check_congruence(matrix, bad_lower, scratch.workspace()),
        Ok(CongruenceVerdict::Rejected(
            CongruenceRejection::Reconstruction { row: 1, column: 2 }
        ))
    );
    corrupted[3] = Rational128::ONE;
    let bad_lower = CongruenceCertificate {
        lower: &corrupted,
        ..certificate
    };
    assert_eq!(
        check_congruence(matrix, bad_lower, scratch.workspace()),
        Ok(CongruenceVerdict::Rejected(
            CongruenceRejection::LowerFactor
        ))
    );
    let bad_permutation = CongruenceCertificate {
        permutation: &[0, 2, 2],
        ..certificate
    };
    assert_eq!(
        check_congruence(matrix, bad_permutation, scratch.workspace()),
        Ok(CongruenceVerdict::Rejected(
            CongruenceRejection::Permutation
        ))
    );
    for pivots in [
        [
            PivotBlock::ZeroDiagonalPair(Rational128::ZERO),
            PivotBlock::PairContinuation,
            PivotBlock::Zero,
        ],
        [
            PivotBlock::ZeroDiagonalPair(integer(2)),
            PivotBlock::Zero,
            PivotBlock::Zero,
        ],
        [
            PivotBlock::Zero,
            PivotBlock::Scalar(integer(1)),
            PivotBlock::Zero,
        ],
    ] {
        let invalid = CongruenceCertificate {
            pivots: &pivots,
            ..certificate
        };
        assert_eq!(
            inertia_from_certificate(matrix, invalid, scratch.workspace()),
            Err(InertiaError::Rejected(CongruenceRejection::PivotBlocks))
        );
    }
}

#[test]
fn empty_and_singular_psd_and_rank_zero_controls() {
    let empty = Rational128Matrix::new(0, 0, &[]).unwrap();
    assert_eq!(evaluate(empty), Ok(inertia(0, 0, 0)));
    let zero = [Rational128::ZERO; 4];
    assert_eq!(
        evaluate(Rational128Matrix::new(2, 2, &zero).unwrap()),
        Ok(inertia(0, 0, 2))
    );
    let dependent = [1, 2, 2, 4].map(integer);
    assert_eq!(
        evaluate(Rational128Matrix::new(2, 2, &dependent).unwrap()),
        Ok(inertia(1, 0, 1))
    );
    let positive = [1, 2, 2, 5].map(integer);
    assert_eq!(
        evaluate(Rational128Matrix::new(2, 2, &positive).unwrap()),
        Ok(inertia(2, 0, 0))
    );
    let lower = [1, 0, 0, 1].map(integer);
    let false_zero = CongruenceCertificate {
        permutation: &[0, 1],
        lower: &lower,
        pivots: &[PivotBlock::Zero; 2],
    };
    let matrix = Rational128Matrix::new(2, 2, &dependent).unwrap();
    assert_eq!(
        check_congruence(matrix, false_zero, Scratch::new(2).workspace()),
        Ok(CongruenceVerdict::Rejected(
            CongruenceRejection::Reconstruction { row: 0, column: 0 }
        ))
    );
}

#[test]
fn shape_and_workspace_errors_do_not_modify_caller_areas() {
    assert_eq!(
        congruence_workspace_size(usize::MAX),
        Err(InertiaError::IndependentRank(
            EliminationError::SizeOverflow
        ))
    );
    let entries = [1, 2, 3, 4].map(integer);
    let rectangular = Rational128Matrix::new(1, 4, &entries).unwrap();
    let asymmetric = Rational128Matrix::new(2, 2, &entries).unwrap();
    assert_eq!(evaluate(rectangular), Err(InertiaError::NotSquare));
    assert_eq!(evaluate(asymmetric), Err(InertiaError::NotSymmetric));

    let symmetric = [1, 2, 2, 4].map(integer);
    let matrix = Rational128Matrix::new(2, 2, &symmetric).unwrap();
    let mut perm = [99; 2];
    let mut lower = [integer(-22); 4];
    let mut pivots = [PivotBlock::Scalar(integer(5)); 2];
    let mut scratch = Scratch::new(2);
    scratch.rationals.truncate(3);
    assert_eq!(
        symmetric_congruence_into(
            matrix,
            CongruenceOutput {
                permutation: &mut perm,
                lower: &mut lower,
                pivots: &mut pivots,
            },
            scratch.workspace()
        ),
        Err(InertiaError::InsufficientWorkspace {
            scratch: CongruenceScratch::Rational,
            required: 4,
            available: 3,
        })
    );
    assert_eq!(perm, [99; 2]);
    assert_eq!(lower, [integer(-22); 4]);
    assert_eq!(pivots, [PivotBlock::Scalar(integer(5)); 2]);
}

#[test]
fn capacity_is_distinct_from_certificate_rejection_and_index() {
    let n = i128::MAX;
    let wide_product = [n, 0, 0, n].map(integer);
    let matrix = Rational128Matrix::new(2, 2, &wide_product).unwrap();
    assert_eq!(
        evaluate(matrix),
        Err(InertiaError::IndependentRank(EliminationError::Capacity(
            Stage::EliminationProduct
        )))
    );
    let division_overflow = [rational(1, n), integer(n), integer(n), integer(0)];
    let matrix = Rational128Matrix::new(2, 2, &division_overflow).unwrap();
    assert_eq!(
        evaluate(matrix),
        Err(InertiaError::Arithmetic(WideError::Overflow))
    );
}
