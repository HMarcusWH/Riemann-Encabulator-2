//! Public core replay of the independent graded-coordinate oracle.

use riemann_encabulator::{
    chain_map::{commutes, homotopy, zero_composite},
    filtered_map::{neighbors, preserves},
    graded::{degree, homogeneous, tensor_index, Grading},
    signed_action::{complement_into, face_into, permutation_sign},
    wide::{Rational128 as Q, Rational128Matrix as M, WideError},
    Error,
};

fn row(id: &str) -> (Vec<&'static str>, &'static str) {
    let rows = include_str!("fixtures/graded-core.tsv");
    let (data, expected) = rows
        .lines()
        .find_map(|s| {
            let (key, tail) = s.split_once('\t')?;
            (key == id).then(|| tail.split_once('\t').unwrap())
        })
        .unwrap();
    (data.split(';').collect(), expected)
}

fn parse<T: std::str::FromStr>(src: &str) -> Vec<T>
where
    T::Err: std::fmt::Debug,
{
    src.split(',').map(|x| x.parse().unwrap()).collect()
}

fn values(src: &str) -> Vec<Q> {
    src.split(',')
        .map(|x| {
            let (a, b) = x.split_once('/').unwrap_or((x, "1"));
            Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
        })
        .collect()
}

#[test]
fn graded_basis_reference() {
    let (a, expected) = row("REF-SOLVER-GRADED");
    let source: Vec<_> = parse(a[0])
        .into_iter()
        .map(|x| degree(x, Grading::Chain, 1).unwrap())
        .collect();
    let dst = parse(a[1]);
    let map = values(a[2]);
    let (size, idx) = tensor_index((dst.len(), source.len()), (1, 1)).unwrap();
    let ok = homogeneous(&source, &dst, M::new(2, 3, &map).unwrap(), 1).unwrap();
    assert_eq!(
        format!(
            "{},{},{},{size},{idx},{ok}",
            source[0], source[1], source[2]
        ),
        expected
    );
    println!("RUST_REFERENCE_CASE REF-SOLVER-GRADED: PASS");
}

#[test]
fn signed_action_reference() {
    let (a, expected) = row("REF-SOLVER-SIGNED-ACTION");
    let perm = parse(a[1]);
    let sign = permutation_sign(&parse(a[0]), &perm).unwrap();
    let mut face = [0; 3];
    let face_sign = face_into(&perm, 1, &mut face).unwrap();
    let mut complement = [0; 2];
    let comp_sign = complement_into(5, &parse(a[2]), &mut complement).unwrap();
    assert_eq!(
        format!(
            "{sign},{face_sign},{},{},{},{comp_sign},{},{}",
            face[0], face[1], face[2], complement[0], complement[1]
        ),
        expected
    );
    println!("RUST_REFERENCE_CASE REF-SOLVER-SIGNED-ACTION: PASS");
}

#[test]
fn chain_map_reference() {
    let (a, expected) = row("REF-SOLVER-CHAIN-MAP");
    let values: Vec<_> = a.into_iter().map(values).collect();
    let da = M::new(2, 2, &values[0]).unwrap();
    let db = M::new(3, 3, &values[1]).unwrap();
    let f = M::new(3, 2, &values[2]).unwrap();
    let h = M::new(3, 2, &values[3]).unwrap();
    let z = M::new(3, 2, &[Q::ZERO; 6]).unwrap();
    assert_eq!(
        format!(
            "{},{},{},{}",
            zero_composite(da, da).unwrap(),
            zero_composite(db, db).unwrap(),
            commutes(da, db, f).unwrap(),
            homotopy(da, db, f, z, h).unwrap()
        ),
        expected
    );
    println!("RUST_REFERENCE_CASE REF-SOLVER-CHAIN-MAP: PASS");
}

#[test]
fn filtered_map_reference() {
    let (a, expected) = row("REF-SOLVER-FILTERED-MAP");
    let map = values(a[2]);
    let ok = preserves(&parse(a[0]), &parse(a[1]), M::new(2, 3, &map).unwrap(), 1).unwrap();
    let page = parse::<i32>(a[3]);
    let [(p, q), (u, v)] = neighbors(page[0], page[1], page[2].try_into().unwrap()).unwrap();
    assert_eq!(format!("{ok},{p},{q},{u},{v}"), expected);
    println!("RUST_REFERENCE_CASE REF-SOLVER-FILTERED-MAP: PASS");
}

#[test]
fn reject_graded_shift_or_empty_index() {
    let i = M::new(1, 1, &[Q::ONE]).unwrap();
    assert_eq!(homogeneous(&[1], &[1], i, -1), Ok(false));
    assert_eq!(
        tensor_index((1, 0), (0, 0)),
        Err(WideError::DimensionMismatch)
    );
}

#[test]
fn reject_duplicated_slots() {
    assert_eq!(
        permutation_sign(&[1, 2], &[0, 0]),
        Err(Error::InvalidDomain)
    );
    let mut dst = [7; 2];
    assert_eq!(
        complement_into(4, &[1, 1], &mut dst),
        Err(Error::InvalidDomain)
    );
    assert_eq!(dst, [7; 2]);
}

#[test]
fn reject_noncommuting_or_wrong_homotopy() {
    let d = M::new(2, 2, &[Q::ZERO, Q::ZERO, Q::ONE, Q::ZERO]).unwrap();
    let f = M::new(2, 2, &[Q::ONE, Q::ZERO, Q::ZERO, Q::ZERO]).unwrap();
    let z = M::new(2, 2, &[Q::ZERO; 4]).unwrap();
    assert_eq!(commutes(d, d, f), Ok(false));
    assert_eq!(homotopy(d, d, f, z, z), Ok(false));
}

#[test]
fn reject_filtration_loss_or_neighbor_overflow() {
    let i = M::new(1, 1, &[Q::ONE]).unwrap();
    assert_eq!(preserves(&[0], &[-1], i, 0), Ok(false));
    assert_eq!(neighbors(i32::MIN, 0, 1), Err(WideError::Overflow));
}
