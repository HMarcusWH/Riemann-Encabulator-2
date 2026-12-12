use riemann_encabulator_integer_lattice::{
    check_chain_boundary, construct_homology, homology_scratch_len, verify_homology,
    HomologyCertificate, HomologyConstructionError, HomologyOutput, IntegerMatrix,
    LatticeConstructionError, LatticeError, SmithCertificate, SmithOutput, TransformOutput,
    VerifiedHomology,
};

const SENTINEL: i128 = 93;

fn matrix(rows: usize, cols: usize, entries: &[i128]) -> IntegerMatrix<'_> {
    IntegerMatrix::new(rows, cols, entries).unwrap()
}

struct SmithStorage {
    left: Vec<i128>,
    left_inverse: Vec<i128>,
    right: Vec<i128>,
    right_inverse: Vec<i128>,
    diagonal: Vec<i128>,
}

impl SmithStorage {
    fn new(rows: usize, cols: usize) -> Self {
        Self {
            left: vec![SENTINEL; rows * rows],
            left_inverse: vec![SENTINEL; rows * rows],
            right: vec![SENTINEL; cols * cols],
            right_inverse: vec![SENTINEL; cols * cols],
            diagonal: vec![SENTINEL; rows.min(cols)],
        }
    }

    fn output(&mut self) -> SmithOutput<'_> {
        SmithOutput {
            left: TransformOutput {
                forward: &mut self.left,
                inverse: &mut self.left_inverse,
            },
            right: TransformOutput {
                forward: &mut self.right,
                inverse: &mut self.right_inverse,
            },
            diagonal: &mut self.diagonal,
        }
    }

    fn untouched(&self) -> bool {
        self.left
            .iter()
            .chain(&self.left_inverse)
            .chain(&self.right)
            .chain(&self.right_inverse)
            .chain(&self.diagonal)
            .all(|&entry| entry == SENTINEL)
    }
}

fn with_homology(
    [target, middle, source]: [usize; 3],
    outgoing_entries: &[i128],
    incoming_entries: &[i128],
    check: impl FnOnce(VerifiedHomology<'_>),
) {
    let outgoing = matrix(target, middle, outgoing_entries);
    let incoming = matrix(middle, source, incoming_entries);
    let mut outgoing_storage = SmithStorage::new(target, middle);
    let mut incoming_storage = SmithStorage::new(middle, source);
    let needed = homology_scratch_len(outgoing, incoming).unwrap();
    assert_eq!(needed, outgoing_entries.len().max(incoming_entries.len()));
    let mut scratch = vec![SENTINEL; needed + 2];
    let constructed = construct_homology(
        outgoing,
        incoming,
        HomologyOutput {
            outgoing: outgoing_storage.output(),
            incoming: incoming_storage.output(),
        },
        &mut scratch,
        256,
    )
    .unwrap();
    let replayed = verify_homology(
        outgoing,
        incoming,
        constructed.certificate(),
        &mut scratch[..needed],
    )
    .unwrap()
    .unwrap();
    assert_eq!(constructed.cycle_rank(), replayed.cycle_rank());
    assert_eq!(constructed.boundary_rank(), replayed.boundary_rank());
    assert_eq!(constructed.free_rank(), replayed.free_rank());
    assert_eq!(
        constructed.torsion_invariants(),
        replayed.torsion_invariants()
    );
    check(replayed);
}

#[test]
fn nonprimitive_boundaries_give_torsion_in_a_saturated_kernel() {
    with_homology([1, 2, 1], &[2, 3], &[-6, 4], |homology| {
        assert_eq!(homology.cycle_rank(), 1);
        assert_eq!(homology.boundary_rank(), 1);
        assert_eq!(homology.free_rank(), 0);
        assert_eq!(homology.torsion_invariants(), &[2]);

        let mut basis = [0; 2];
        homology.cycle_basis_into(&mut basis).unwrap();
        assert!(basis == [-3, 2] || basis == [3, -2]);
    });

    with_homology([1, 3, 2], &[2, 3, 0], &[-6, 0, 4, 0, 0, 3], |homology| {
        assert_eq!(homology.cycle_rank(), 2);
        assert_eq!(homology.boundary_rank(), 2);
        assert_eq!(homology.free_rank(), 0);
        // The independent cyclic factors 2 and 3 merge into invariant factor 6.
        assert_eq!(homology.torsion_invariants(), &[6]);
    });
}

fn gcd(mut left: i128, mut right: i128) -> i128 {
    while right != 0 {
        (left, right) = (right, left % right);
    }
    left.abs()
}

// Determinantal divisors for a three-by-two matrix in original coordinates.
fn determinantal_divisors(entries: &[i128; 6]) -> (i128, i128) {
    let first = entries.iter().copied().fold(0, gcd);
    let minor = |i: usize, j: usize| {
        entries[2 * i] * entries[2 * j + 1] - entries[2 * i + 1] * entries[2 * j]
    };
    let second = gcd(gcd(minor(0, 1), minor(0, 2)), minor(1, 2));
    (first, second)
}

#[test]
fn varied_integral_chains_match_original_coordinate_determinantal_divisors() {
    for shift in [-2, 0, 3] {
        let outgoing = [2, 3, shift];
        for mut pattern in 0_i128..81 {
            let [a, b, c, d] = std::array::from_fn(|_| {
                let coefficient = pattern % 3 - 1;
                pattern /= 3;
                coefficient
            });
            // Each column is a combination of (-3,2,0) and (shift,-shift,1).
            let incoming = [
                -3 * a + shift * c,
                -3 * b + shift * d,
                2 * a - shift * c,
                2 * b - shift * d,
                c,
                d,
            ];
            let (first, second) = determinantal_divisors(&incoming);
            let (rank, factors) = if second != 0 {
                (2, [first, second / first])
            } else if first != 0 {
                (1, [first, 1])
            } else {
                (0, [1, 1])
            };
            let torsion: Vec<_> = factors.into_iter().filter(|&factor| factor > 1).collect();
            with_homology([1, 3, 2], &outgoing, &incoming, |homology| {
                assert_eq!(homology.cycle_rank(), 2);
                assert_eq!(homology.boundary_rank(), rank, "{incoming:?}");
                assert_eq!(homology.free_rank(), 2 - rank, "{incoming:?}");
                assert_eq!(
                    homology.torsion_invariants(),
                    torsion.as_slice(),
                    "{incoming:?}"
                );
                let mut basis = [0; 6];
                homology.cycle_basis_into(&mut basis).unwrap();
                assert_eq!(determinantal_divisors(&basis).1, 1);
                for column in 0..2 {
                    let dot = outgoing
                        .iter()
                        .enumerate()
                        .map(|(row, &coefficient)| coefficient * basis[2 * row + column])
                        .sum::<i128>();
                    assert_eq!(dot, 0);
                }
            });
        }
    }
}

#[test]
fn empty_and_full_rank_boundaries_preserve_exact_dimensions() {
    with_homology([1, 3, 0], &[1, 0, 0], &[], |homology| {
        assert_eq!(homology.cycle_rank(), 2);
        assert_eq!(homology.boundary_rank(), 0);
        assert_eq!(homology.free_rank(), 2);
        assert!(homology.torsion_invariants().is_empty());
        assert_eq!(
            homology.cycle_basis_into(&mut [0; 5]),
            Err(LatticeError::DimensionMismatch)
        );
    });
    with_homology([0, 3, 2], &[], &[2, 0, 0, 6, 0, 0], |homology| {
        assert_eq!(homology.cycle_rank(), 3);
        assert_eq!(homology.boundary_rank(), 2);
        assert_eq!(homology.free_rank(), 1);
        assert_eq!(homology.torsion_invariants(), &[2, 6]);
    });
    with_homology([2, 2, 3], &[1, 0, 0, 2], &[0; 6], |homology| {
        assert_eq!(homology.cycle_rank(), 0);
        assert_eq!(homology.boundary_rank(), 0);
        assert_eq!(homology.free_rank(), 0);
        assert!(homology.torsion_invariants().is_empty());
        homology.cycle_basis_into(&mut []).unwrap();
    });
    with_homology([2, 0, 3], &[], &[], |homology| {
        assert_eq!(homology.cycle_rank(), 0);
        assert_eq!(homology.boundary_rank(), 0);
        assert_eq!(homology.free_rank(), 0);
        assert!(homology.torsion_invariants().is_empty());
        homology.cycle_basis_into(&mut []).unwrap();
    });
}

#[test]
fn checker_rejects_forged_transform_inverse_and_invariant_factor() {
    let zero = matrix(0, 0, &[]);
    let identity = matrix(2, 2, &[1, 0, 0, 1]);
    let outgoing = matrix(0, 2, &[]);
    let incoming = matrix(2, 2, &[2, 0, 0, 6]);
    let outgoing_smith = SmithCertificate {
        left: zero,
        left_inverse: zero,
        right: identity,
        right_inverse: identity,
        diagonal: &[],
    };
    let incoming_smith = SmithCertificate {
        left: identity,
        left_inverse: identity,
        right: identity,
        right_inverse: identity,
        diagonal: &[2, 6],
    };
    let mut scratch = [0; 4];
    let good = verify_homology(
        outgoing,
        incoming,
        HomologyCertificate {
            outgoing: outgoing_smith,
            incoming: incoming_smith,
        },
        &mut scratch,
    )
    .unwrap()
    .unwrap();
    assert_eq!(good.torsion_invariants(), &[2, 6]);
    assert!(matches!(
        verify_homology(outgoing, incoming, good.certificate(), &mut scratch[..3]),
        Err(LatticeError::DimensionMismatch)
    ));

    let wrong_inverse = [2, 0, 0, 1];
    let forged = [
        HomologyCertificate {
            outgoing: SmithCertificate {
                right_inverse: matrix(2, 2, &wrong_inverse),
                ..outgoing_smith
            },
            incoming: incoming_smith,
        },
        HomologyCertificate {
            outgoing: outgoing_smith,
            incoming: SmithCertificate {
                diagonal: &[2, 12],
                ..incoming_smith
            },
        },
    ];
    for certificate in forged {
        assert!(
            verify_homology(outgoing, incoming, certificate, &mut scratch)
                .unwrap()
                .is_none()
        );
    }
}

#[test]
fn valid_individual_forms_do_not_certify_an_invalid_chain() {
    let outgoing = matrix(1, 2, &[1, 0]);
    let incoming = matrix(2, 1, &[1, 0]);
    let one = matrix(1, 1, &[1]);
    let two = matrix(2, 2, &[1, 0, 0, 1]);
    let certificate = HomologyCertificate {
        outgoing: SmithCertificate {
            left: one,
            left_inverse: one,
            right: two,
            right_inverse: two,
            diagonal: &[1],
        },
        incoming: SmithCertificate {
            left: two,
            left_inverse: two,
            right: one,
            right_inverse: one,
            diagonal: &[1],
        },
    };
    let mut scratch = [SENTINEL; 2];
    assert_eq!(check_chain_boundary(outgoing, incoming), Ok(false));
    assert!(
        verify_homology(outgoing, incoming, certificate, &mut scratch)
            .unwrap()
            .is_none()
    );

    let mut outgoing_storage = SmithStorage::new(1, 2);
    let mut incoming_storage = SmithStorage::new(2, 1);
    let result = construct_homology(
        outgoing,
        incoming,
        HomologyOutput {
            outgoing: outgoing_storage.output(),
            incoming: incoming_storage.output(),
        },
        &mut scratch,
        256,
    );
    assert!(matches!(
        result,
        Err(HomologyConstructionError::NotChainComplex)
    ));
    assert!(outgoing_storage.untouched());
    assert!(incoming_storage.untouched());
}

#[test]
fn both_output_shapes_and_scratch_are_checked_before_writes() {
    let outgoing = matrix(1, 2, &[1, 0]);
    let incoming = matrix(2, 2, &[0, 0, 2, 0]);
    let bad_dimensions = matrix(1, 1, &[0]);
    assert_eq!(
        check_chain_boundary(outgoing, bad_dimensions),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        homology_scratch_len(outgoing, bad_dimensions),
        Err(LatticeError::DimensionMismatch)
    );

    for short_scratch in [false, true] {
        let mut outgoing_storage = SmithStorage::new(1, 2);
        let mut incoming_storage = SmithStorage::new(2, 2);
        let mut scratch = [SENTINEL; 4];
        if !short_scratch {
            incoming_storage.right_inverse.pop();
        }
        let length = if short_scratch { 3 } else { 4 };
        let result = construct_homology(
            outgoing,
            incoming,
            HomologyOutput {
                outgoing: outgoing_storage.output(),
                incoming: incoming_storage.output(),
            },
            &mut scratch[..length],
            256,
        );
        assert!(matches!(
            result,
            Err(HomologyConstructionError::Lattice(
                LatticeConstructionError::Lattice(LatticeError::DimensionMismatch)
            ))
        ));
        assert!(outgoing_storage.untouched());
        assert!(incoming_storage.untouched());
        assert_eq!(scratch, [SENTINEL; 4]);
    }
}

#[test]
fn the_transformation_limit_applies_to_each_boundary_independently() {
    let outgoing = matrix(1, 2, &[-1, 0]);
    let incoming = matrix(2, 1, &[0, 1]);
    for limit in [0, 1] {
        let mut outgoing_storage = SmithStorage::new(1, 2);
        let mut incoming_storage = SmithStorage::new(2, 1);
        let result = construct_homology(
            outgoing,
            incoming,
            HomologyOutput {
                outgoing: outgoing_storage.output(),
                incoming: incoming_storage.output(),
            },
            &mut [0; 2],
            limit,
        );
        if limit == 0 {
            assert!(matches!(
                result,
                Err(HomologyConstructionError::Lattice(
                    LatticeConstructionError::WorkLimit
                ))
            ));
        } else {
            let homology = result.unwrap();
            assert_eq!(homology.free_rank(), 0);
            assert!(homology.torsion_invariants().is_empty());
        }
    }
}

#[test]
fn sparse_and_dense_rows_keep_dot_product_order_across_the_density_gate() {
    for cols in [1, 7, 8, 64] {
        for nonzero in [0, 2, 4, 6, 16] {
            let mut left = [0; 16];
            left[..nonzero].fill(1);
            let outgoing = matrix(1, 16, &left);
            let mut right: Vec<_> = (0..16 * cols)
                .map(|k| {
                    if k / cols % 2 == 0 {
                        i128::MAX
                    } else {
                        -i128::MAX
                    }
                })
                .collect();
            let check =
                |entries: &[i128]| check_chain_boundary(outgoing, matrix(16, cols, entries));
            assert_eq!(check(&right), Ok(true));
            if nonzero != 0 {
                right[nonzero * cols - 1] += 1;
                assert_eq!(check(&right), Ok(false));
                right[2 * cols - 1] = 1;
                assert_eq!(check(&right), Err(LatticeError::Capacity));
            }
        }
    }
}

#[test]
fn checked_chain_arithmetic_reports_capacity_even_if_the_exact_sum_is_zero() {
    let outgoing = matrix(1, 4, &[1, 1, 1, 1]);
    let largest = i128::MAX;
    let values = [largest, largest, -largest, -largest];
    let incoming = matrix(4, 1, &values);
    assert_eq!(
        check_chain_boundary(outgoing, incoming),
        Err(LatticeError::Capacity)
    );
}
