use riemann_encabulator::{
    atomic_spectral::{
        cauchy_samples_into, check_pick_inertia, check_signed_pick_gram, signed_divided_difference,
        signed_pick_gram_into, stieltjes_response, AtomicError, RealPoleTable,
    },
    elimination::RankWorkspace,
    inertia::{symmetric_congruence_into, CongruenceOutput, Inertia, PivotBlock},
    signed_spectral::{SpectralAtom, SpectralError},
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn q(n: i128) -> Q {
    Q::from_i128(n)
}

fn atom(pole: i128, residue: i128) -> SpectralAtom {
    SpectralAtom {
        pole: q(pole),
        residue: q(residue),
    }
}

fn exact_case(id: &str, observed: impl IntoIterator<Item = Q>) {
    let (_, values) = include_str!("fixtures/x15.tsv")
        .lines()
        .filter_map(|line| line.split_once('|'))
        .find(|(case, _)| *case == id)
        .unwrap();
    let actual: Vec<_> = observed.into_iter().map(|x| x.to_string()).collect();
    assert_eq!(actual, values.split('|').collect::<Vec<_>>(), "{id}");
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn x15_divided_difference_matches_independent_cauchy_products() {
    for a in -3..=3 {
        for b in -3..=3 {
            let atoms = [atom(-2, a), atom(1, b)];
            let table = RealPoleTable::new(&atoms).unwrap();
            let samples = [q(-3), q(0), q(2), q(0)];
            let row = [
                Q::ONE,
                Q::new(-1, 2).unwrap(),
                Q::new(-1, 4).unwrap(),
                Q::new(-1, 2).unwrap(),
                Q::new(1, 4).unwrap(),
                Q::ONE,
                q(-1),
                Q::ONE,
            ];
            let mut out = [Q::ZERO; 16];
            let mut c = [Q::ZERO; 8];
            cauchy_samples_into(&table, &samples, &mut c).unwrap();
            assert_eq!(c, row);
            signed_pick_gram_into(&table, &samples, &mut out, &mut c).unwrap();
            for i in 0..4 {
                for j in 0..4 {
                    let result = q(a)
                        .checked_mul(row[i])
                        .unwrap()
                        .checked_mul(row[j])
                        .unwrap()
                        .checked_add(
                            q(b).checked_mul(row[i + 4])
                                .unwrap()
                                .checked_mul(row[j + 4])
                                .unwrap(),
                        )
                        .unwrap();
                    assert_eq!(result, out[i * 4 + j]);
                    assert_eq!(
                        signed_divided_difference(&table, samples[i], samples[j]),
                        Ok(result)
                    );
                }
            }
            assert!(
                check_signed_pick_gram(&table, &samples, Matrix::new(4, 4, &out).unwrap()).unwrap()
            );
            exact_case(
                &format!("REF-X15-SAMPLE-{}-{}", a + 3, b + 3),
                c.into_iter().chain(out),
            );
        }
    }
}

fn check_indices(id: &str, samples: &[Q; 3], expected: Inertia, surjective: bool) {
    let atoms = [atom(0, 3), atom(2, -2), atom(5, 0)];
    let table = RealPoleTable::new(&atoms).unwrap();
    let mut gram = [Q::ZERO; 9];
    signed_pick_gram_into(&table, samples, &mut gram, &mut [Q::ZERO; 9]).unwrap();
    let pick = Matrix::new(3, 3, &gram).unwrap();
    let (mut lower, mut perm, mut blocks) = ([Q::ZERO; 9], [0; 3], [PivotBlock::Zero; 3]);
    let (mut ints, mut idx, mut rats) = ([0; 9], [0; 6], [Q::ZERO; 9]);
    let factors = symmetric_congruence_into(
        pick,
        CongruenceOutput {
            permutation: &mut perm,
            lower: &mut lower,
            pivots: &mut blocks,
        },
        RankWorkspace {
            integers: &mut ints,
            indices: &mut idx,
            rationals: &mut rats,
        },
    )
    .unwrap();
    let result = check_pick_inertia(
        &table,
        samples,
        pick,
        factors.certificate(),
        RankWorkspace {
            integers: &mut ints,
            indices: &mut idx,
            rationals: &mut rats,
        },
    )
    .unwrap()
    .unwrap();
    assert_eq!(result.inertia, expected);
    assert_eq!(result.evaluation_surjective, surjective);
    assert_eq!((result.positive_residues, result.negative_residues), (1, 1));
    exact_case(
        id,
        [
            result.inertia.positive,
            result.inertia.negative,
            result.inertia.zero,
            result.positive_residues,
            result.negative_residues,
            usize::from(result.evaluation_surjective),
        ]
        .map(|value| q(i128::try_from(value).unwrap())),
    );
    let zero = Matrix::new(3, 3, &[Q::ZERO; 9]).unwrap();
    assert!(check_pick_inertia(
        &table,
        samples,
        zero,
        factors.certificate(),
        RankWorkspace {
            integers: &mut ints,
            indices: &mut idx,
            rationals: &mut rats
        }
    )
    .unwrap()
    .is_none());
}

#[test]
fn x15_signed_index_bounds_and_surjective_equality() {
    check_indices(
        "REF-X15-INERTIA-SURJECTIVE",
        &[q(-1), q(1), q(3)],
        Inertia {
            positive: 1,
            negative: 1,
            zero: 1,
        },
        true,
    );
    check_indices(
        "REF-X15-INERTIA-REPEATED",
        &[q(-1); 3],
        Inertia {
            positive: 1,
            negative: 0,
            zero: 2,
        },
        false,
    );
}

#[test]
fn x15_retained_zero_poles_and_checked_spacing() {
    let ungrouped = [atom(1, 1), atom(1, -1)];
    assert!(matches!(
        RealPoleTable::new(&ungrouped),
        Err(AtomicError::UnorderedOrRepeatedPoles)
    ));
    let grouped = [atom(1, 0), atom(4, 3)];
    let table = RealPoleTable::new(&grouped).unwrap();
    let mut values = [Q::ONE];
    assert_eq!(
        signed_pick_gram_into(&table, &[Q::ONE], &mut values, &mut [Q::ZERO; 2]),
        Err(AtomicError::Spectral(SpectralError::ShiftAtPole {
            index: 0
        }))
    );
    assert_eq!(values, [Q::ONE]);
    exact_case(
        "REF-X15-SAMPLE-RETAINED-ZERO",
        [stieltjes_response(&table, q(3)).unwrap()],
    );
    let signed = [atom(4, -3)];
    let table = RealPoleTable::new(&signed).unwrap();
    assert_eq!(
        stieltjes_response(&table, q(3)),
        Err(AtomicError::NegativeStieltjesWeight)
    );
    let empty = RealPoleTable::new(&[]).unwrap();
    assert_eq!(signed_pick_gram_into(&empty, &[], &mut [], &mut []), Ok(()));
    assert_eq!(
        signed_pick_gram_into(&empty, &[Q::ZERO], &mut values, &mut []),
        Ok(())
    );
    exact_case("REF-X15-SAMPLE-EMPTY", values);
}

#[test]
fn pick_replay_handles_both_sample_orders_and_preserves_errors() {
    let r = 1i128 << 126;
    for residue in [r, -r, i128::MAX] {
        let data = [atom(0, residue)];
        let table = RealPoleTable::new(&data).unwrap();
        for xs in [[-1, 1], [1, -1]] {
            let samples = xs.map(q);
            let mut out = [Q::ZERO; 4];
            signed_pick_gram_into(&table, &samples, &mut out, &mut [Q::ZERO; 2]).unwrap();
            assert_eq!(out, [residue, -residue, -residue, residue].map(q));
            assert_eq!(
                signed_divided_difference(&table, samples[0], samples[1]),
                Ok(q(-residue))
            );
            assert!(
                check_signed_pick_gram(&table, &samples, Matrix::new(2, 2, &out).unwrap()).unwrap()
            );
            out[1] = Q::ZERO;
            out[2] = Q::ZERO;
            assert!(
                !check_signed_pick_gram(&table, &samples, Matrix::new(2, 2, &out).unwrap())
                    .unwrap()
            );
        }
    }
    let data = [atom(0, r), atom(2, 0)];
    let table = RealPoleTable::new(&data).unwrap();
    // r / (1/2) is too large, but r / ((1/2) * 2) fits.
    let half = Q::new(-1, 2).unwrap();
    for (a, b) in [(half, q(-2)), (q(-2), half)] {
        assert_eq!(signed_divided_difference(&table, a, b), Ok(q(r)));
    }
    assert!(matches!(
        signed_divided_difference(&table, half, q(2)),
        Err(AtomicError::Spectral(SpectralError::ShiftAtPole {
            index: 1
        }))
    ));
    assert!(matches!(
        signed_divided_difference(&table, half, q(-1)),
        Err(AtomicError::Arithmetic(
            riemann_encabulator::wide::WideError::Overflow
        ))
    ));
}
