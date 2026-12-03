use riemann_encabulator_integer_lattice::{
    is_residue_unit, verify_smith, IntegerMatrix, LatticeError, SmithCertificate,
};

fn mat(rows: usize, cols: usize, data: &[i128]) -> IntegerMatrix<'_> {
    IntegerMatrix::new(rows, cols, data).unwrap()
}

fn rectangular_certificate(diagonal: &[i128]) -> SmithCertificate<'_> {
    SmithCertificate {
        left: mat(2, 2, &[1, 1, 1, 2]),
        left_inverse: mat(2, 2, &[2, -1, -1, 1]),
        right: mat(3, 3, &[1, 2, 0, 0, 1, 1, 0, 0, 1]),
        right_inverse: mat(3, 3, &[1, -2, 2, 0, 1, -1, 0, 0, 1]),
        diagonal,
    }
}

#[test]
fn rectangular_smith_certificate_checks_original_identity_and_integer_invariants() {
    let original = mat(2, 3, &[4, -14, 14, -2, 10, -10]);
    let mut scratch = [0; 6];
    let verified = verify_smith(original, rectangular_certificate(&[2, 6]), &mut scratch)
        .unwrap()
        .unwrap();
    assert_eq!(scratch, [2, -4, 4, 0, 6, -6]);
    assert_eq!(verified.rank(), 2);
    assert_eq!(verified.image_index(), Ok(Some(12)));
    assert_eq!(verified.integral_rhs_compatible(&[4, -2]), Ok(true));
    assert_eq!(verified.integral_rhs_compatible(&[2, -1]), Ok(false));
    assert_eq!(
        verified.integral_rhs_compatible(&[0]),
        Err(LatticeError::DimensionMismatch)
    );

    for modulus in 2i128..=12 {
        let mut exact_count = 0;
        for x in 0..modulus {
            for y in 0..modulus {
                for z in 0..modulus {
                    if (4 * x - 14 * y + 14 * z) % modulus == 0
                        && (-2 * x + 10 * y - 10 * z) % modulus == 0
                    {
                        exact_count += 1;
                    }
                }
            }
        }
        assert_eq!(
            verified.modular_kernel_cardinality(modulus as u128),
            Ok(exact_count)
        );
    }
}

#[test]
fn forged_divisibility_inverses_and_coordinate_transports_are_rejected() {
    let original = mat(2, 3, &[4, -14, 14, -2, 10, -10]);
    let mut scratch = [99; 6];
    for diagonal in [[-2, 6], [0, 6], [2, 3], [2, 4]] {
        assert!(
            verify_smith(original, rectangular_certificate(&diagonal), &mut scratch)
                .unwrap()
                .is_none()
        );
    }

    let correct = rectangular_certificate(&[2, 6]);
    let reversed_right = SmithCertificate {
        right: correct.right_inverse,
        right_inverse: correct.right,
        ..correct
    };
    assert!(verify_smith(original, reversed_right, &mut scratch)
        .unwrap()
        .is_none());
    let bad_inverse = SmithCertificate {
        left_inverse: mat(2, 2, &[1, 0, 0, 1]),
        ..correct
    };
    assert!(verify_smith(original, bad_inverse, &mut scratch)
        .unwrap()
        .is_none());
    let forged_scale = SmithCertificate {
        left: mat(1, 1, &[2]),
        left_inverse: mat(1, 1, &[1]),
        right: mat(1, 1, &[1]),
        right_inverse: mat(1, 1, &[1]),
        diagonal: &[6],
    };
    assert!(verify_smith(mat(1, 1, &[3]), forged_scale, &mut [0])
        .unwrap()
        .is_none());
}

#[test]
fn zero_shapes_nonunit_domains_and_capacity_are_explicit() {
    let empty = mat(0, 0, &[]);
    let identity2 = mat(2, 2, &[1, 0, 0, 1]);
    let no_rows = SmithCertificate {
        left: empty,
        left_inverse: empty,
        right: identity2,
        right_inverse: identity2,
        diagonal: &[],
    };
    let verified = verify_smith(mat(0, 2, &[]), no_rows, &mut [])
        .unwrap()
        .unwrap();
    assert_eq!(verified.image_index(), Ok(Some(1)));
    assert_eq!(verified.modular_kernel_cardinality(4), Ok(16));
    assert_eq!(
        verified.modular_kernel_cardinality(0),
        Err(LatticeError::InvalidModulus)
    );
    assert_eq!(
        verified.modular_kernel_cardinality(u128::MAX),
        Err(LatticeError::Capacity)
    );

    let no_columns = SmithCertificate {
        left: identity2,
        left_inverse: identity2,
        right: empty,
        right_inverse: empty,
        diagonal: &[],
    };
    let checked = verify_smith(mat(2, 0, &[]), no_columns, &mut [])
        .unwrap()
        .unwrap();
    assert_eq!(checked.image_index(), Ok(None));
    assert_eq!(checked.integral_rhs_compatible(&[0, 1]), Ok(false));
    assert_eq!(checked.integral_rhs_compatible(&[0, 0]), Ok(true));
    assert_eq!(checked.modular_kernel_cardinality(4), Ok(1));

    assert_eq!(is_residue_unit(i128::MIN, 3), Ok(true));
    assert_eq!(is_residue_unit(i128::MIN, 6), Ok(false));
    assert_eq!(is_residue_unit(-5, 6), Ok(true));
    assert_eq!(is_residue_unit(2, 6), Ok(false));
    assert_eq!(is_residue_unit(1, 1), Err(LatticeError::InvalidModulus));
}

#[test]
fn checked_intermediates_do_not_wrap_and_shape_error_preserves_workspace() {
    let huge = i128::MAX;
    let left = [1, huge, 0, 1];
    let inverse = [1, -huge, 0, 1];
    let cert = SmithCertificate {
        left: mat(2, 2, &left),
        left_inverse: mat(2, 2, &inverse),
        right: mat(1, 1, &[1]),
        right_inverse: mat(1, 1, &[1]),
        diagonal: &[1],
    };
    let matrix = mat(2, 1, &[1, 2]);
    let mut short = [99];
    assert!(matches!(
        verify_smith(matrix, cert, &mut short),
        Err(LatticeError::DimensionMismatch)
    ));
    assert_eq!(short, [99]);
    assert!(matches!(
        verify_smith(matrix, cert, &mut [0; 2]),
        Err(LatticeError::Capacity)
    ));
    assert!(matches!(
        IntegerMatrix::new(usize::MAX, 2, &[]),
        Err(LatticeError::Capacity)
    ));
}
