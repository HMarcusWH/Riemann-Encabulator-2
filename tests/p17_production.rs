use riemann_encabulator::{
    completion::{
        check_completion, check_zero_sum_restriction, completion_vector_into, Completion,
        CompletionError, CompletionRankBound, NonzeroPairing, Restriction,
    },
    gram_witness::{
        BackgroundComparison, BlockInertia, GramEntries, GramWitnessError, SignedBlock,
    },
    wide::{Rational128, Rational128Matrix, WideError},
};

const ZERO: Rational128 = Rational128::ZERO;
const ONE: Rational128 = Rational128::ONE;

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn ratio(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

#[test]
fn gram_fractional_witness_matches_dense_block() {
    let x = [ratio(1, 2), ratio(1, 3)];
    let y = [ratio(1, 3), ratio(1, 2)];
    let weight = ratio(3, 2);
    let block = SignedBlock::new(&x, &y, weight).unwrap();
    let mut direction = [ZERO; 2];
    let witness = block.witness_into(&mut direction).unwrap();
    assert_eq!(direction, [ratio(-5, 108), ratio(5, 72)]);
    assert_eq!(
        witness.gram,
        GramEntries {
            aa: ratio(13, 36),
            ab: ratio(1, 3),
            bb: ratio(13, 36)
        }
    );
    assert_eq!(witness.determinant, ratio(25, 1296));
    assert_eq!(witness.energy, ratio(-625, 1119744));
    assert!(witness.strict_negative);
    let expected_entries = [ratio(5, 24), ZERO, ZERO, ratio(-5, 24)];
    let dense = Rational128Matrix::new(2, 2, &expected_entries).unwrap();
    assert_eq!(dense.quadratic(&direction), Ok(witness.energy));
    assert_eq!(block.energy(&direction), Ok(witness.energy));
    assert!(block.check_witness(witness, &direction).is_ok());
}

#[test]
fn gram_witness_verifier_checks_canonical_coordinates_and_claims() {
    let x = [ONE, ZERO, ZERO];
    let y = [ONE, integer(2), ZERO];
    let block = SignedBlock::new(&x, &y, ONE).unwrap();
    let mut direction = [ZERO; 3];
    let witness = block.witness_into(&mut direction).unwrap();
    assert_eq!(direction, [ZERO, integer(2), ZERO]);
    let off_span = [ZERO, integer(2), ONE];
    assert_eq!(block.energy(&off_span), Ok(witness.energy));
    assert_eq!(
        block.check_witness(witness, &off_span).unwrap_err(),
        GramWitnessError::WitnessMismatch,
    );
    let mut mutated = witness;
    mutated.strict_negative = false;
    assert_eq!(
        block.check_witness(mutated, &direction).unwrap_err(),
        GramWitnessError::WitnessMismatch,
    );
}

#[test]
fn gram_degenerate_signed_and_empty_cases_are_distinct_from_errors() {
    let x = [ONE, ZERO];
    let y = [ZERO, ONE];
    let mut direction = [ZERO; 2];
    for weight in [integer(-1), ZERO] {
        let block = SignedBlock::new(&x, &y, weight).unwrap();
        let witness = block.witness_into(&mut direction).unwrap();
        assert_eq!(witness.determinant, ONE);
        assert_eq!(witness.energy, weight.checked_neg().unwrap());
        assert!(!witness.strict_negative);
        let checked = block.check_witness(witness, &direction).unwrap();
        assert_eq!(
            checked.positive_into(&mut [ZERO; 2], &mut [ZERO; 2]),
            Err(GramWitnessError::MissingStrictWitness),
        );
    }

    let opposite = [integer(-2), ZERO];
    let collinear = SignedBlock::new(&x, &opposite, ONE).unwrap();
    assert_eq!(
        collinear.witness_into(&mut direction).unwrap().determinant,
        ZERO
    );
    assert_eq!(direction, [ZERO; 2]);

    let zero = [ZERO; 2];
    let missing_x = SignedBlock::new(&zero, &y, ONE).unwrap();
    assert_eq!(missing_x.witness_into(&mut direction).unwrap().energy, ZERO);
    assert_eq!(missing_x.energy(&y), Ok(integer(-1)));

    let empty = SignedBlock::new(&[], &[], ONE).unwrap();
    let witness = empty.witness_into(&mut []).unwrap();
    assert_eq!(witness.determinant, ZERO);
    assert!(empty.check_witness(witness, &[]).is_ok());
}

#[test]
fn gram_wide_weighted_energy_avoids_an_unrepresentable_square() {
    let x = [integer(1 << 32), ZERO];
    let y = [ZERO, ONE];
    let block = SignedBlock::new(&x, &y, ratio(1, 1 << 120)).unwrap();
    let mut direction = [ZERO; 2];
    let witness = block.witness_into(&mut direction).unwrap();
    assert_eq!(direction, [ZERO, integer(1 << 64)]);
    assert_eq!(witness.determinant, integer(1 << 64));
    assert_eq!(
        witness.determinant.checked_mul(witness.determinant),
        Err(WideError::Overflow)
    );
    assert_eq!(witness.energy, integer(-256));
    assert_eq!(block.energy(&direction), Ok(witness.energy));
    assert!(block.check_witness(witness, &direction).is_ok());
}

#[test]
fn gram_margin_and_actual_background_energy_are_separate_checks() {
    let x = [ONE, ZERO, ZERO];
    let y = [ONE, integer(2), ZERO];
    let block = SignedBlock::new(&x, &y, ONE).unwrap();
    let mut direction = [ZERO; 3];
    let witness = block.witness_into(&mut direction).unwrap();
    let checked = block.check_witness(witness, &direction).unwrap();
    let mut positive = [ONE; 3];
    assert_eq!(
        checked.positive_into(&mut positive, &mut [ONE; 2]),
        Err(GramWitnessError::InsufficientScratch),
    );
    assert_eq!(positive, [ONE; 3]);
    let mut scratch = [ONE; 4];
    let margin = checked.positive_into(&mut positive, &mut scratch).unwrap();
    assert_eq!(positive, [integer(4), integer(-2), ZERO]);
    assert_eq!(scratch[3], ONE);
    assert_eq!(margin.squared_norm, integer(4));
    assert_eq!(margin.magnitude, integer(4));
    assert_eq!(
        margin.inertia,
        BlockInertia {
            positive: 1,
            negative: 1,
            zero: 1
        }
    );
    assert_eq!(block.energy(&positive), Ok(integer(16)));

    for (entries, frobenius, perturbation, full, strict_bound) in [
        ([0, 1, 0, 1, 0, 0, 0, 0, 0], 2, 0, -16, true),
        ([4, 0, 0, 0, 0, 0, 0, 0, 0], 16, 0, -16, false),
        ([0, 0, 0, 0, 4, 0, 0, 0, 0], 16, 16, 0, false),
        ([5, 0, 0, 0, 5, 0, 0, 0, 5], 75, 20, 4, false),
    ] {
        let entries = entries.map(integer);
        let matrix = Rational128Matrix::new(3, 3, &entries).unwrap();
        assert_eq!(
            checked.compare_background(matrix),
            Ok(BackgroundComparison {
                frobenius_squared: integer(frobenius),
                background_energy: integer(perturbation),
                target_energy: integer(full),
                frobenius_certifies_negative: strict_bound,
            }),
        );
    }

    let asymmetric = [ZERO, ONE, ZERO, ZERO, ZERO, ZERO, ZERO, ZERO, ZERO];
    assert_eq!(
        checked.background_energy(Rational128Matrix::new(3, 3, &asymmetric).unwrap()),
        Err(GramWitnessError::AsymmetricBackground),
    );
    let large = [
        integer(i128::MAX),
        ZERO,
        ZERO,
        ZERO,
        ZERO,
        ZERO,
        ZERO,
        ZERO,
        ZERO,
    ];
    let matrix = Rational128Matrix::new(3, 3, &large).unwrap();
    assert_eq!(checked.background_energy(matrix), Ok((ZERO, integer(-16))));
    assert_eq!(
        checked.compare_background(matrix),
        Err(GramWitnessError::Arithmetic(WideError::Overflow))
    );
}

#[test]
fn gram_shape_and_capacity_errors_precede_invariant_writes() {
    let x = [integer(i128::MAX), ZERO];
    let y = [ZERO, ONE];
    assert_eq!(
        SignedBlock::new(&x, &y[..1], ONE).unwrap_err(),
        GramWitnessError::DimensionMismatch
    );
    let block = SignedBlock::new(&x, &y, ONE).unwrap();
    let mut out = [ONE; 2];
    assert_eq!(
        block.witness_into(&mut out[..1]),
        Err(GramWitnessError::DimensionMismatch)
    );
    assert_eq!(
        block.witness_into(&mut out),
        Err(GramWitnessError::Arithmetic(WideError::Overflow)),
    );
    assert_eq!(out, [ONE; 2]);
    let zero = SignedBlock::new(&x, &y, ZERO).unwrap();
    assert_eq!(zero.energy(&x), Ok(ZERO));
    assert_eq!(
        zero.energy(&x[..1]),
        Err(GramWitnessError::DimensionMismatch)
    );
}

#[test]
fn completion_is_pivot_independent_and_matches_dense_quadratic() {
    let entries = [
        ONE,
        integer(-1),
        ratio(7, 6),
        integer(-1),
        integer(-3),
        ratio(-5, 6),
        ratio(7, 6),
        ratio(-5, 6),
        ratio(4, 3),
    ];
    let matrix = Rational128Matrix::new(3, 3, &entries).unwrap();
    let candidate = [ratio(1, 2), ratio(-3, 2), ratio(2, 3)];
    let probe = [integer(2), integer(-1), integer(3)];
    for pivot in 0..3 {
        let mut output = [ZERO; 3];
        let mut scratch = [ONE; 4];
        assert_eq!(
            check_zero_sum_restriction(matrix, pivot),
            Ok(Restriction::Vanishes)
        );
        let Completion::Complete(verified) =
            completion_vector_into(matrix, pivot, &mut output, &mut scratch).unwrap()
        else {
            panic!("expected a completion");
        };
        assert_eq!(verified.vector(), &candidate);
        assert_eq!(verified.rank_bound(), CompletionRankBound::AtMostTwo);
        assert_eq!(verified.quadratic(&probe), Ok(integer(36)));
        assert_eq!(
            verified.quadratic(&probe),
            matrix.quadratic(&probe).map_err(CompletionError::from)
        );
        assert_eq!(
            check_completion(matrix, verified.vector()),
            Ok(Some(verified))
        );
        assert_eq!(scratch[3], ONE);
    }
}

#[test]
fn completion_reports_nonmatching_and_rejects_bad_candidate_or_asymmetry() {
    let entries = [ONE, ZERO, ZERO, ONE];
    let matrix = Rational128Matrix::new(2, 2, &entries).unwrap();
    let nonzero = NonzeroPairing {
        row: 1,
        column: 1,
        value: integer(2),
    };
    let mut out = [ONE; 2];
    let mut scratch = [ZERO; 2];
    assert_eq!(
        check_zero_sum_restriction(matrix, 0),
        Ok(Restriction::Nonzero(nonzero))
    );
    assert_eq!(
        completion_vector_into(matrix, 0, &mut out, &mut scratch),
        Ok(Completion::Nonmatching(nonzero))
    );
    assert_eq!(out, [ONE; 2]);
    assert_eq!(scratch, [ZERO; 2]);

    let ones = [ONE; 4];
    let matrix = Rational128Matrix::new(2, 2, &ones).unwrap();
    assert_eq!(check_completion(matrix, &[ZERO, ONE]), Ok(None));
    let entries = [ZERO, ONE, ZERO, ONE];
    let matrix = Rational128Matrix::new(2, 2, &entries).unwrap();
    assert_eq!(
        check_zero_sum_restriction(matrix, 0),
        Err(CompletionError::Asymmetric)
    );
    assert_eq!(
        completion_vector_into(matrix, 0, &mut out, &mut scratch),
        Err(CompletionError::Asymmetric)
    );
}

#[test]
fn completion_handles_singleton_wide_capacity_and_constant_rank() {
    let old_limit = i128::from(i64::MAX);
    let entry = [ratio(1, old_limit)];
    let matrix = Rational128Matrix::new(1, 1, &entry).unwrap();
    let mut output = [ZERO];
    let Completion::Complete(certificate) =
        completion_vector_into(matrix, 0, &mut output, &mut [ZERO]).unwrap()
    else {
        panic!("expected a singleton completion");
    };
    assert_eq!(certificate.vector(), &[ratio(1, 2 * old_limit)]);
    assert_eq!(certificate.rank_bound(), CompletionRankBound::One);
    for (diagonal, rank) in [
        (ZERO, CompletionRankBound::Zero),
        (ratio(-3, 2), CompletionRankBound::One),
    ] {
        let entries = [diagonal; 4];
        let matrix = Rational128Matrix::new(2, 2, &entries).unwrap();
        let coefficients = [diagonal.checked_div(integer(2)).unwrap(); 2];
        assert_eq!(
            check_completion(matrix, &coefficients)
                .unwrap()
                .unwrap()
                .rank_bound(),
            rank
        );
    }
}

#[test]
fn completion_checks_shapes_and_preserves_output_on_late_overflow() {
    let pivot_entry = ratio(i128::MAX / 2 + 1, i128::MAX);
    let entries = [ONE, pivot_entry, pivot_entry, ratio(1, i128::MAX)];
    let matrix = Rational128Matrix::new(2, 2, &entries).unwrap();
    let mut output = [ONE; 2];
    let mut scratch = [ZERO; 2];
    assert_eq!(
        check_zero_sum_restriction(matrix, 0),
        Ok(Restriction::Vanishes)
    );
    assert_eq!(
        completion_vector_into(matrix, 0, &mut output, &mut scratch),
        Err(CompletionError::Arithmetic(WideError::Overflow)),
    );
    assert_eq!(output, [ONE; 2]);
    assert_eq!(scratch, [ratio(1, 2), ZERO]);

    assert_eq!(
        completion_vector_into(matrix, 2, &mut output, &mut scratch),
        Err(CompletionError::PivotOutOfBounds)
    );
    assert_eq!(
        completion_vector_into(matrix, 0, &mut output[..1], &mut scratch),
        Err(CompletionError::OutputLength)
    );
    assert_eq!(
        completion_vector_into(matrix, 0, &mut output, &mut scratch[..1]),
        Err(CompletionError::InsufficientScratch)
    );
    assert_eq!(
        check_completion(matrix, &[ONE]),
        Err(CompletionError::CandidateLength)
    );
    assert_eq!(
        check_zero_sum_restriction(Rational128Matrix::new(0, 0, &[]).unwrap(), 0),
        Err(CompletionError::Empty)
    );
    assert_eq!(
        check_zero_sum_restriction(Rational128Matrix::new(1, 2, &entries[..2]).unwrap(), 0),
        Err(CompletionError::NotSquare)
    );
    assert_eq!(output, [ONE; 2]);
}

#[test]
fn completion_quadratic_returns_zero_before_an_unneeded_contraction() {
    let coefficient = i128::MAX / 2;
    let entries = [integer(2 * coefficient); 4];
    let matrix = Rational128Matrix::new(2, 2, &entries).unwrap();
    let coefficients = [integer(coefficient); 2];
    let completion = check_completion(matrix, &coefficients).unwrap().unwrap();
    assert_eq!(completion.quadratic(&[integer(3), integer(-3)]), Ok(ZERO));
    assert_eq!(
        completion.quadratic(&[ONE]),
        Err(CompletionError::VectorLength)
    );
}

#[test]
fn gram_transverse_energy_can_reach_signed_minimum() {
    let x = [ONE, ZERO];
    let y = [ZERO, integer(2)];
    let block = SignedBlock::new(&x, &y, integer(1 << 123)).unwrap();
    let mut direction = [ZERO; 2];
    let witness = block.witness_into(&mut direction).unwrap();
    assert_eq!(direction, y);
    assert_eq!(witness.energy, integer(i128::MIN));
    assert_eq!(block.energy(&direction), Ok(witness.energy));
    assert!(block.check_witness(witness, &direction).is_ok());
}
