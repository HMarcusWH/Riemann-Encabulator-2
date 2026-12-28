//! First checked clocks for the four new finite modules.
//! Compile against a local release library with replay.sh.
#![forbid(unsafe_code)]
use riemann_encabulator::{
    chain_map::{commutes, homotopy, zero_composite},
    filtered_map::{neighbors, preserves},
    graded::{degree, homogeneous, tensor_index, Grading},
    signed_action::{complement_into, face_into, koszul, permutation_sign},
    wide::{Rational128 as Q, Rational128Matrix as M, WideError},
    Error,
};
use std::hint::black_box as opaque;
use std::time::Instant;

fn sample(name: &str, count: usize, mut check: impl FnMut()) {
    for batch in 0..=15 {
        let start = Instant::now();
        for _ in 0..count {
            check();
        }
        let ns = start.elapsed().as_nanos();
        if batch != 0 {
            println!("{name}\t{batch}\t{count}\t{ns}");
        }
    }
}

fn main() {
    // Eleven independent pairs. On pair i, d(2i) = w_i(2i+1) and
    // h(2i+1) = (2i)/w_i. Thus d² = 0 and dh + hd = identity.
    const N: usize = 22;
    let mut boundary = [Q::ZERO; N * N];
    let mut contraction = boundary;
    let mut identity = boundary;
    let zero = boundary;
    for i in 0..N {
        identity[i * N + i] = Q::ONE;
        if i % 2 == 0 {
            let a = i as i128 + 2;
            boundary[(i + 1) * N + i] = Q::new(a, a + 1).unwrap();
            contraction[i * N + i + 1] = Q::new(a + 1, a).unwrap();
        }
    }
    let d = M::new(N, N, &boundary).unwrap();
    let h = M::new(N, N, &contraction).unwrap();
    let id = M::new(N, N, &identity).unwrap();
    let z = M::new(N, N, &zero).unwrap();
    let degrees: Vec<_> = (0..N as i32).map(|i| i % 2 - 1).collect();
    let order: Vec<_> = (0..N).rev().collect();
    let evens: Vec<_> = (0..N).step_by(2).collect();
    let odds: Vec<_> = (1..N).step_by(2).collect();
    let mut face = [0; N - 1];
    let expected_face: Vec<_> = order[..9].iter().chain(&order[10..]).copied().collect();
    let mut rest = [0; N / 2];

    // The homotopy predicate checks one matrix identity. Establish its
    // grading, square-zero and cochain-map premises independently.
    for (map, shift) in [(d, 1), (h, -1), (id, 0), (z, 0)] {
        assert_eq!(homogeneous(&degrees, &degrees, map, shift), Ok(true));
    }
    assert_eq!(zero_composite(d, d), Ok(true));
    for map in [id, z] {
        assert_eq!(commutes(d, d, map), Ok(true));
    }

    // Every positive case has an untimed control. A changed sign is an
    // ordinary value. A malformed permutation or index must be rejected.
    assert_eq!(
        degree(i32::MIN, Grading::Chain, 0),
        Err(WideError::Overflow)
    );
    assert_eq!(
        tensor_index((22, 7), (22, 0)),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(homogeneous(&degrees, &degrees, h, 1), Ok(false));
    assert_eq!(preserves(&degrees, &degrees, d, 2), Ok(false));
    assert_eq!(neighbors(i32::MIN, 0, 1), Err(WideError::Overflow));
    assert_eq!(zero_composite(d, h), Ok(false));
    assert_eq!(commutes(d, d, h), Ok(false));
    assert_eq!(homotopy(d, d, z, id, h), Ok(false));
    assert_eq!(koszul(-3, 2), 1);
    assert_eq!(
        permutation_sign(&degrees, &[1; N]),
        Err(Error::InvalidDomain)
    );
    assert_eq!(face_into(&order, N, &mut face), Err(Error::InvalidDomain));
    assert_eq!(face, [0; N - 1]);
    assert_eq!(
        complement_into(N, &order[..N / 2], &mut rest),
        Err(Error::InvalidDomain)
    );
    assert_eq!(rest, [0; N / 2]);

    sample("degree", 250_000, || {
        assert_eq!(
            degree(opaque(7), opaque(Grading::Chain), opaque(-3)),
            Ok(-10)
        )
    });
    sample("tensor_index", 250_000, || {
        assert_eq!(tensor_index(opaque((N, 7)), opaque((8, 6))), Ok((154, 62)))
    });
    sample("homogeneous", 2_000, || {
        assert_eq!(
            homogeneous(opaque(&degrees), opaque(&degrees), opaque(d), opaque(1)),
            Ok(true)
        )
    });
    sample("preserves", 2_000, || {
        assert_eq!(
            preserves(opaque(&degrees), opaque(&degrees), opaque(d), opaque(1)),
            Ok(true)
        )
    });
    sample("neighbors", 250_000, || {
        assert_eq!(
            neighbors(opaque(-5), opaque(6), opaque(8)),
            Ok([(-13, 13), (3, -1)])
        )
    });
    sample("zero_composite", 50, || {
        assert_eq!(zero_composite(opaque(d), opaque(d)), Ok(true))
    });
    sample("commutes", 24, || {
        assert_eq!(commutes(opaque(d), opaque(d), opaque(id)), Ok(true))
    });
    sample("homotopy", 24, || {
        assert_eq!(
            homotopy(opaque(d), opaque(d), opaque(id), opaque(z), opaque(h)),
            Ok(true)
        )
    });
    sample("koszul", 500_000, || {
        assert_eq!(koszul(opaque(-3), opaque(1)), -1)
    });
    // Both signs are negative. Reversal exchanges 55 odd pairs, and
    // moving the evens ahead of the odds crosses 0+1+...+10 = 55 times.
    sample("permutation_sign", 2_000, || {
        assert_eq!(permutation_sign(opaque(&degrees), opaque(&order)), Ok(-1))
    });
    sample("face_into", 50_000, || {
        assert_eq!(
            face_into(opaque(&order), opaque(9), opaque(&mut face)),
            Ok(-1)
        );
        assert_eq!(face.as_slice(), expected_face)
    });
    sample("complement_into", 20_000, || {
        assert_eq!(
            complement_into(opaque(N), opaque(&evens), opaque(&mut rest)),
            Ok(-1)
        );
        assert_eq!(rest.as_slice(), odds)
    });
}
