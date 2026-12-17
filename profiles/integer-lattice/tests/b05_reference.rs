//! Replay the independent B05 fixtures: the section 2 digit and valuation skeleton.
//!
//! Unlike the B04 contracts, this one has a complete Lean anchor —
//! `BinaryTwo.Carry` is over the natural numbers from beginning to end — so the
//! reference is not establishing the statement. It is establishing that the
//! Rust is the same statement, which is why every case here is checked twice:
//! once against the published digits, and once against packed integer
//! arithmetic computed in this file rather than by the profile.

use riemann_encabulator_integer_lattice::{
    add_end_around, apply_centre_shift, centre_shift, check_approximate, check_central,
    check_digit_shape, digit_box, digit_shift_cost, multiplicity_margin, pack_digits,
    recover_digits, subtract_end_around, unpack_digits, DigitShape, LatticeError, ShiftVerdict,
    MAX_DIGIT_POSITIONS, MAX_DIGIT_SPLIT,
};

fn fixture(name: &str) -> String {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/");
    std::fs::read_to_string(format!("{path}{name}")).expect("fixture is readable")
}

fn parse_digits(field: &str) -> Vec<u64> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|value| value.parse().expect("fixture holds decimal digits"))
        .collect()
}

/// `q^positions - 1` computed here, so the replay does not take the profile's
/// word for the modulus it reduces against.
fn modulus_of(shape: DigitShape) -> u128 {
    let radix = u128::from(shape.split) * u128::from(shape.split);
    let mut box_size = 0u128;
    for _ in 0..shape.positions {
        box_size = box_size * radix + (radix - 1);
    }
    box_size
}

/// Pack half-digits independently of the profile.
fn pack_here(shape: DigitShape, high: &[u64], low: &[u64]) -> u128 {
    let split = u128::from(shape.split);
    let radix = split * split;
    let mut packed = 0u128;
    for index in (0..shape.positions).rev() {
        packed = packed * radix + split * u128::from(high[index]) + u128::from(low[index]);
    }
    packed
}

#[test]
fn shared_b05_digit_shapes() {
    let text = fixture("digit_shapes.tsv");
    let mut admissible = 0;
    let mut refused = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 6, "{line}");
        let name = field[0];
        let positions: usize = field[1].parse().expect("positions");
        let split: u64 = field[2].parse().expect("split");
        let shape = DigitShape { positions, split };
        match field[3] {
            "ok" => {
                admissible += 1;
                check_digit_shape(shape).expect("the shape is admissible");
                assert_eq!(
                    multiplicity_margin(positions).expect("margin").to_string(),
                    field[4],
                    "{name}: margin"
                );
                assert_eq!(
                    digit_box(shape).expect("the box fits").to_string(),
                    field[5],
                    "{name}: digit box"
                );
                assert_eq!(digit_box(shape).expect("box"), modulus_of(shape), "{name}");
                // The admissibility inequality the windows depend on.
                let margin = multiplicity_margin(positions).expect("margin");
                assert!(margin + 1 < split / 2, "{name}: the windows do not fit");
            }
            "positions" => {
                refused += 1;
                assert_eq!(
                    check_digit_shape(shape),
                    Err(LatticeError::DimensionMismatch),
                    "{name}"
                );
            }
            "split" => {
                refused += 1;
                assert_eq!(
                    check_digit_shape(shape),
                    Err(LatticeError::InvalidModulus),
                    "{name}"
                );
            }
            other => panic!("{name}: unknown verdict {other}"),
        }
    }
    assert_eq!(
        (admissible, refused),
        (5, 6),
        "admissible and refused shapes"
    );
}

#[test]
fn shared_b05_centre_shift_cases() {
    let text = fixture("centre_shift.tsv");
    let mut centred = 0;
    let mut refused = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 12, "{line}");
        let name = field[0];
        let positions: usize = field[1].parse().expect("positions");
        let split: u64 = field[2].parse().expect("split");
        let shape = DigitShape { positions, split };
        let exponent: u128 = field[3].parse().expect("exponent");
        let nu = parse_digits(field[4]);
        let mu = parse_digits(field[5]);

        let mut high = vec![0u64; positions];
        let mut low = vec![0u64; positions];
        unpack_digits(shape, exponent, &mut high, &mut low).expect("unpack");
        assert_eq!(
            pack_here(shape, &high, &low),
            exponent,
            "{name}: round trip"
        );

        // The published shift must be the one the profile builds.
        let mut shift_high = vec![0u64; positions];
        let mut shift_low = vec![0u64; positions];
        centre_shift(shape, &nu, &mu, &mut shift_high, &mut shift_low).expect("shift");
        assert_eq!(
            pack_here(shape, &shift_high, &shift_low).to_string(),
            field[10],
            "{name}: shift"
        );
        assert!(
            pack_here(shape, &shift_high, &shift_low) <= modulus_of(shape),
            "{name}: the shift exceeds the modulus"
        );

        let before = (high.clone(), low.clone());
        let mut scratch_high = vec![0u64; positions];
        let mut scratch_low = vec![0u64; positions];
        let verdict = apply_centre_shift(
            shape,
            &mut high,
            &mut low,
            &nu,
            &mu,
            &mut scratch_high,
            &mut scratch_low,
        )
        .expect("the case is answerable");

        match field[6] {
            "not-approximate" => {
                refused += 1;
                let position: usize = field[7].parse().expect("position");
                assert_eq!(verdict, ShiftVerdict::NotApproximate { position }, "{name}");
                assert_eq!((high.clone(), low.clone()), before, "{name}: digits moved");
                assert_eq!(
                    check_approximate(shape, &high, &low, &nu, &mu).expect("window"),
                    Some(position),
                    "{name}"
                );
            }
            "centred" => {
                centred += 1;
                assert_eq!(verdict, ShiftVerdict::Centred, "{name}");
                assert_eq!(field[7], "-", "{name}: a centred case names no position");
                assert_eq!(high, parse_digits(field[8]), "{name}: shifted high");
                assert_eq!(low, parse_digits(field[9]), "{name}: shifted low");
                assert_eq!(
                    check_central(shape, &high, &low).expect("central"),
                    None,
                    "{name}"
                );
                // The shifted value must be the packed sum modulo the box.
                let wanted =
                    (exponent + pack_here(shape, &shift_high, &shift_low)) % modulus_of(shape);
                assert_eq!(pack_here(shape, &high, &low), wanted, "{name}: packed sum");
                // Undoing the shift restores the exponent.
                subtract_end_around(shape, &mut high, &mut low, &shift_high, &shift_low)
                    .expect("subtract");
                assert_eq!(
                    pack_here(shape, &high, &low).to_string(),
                    field[11],
                    "{name}: restored"
                );
                assert_eq!(pack_here(shape, &high, &low), exponent, "{name}");
            }
            other => panic!("{name}: unknown verdict {other}"),
        }
    }
    assert_eq!((centred, refused), (9, 3), "centred and refused cases");
}

#[test]
fn shared_b05_end_around_cases() {
    let text = fixture("end_around.tsv");
    let mut wrapped = 0;
    let mut quiet = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 8, "{line}");
        let name = field[0];
        let positions: usize = field[1].parse().expect("positions");
        let split: u64 = field[2].parse().expect("split");
        let shape = DigitShape { positions, split };
        let left: u128 = field[3].parse().expect("left");
        let right: u128 = field[4].parse().expect("right");

        let mut high = vec![0u64; positions];
        let mut low = vec![0u64; positions];
        let mut right_high = vec![0u64; positions];
        let mut right_low = vec![0u64; positions];
        unpack_digits(shape, left, &mut high, &mut low).expect("unpack");
        unpack_digits(shape, right, &mut right_high, &mut right_low).expect("unpack");

        let fired =
            add_end_around(shape, &mut high, &mut low, &right_high, &right_low).expect("addition");
        assert_eq!(
            pack_digits(shape, &high, &low).expect("pack").to_string(),
            field[5],
            "{name}: sum"
        );
        assert_eq!(
            u8::from(fired).to_string(),
            field[6],
            "{name}: cyclic carry"
        );
        assert_eq!(
            pack_here(shape, &high, &low),
            (left + right) % modulus_of(shape),
            "{name}: the ripple disagrees with integer arithmetic"
        );
        if fired {
            wrapped += 1;
        } else {
            quiet += 1;
        }

        subtract_end_around(shape, &mut high, &mut low, &right_high, &right_low)
            .expect("subtraction");
        assert_eq!(
            pack_here(shape, &high, &low).to_string(),
            field[7],
            "{name}: difference"
        );
        assert_eq!(
            pack_here(shape, &high, &low),
            left % modulus_of(shape),
            "{name}: subtraction does not invert"
        );
    }
    assert_eq!((wrapped, quiet), (7, 2), "wrapping and quiet additions");
}

#[test]
fn shared_b05_second_pass_cases() {
    let text = fixture("second_pass.tsv");
    let mut accepted = 0;
    let mut rejected = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 11, "{line}");
        let name = field[0];
        let positions: usize = field[1].parse().expect("positions");
        let split: u64 = field[2].parse().expect("split");
        let shape = DigitShape { positions, split };
        let nu = parse_digits(field[3]);
        let mu = parse_digits(field[4]);
        let mut high = vec![0u64; positions];
        let mut low = vec![0u64; positions];
        let read = recover_digits(shape, &nu, &mu, &mut high, &mut low).expect("answerable");
        assert_eq!(u8::from(read).to_string(), field[5], "{name}: accepted");
        if !read {
            rejected += 1;
            continue;
        }
        accepted += 1;
        assert_eq!(high, parse_digits(field[6]), "{name}: high digits");
        assert_eq!(low, parse_digits(field[7]), "{name}: low digits");
        assert_eq!(
            pack_here(shape, &high, &low).to_string(),
            field[8],
            "{name}: exponent"
        );
        // The saturation identities, recomputed here.
        let degree_d: u64 = high.iter().map(|value| value + 1).sum();
        let degree_a: u64 = low.iter().map(|value| split - value).sum();
        assert_eq!(degree_d, nu.iter().sum::<u64>(), "{name}: sum of nu");
        assert_eq!(degree_a, mu.iter().sum::<u64>(), "{name}: sum of mu");
        assert_eq!(degree_d.to_string(), field[9], "{name}: degree of D");
        assert_eq!(degree_a.to_string(), field[10], "{name}: degree of A");
    }
    assert_eq!(
        (accepted, rejected),
        (4, 4),
        "accepted and rejected readings"
    );
}

#[test]
fn the_shift_centres_every_exponent_it_accepts() {
    // The implication itself, over a dense sample at the smallest admissible
    // shape, with the approximation built to sit at every offset in the window.
    let shape = DigitShape {
        positions: 2,
        split: 64,
    };
    let margin = multiplicity_margin(2).expect("margin");
    let modulus = modulus_of(shape);
    let mut checked = 0u32;
    let mut state = 0x243f_6a88_85a3_08d3u64;
    for _ in 0..4000 {
        // xorshift, so the sample is reproducible without a dependency.
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        let exponent = u128::from(state) % modulus;
        let mut high = vec![0u64; 2];
        let mut low = vec![0u64; 2];
        unpack_digits(shape, exponent, &mut high, &mut low).expect("unpack");
        let shortfall = [state % (margin + 1), (state >> 8) % (margin + 1)];
        let excess = [(state >> 16) % (margin + 1), (state >> 24) % (margin + 1)];
        let nu: Vec<u64> = (0..2)
            .map(|i| (high[i] + shortfall[i]) % shape.split)
            .collect();
        let mu: Vec<u64> = (0..2)
            .map(|i| (shape.split * 2 - low[i] - 1 + excess[i]) % shape.split)
            .collect();
        assert_eq!(
            check_approximate(shape, &high, &low, &nu, &mu).expect("window"),
            None,
            "a constructed approximation was refused at exponent {exponent}"
        );
        let mut scratch_high = vec![0u64; 2];
        let mut scratch_low = vec![0u64; 2];
        let verdict = apply_centre_shift(
            shape,
            &mut high,
            &mut low,
            &nu,
            &mu,
            &mut scratch_high,
            &mut scratch_low,
        )
        .expect("answerable");
        assert_eq!(
            verdict,
            ShiftVerdict::Centred,
            "exponent {exponent} escaped its window"
        );
        // and the shifted halves are exactly where the algebra puts them
        for i in 0..2 {
            assert!(
                shape.split / 2 - shortfall[i] <= high[i] && high[i] <= shape.split / 2 + 1,
                "high half {i} is outside the predicted position"
            );
            assert!(
                shape.split / 2 <= low[i] && low[i] <= shape.split / 2 + excess[i] + 1,
                "low half {i} is outside the predicted position"
            );
        }
        checked += 1;
    }
    assert_eq!(checked, 4000);
}

#[test]
fn the_skeleton_refuses_degenerate_input() {
    let shape = DigitShape {
        positions: 2,
        split: 64,
    };
    let mut high = vec![0u64; 2];
    let mut low = vec![0u64; 2];
    // Lengths must match the declared position count.
    assert_eq!(
        centre_shift(shape, &[1, 2, 3], &[1, 2], &mut high, &mut low),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        check_central(shape, &[1], &[1]),
        Err(LatticeError::DimensionMismatch)
    );
    // A half-digit at or above the split is not a digit.
    assert_eq!(
        check_central(shape, &[64, 0], &[0, 0]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        check_approximate(shape, &[0, 0], &[0, 64], &[1, 1], &[1, 1]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        add_end_around(shape, &mut high, &mut low, &[64, 0], &[0, 0]),
        Err(LatticeError::DimensionMismatch)
    );
    // Shape refusals propagate through every entry point.
    let bad = DigitShape {
        positions: 1,
        split: 64,
    };
    assert_eq!(digit_box(bad), Err(LatticeError::DimensionMismatch));
    assert_eq!(
        check_central(bad, &[1], &[1]),
        Err(LatticeError::DimensionMismatch)
    );
    let odd = DigitShape {
        positions: 2,
        split: 96,
    };
    assert_eq!(digit_box(odd), Err(LatticeError::InvalidModulus));
    let huge = DigitShape {
        positions: MAX_DIGIT_POSITIONS + 1,
        split: MAX_DIGIT_SPLIT,
    };
    assert_eq!(digit_box(huge), Err(LatticeError::DimensionMismatch));
    // The box boundary: 2^128 is the largest that fits, and the next shape up
    // is refused rather than wrapped.
    let edge = DigitShape {
        positions: 8,
        split: 256,
    };
    assert_eq!(digit_box(edge), Ok(u128::MAX));
    let over = DigitShape {
        positions: 9,
        split: 512,
    };
    check_digit_shape(over).expect("the shape itself is admissible");
    assert_eq!(digit_box(over), Err(LatticeError::Capacity));
    let mut wide_high = vec![0u64; 9];
    let mut wide_low = vec![0u64; 9];
    assert_eq!(
        pack_digits(over, &wide_high, &wide_low),
        Err(LatticeError::Capacity)
    );
    assert_eq!(
        unpack_digits(over, 0, &mut wide_high, &mut wide_low),
        Err(LatticeError::Capacity)
    );
    // Margin and cost refuse a zero position count.
    assert_eq!(multiplicity_margin(0), Err(LatticeError::DimensionMismatch));
    assert_eq!(digit_shift_cost(0), Err(LatticeError::DimensionMismatch));
    assert_eq!(
        digit_shift_cost(MAX_DIGIT_POSITIONS + 1),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(digit_shift_cost(2), Ok(40));
    assert_eq!(multiplicity_margin(2), Ok(12));
}

#[test]
fn every_route_through_the_ripple_normalizes_the_non_canonical_zero() {
    let shape = DigitShape {
        positions: 2,
        split: 64,
    };
    let top = shape.split - 1;
    let maximal = vec![top; shape.positions];
    let zero = vec![0u64; shape.positions];
    // Both operands are the modulus: the sum reduces to zero, and the carry
    // out of the top pushes the end-around ripple back onto the all-maximal
    // vector. This is the one addition that reaches the second branch there.
    let mut high = maximal.clone();
    let mut low = maximal.clone();
    assert_eq!(
        add_end_around(shape, &mut high, &mut low, &maximal, &maximal),
        Ok(true)
    );
    assert_eq!((high.as_slice(), low.as_slice()), (&zero[..], &zero[..]));
    // One operand is the modulus: the ripple stops short of a carry and the
    // first branch normalizes.
    let mut high = maximal.clone();
    let mut low = maximal.clone();
    assert_eq!(
        add_end_around(shape, &mut high, &mut low, &zero, &zero),
        Ok(true)
    );
    assert_eq!((high.as_slice(), low.as_slice()), (&zero[..], &zero[..]));
    // Subtracting zero from the modulus is the mirror: the complement of zero
    // is the modulus, so the ripple carries and lands back on all-maximal.
    let mut high = maximal.clone();
    let mut low = maximal.clone();
    assert_eq!(
        subtract_end_around(shape, &mut high, &mut low, &zero, &zero),
        Ok(true)
    );
    assert_eq!((high.as_slice(), low.as_slice()), (&zero[..], &zero[..]));
    // And a value less itself reaches the same answer by the first branch.
    let mut high = vec![7, 41];
    let mut low = vec![13, 2];
    assert_eq!(
        subtract_end_around(shape, &mut high, &mut low, &[7, 41], &[13, 2]),
        Ok(true)
    );
    assert_eq!((high.as_slice(), low.as_slice()), (&zero[..], &zero[..]));
    // Normalization is confined to that vector: a value one below it stands.
    let mut high = maximal.clone();
    let mut low = vec![top, top - 1];
    assert_eq!(
        add_end_around(shape, &mut high, &mut low, &zero, &zero),
        Ok(false)
    );
    assert_eq!(
        (high.as_slice(), low.as_slice()),
        (&maximal[..], &[top, top - 1][..])
    );
}

#[test]
fn a_digit_outside_the_split_leaves_the_operands_as_they_were() {
    let shape = DigitShape {
        positions: 2,
        split: 64,
    };
    // The offending digit sits at the last position, so a check folded into
    // the ripple would only reach it after the first position was rewritten.
    for (high_seed, low_seed) in [
        (vec![1u64, shape.split], vec![2u64, 3]),
        (vec![1u64, 2], vec![3u64, shape.split]),
    ] {
        let mut high = high_seed.clone();
        let mut low = low_seed.clone();
        assert_eq!(
            add_end_around(shape, &mut high, &mut low, &[1, 1], &[1, 1]),
            Err(LatticeError::DimensionMismatch)
        );
        assert_eq!((&high, &low), (&high_seed, &low_seed));
        assert_eq!(
            subtract_end_around(shape, &mut high, &mut low, &[1, 1], &[1, 1]),
            Err(LatticeError::DimensionMismatch)
        );
        assert_eq!((&high, &low), (&high_seed, &low_seed));
    }
    // The same holds when it is the subtrahend that is out of range.
    let mut high = vec![5u64, 6];
    let mut low = vec![7u64, 8];
    assert_eq!(
        subtract_end_around(shape, &mut high, &mut low, &[1, shape.split], &[1, 1]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        (high.as_slice(), low.as_slice()),
        (&[5, 6][..], &[7, 8][..])
    );
    assert_eq!(
        subtract_end_around(shape, &mut high, &mut low, &[1, 1], &[1, shape.split]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        (high.as_slice(), low.as_slice()),
        (&[5, 6][..], &[7, 8][..])
    );
}

#[test]
fn shared_b05_central_window_cases() {
    // Direct controls for the window predicate. Nothing built through the
    // shift can be outside the window, so without these a `check_central`
    // that accepts everything would pass the whole suite.
    let text = fixture("central_window.tsv");
    let mut centred = 0;
    let mut outside = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 7, "{line}");
        let name = field[0];
        let shape = DigitShape {
            positions: field[1].parse().expect("positions"),
            split: field[2].parse().expect("split"),
        };
        let high = parse_digits(field[3]);
        let low = parse_digits(field[4]);
        let verdict = check_central(shape, &high, &low).expect("the digits are answerable");
        match field[5] {
            "1" => {
                centred += 1;
                assert_eq!(verdict, None, "{name}: should be centred");
            }
            "0" => {
                outside += 1;
                let position: usize = field[6].parse().expect("position");
                assert_eq!(verdict, Some(position), "{name}: refusal position");
            }
            other => panic!("{name}: unknown flag {other}"),
        }
    }
    assert_eq!((centred, outside), (6, 8), "centred and outside cases");
}

/// The wide shapes, where the exponent is far past any machine integer.
///
/// Every narrow case above is cross-checked against packed arithmetic in this
/// file. Here that route does not exist — at 256 positions and split 8192 the
/// modulus has over six thousand bits — so the digits are the only
/// representation, and the check is that the profile reproduces the published
/// shifted digits and then restores the originals exactly.
#[test]
fn shared_b05_wide_shift_cases() {
    let text = fixture("wide_shift.tsv");
    let mut centred = 0;
    let mut refused = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 11, "{line}");
        let name = field[0];
        let positions: usize = field[1].parse().expect("positions");
        let split: u64 = field[2].parse().expect("split");
        let shape = DigitShape { positions, split };
        check_digit_shape(shape).expect("the wide shapes are admissible");
        let mut high = parse_digits(field[3]);
        let mut low = parse_digits(field[4]);
        let nu = parse_digits(field[5]);
        let mu = parse_digits(field[6]);
        assert_eq!(high.len(), positions, "{name}: high digits");
        assert_eq!(low.len(), positions, "{name}: low digits");
        assert!(
            high.iter().chain(low.iter()).all(|digit| *digit < split),
            "{name}: a published digit is not below the split"
        );

        let before = (high.clone(), low.clone());
        let mut scratch_high = vec![0u64; positions];
        let mut scratch_low = vec![0u64; positions];
        let verdict = apply_centre_shift(
            shape,
            &mut high,
            &mut low,
            &nu,
            &mu,
            &mut scratch_high,
            &mut scratch_low,
        )
        .expect("the case is answerable");

        match field[7] {
            "not-approximate" => {
                refused += 1;
                let position: usize = field[8].parse().expect("position");
                assert_eq!(verdict, ShiftVerdict::NotApproximate { position }, "{name}");
                assert_eq!((high.clone(), low.clone()), before, "{name}: digits moved");
            }
            "centred" => {
                centred += 1;
                assert_eq!(verdict, ShiftVerdict::Centred, "{name}");
                assert_eq!(high, parse_digits(field[9]), "{name}: shifted high");
                assert_eq!(low, parse_digits(field[10]), "{name}: shifted low");
                // Every shifted digit sits inside the window the anchor names,
                // checked here against the bounds rather than by the profile.
                let margin = multiplicity_margin(positions).expect("margin");
                let half = split / 2;
                for index in 0..positions {
                    assert!(
                        high[index] >= half - margin && high[index] <= half + 1,
                        "{name}: high digit {index} outside the window"
                    );
                    assert!(
                        low[index] >= half && low[index] <= half + margin + 1,
                        "{name}: low digit {index} outside the window"
                    );
                }
                // Undoing the shift is subtracting the same movement back.
                let mut shift_high = vec![0u64; positions];
                let mut shift_low = vec![0u64; positions];
                centre_shift(shape, &nu, &mu, &mut shift_high, &mut shift_low).expect("shift");
                subtract_end_around(shape, &mut high, &mut low, &shift_high, &shift_low)
                    .expect("subtract");
                assert_eq!((high, low), before, "{name}: undoing the shift");
            }
            other => panic!("{name}: unknown verdict {other}"),
        }
    }
    assert_eq!((centred, refused), (3, 1), "wide centred and refused cases");
}

/// What the end-around operations return is "the ripple reduced", not "the
/// cyclic carry fired".
///
/// The two differ at exactly the points where the exact integer result lands on
/// the modulus: there no carry leaves the top, the result is the all-maximal
/// vector, the normalization rewrites it as zero, and `true` comes back having
/// fired no carry. The documented contract used to name the carry alone. This
/// states the predicate the implementation decides, with the comparison
/// recomputed here from integer arithmetic rather than read off the digits.
///
/// The smallest shape the profile admits has `split >= 32 * positions`, so the
/// narrowest modulus is `64^4 - 1 = 16,777,215` and the closed range cannot be
/// swept in a test. This is therefore **not exhaustive**; it is aimed at the
/// transition rather than spread over the interior. For each minuend it tests
/// the three addends on either side of `modulus - left`, where the addition's
/// predicate changes, and the three subtrahends on either side of `left`, where
/// the subtraction's does, together with both representatives of zero and both
/// ends of the range. The reference's own sweep over a complete closed range at
/// `split = 4` is what covers the interior, and it cannot run against this
/// crate because the crate refuses that shape.
#[test]
fn the_end_around_operations_report_that_the_ripple_reduced() {
    /// Split a value in `[0, box]` into half-digits, independently of the
    /// profile's own unpacking.
    fn unpack_here(shape: DigitShape, mut value: u128) -> (Vec<u64>, Vec<u64>) {
        let split = u128::from(shape.split);
        let radix = split * split;
        let mut high = vec![0u64; shape.positions];
        let mut low = vec![0u64; shape.positions];
        for index in 0..shape.positions {
            let digit = value % radix;
            low[index] = (digit % split) as u64;
            high[index] = (digit / split) as u64;
            value /= radix;
        }
        assert_eq!(value, 0, "the value must fit the shape");
        (high, low)
    }

    let shape = DigitShape {
        positions: 2,
        split: 64,
    };
    let box_size = modulus_of(shape);
    assert_eq!(box_size, 16_777_215);

    let mut minuends = vec![0u128, 1, 2, 3, box_size - 2, box_size - 1, box_size];
    let mut walk = 1u128;
    while walk < box_size {
        minuends.push(walk);
        walk = walk * 7 / 5 + 1;
    }
    minuends.push(box_size / 2);
    minuends.sort_unstable();
    minuends.dedup();

    let mut reduced = 0usize;
    let mut quiet = 0usize;
    let mut compared = 0usize;
    for &left in &minuends {
        let mut partners = vec![0u128, 1, box_size - 1, box_size];
        for delta in 0..=2u128 {
            // Around `modulus - left`, where the addition's predicate changes.
            let near = box_size + delta;
            if near > left {
                let candidate = near - left - 1;
                if candidate <= box_size {
                    partners.push(candidate);
                }
            }
            // Around `left`, where the subtraction's does.
            if left + delta >= 1 {
                let candidate = left + delta - 1;
                if candidate <= box_size {
                    partners.push(candidate);
                }
            }
        }
        partners.sort_unstable();
        partners.dedup();

        for right in partners {
            let (mut high, mut low) = unpack_here(shape, left);
            let (addend_high, addend_low) = unpack_here(shape, right);
            let wrapped = add_end_around(shape, &mut high, &mut low, &addend_high, &addend_low)
                .expect("the shape and the digits are admissible");
            assert_eq!(
                wrapped,
                left + right >= box_size,
                "addition of {left} and {right} misreports the reduction"
            );
            assert_eq!(
                pack_here(shape, &high, &low),
                (left + right) % box_size,
                "addition of {left} and {right} is not the reduced sum"
            );
            if wrapped {
                reduced += 1;
            } else {
                quiet += 1;
            }

            let (mut high, mut low) = unpack_here(shape, left);
            let (subtrahend_high, subtrahend_low) = unpack_here(shape, right);
            let borrowed = subtract_end_around(
                shape,
                &mut high,
                &mut low,
                &subtrahend_high,
                &subtrahend_low,
            )
            .expect("the shape and the digits are admissible");
            assert_eq!(
                borrowed,
                left >= right,
                "subtraction of {right} from {left} misreports the reduction"
            );
            assert_eq!(
                pack_here(shape, &high, &low),
                (left + box_size - right) % box_size,
                "subtraction of {right} from {left} is not the reduced difference"
            );
            compared += 1;
        }
    }
    assert_eq!(minuends.len(), 52, "the minuend set is the one described");
    assert_eq!(compared, 494, "the comparison count is the one described");
    assert!(reduced > 0 && quiet > 0, "both outcomes must occur");
}

/// A packed value the shape cannot hold is refused rather than reduced.
///
/// The whole boundary is tested and not the first value past it alone. For
/// three shapes whose box is a proper part of the `u128` range, both ends of
/// the canonical range unpack, the eight values above the box and `u128::MAX`
/// are refused, and a refusal leaves arrays that were filled beforehand
/// exactly as they were. The widest admissible box is the whole `u128` range,
/// where the test can refuse nothing, so every value there must still unpack.
/// The inverse is then checked across the narrowest box at both ends and at a
/// prime stride through the middle, which crosses every digit transition.
///
/// An earlier revision divided the surplus out instead of refusing it, so
/// `digit_box + 1` unpacked to every digit zero -- the same answer as zero
/// itself -- and reported success.
#[test]
fn a_value_the_shape_cannot_hold_is_refused_rather_than_reduced() {
    for shape in [
        DigitShape {
            positions: 2,
            split: 64,
        },
        DigitShape {
            positions: 2,
            split: 256,
        },
        DigitShape {
            positions: 3,
            split: 128,
        },
    ] {
        let box_size = digit_box(shape).expect("box");
        assert_eq!(
            box_size,
            modulus_of(shape),
            "the box is the one computed here"
        );
        assert!(
            box_size < u128::MAX,
            "this shape must leave room above its box"
        );
        let mut high = vec![0u64; shape.positions];
        let mut low = vec![0u64; shape.positions];

        unpack_digits(shape, 0, &mut high, &mut low).expect("zero is in range");
        assert!(
            high.iter().chain(low.iter()).all(|&digit| digit == 0),
            "zero is the all-zero vector"
        );
        unpack_digits(shape, box_size, &mut high, &mut low).expect("the box itself is in range");
        assert!(
            high.iter()
                .chain(low.iter())
                .all(|&digit| digit == shape.split - 1),
            "the box is the all-maximal vector"
        );
        assert_eq!(pack_digits(shape, &high, &low), Ok(box_size));

        let guard_high = high.clone();
        let guard_low = low.clone();
        for step in 1..=8u128 {
            let packed = box_size + step;
            assert_eq!(
                unpack_digits(shape, packed, &mut high, &mut low),
                Err(LatticeError::DimensionMismatch),
                "{packed} is above the box {box_size}"
            );
            assert_eq!(high, guard_high, "a refusal writes no high digit");
            assert_eq!(low, guard_low, "a refusal writes no low digit");
        }
        assert_eq!(
            unpack_digits(shape, u128::MAX, &mut high, &mut low),
            Err(LatticeError::DimensionMismatch)
        );
        assert_eq!(high, guard_high, "a refusal writes no high digit");
        assert_eq!(low, guard_low, "a refusal writes no low digit");
    }

    // The widest admissible box is the whole range, so the test refuses
    // nothing there and `u128::MAX` is an ordinary value.
    let edge = DigitShape {
        positions: 8,
        split: 256,
    };
    assert_eq!(digit_box(edge), Ok(u128::MAX));
    let mut wide_high = vec![0u64; edge.positions];
    let mut wide_low = vec![0u64; edge.positions];
    for packed in [0u128, 1, u128::MAX / 2, u128::MAX - 1, u128::MAX] {
        unpack_digits(edge, packed, &mut wide_high, &mut wide_low)
            .expect("every value is in range");
        assert_eq!(
            pack_digits(edge, &wide_high, &wide_low),
            Ok(packed),
            "{packed} does not round trip"
        );
    }

    // The inverse across the narrowest box: both ends and a prime stride.
    let narrow = DigitShape {
        positions: 2,
        split: 64,
    };
    let box_size = digit_box(narrow).expect("box");
    let mut high = vec![0u64; narrow.positions];
    let mut low = vec![0u64; narrow.positions];
    let mut checked = 0u32;
    let mut values: Vec<u128> = (0..4096).collect();
    values.extend((box_size - 4095)..=box_size);
    values.extend((0..=box_size).step_by(4093));
    for packed in values {
        unpack_digits(narrow, packed, &mut high, &mut low).expect("in range");
        assert!(
            high.iter()
                .chain(low.iter())
                .all(|&digit| digit < narrow.split),
            "{packed}: a digit left the split"
        );
        assert_eq!(
            pack_digits(narrow, &high, &low),
            Ok(packed),
            "{packed} does not round trip"
        );
        assert_eq!(
            pack_here(narrow, &high, &low),
            packed,
            "{packed}: packed here"
        );
        checked += 1;
    }
    assert_eq!(
        checked, 12_292,
        "the swept value count is the one described"
    );
}
