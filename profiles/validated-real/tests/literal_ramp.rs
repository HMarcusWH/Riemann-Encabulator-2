use riemann_encabulator_validated_real::{
    replay_literal_ramp, Interval, LiteralRampError as Error, Rational128 as Q, LITERAL_RAMP_PREFIX,
};

fn data(window: u8, support: &[u8]) -> Vec<u8> {
    let mut record = LITERAL_RAMP_PREFIX.to_vec();
    record.push(window);
    record.extend_from_slice(support);
    record
}

fn record4() -> Vec<u8> {
    data(4, &[2, 2, 3, 3, 4, 2])
}

fn contains(value: Interval, expected: Q, max_width: Q) {
    let (lo, hi) = value.endpoints();
    assert!(
        lo <= expected && expected <= hi,
        "{value:?} misses {expected}"
    );
    assert!(hi.checked_sub(lo).unwrap() <= max_width);
}

#[test]
fn finite_native_channels_match_independent_values() {
    let pin = record4();
    let record = pin.clone();
    let shift = Q::from_i128(3);
    let result = replay_literal_ramp(4, shift, Q::ONE, &pin, &record).unwrap();
    assert_eq!(result.evidence, record);
    assert_eq!(
        result.zero_frequency,
        Interval::point(Q::new(1, 2).unwrap())
    );
    let q = |n, d| Q::new(n, d).unwrap();
    contains(
        result.half_autocorrelation,
        q(72168784, 1000000000),
        q(1, 100000),
    );
    contains(result.prime_sum, q(264837819, 1000000000), q(1, 1000));
    contains(result.pole_sum, q(1039720771, 1000000000), q(1, 1000));
    contains(
        result.normalized_literal,
        q(455759123, 1000000000),
        q(1, 30),
    );
    contains(result.real_frequency, q(426617210, 1000000000), q(1, 100));
    let neg = replay_literal_ramp(4, shift, Q::from_i128(-1), &pin, &record).unwrap();
    assert_eq!(result.real_frequency, neg.real_frequency);
}

#[test]
fn origin_boundary_exterior_and_inclusive_prime_powers() {
    let pin = record4();
    let origin = replay_literal_ramp(4, Q::ONE, Q::ZERO, &pin, &pin).unwrap();
    assert_eq!(
        origin.half_autocorrelation,
        Interval::point(Q::new(3, 8).unwrap())
    );
    assert_eq!(origin.real_frequency, origin.zero_frequency);
    for y in [4, 5] {
        let edge = replay_literal_ramp(4, Q::from_i128(y), Q::ZERO, &pin, &pin).unwrap();
        assert_eq!(edge.half_autocorrelation, Interval::point(Q::ZERO));
    }
    let eight = data(8, &[2, 2, 3, 3, 4, 2, 5, 5, 7, 7, 8, 2]);
    let result = replay_literal_ramp(8, Q::ONE, Q::ZERO, &eight, &eight).unwrap();
    contains(
        result.prime_sum,
        Q::new(730907389, 1000000000).unwrap(),
        Q::new(1, 1000).unwrap(),
    );
}

#[test]
fn tampering_and_semantic_mismatches_fail_closed() {
    let pin = record4();
    let replay = |window, expected: &[u8], evidence: &[u8]| {
        replay_literal_ramp(window, Q::ONE, Q::ZERO, expected, evidence).map(|_| ())
    };
    for wrong in [
        data(4, &[2, 2, 3, 3]),
        data(4, &[2, 2, 3, 3, 4, 4]),
        data(4, &[2, 2, 2, 2, 4, 2]),
        data(4, &[2, 2, 3, 3, 4, 2, 5, 5]),
    ] {
        assert_eq!(replay(4, &pin, &wrong), Err(Error::PinMismatch));
        assert_eq!(replay(4, &wrong, &wrong), Err(Error::InvalidSupport));
    }
    let mut wrong = pin.clone();
    wrong[0] ^= 1;
    assert_eq!(replay(4, &wrong, &wrong), Err(Error::WrongDictionary));
    assert_eq!(replay(3, &pin, &pin), Err(Error::InvalidSupport));
    assert_eq!(replay(1, &pin, &pin), Err(Error::InvalidWindow));
    assert_eq!(replay(65, &pin, &pin), Err(Error::ResourceLimit));
    assert_eq!(replay(4, &[0; 1024], &pin), Err(Error::ResourceLimit));
    assert_eq!(
        replay_literal_ramp(4, Q::ZERO, Q::ZERO, &pin, &pin),
        Err(Error::InvalidWindow)
    );
    assert_eq!(
        replay_literal_ramp(4, Q::ONE, Q::from_i128(33), &pin, &pin),
        Err(Error::ResourceLimit)
    );
}

#[test]
fn all_supported_windows_include_every_prime_power_and_enclose_its_weight() {
    // floor(10^9 ln p). After binary reduction, 16 exact rational atanh
    // terms and their geometric remainder give the same floor at both ends.
    let primes: [(u8, i128); 18] = [
        (2, 693147180),
        (3, 1098612288),
        (5, 1609437912),
        (7, 1945910149),
        (11, 2397895272),
        (13, 2564949357),
        (17, 2833213344),
        (19, 2944438979),
        (23, 3135494215),
        (29, 3367295829),
        (31, 3433987204),
        (37, 3610917912),
        (41, 3713572066),
        (43, 3761200115),
        (47, 3850147601),
        (53, 3970291913),
        (59, 4077537443),
        (61, 4110873864),
    ];
    for window in 2u8..=64 {
        let mut support = Vec::new();
        let (mut lower, mut upper) = (0, 0);
        for (p, log_floor) in primes {
            let mut n = u16::from(p);
            while n <= u16::from(window) {
                support.push([n as u8, p]);
                let numerator = i128::from(window) - i128::from(n);
                let denominator = i128::from(window) * i128::from(n);
                lower += log_floor * numerator / denominator;
                upper += ((log_floor + 1) * numerator + denominator - 1) / denominator;
                n *= u16::from(p);
            }
        }
        support.sort_unstable();
        let pin = data(window, &support.concat());
        let result = replay_literal_ramp(window, Q::ONE, Q::from_i128(32), &pin, &pin).unwrap();
        let (lo, hi) = result.prime_sum.endpoints();
        assert!(lo <= Q::new(lower, 1000000000).unwrap());
        assert!(hi >= Q::new(upper, 1000000000).unwrap());
        assert!(hi.checked_sub(lo).unwrap() <= Q::new(1, 1000).unwrap());
    }
}

#[test]
fn batch_literal_ramp_matches_every_independently_verified_frequency() {
    use riemann_encabulator_validated_real::replay_literal_ramp_batch;
    let pin = record4();
    let frequencies = [0, -1, 1, 2].map(Q::from_i128);
    let mut batch = [None; 4];
    replay_literal_ramp_batch(4, Q::ONE, &frequencies, &pin, &pin, &mut batch).unwrap();
    for (&frequency, bound) in frequencies.iter().zip(batch) {
        assert_eq!(
            bound,
            Some(replay_literal_ramp(4, Q::ONE, frequency, &pin, &pin).unwrap())
        );
    }
    let mut poisoned = pin.clone();
    *poisoned.last_mut().unwrap() = 3;
    assert_eq!(
        replay_literal_ramp_batch(4, Q::ONE, &frequencies, &pin, &poisoned, &mut batch),
        Err(Error::PinMismatch)
    );
}
