use core::cmp::Ordering::{Equal, Greater, Less};

use riemann_encabulator::{
    gram_witness::{BlockInertia, GramWitnessError, SignedBlock},
    translate2::{EqualDiagonalBlock, TranslateWitness},
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

const fn q(value: i128) -> Q {
    Q::from_i128(value)
}

const fn inertia(positive: usize, negative: usize, zero: usize) -> BlockInertia {
    BlockInertia {
        positive,
        negative,
        zero,
    }
}

#[test]
fn two_translate_matches_exact_eigenvalue_signs_and_witness_energies() {
    let mut cases = 0;
    for d in -4..=4 {
        for c in -4..=4 {
            let entries = [d, c, c, d].map(q);
            let matrix = Matrix::new(2, 2, &entries).unwrap();
            let block = EqualDiagonalBlock::from_matrix(matrix).unwrap();
            let signs = [(d + c).cmp(&0), (d - c).cmp(&0)];
            let count = |sign| signs.iter().filter(|&&value| value == sign).count();
            let expected = inertia(count(Greater), count(Less), count(Equal));
            let classification = block.classify().unwrap();
            assert_eq!(classification.determinant, q(d * d - c * c));
            assert_eq!(classification.inertia, expected);
            let positive_semidefinite = d >= 0 && d * d >= c * c;
            assert_eq!(block.is_psd(), positive_semidefinite);
            let constructed = block.negative_witness().unwrap();
            if positive_semidefinite {
                assert_eq!(constructed, None);
            } else {
                let witness = constructed.unwrap();
                let (direction, energy) = match d.cmp(&0) {
                    Less => ([1, 0], d),
                    Equal => ([-c, 1], -2 * c * c),
                    Greater => ([-c, d], d * (d * d - c * c)),
                };
                assert_eq!(witness.direction, direction.map(q));
                assert_eq!(witness.energy, q(energy));
                assert_eq!(matrix.quadratic(&witness.direction), Ok(witness.energy));
                assert_eq!(block.check_negative_witness(witness), Ok(true));
                assert_eq!(
                    block.check_negative_witness(TranslateWitness {
                        energy: q(energy - 1),
                        ..witness
                    }),
                    Ok(false),
                );
            }
            cases += 1;
        }
    }
    assert_eq!(cases, 81);
}

#[test]
fn two_translate_validates_actual_entries_and_fractional_branches() {
    let half = Q::new(1, 2).unwrap();
    let three_quarters = Q::new(3, 4).unwrap();
    let block = EqualDiagonalBlock::new(half, three_quarters);
    assert_eq!(block.determinant(), Q::new(-5, 16));
    let witness = block.negative_witness().unwrap().unwrap();
    assert_eq!(witness.direction, [Q::new(-3, 4).unwrap(), half]);
    assert_eq!(witness.energy, Q::new(-5, 32).unwrap());
    assert_eq!(
        block.check_negative_witness(TranslateWitness {
            direction: [three_quarters, half],
            ..witness
        }),
        Ok(false),
    );
    for entries in [[1, 2, 3, 1], [1, 2, 2, 3]] {
        let entries = entries.map(q);
        assert_eq!(
            EqualDiagonalBlock::from_matrix(Matrix::new(2, 2, &entries).unwrap()),
            Err(WideError::InvalidDomain),
        );
    }
    assert_eq!(
        EqualDiagonalBlock::from_matrix(Matrix::new(1, 2, &[half, half]).unwrap()),
        Err(WideError::DimensionMismatch),
    );
}

#[test]
fn two_translate_separates_sign_decisions_from_exact_scalar_capacity() {
    let high = q(i128::MAX);
    let low = q(i128::MIN);
    let rank_one = EqualDiagonalBlock::new(low, low);
    assert_eq!(rank_one.determinant(), Ok(Q::ZERO));
    assert_eq!(rank_one.inertia(), inertia(0, 1, 1));
    assert_eq!(rank_one.negative_witness().unwrap().unwrap().energy, low);
    assert!(EqualDiagonalBlock::new(high, high).is_psd());
    let mixed = EqualDiagonalBlock::new(high, low);
    assert_eq!(mixed.inertia(), inertia(1, 1, 0));
    assert_eq!(mixed.determinant(), Err(WideError::Overflow));
    assert_eq!(mixed.negative_witness(), Err(WideError::Overflow));

    let block = EqualDiagonalBlock::new(Q::ZERO, q(1 << 63));
    assert_eq!(block.negative_witness().unwrap().unwrap().energy, low);
}

#[test]
fn positive_gram_witness_and_masked_full_target_are_bound_to_actual_inputs() {
    let x = [1, 0, 0].map(q);
    let y = [1, 2, 0].map(q);
    let block = SignedBlock::new(&x, &y, Q::ONE).unwrap();
    let mut w = [Q::ZERO; 3];
    let claim = block.witness_into(&mut w).unwrap();
    let checked = block.check_witness(claim, &w).unwrap();
    let mut positive = [Q::ZERO; 3];
    let margin = checked
        .positive_into(&mut positive, &mut [Q::ZERO; 3])
        .unwrap();
    assert_eq!(positive, [4, -2, 0].map(q));
    assert_eq!(block.energy(&positive), Ok(q(16)));
    assert_eq!(margin.squared_norm, q(4));
    assert_eq!(margin.magnitude, q(4));
    assert_eq!(margin.inertia, inertia(1, 1, 1));
    assert_eq!(checked.check_positive(&positive), Ok(margin));
    positive[2] = q(7);
    assert_eq!(block.energy(&positive), Ok(q(16)));
    assert_eq!(
        checked.check_positive(&positive),
        Err(GramWitnessError::WitnessMismatch)
    );

    let exact_boundary = [0, 0, 0, 0, 4, 0, 0, 0, 0].map(q);
    let boundary = checked
        .compare_background(Matrix::new(3, 3, &exact_boundary).unwrap())
        .unwrap();
    assert_eq!(boundary.frobenius_squared, q(16));
    assert!(!boundary.frobenius_certifies_negative);
    assert_eq!(boundary.target_energy, Q::ZERO);
    let masked = [5, -2, 0, -2, 1, 0, 0, 0, 5].map(q);
    assert_eq!(
        checked.full_target_energy(Matrix::new(3, 3, &masked).unwrap()),
        Ok(q(4))
    );
}

#[test]
fn rank_one_gram_witness_uses_the_degenerate_spanning_vector() {
    let x = [0, 0].map(q);
    let y = [2, 0].map(q);
    let block = SignedBlock::new(&x, &y, Q::ONE).unwrap();
    let mut transverse = [q(99); 2];
    assert!(!block.witness_into(&mut transverse).unwrap().strict_negative);
    assert_eq!(transverse, [Q::ZERO; 2]);
    let degenerate = block.negative_rank_one_witness().unwrap().unwrap();
    assert_eq!(degenerate.direction, &y);
    assert_eq!(degenerate.energy, q(-16));
    assert_eq!(degenerate.inertia, inertia(0, 1, 1));

    let z = [1, 0].map(q);
    let negative_weight = SignedBlock::new(&y, &z, q(-1)).unwrap();
    let degenerate = negative_weight
        .negative_rank_one_witness()
        .unwrap()
        .unwrap();
    assert_eq!(degenerate.direction, &y);
    assert_eq!(degenerate.energy, q(-12));
    for (x, y, weight) in [
        (&y, &z, q(1)),
        (&y, &y, q(1)),
        (&y, &z, q(0)),
        (&x, &x, q(1)),
        (&y, &[q(0), q(1)], q(1)),
    ] {
        assert_eq!(
            SignedBlock::new(x, y, weight)
                .unwrap()
                .negative_rank_one_witness(),
            Ok(None)
        );
    }
}

#[test]
fn nearly_dependent_gram_vectors_keep_exact_margin_and_negative_background() {
    let epsilon = Q::new(1, 1000).unwrap();
    let x = [Q::ONE, Q::ONE];
    let y = [Q::ONE, Q::ONE.checked_add(epsilon).unwrap()];
    let block = SignedBlock::new(&x, &y, Q::ONE).unwrap();
    let mut direction = [Q::ZERO; 2];
    let witness = block.witness_into(&mut direction).unwrap();
    assert_eq!(witness.determinant, Q::new(1, 1_000_000).unwrap());
    assert_eq!(direction, [epsilon.checked_neg().unwrap(), epsilon]);
    let checked = block.check_witness(witness, &direction).unwrap();
    let mut positive = [Q::ZERO; 2];
    let margin = checked
        .positive_into(&mut positive, &mut [Q::ZERO; 2])
        .unwrap();
    assert_eq!(margin.magnitude, Q::new(1, 2_000_000).unwrap());
    assert_eq!(checked.check_positive(&positive), Ok(margin));
    let background = [q(-1), Q::ZERO, Q::ZERO, Q::ZERO];
    let assessment = checked
        .compare_background(Matrix::new(2, 2, &background).unwrap())
        .unwrap();
    assert!(!assessment.frobenius_certifies_negative);
    assert_eq!(assessment.background_energy, Q::new(-1, 1_000_000).unwrap());
    assert!(assessment.target_energy < witness.energy);
}
