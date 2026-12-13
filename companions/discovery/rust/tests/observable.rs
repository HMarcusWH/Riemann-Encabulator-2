use riemann_encabulator_discovery::{
    discover, replay, samples, Error::*, MAX_DIMENSION, MAX_SAMPLES,
};

#[test]
fn mixed_coordinates_reveal_closed_observables() {
    // The first two coordinates exchange mass. Their sum and the third
    // coordinate evolve separately even though the full matrix is coupled.
    let a = vec![vec![3, -1, 5], vec![-1, 3, -5], vec![0, 0, -1]];
    let c = [1, 1, 2];
    let model = discover(&a, &c).unwrap();
    model.verify(&a, &c).unwrap();
    assert_eq!(model.rank(), 2);
    assert_eq!(model.basis(), &[vec![1, 1, 2], vec![2, 2, -2]]);
    assert_eq!(model.taps(), &[-2, -1, 1]);
    for initial in [[4, -1, 2], [6, -3, 2]] {
        assert_eq!(model.samples(&initial, 4).unwrap(), [7, 2, 16, 20]);
        assert_eq!(model.samples(&initial, 12), samples(&a, &c, &initial, 12));
    }
    // Same recurrence and a different projection.
    assert_eq!(model.verify(&a, &[1, 1, 1]), Err(InvalidCertificate));
}

#[test]
fn replay_rejects_nonminimal_false_and_malformed_claims() {
    let a = vec![vec![2, 0], vec![0, 3]];
    let c = [1, 0];
    assert!(replay(&a, &c, &[-2, 1]).is_ok());
    // The characteristic polynomial is valid but not minimal here.
    assert_eq!(replay(&a, &c, &[6, -5, 1]), Err(InvalidCertificate));
    for taps in [&[][..], &[1], &[0, 1], &[-4, 2], &[0, 0, 0, 1]] {
        assert_eq!(replay(&a, &c, taps), Err(InvalidCertificate));
    }
    // A trajectory with initial state [1,0] masks the missing mode.
    assert_eq!(replay(&a, &[1, 1], &[-2, 1]), Err(InvalidCertificate));
}

#[test]
fn zero_output_preserves_state_dimension() {
    let a = vec![vec![3]];
    let model = discover(&a, &[0]).unwrap();
    assert_eq!(model.rank(), 0);
    assert_eq!(model.taps(), &[1]);
    assert_eq!(model.samples(&[i128::MAX], 5).unwrap(), [0; 5]);
    assert_eq!(model.samples(&[], 0), Err(Shape));
    model.verify(&a, &[0]).unwrap();
    assert_eq!(replay(&a, &[0], &[0, 1]), Err(InvalidCertificate));
}

#[test]
fn failures_are_explicit_at_input_and_output_boundaries() {
    assert_eq!(discover(&[], &[]), Err(Shape));
    assert_eq!(discover(&[vec![1, 2], vec![3]], &[1, 0]), Err(Shape));
    assert_eq!(discover(&[vec![1]], &[]), Err(Shape));
    assert_eq!(discover(&vec![vec![]; MAX_DIMENSION + 1], &[]), Err(Limit));
    let a = vec![vec![1]];
    let model = discover(&a, &[1]).unwrap();
    assert_eq!(samples(&a, &[1], &[], 0), Err(Shape));
    assert_eq!(samples(&a, &[1], &[0], usize::MAX), Err(Limit));
    assert_eq!(model.samples(&[0], MAX_SAMPLES + 1), Err(Limit));
    assert_eq!(
        model.samples(&[7], MAX_SAMPLES).unwrap(),
        vec![7; MAX_SAMPLES]
    );
    assert!(model.samples(&[1], 0).unwrap().is_empty());
}

#[test]
fn checked_arithmetic_in_every_execution_path() {
    let a = vec![vec![2]];
    let c = [i128::MAX];
    assert_eq!(discover(&a, &c), Err(Overflow));
    assert_eq!(replay(&a, &c, &[-2, 1]), Err(Overflow));
    let x = [i128::MAX];
    assert_eq!(samples(&a, &[1], &x, 1).unwrap(), x);
    assert_eq!(samples(&a, &[1], &x, 2), Err(Overflow));
    assert_eq!(discover(&a, &[1]).unwrap().samples(&x, 2), Err(Overflow));
    assert_eq!(samples(&a, &c, &[2], 1), Err(Overflow));
    assert_eq!(discover(&[vec![i128::MIN]], &[1]), Err(Overflow));
}

#[test]
fn all_small_two_dimensional_systems_agree_with_direct_simulation() {
    // 81 matrices times 9 observations. The two-row determinant provides
    // an independent rank oracle without any pivot arithmetic.
    for mut code in 0..729 {
        let [a, b, d, e, u, v] = std::array::from_fn(|_| {
            let digit = code % 3 - 1;
            code /= 3;
            digit
        });
        let matrix = vec![vec![a, b], vec![d, e]];
        let c = [u, v];
        let model = discover(&matrix, &c).unwrap();
        let rank = if [u, v] == [0, 0] {
            0
        } else if u * (u * b + v * e) == v * (u * a + v * d) {
            1
        } else {
            2
        };
        assert_eq!(model.rank(), rank);
        model.verify(&matrix, &c).unwrap();
        for x in [[1, 0], [0, 1]] {
            let direct = samples(&matrix, &c, &x, 8).unwrap();
            assert_eq!(model.samples(&x, 8).unwrap(), direct);
        }
    }
}
