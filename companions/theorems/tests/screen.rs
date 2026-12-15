use riemann_encabulator_theorems::{
    conjecture, screened_conjecture, verify_minimal, Error, Route, MAX_SAVED_LAWS,
};

#[test]
fn rejects_stale_and_nonminimal_matches_then_uses_memory() {
    // All but the final window fit y(k+1)=2y(k) on the corrupted prefix.
    let doubled: &[i128] = &[-2, 1];
    assert!(screened_conjecture(&[1, 2, 4, 8, 17], [doubled], 1, 1)
        .unwrap()
        .is_none());
    let saved: &[&[i128]] = &[
        &[],
        &[1, 2],
        &[0, 0, 0, 1],
        &[2, -3, 1],
        &[4, -4, 1],
        doubled,
    ];
    let law = screened_conjecture(&[1, 2, 4, 8], saved.iter().copied(), 0, 2)
        .unwrap()
        .unwrap();
    assert_eq!(law.route, Route::Stored(5));
    assert!(verify_minimal(&[vec![2]], &[1], &[1], &law.taps).unwrap());
    assert!(!verify_minimal(&[vec![3]], &[1], &[1], &law.taps).unwrap());
}

#[test]
fn bounded_then_fallback_agree_with_direct_search() {
    let fib = [0, 1, 1, 2, 3, 5, 8, 13];
    for (bound, route) in [(1, Route::Fallback), (2, Route::Bounded)] {
        let law = screened_conjecture(&fib, [], bound, 4).unwrap().unwrap();
        assert_eq!(law.route, route);
        assert_eq!(law.taps, conjecture(&fib, 4).unwrap().unwrap());
    }
    assert_eq!(screened_conjecture(&fib, [], 1, 1).unwrap(), None);
    assert_eq!(
        screened_conjecture(&[0, 0], [], 0, 0)
            .unwrap()
            .unwrap()
            .taps,
        [1]
    );
    // Exhaust all ternary prefixes of length six with a mixed cache.
    let saved: &[&[i128]] = &[
        &[1],
        &[0, 1],
        &[-1, 1],
        &[1, 0, 1],
        &[0, -1, 1],
        &[-1, 0, 0, 1],
    ];
    for mut id in 0..729 {
        let mut x = [0i128; 6];
        for v in &mut x {
            *v = id % 3 - 1;
            id /= 3;
        }
        let got = screened_conjecture(&x, saved.iter().copied(), 1, 3).unwrap();
        assert_eq!(got.map(|l| l.taps), conjecture(&x, 3).unwrap());
    }
}

#[test]
fn insufficient_data_and_hard_failures_are_distinct() {
    let fib: &[i128] = &[-1, -1, 1];
    assert!(screened_conjecture(&[0, 1, 1], [fib], 1, 2)
        .unwrap()
        .is_none());
    assert_eq!(
        screened_conjecture(&[1, 2], [], 2, 1),
        Err(Error::InvalidShape)
    );
    assert_eq!(
        screened_conjecture(&[1, 2], [], 0, 65),
        Err(Error::LimitExceeded)
    );
    assert_eq!(
        screened_conjecture(&[1, 2], std::iter::repeat_n(fib, MAX_SAVED_LAWS + 1), 0, 1),
        Err(Error::LimitExceeded)
    );
    let huge: &[i128] = &[i128::MAX, 1];
    assert_eq!(
        screened_conjecture(&[2, 4, 8], [huge], 0, 1),
        Err(Error::Overflow)
    );
}
