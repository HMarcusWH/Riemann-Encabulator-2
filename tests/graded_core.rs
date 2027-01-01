//! Public core checks for graded, signed and filtered maps.
use riemann_encabulator::{
    chain_map::{commutes, homotopy, zero_composite},
    filtered_map::{neighbors, preserves},
    graded::{degree, homogeneous, tensor_index, Grading},
    signed_action::{complement_into, face_into, koszul, permutation_sign},
    wide::{Rational128 as Q, Rational128Matrix as M, WideError},
    Error,
};
#[test]
fn signed_faces_and_complements() {
    assert_eq!(koszul(-3, 1), -1);
    assert_eq!(permutation_sign(&[1, 2, -1], &[2, 0, 1]), Ok(-1));
    assert_eq!(
        permutation_sign(&[1, 1], &[1, 1]),
        Err(Error::InvalidDomain)
    );
    let mut out = [99, 99];
    assert_eq!(face_into(&[0, 1, 2], 1, &mut out), Ok(-1));
    assert_eq!(out, [0, 2]);
    assert_eq!(complement_into(4, &[1, 2], &mut out), Ok(1));
    assert_eq!(out, [0, 3]);
    assert_eq!(
        complement_into(4, &[0, 0], &mut out),
        Err(Error::InvalidDomain)
    );
    assert_eq!(out, [0, 3]);
    assert_eq!(
        face_into(&[0, 1], 0, &mut out),
        Err(Error::DimensionMismatch)
    );
}
#[test]
fn contractible_pair() {
    let (a, b) = (Q::ONE, Q::ZERO);
    let identity = [a, b, b, a];
    let boundary = [b, b, a, b];
    let shift = [b, a, b, b];
    let d = M::new(2, 2, &boundary).unwrap();
    let i = M::new(2, 2, &identity).unwrap();
    let x = M::new(2, 2, &shift).unwrap();
    let z = M::new(2, 2, &[Q::ZERO; 4]).unwrap();
    assert!(homogeneous(&[-1, 0], &[-1, 0], d, 1).unwrap());
    assert!(!homogeneous(&[-1, 0], &[-1, 0], d, -1).unwrap());
    assert!(zero_composite(d, d).unwrap());
    assert!(commutes(d, d, i).unwrap());
    assert!(homotopy(d, d, i, z, x).unwrap());
    assert!(!homotopy(d, d, z, i, x).unwrap());
    assert!(preserves(&[0, 2], &[0, 2], d, 2).unwrap());
    assert!(!preserves(&[0, 2], &[0, 2], d, 3).unwrap());
    assert_eq!(neighbors(0, 0, 2), Ok([(-2, 1), (2, -1)]));
    assert_eq!(neighbors(i32::MAX, 0, 1), Err(WideError::Overflow));
    let empty = M::new(0, 0, &[]).unwrap();
    assert!(zero_composite(empty, empty).unwrap());
    assert_eq!(zero_composite(d, empty), Err(WideError::DimensionMismatch));
    assert_eq!(
        degree(i32::MIN, Grading::Chain, 0),
        Err(WideError::Overflow)
    );
    assert_eq!(
        tensor_index((usize::MAX, 2), (0, 0)),
        Err(WideError::Overflow)
    );
}

#[test]
fn chain_shift_checks_the_final_degree() {
    let edge = [
        i32::MIN,
        i32::MIN + 1,
        -2,
        -1,
        0,
        1,
        2,
        i32::MAX - 1,
        i32::MAX,
    ];
    for input in edge {
        for shift in edge {
            for sign in [-1, 1] {
                let mode = if sign < 0 {
                    Grading::Chain
                } else {
                    Grading::Cochain
                };
                let expected = i32::try_from(sign * i64::from(input) + i64::from(shift))
                    .map_err(|_| WideError::Overflow);
                assert_eq!(degree(input, mode, shift), expected);
            }
        }
    }
}
