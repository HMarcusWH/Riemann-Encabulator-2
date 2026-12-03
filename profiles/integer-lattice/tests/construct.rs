use riemann_encabulator_integer_lattice::{
    construct_hermite, construct_smith, verify_hermite, verify_integral_obstruction,
    verify_modular_obstruction, verify_smith, HermiteCertificate, IntegerMatrix, IntegralSolve,
    LatticeConstructionError, LatticeError, ModularCoordinate, ModularSolve, SmithCertificate,
    SmithOutput, TransformOutput,
};
use std::collections::BTreeSet;

fn matrix(rows: usize, cols: usize, entries: &[i128]) -> IntegerMatrix<'_> {
    IntegerMatrix::new(rows, cols, entries).unwrap()
}

struct SmithStorage {
    rows: usize,
    cols: usize,
    left: Vec<i128>,
    left_inverse: Vec<i128>,
    right: Vec<i128>,
    right_inverse: Vec<i128>,
    diagonal: Vec<i128>,
}

impl SmithStorage {
    fn new(rows: usize, cols: usize) -> Self {
        Self {
            rows,
            cols,
            left: vec![93; rows * rows],
            left_inverse: vec![93; rows * rows],
            right: vec![93; cols * cols],
            right_inverse: vec![93; cols * cols],
            diagonal: vec![93; rows.min(cols)],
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

    fn certificate(&self) -> SmithCertificate<'_> {
        SmithCertificate {
            left: matrix(self.rows, self.rows, &self.left),
            left_inverse: matrix(self.rows, self.rows, &self.left_inverse),
            right: matrix(self.cols, self.cols, &self.right),
            right_inverse: matrix(self.cols, self.cols, &self.right_inverse),
            diagonal: &self.diagonal,
        }
    }
}

fn determinant(order: usize, data: &[i128]) -> i128 {
    if order == 0 {
        return 1;
    }
    let mut total = 0;
    for (col, &value) in data[..order].iter().enumerate() {
        let minor: Vec<_> = (1..order)
            .flat_map(|row| {
                (0..order)
                    .filter(move |&j| j != col)
                    .map(move |j| data[row * order + j])
            })
            .collect();
        let term = value * determinant(order - 1, &minor);
        total += if col % 2 == 0 { term } else { -term };
    }
    total
}

fn gcd(mut left: i128, mut right: i128) -> i128 {
    while right != 0 {
        (left, right) = (right, left % right);
    }
    left.abs()
}

fn minor_gcd(rows: usize, cols: usize, entries: &[i128], order: usize) -> i128 {
    let mut value = 0;
    let needed = u32::try_from(order).unwrap();
    for row_mask in (0usize..1usize << rows).filter(|mask| mask.count_ones() == needed) {
        for col_mask in (0usize..1usize << cols).filter(|mask| mask.count_ones() == needed) {
            let square: Vec<_> = (0..rows)
                .filter(|&row| (row_mask >> row) & 1 != 0)
                .flat_map(|row| {
                    (0..cols)
                        .filter(move |&col| (col_mask >> col) & 1 != 0)
                        .map(move |col| entries[row * cols + col])
                })
                .collect();
            value = gcd(value, determinant(order, &square));
        }
    }
    value
}

fn check_smith(rows: usize, cols: usize, entries: &[i128]) {
    let original = matrix(rows, cols, entries);
    let mut storage = SmithStorage::new(rows, cols);
    let mut scratch = vec![0; rows * cols];
    let rank = construct_smith(original, storage.output(), &mut scratch, 8_000).unwrap();
    let verified = verify_smith(original, storage.certificate(), &mut scratch)
        .unwrap()
        .unwrap();
    assert_eq!(verified.rank(), rank);
    let mut product = 1;
    for (index, &factor) in storage.diagonal.iter().enumerate() {
        product *= factor;
        assert_eq!(
            product,
            minor_gcd(rows, cols, entries, index + 1),
            "matrix {rows} × {cols} = {entries:?}, diagonal {:?}",
            storage.diagonal
        );
    }
}

#[test]
fn smith_invariant_factors_agree_with_independent_determinantal_divisors() {
    for (rows, cols, scale) in [(2, 2, 5i128), (2, 3, 3), (3, 2, 3)] {
        let mut entries = vec![0; rows * cols];
        for mut code in 0..scale.pow(u32::try_from(rows * cols).unwrap()) {
            for value in &mut entries {
                *value = code % scale - scale / 2;
                code /= scale;
            }
            check_smith(rows, cols, &entries);
        }
    }
    let mut seed = 0xD73BB2EC1D7072E9u64;
    for (rows, cols) in [(3, 3), (3, 4), (4, 3), (4, 4)] {
        let mut entries = vec![0; rows * cols];
        for trial in 0..40 {
            for value in &mut entries {
                seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
                *value = i128::from(seed >> 40) % 29 - 14;
            }
            if trial % 4 == 0 {
                for col in 0..cols {
                    entries[(rows - 1) * cols + col] = 2 * entries[col] - entries[cols + col];
                }
            }
            check_smith(rows, cols, &entries);
        }
    }
}

#[test]
fn smith_solution_and_saturated_kernel_transport_right_operations_in_correct_order() {
    let original = matrix(1, 3, &[2, 1, 1]);
    let mut storage = SmithStorage::new(1, 3);
    let mut scratch = [0; 3];
    assert_eq!(
        construct_smith(original, storage.output(), &mut scratch, 16),
        Ok(1)
    );
    let verified = verify_smith(original, storage.certificate(), &mut scratch)
        .unwrap()
        .unwrap();
    let mut solution = [0; 3];
    assert_eq!(
        verified.solve_integral_into(&[7], &mut solution, &mut [0]),
        Ok(IntegralSolve::Solved)
    );
    assert_eq!(2 * solution[0] + solution[1] + solution[2], 7);

    let witness = [-1, 1, 1];
    let mut kernel = [0; 6];
    verified.kernel_basis_into(&mut kernel).unwrap();
    for ((first, second), third) in kernel[..2].iter().zip(&kernel[2..4]).zip(&kernel[4..]) {
        assert_eq!(2 * first + second + third, 0);
    }
    let coordinates: Vec<i128> = storage
        .right_inverse
        .chunks_exact(3)
        .map(|row| {
            row.iter()
                .zip(witness)
                .map(|(left, right)| left * right)
                .sum()
        })
        .collect();
    assert_eq!(coordinates[0], 0);
    let rebuilt: Vec<i128> = kernel
        .chunks_exact(2)
        .map(|row| row[0] * coordinates[1] + row[1] * coordinates[2])
        .collect();
    assert_eq!(rebuilt, witness);
}

#[test]
fn integral_congruence_and_zero_row_obstructions_replay_independently() {
    let original = matrix(2, 1, &[2, 4]);
    let mut storage = SmithStorage::new(2, 1);
    let mut scratch = [0; 2];
    construct_smith(original, storage.output(), &mut scratch, 4).unwrap();
    let verified = verify_smith(original, storage.certificate(), &mut scratch)
        .unwrap()
        .unwrap();
    for (rhs, expected_divisor) in [([1, 2], 2), ([2, 3], 0)] {
        let mut solution = [93];
        let IntegralSolve::Incompatible { row, divisor, .. } = verified
            .solve_integral_into(&rhs, &mut solution, &mut [0])
            .unwrap()
        else {
            panic!("expected an exact obstruction");
        };
        assert_eq!(divisor, expected_divisor);
        assert_eq!(solution, [93]);
        let witness = verified.left_transform_row(row).unwrap();
        assert_eq!(
            verify_integral_obstruction(original, &rhs, witness, divisor),
            Ok(true)
        );
        assert_eq!(
            verify_integral_obstruction(original, &[2, 4], witness, divisor),
            Ok(false)
        );
    }
}

#[test]
fn hermite_is_canonical_under_integer_row_changes_and_checks_the_actual_input() {
    let first = matrix(3, 3, &[2, -5, 1, 4, -3, 2, 0, 7, 0]);
    let changed = matrix(3, 3, &[0, -7, 0, 2, -5, 1, 6, -8, 3]);
    let expected = [2, 2, 1, 0, 7, 0, 0, 0, 0];
    for input in [first, changed] {
        let (mut left, mut inverse, mut form) = ([0; 9], [0; 9], [0; 9]);
        let rank = construct_hermite(
            input,
            TransformOutput {
                forward: &mut left,
                inverse: &mut inverse,
            },
            &mut form,
            64,
        )
        .unwrap();
        assert_eq!(rank, 2);
        assert_eq!(form, expected);
        let certificate = HermiteCertificate {
            left: matrix(3, 3, &left),
            left_inverse: matrix(3, 3, &inverse),
            form: matrix(3, 3, &form),
        };
        assert_eq!(verify_hermite(input, certificate), Ok(Some(2)));
        let forged = HermiteCertificate {
            form: matrix(3, 3, &[2, 9, 1, 0, 7, 0, 0, 0, 0]),
            ..certificate
        };
        assert_eq!(verify_hermite(input, forged), Ok(None));
        let other_matrix = HermiteCertificate {
            form: matrix(3, 3, &[2, 2, 2, 0, 7, 0, 0, 0, 0]),
            ..certificate
        };
        assert_eq!(verify_hermite(input, other_matrix), Ok(None));
    }
}

#[test]
fn modular_solution_families_equal_brute_force_over_composite_rings() {
    let original = matrix(2, 3, &[4, -14, 14, -2, 10, -10]);
    let mut storage = SmithStorage::new(2, 3);
    let mut scratch = [0; 6];
    construct_smith(original, storage.output(), &mut scratch, 80).unwrap();
    let verified = verify_smith(original, storage.certificate(), &mut scratch)
        .unwrap()
        .unwrap();
    for modulus in 2u128..=9 {
        let m = modulus as i128;
        let mut factors = [0; 3];
        verified
            .modular_kernel_factors_into(modulus, &mut factors)
            .unwrap();
        assert_eq!(
            Ok(factors.iter().product()),
            verified.modular_kernel_cardinality(modulus)
        );
        for rhs in [[0, 0], [4, -2], [1, 0], [8, 1]] {
            let mut expected = BTreeSet::new();
            for x in 0..m {
                for y in 0..m {
                    for z in 0..m {
                        if (4 * x - 14 * y + 14 * z - rhs[0]) % m == 0
                            && (-2 * x + 10 * y - 10 * z - rhs[1]) % m == 0
                        {
                            expected.insert([x as u128, y as u128, z as u128]);
                        }
                    }
                }
            }
            let mut coordinates = [ModularCoordinate::default(); 3];
            match verified
                .solve_modular_into(&rhs, modulus, &mut coordinates)
                .unwrap()
            {
                ModularSolve::Solved => {
                    let [a, b, c] = coordinates;
                    let mut obtained = BTreeSet::new();
                    for x in 0..a.count {
                        for y in 0..b.count {
                            for z in 0..c.count {
                                let smith = [
                                    a.residue + x * a.step,
                                    b.residue + y * b.step,
                                    c.residue + z * c.step,
                                ];
                                let mut lifted = [0; 3];
                                assert_eq!(
                                    verified.lift_modular_coordinates_into(
                                        &smith,
                                        modulus,
                                        &mut lifted,
                                    ),
                                    Ok(true)
                                );
                                assert!(obtained.insert(lifted));
                            }
                        }
                    }
                    assert_eq!(obtained, expected);
                    assert!(!obtained.is_empty());
                }
                ModularSolve::Incompatible { row, divisor, .. } => {
                    assert!(expected.is_empty());
                    assert_eq!(
                        verify_modular_obstruction(
                            original,
                            &rhs,
                            modulus,
                            verified.left_transform_row(row).unwrap(),
                            divisor,
                        ),
                        Ok(true)
                    );
                }
            }
        }
    }
}

#[test]
fn modular_solutions_cover_full_width_moduli_and_factored_counts() {
    let input = matrix(1, 2, &[2, 0]);
    let mut storage = SmithStorage::new(1, 2);
    let mut scratch = [0; 2];
    construct_smith(input, storage.output(), &mut scratch, 0).unwrap();
    let verified = verify_smith(input, storage.certificate(), &mut scratch)
        .unwrap()
        .unwrap();
    let mut coordinates = [ModularCoordinate::default(); 2];
    let m = u128::MAX;
    assert_eq!(
        verified.solve_modular_into(&[-1], m, &mut coordinates),
        Ok(ModularSolve::Solved)
    );
    assert_eq!(coordinates[0].residue, (m - 1) / 2);
    assert_eq!(coordinates[0].count, 1);
    assert_eq!(coordinates[1].count, m);
    let mut lifted = [7; 2];
    assert_eq!(
        verified.lift_modular_coordinates_into(&[0, m], m, &mut lifted),
        Ok(false)
    );
    assert_eq!(lifted, [7; 2]);

    let mut factors = [0; 2];
    assert_eq!(
        verified.modular_kernel_factors_into(m - 1, &mut factors),
        Ok(())
    );
    assert_eq!(factors, [2, m - 1]);
    assert_eq!(
        verified.modular_kernel_cardinality(m - 1),
        Err(LatticeError::Capacity)
    );
}

#[test]
fn empty_shapes_checked_capacity_and_transformation_limits() {
    for (rows, cols) in [(0, 0), (0, 2), (2, 0)] {
        let input = matrix(rows, cols, &[]);
        let mut storage = SmithStorage::new(rows, cols);
        assert_eq!(construct_smith(input, storage.output(), &mut [], 0), Ok(0));
        let verified = verify_smith(input, storage.certificate(), &mut [])
            .unwrap()
            .unwrap();
        assert_eq!(verified.rank(), 0);
        let mut kernel = vec![0; cols * cols];
        verified.kernel_basis_into(&mut kernel).unwrap();
        assert_eq!(kernel, storage.right);
        assert_eq!(
            construct_hermite(
                input,
                TransformOutput {
                    forward: &mut storage.left,
                    inverse: &mut storage.left_inverse,
                },
                &mut [],
                0,
            ),
            Ok(0)
        );
    }

    let mut storage = SmithStorage::new(1, 1);
    let mut scratch = [93];
    assert_eq!(
        construct_smith(matrix(1, 1, &[1]), storage.output(), &mut [], 1),
        Err(LatticeError::DimensionMismatch.into())
    );
    assert_eq!(storage.left, [93]);
    assert_eq!(
        construct_smith(matrix(1, 1, &[-1]), storage.output(), &mut scratch, 0),
        Err(LatticeConstructionError::WorkLimit)
    );
    assert_eq!(
        construct_smith(
            matrix(1, 1, &[i128::MIN]),
            storage.output(),
            &mut scratch,
            1,
        ),
        Err(LatticeError::Capacity.into())
    );
}
