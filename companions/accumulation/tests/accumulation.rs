#![forbid(unsafe_code)]

use riemann_encabulator_accumulation::{
    convolve, filter, support, Error, Memory, MAX_ENTRIES, MAX_ORDER, MAX_SAMPLES,
    MAX_SNAPSHOT_BYTES, MAX_SOURCE_BYTES,
};

fn check(id: &str, taps: &[i128]) -> bool {
    matches!(
        (id, taps),
        ("a" | "b", [-2, 1]) | ("c", [i128::MIN, i128::MAX, 1])
    )
}

#[test]
fn sources_are_immutable_and_duplicates_are_replayed() {
    let mut m = Memory::new();
    assert!(m.is_empty());
    assert_eq!(m.admit("a", &[-2, 1], check), Ok(true));
    assert_eq!(m.admit("a", &[-2, 1], check), Ok(false));
    assert_eq!(m.admit("a", &[-2, 1], |_, _| false), Err(Error::Rejected));
    assert_eq!(m.admit("a", &[-3, 1], check), Err(Error::Conflict));
    assert_eq!(m.admit("b", &[-3, 1], check), Err(Error::Rejected));
    assert_eq!(m.admit("b", &[1, 2], check), Err(Error::InvalidTaps));
    for id in ["", "c d", "x\n", "π", &"x".repeat(MAX_SOURCE_BYTES + 1)] {
        assert_eq!(m.admit(id, &[-2, 1], check), Err(Error::InvalidSource));
    }
    assert_eq!(m.len(), 1);
    assert_eq!(m.get("a"), Some(&[-2, 1][..]));
    assert_eq!(m.get("b"), None);
}

#[test]
fn canonical_across_insertion_orders_and_exact_at_both_extremes() {
    let mut forward = Memory::new();
    let mut reversed = Memory::new();
    for (m, keys) in [(&mut forward, ["a", "b"]), (&mut reversed, ["b", "a"])] {
        for key in keys {
            m.admit(key, &[-2, 1], check).unwrap();
        }
        m.admit("c", &[i128::MIN, i128::MAX, 1], check).unwrap();
    }
    let bytes = forward.to_bytes();
    assert_eq!(bytes, reversed.to_bytes());
    let mut replayed = Vec::new();
    let restored = Memory::from_bytes(&bytes, |id, taps| {
        replayed.push(id.to_owned());
        check(id, taps)
    })
    .unwrap();
    assert_eq!(replayed, ["a", "b", "c"]);
    assert_eq!(restored, forward);
    assert_eq!(restored.to_bytes(), bytes);
    let empty = Memory::new();
    assert_eq!(Memory::from_bytes(&empty.to_bytes(), check).unwrap(), empty);
}

#[test]
fn malformed_snapshots_fail_before_replay() {
    let invalid = |bytes: &[u8]| {
        assert_eq!(
            Memory::from_bytes(bytes, |_, _| panic!("malformed snapshot reached replay")),
            Err(Error::InvalidSnapshot)
        );
    };
    let mut memory = Memory::new();
    memory.admit("a", &[-2, 1], check).unwrap();
    memory.admit("b", &[-2, 1], check).unwrap();
    let bytes = memory.to_bytes();
    for size in 0..bytes.len() {
        invalid(&bytes[..size]);
    }
    // Version, count, source length, degree, encoding, duplicate and reversed identifiers.
    for (i, value) in [
        (4, 2),
        (6, 255),
        (7, 0),
        (8, 0),
        (8, 65),
        (9, 255),
        (28, b'a'),
        (9, b'z'),
    ] {
        let mut changed = bytes.clone();
        changed[i] = value;
        invalid(&changed);
    }
    let mut extra = bytes;
    extra.push(0);
    invalid(&extra);
    invalid(&vec![0; MAX_SNAPSHOT_BYTES + 1]);
}

#[test]
fn valid_structure_does_not_bypass_the_source_verifier() {
    let mut memory = Memory::new();
    memory.admit("a", &[-2, 1], check).unwrap();
    memory.admit("b", &[-2, 1], check).unwrap();
    let mut changed = memory.to_bytes();
    // Alter the final coefficient while retaining the complete canonical format.
    *changed.last_mut().unwrap() ^= 1;
    assert_eq!(Memory::from_bytes(&changed, check), Err(Error::Rejected));
    let mut changed = memory.to_bytes();
    changed[28] = b'd';
    assert_eq!(Memory::from_bytes(&changed, check), Err(Error::Rejected));
}

#[test]
fn largest_memory_round_trips_and_enforces_capacity() {
    let mut memory = Memory::new();
    let taps = [1; MAX_ORDER + 1];
    let id = |i: usize| format!("{i:0width$}", width = MAX_SOURCE_BYTES);
    let replay = |_: &str, p: &[i128]| p == taps;
    for i in 0..MAX_ENTRIES {
        assert_eq!(memory.admit(&id(i), &taps, replay), Ok(true));
    }
    assert_eq!(memory.admit(&id(0), &taps, replay), Ok(false));
    assert_eq!(memory.admit("new", &taps, replay), Err(Error::Capacity));
    let bytes = memory.to_bytes();
    assert_eq!(bytes.len(), MAX_SNAPSHOT_BYTES);
    assert_eq!(Memory::from_bytes(&bytes, replay).unwrap(), memory);
}

#[test]
fn archive_filter_from_generation_seven_on_generation_eight() {
    // PR 24, research/accumulation/bank/data/07.json (9816f2782ce5ba026f3d4dcc)
    // and 08.json (9cdeeeb393ddcdd0a48b70b8). Test the finite transform only.
    let p = [1, 0, -6, 0, 15, 0, -20, 0, 15, 0, -6, 0, 1];
    let x = [
        30, 55, 91, 149, -56, 131, -861, -567, -2662, -3217, -5333, -10051, -7804, -24517, -7453,
        -51535, 630, -97753, 24507, -171803, 76384, -284557, 173731, -449383, 340530, -682401,
        608651, -1002739, 1019356, -1432789, 1624931, -1998463,
    ];
    let residual = filter(&x, &p).unwrap();
    assert_eq!(residual, [128, 0].repeat(10));
    let product = convolve(&p, &[-1, 0, 1]).unwrap();
    assert_eq!(
        product,
        [-1, 0, 7, 0, -21, 0, 35, 0, -35, 0, 21, 0, -7, 0, 1]
    );
    assert_eq!(support(&product).unwrap(), [0, 2, 4, 6, 8, 10, 12, 14]);
    assert_eq!(filter(&x, &product).unwrap(), [0; 18]);
}

#[test]
fn product_and_composed_window_agree() {
    let samples = [-3, 8, 9, 4, 0, 3, 1];
    for a in -3..=3 {
        for b in -3..=3 {
            let p = [a, 1];
            let q = [b, 0, 1];
            let pq = convolve(&p, &q).unwrap();
            assert_eq!(pq, convolve(&q, &p).unwrap());
            assert_eq!(
                filter(&samples, &pq),
                filter(&filter(&samples, &p).unwrap(), &q)
            );
        }
    }
    assert_eq!(support(&[0, 0, 1]).unwrap(), [2]);
}

#[test]
fn invalid_dimensions_and_overflow_are_explicit() {
    let p = [1, 1];
    for invalid in [&[][..], &[1], &[1, -1], &[1; MAX_ORDER + 2]] {
        assert_eq!(support(invalid), Err(Error::InvalidTaps));
        assert_eq!(filter(&p, invalid), Err(Error::InvalidTaps));
        assert_eq!(convolve(invalid, &p), Err(Error::InvalidTaps));
        assert_eq!(convolve(&p, invalid), Err(Error::InvalidTaps));
    }
    assert_eq!(filter(&[1], &p), Err(Error::InvalidSamples));
    assert_eq!(
        filter(&[0; MAX_SAMPLES + 1], &p),
        Err(Error::InvalidSamples)
    );
    assert_eq!(
        filter(&[0; MAX_SAMPLES], &p).unwrap().len(),
        MAX_SAMPLES - 1
    );
    assert_eq!(convolve(&p, &[1; MAX_ORDER + 1]), Err(Error::OrderLimit));
    assert_eq!(filter(&[i128::MIN, 0], &[-1, 1]), Err(Error::Overflow));
    assert_eq!(filter(&[i128::MAX, 1], &p), Err(Error::Overflow));
    assert_eq!(convolve(&[i128::MAX, 1], &p), Err(Error::Overflow));
    assert_eq!(convolve(&[i128::MIN, 1], &[-1, 1]), Err(Error::Overflow));
}
