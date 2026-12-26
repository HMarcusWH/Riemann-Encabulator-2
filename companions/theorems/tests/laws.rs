use riemann_encabulator_theorems::{
    classify, conjecture, conjecture_on_support, verify, verify_minimal, Decision, Error,
    MAX_DIMENSION, MAX_ORDER, MAX_SAMPLES,
};

#[test]
fn replays_frozen_alternating_language() -> Result<(), Error> {
    // PR 24, research/accumulation/bank/data/final.json, 4439d495135cd7110e23d0fb.
    let samples = [
        2, 5, 5, 8, 10, 15, 20, 30, 40, 63, 79, 123, 159, 249, 315, 493, 628, 981, 1251, 1954,
        2492, 3893, 4964, 7756, 9888, 15449, 19697, 30775, 39235, 61301, 78155, 122109,
    ];
    let taps = conjecture_on_support(&samples, &[0, 2, 4, 6, 8, 10, 12, 14])?.unwrap();
    assert_eq!(taps, [-1, 0, -1, 0, -1, 0, -1, 0, -1, 0, -1, 0, -1, 0, 1]);
    let mut matrix = vec![vec![0; 14]; 14];
    matrix[0][7..].fill(1);
    for j in 0..7 {
        matrix[j + 7][j] = 1;
        if j != 6 {
            matrix[j + 1][j + 7] = 1;
        }
    }
    let output = [2, 3, 3, 3, 3, 2, 3, 5, 3, 2, 2, 5, 2, 5];
    let mut initial = [0; 14];
    initial[0] = 1;
    assert!(verify_minimal(&matrix, &output, &initial, &taps)?);
    assert_eq!(conjecture(&samples, 16)?, Some(taps));
    Ok(())
}

#[test]
fn finite_fit_can_fail_at_the_last_required_shift() -> Result<(), Error> {
    let taps = conjecture(&[1, 1], 1)?.unwrap();
    // Outputs 1, 1, 0, ... . The residual at k=0 vanishes, but k=1 fails.
    let matrix = [vec![0, 1], vec![0, 0]];
    assert!(!verify(&matrix, &[1, 0], &[1, 1], &taps)?);
    assert!(verify_minimal(&matrix, &[1, 0], &[1, 1], &[0, 0, 1])?);
    Ok(())
}

#[test]
fn checks_fixed_orbit_and_rejects_nonminimal_multiples() -> Result<(), Error> {
    let matrix = [vec![1, 0], vec![0, 2]];
    let output = [1, 1];
    let taps = [-1, 1];
    assert!(verify_minimal(&matrix, &output, &[1, 0], &taps)?);
    assert!(!verify(&matrix, &output, &[0, 1], &taps)?);
    assert!(!verify(&matrix, &output, &[1, 0], &[1, 1])?);
    assert!(verify(&matrix, &output, &[1, 0], &[2, -3, 1])?);
    assert!(!verify_minimal(&matrix, &output, &[1, 0], &[2, -3, 1])?);
    assert!(verify_minimal(&matrix, &output, &[1, 1], &[2, -3, 1])?);
    assert!(!verify_minimal(&matrix, &output, &[1, 1], &[0, 2, -3, 1])?);
    Ok(())
}

#[test]
fn fits_only_exact_supported_integer_laws() -> Result<(), Error> {
    assert_eq!(conjecture(&[0, 0, 0], 2)?, Some(vec![1]));
    assert!(verify_minimal(&[vec![1]], &[0], &[1], &[1])?);
    assert_eq!(conjecture(&[1], 1)?, None);
    assert_eq!(conjecture(&[2, 1], 1)?, None);
    assert_eq!(conjecture(&[1, 2, 4, 7], 1)?, None);
    assert_eq!(conjecture(&[0, 1, 1, 2, 3, 5], 1)?, None);
    assert_eq!(conjecture_on_support(&[1, 2, 4], &[0, 1, 2])?, None);
    assert_eq!(conjecture_on_support(&[1, 2, 4, 8], &[0, 1, 2])?, None);
    assert_eq!(conjecture_on_support(&[1, 2, 4, 9], &[0, 2])?, None);
    assert_eq!(conjecture_on_support(&[1, 0, 0], &[1])?, Some(vec![0, 1]));
    assert_eq!(conjecture_on_support(&[1], &[1])?, None);
    Ok(())
}

#[test]
fn rejects_bad_shapes_and_sizes() {
    assert_eq!(conjecture(&[], 3), Err(Error::InvalidShape));
    assert_eq!(
        conjecture(&[0; MAX_SAMPLES + 1], 1),
        Err(Error::LimitExceeded)
    );
    assert_eq!(conjecture(&[1], MAX_ORDER + 1), Err(Error::LimitExceeded));
    for powers in [&[][..], &[1, 0], &[1, 1]] {
        assert_eq!(
            conjecture_on_support(&[0, 1], powers),
            Err(Error::InvalidSupport)
        );
    }
    assert_eq!(
        conjecture_on_support(&[2], &[usize::MAX]),
        Err(Error::LimitExceeded)
    );
    for taps in [&[][..], &[1, 0], &[2], &[0, -1]] {
        assert_eq!(
            verify(&[vec![1]], &[0], &[1], taps),
            Err(Error::InvalidTaps)
        );
    }
    assert_eq!(verify(&[], &[], &[], &[1]), Err(Error::InvalidShape));
    assert_eq!(
        verify(&[vec![1, 2], vec![]], &[1, 2], &[1, 2], &[1]),
        Err(Error::InvalidShape)
    );
    assert_eq!(
        verify(&[vec![1]], &[1], &[], &[1]),
        Err(Error::InvalidShape)
    );
    assert_eq!(
        verify(&vec![vec![]; MAX_DIMENSION + 1], &[], &[], &[1]),
        Err(Error::LimitExceeded)
    );
}

#[test]
fn overflow_is_an_error_in_every_profile() {
    assert_eq!(
        verify(&[vec![i128::MAX]], &[1], &[2], &[0, 1]),
        Err(Error::Overflow)
    );
    assert_eq!(
        verify(&[vec![0]], &[-1], &[i128::MIN], &[1]),
        Err(Error::Overflow)
    );
    assert_eq!(conjecture(&[1, i128::MIN], 1), Err(Error::Overflow));
    assert_eq!(conjecture(&[i128::MIN, 0], 1), Ok(Some(vec![0, 1])));
    assert_eq!(conjecture(&[i128::MIN, i128::MIN], 1), Err(Error::Overflow));
}

#[test]
fn exhaustive_small_integer_orbits() -> Result<(), Error> {
    // All 3^8 two-state models with entries in {-1, 0, 1}. By the
    // characteristic polynomial their outputs satisfy a law of order <= 2.
    for mut id in 0..3_usize.pow(8) {
        let mut next = || {
            let item = (id % 3) as i128 - 1;
            id /= 3;
            item
        };
        let (a, b, c, d) = (next(), next(), next(), next());
        let (u, v, x, y) = (next(), next(), next(), next());
        let (mut h, mut k) = (x, y);
        let mut obs = [0; 8];
        for z in &mut obs {
            *z = u * h + v * k;
            (h, k) = (a * h + b * k, c * h + d * k);
        }
        let taps = conjecture(&obs[..4], 2)?.unwrap();
        assert!(verify_minimal(
            &[vec![a, b], vec![c, d]],
            &[u, v],
            &[x, y],
            &taps
        )?);
        for w in obs.windows(taps.len()) {
            assert_eq!(w.iter().zip(&taps).map(|(x, y)| x * y).sum::<i128>(), 0);
        }
    }
    Ok(())
}

#[test]
fn modular_rank_certifies_only_nonzero_determinants() {
    // All values are mathematically integral. The first Hankel entry
    // overflows, while the verified residual is exactly zero.
    let matrix = [vec![1]];
    let large = i128::MAX;
    assert_eq!(verify_minimal(&matrix, &[2], &[large], &[-1, 1]), Ok(true));
    // Divisible by the first witness prime only: the second one certifies it.
    assert_eq!(
        verify_minimal(&matrix, &[(1 << 31) - 1], &[large], &[-1, 1]),
        Ok(true)
    );
    // The true determinant is divisible by every witness prime.
    let both = ((1i128 << 31) - 1) * ((1i128 << 32) - 5);
    assert_eq!(
        verify_minimal(&matrix, &[both], &[large], &[-1, 1]),
        Err(Error::Overflow)
    );
    // A genuinely nonminimal law cannot be certified by the fallback.
    let hidden = [vec![1, 0], vec![0, 1]];
    assert_eq!(
        verify_minimal(&hidden, &[2, 0], &[large, 0], &[-1, 0, 1]),
        Err(Error::Overflow)
    );
}

#[test]
fn classified_validity_survives_an_open_minimum() -> Result<(), Error> {
    use Decision::{Fails, Holds, NotRun, Open};
    let diag = [vec![2, 0], vec![0, 3]];
    let at =
        |o: &[i128], x: &[i128], t: &[i128]| classify(&diag, o, x, t).map(|c| (c.valid, c.minimal));
    // F4: (t-2)(t-3) kills the state; 5k exceeds i128 and k vanishes mod 2^31 - 1.
    let k = ((1i128 << 31) - 1) << 95;
    assert_eq!(at(&[k, k], &[1, 1], &[6, -5, 1])?, (Holds, Holds));
    assert_eq!(
        verify_minimal(&diag, &[k, k], &[1, 1], &[6, -5, 1]),
        Ok(true)
    );
    // Valid but not minimal: the orbit of (1, 0) obeys t - 2 already.
    assert_eq!(at(&[1, 1], &[1, 0], &[6, -5, 1])?, (Holds, Fails));
    // Zero output: every law holds, and only the constant one is minimal.
    assert_eq!(at(&[0, 0], &[1, 1], &[-2, 1])?, (Holds, Fails));
    assert_eq!(at(&[0, 0], &[1, 1], &[1])?, (Holds, Holds));
    // Wrong initial state for the law t - 2: invalid, minimality not examined.
    assert_eq!(at(&[1, 1], &[0, 1], &[-2, 1])?, (Fails, NotRun));
    // A degree above the dimension is valid here but never minimal.
    assert_eq!(at(&[1, 1], &[1, 1], &[0, 6, -5, 1])?, (Holds, Fails));
    // Malformed shape and missing monic term stay errors.
    assert_eq!(
        classify(&[vec![1, 0]], &[1], &[1], &[-1, 1]),
        Err(Error::InvalidShape)
    );
    assert_eq!(
        classify(&diag, &[1, 1], &[1, 1], &[6, -5, 2]),
        Err(Error::InvalidTaps)
    );
    // Validity itself overflowing is open, not an error, and never a refutation.
    let big = [vec![i128::MAX]];
    assert_eq!(
        classify(&big, &[1], &[2], &[-1, 1]).map(|c| (c.valid, c.minimal)),
        Ok((Open, NotRun))
    );
    // A determinant divisible by both witness primes keeps minimality open.
    let both = ((1i128 << 31) - 1) * ((1i128 << 32) - 5);
    assert_eq!(
        classify(&[vec![1]], &[both], &[i128::MAX], &[-1, 1])?.minimal,
        Open
    );
    // A hidden nonminimal law cannot be certified by any prime.
    let hidden = [vec![1, 0], vec![0, 1]];
    assert_eq!(
        classify(&hidden, &[2, 0], &[i128::MAX, 0], &[-1, 0, 1])?.minimal,
        Open
    );
    Ok(())
}
