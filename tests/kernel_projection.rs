use riemann_encabulator::{
    kernel_projection::verify,
    wide::{Rational128 as Q, Rational128Matrix as M, WideError},
};

#[test]
fn kernel_projection_reference() {
    let line = include_str!("fixtures/kernel-projection.tsv").trim_end();
    let mut parts = line.split('\t');
    assert_eq!(parts.next(), Some("REF-SOLVER-KERNEL-PROJECTION"));
    let matrices = parts
        .next()
        .unwrap()
        .split(';')
        .map(|s| {
            s.split(',')
                .map(|v| {
                    let (a, b) = v.split_once('/').unwrap_or((v, "1"));
                    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
                })
                .collect::<Vec<_>>()
        })
        .collect::<Vec<_>>();
    let d = M::new(1, 2, &matrices[0]).unwrap();
    let p = M::new(2, 2, &matrices[1]).unwrap();
    let b = M::new(2, 1, &matrices[2]).unwrap();
    assert_eq!(verify(d, p, b), Ok(parts.next().unwrap().parse().unwrap()));
    assert_eq!(parts.next(), None);
    println!("RUST_REFERENCE_CASE REF-SOLVER-KERNEL-PROJECTION: PASS");
}

#[test]
fn reject_false_kernel_retraction() {
    let z = Q::ZERO;
    let u = Q::ONE;
    let data = [u, z, z, u];
    let d = M::new(1, 2, &data[..2]).unwrap();
    let b = M::new(2, 1, &data[..2]).unwrap();
    let id = M::new(2, 2, &data).unwrap();
    let null = [z; 4];
    // The zero map kills D but fails to fix its kernel. The identity fails DP=0.
    assert_eq!(verify(d, M::new(2, 2, &null).unwrap(), b), Ok(false));
    assert_eq!(verify(d, id, b), Ok(false));
    assert_eq!(verify(d, id, d), Err(WideError::DimensionMismatch));
    assert_eq!(
        verify(M::new(0, 2, &[]).unwrap(), id, M::new(2, 0, &[]).unwrap()),
        Ok(true)
    );
    let zero = M::new(0, 0, &[]).unwrap();
    assert_eq!(verify(zero, zero, zero), Ok(true));
    let huge = [Q::from_i128(i128::MAX)];
    let two = [Q::from_i128(2)];
    let q = M::new(1, 1, &huge).unwrap();
    assert!(verify(q, M::new(1, 1, &two).unwrap(), q).is_err());
}
