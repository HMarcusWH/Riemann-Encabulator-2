//! Replay the independent B03 pinning fixtures against the implementation.
//!
//! The reference publishes, per configuration, the *set* of conditions it
//! violates, so the fixture does not depend on the order the implementation
//! checks in. It also publishes whether the conclusion holds, which makes one
//! control visible as load-bearing: `REJECT-SWAP` satisfies every condition
//! but the swap, and its minors genuinely fail — dropping that condition would
//! make the criterion unsound rather than merely unproven.
//!
//! Separately, `verification/b03_reference.py` sweeps a bounded space
//! exhaustively and confirms that the conditions imply the conclusion there.
//! That is the part this replay cannot do: it checks agreement about which
//! conditions hold, not that the criterion is sound.

use riemann_encabulator_integer_lattice::{
    rank_one_pinning_cost, LatticeError, PinningShape, RankOnePinning, RankOnePremise,
    RankOneVerdict, MAX_PINNING_DIMENSION, MAX_PINNING_WORK,
};

fn fixture(name: &str) -> String {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/");
    std::fs::read_to_string(format!("{path}{name}")).expect("fixture is readable")
}

fn parse_list(field: &str) -> Vec<u128> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|value| value.parse().expect("fixture holds decimal residues"))
        .collect()
}

fn parse_indices(field: &str) -> Vec<usize> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|value| value.parse().expect("fixture holds indices"))
        .collect()
}

fn premise(name: &str) -> RankOnePremise {
    match name {
        "even" => RankOnePremise::EvenScalars,
        "norm" => RankOnePremise::ScaledNorm,
        "action" => RankOnePremise::RowAction,
        "orthogonal" => RankOnePremise::Orthogonality,
        "swap" => RankOnePremise::Swap,
        other => panic!("unknown premise name in fixture: {other}"),
    }
}

#[test]
fn shared_b03_rank_one_pinning_cases() {
    let text = fixture("rank_one_pinning.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\tmodulus\trows\tcols\tindices\tweight\tdistinguished\tincidence\tnegate\tleft\tright\tfirst\tsecond\tviolated\tcross"
    );
    let mut replayed = 0;
    let mut accepted = 0;
    let mut load_bearing = 0;
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 15, "{line}");
        let case = fields[0];
        let modulus: u128 = fields[1].parse().expect("modulus");
        let shape = PinningShape {
            rows: fields[2].parse().expect("rows"),
            cols: fields[3].parse().expect("cols"),
            indices: fields[4].parse().expect("indices"),
        };
        let weight = parse_list(fields[5]);
        let distinguished = parse_list(fields[6]);
        let incidence = parse_list(fields[7]);
        let negate = parse_indices(fields[8]);
        let left = parse_list(fields[9]);
        let right = parse_list(fields[10]);
        let first = parse_list(fields[11]);
        let second = parse_list(fields[12]);
        let violated: Vec<&str> = if fields[13] == "-" {
            Vec::new()
        } else {
            fields[13].split(',').collect()
        };
        let cross = fields[14] == "1";

        // The cost preflight must accept a shape the fixture publishes.
        assert!(
            rank_one_pinning_cost(shape).is_ok(),
            "{case}: published shape exceeds the cost ceiling"
        );

        let pinning =
            RankOnePinning::new(modulus, shape, &weight, &distinguished, &incidence, &negate)
                .expect("pinning arrays");
        assert_eq!(pinning.modulus(), modulus);
        assert_eq!(pinning.shape(), shape);

        let verdict = pinning
            .check(&first, &second, &left, &right)
            .expect("check");

        match verdict {
            RankOneVerdict::Pinned => {
                assert!(
                    violated.is_empty(),
                    "{case}: accepted although the reference violates {violated:?}"
                );
                // Acceptance asserts the conclusion, so it had better hold.
                assert!(
                    cross,
                    "{case}: accepted a configuration with a nonzero minor"
                );
                accepted += 1;
            }
            RankOneVerdict::PremiseUnmet(reported) => {
                assert!(
                    !violated.is_empty(),
                    "{case}: rejected although the reference violates nothing"
                );
                assert!(
                    violated.iter().any(|name| premise(name) == reported),
                    "{case}: reported {reported:?}, not among {violated:?}"
                );
                if !cross {
                    load_bearing += 1;
                }
            }
            RankOneVerdict::Inconsistent => panic!(
                "{case}: conditions met but a minor is nonzero, so the criterion or \
                 its transcription is wrong"
            ),
        }
        replayed += 1;
    }
    assert_eq!(replayed, 12, "every published configuration is replayed");
    assert!(accepted >= 7, "the fixture must cover acceptance");
    assert!(
        load_bearing >= 1,
        "no control shows a condition to be load-bearing"
    );
}

#[test]
fn the_cost_preflight_bounds_every_dimension() {
    let small = PinningShape {
        rows: 2,
        cols: 2,
        indices: 2,
    };
    // Norm 4, action 24, orthogonality 16, swap 128, minors 8.
    assert_eq!(rank_one_pinning_cost(small).unwrap(), 4 + 24 + 16 + 128 + 8);

    // Each dimension is bounded on its own.
    for shape in [
        PinningShape {
            rows: MAX_PINNING_DIMENSION + 1,
            cols: 1,
            indices: 1,
        },
        PinningShape {
            rows: 1,
            cols: MAX_PINNING_DIMENSION + 1,
            indices: 1,
        },
        PinningShape {
            rows: 1,
            cols: 1,
            indices: MAX_PINNING_DIMENSION + 1,
        },
    ] {
        assert_eq!(
            rank_one_pinning_cost(shape).unwrap_err(),
            LatticeError::Capacity
        );
    }

    // And the product is bounded even when each dimension is legal: the swap
    // term alone exceeds the work ceiling well before the dimension ceiling.
    let wide = PinningShape {
        rows: MAX_PINNING_DIMENSION,
        cols: MAX_PINNING_DIMENSION,
        indices: MAX_PINNING_DIMENSION,
    };
    assert_eq!(
        rank_one_pinning_cost(wide).unwrap_err(),
        LatticeError::Capacity
    );

    // The conclusion's minors count too, and here they alone decide. The other
    // four terms sum to 16,767,066, which clears the ceiling; the minors take
    // the total to 16,797,818, which does not.
    let boundary = PinningShape {
        rows: 17,
        cols: 4,
        indices: 124,
    };
    assert_eq!(
        rank_one_pinning_cost(boundary).unwrap_err(),
        LatticeError::Capacity
    );
    let under = PinningShape {
        rows: 17,
        cols: 4,
        indices: 123,
    };
    assert_eq!(rank_one_pinning_cost(under).unwrap(), 16_528_282);
    assert!(rank_one_pinning_cost(under).unwrap() <= MAX_PINNING_WORK);
}

/// The published figure is a bound, so it must never undercount a real check.
///
/// The actual count is computable once the negation map is known: `2 * rows`
/// for the norm; `2 * indices * rows * (cols + 1)` for the two row actions;
/// `2 * indices * cols * rows` for the orthogonality; `4 * rows * cols^2` for
/// each ordered index pair the swap does not skip; and `2 * indices^2` for the
/// minors. Only the swap term differs from the published figure.
///
/// The `cols == 0` shapes are the ones that matter here. The row action still
/// computes an expected value per index and row with no columns to sum, so a
/// term proportional to `cols` reports less work than the check performs.
#[test]
fn the_cost_preflight_never_undercounts_a_complete_check() {
    fn performed(shape: PinningShape, negate: &[usize]) -> u64 {
        let (rows, cols, indices) = (shape.rows as u64, shape.cols as u64, shape.indices as u64);
        let pairs = (0..shape.indices)
            .flat_map(|left| (0..shape.indices).map(move |right| (left, right)))
            .filter(|&(left, right)| left != right && left != negate[right])
            .count() as u64;
        2 * rows
            + 2 * indices * rows * (cols + 1)
            + 2 * indices * cols * rows
            + 4 * rows * cols * cols * pairs
            + 2 * indices * indices
    }

    // Identity negation skips nothing beyond the diagonal; the involution on
    // pairs skips twice as much. Both must stay under the published figure.
    for (rows, cols, indices) in [
        (2, 2, 2),
        (3, 4, 4),
        (15, 12, 43),
        (7, 5, 6),
        (1, 0, 1),
        (15, 0, 44),
        (128, 0, 128),
        (17, 4, 123),
    ] {
        let shape = PinningShape {
            rows,
            cols,
            indices,
        };
        let identity: Vec<usize> = (0..indices).collect();
        let paired: Vec<usize> = (0..indices).map(|index| index ^ 1).collect();
        let bound = rank_one_pinning_cost(shape).unwrap();
        for negate in [identity, paired] {
            assert!(
                performed(shape, &negate) <= bound,
                "shape {shape:?} performs more than the published bound {bound}"
            );
        }
    }
}

#[test]
fn rejects_invalid_shapes_moduli_and_squares() {
    let shape = PinningShape {
        rows: 2,
        cols: 1,
        indices: 2,
    };
    let weight = [1u128, 1];
    let distinguished = [1u128, 1];
    let incidence = [1u128, 3, 1, 3];
    let negate = [0usize, 1];

    // A modulus below two is not a residue ring.
    assert_eq!(
        RankOnePinning::new(1, shape, &weight, &distinguished, &incidence, &negate).unwrap_err(),
        LatticeError::InvalidModulus
    );

    // The criterion lives modulo the square, so the square must be
    // representable. This path therefore stops below 2^64.
    assert_eq!(
        RankOnePinning::new(
            1u128 << 64,
            shape,
            &weight,
            &distinguished,
            &incidence,
            &negate
        )
        .unwrap_err(),
        LatticeError::Capacity
    );
    assert!(RankOnePinning::new(
        (1u128 << 64) - 59,
        shape,
        &weight,
        &distinguished,
        &incidence,
        &negate
    )
    .is_ok());

    // Every array length is checked against the declared shape.
    assert_eq!(
        RankOnePinning::new(2, shape, &weight[..1], &distinguished, &incidence, &negate)
            .unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        RankOnePinning::new(2, shape, &weight, &distinguished, &incidence[..3], &negate)
            .unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        RankOnePinning::new(2, shape, &weight, &distinguished, &incidence, &negate[..1])
            .unwrap_err(),
        LatticeError::DimensionMismatch
    );

    // The negation must land inside the index set.
    assert_eq!(
        RankOnePinning::new(2, shape, &weight, &distinguished, &incidence, &[0, 2]).unwrap_err(),
        LatticeError::DimensionMismatch
    );

    // Scalar and vector lengths are checked at the point of use.
    let pinning =
        RankOnePinning::new(2, shape, &weight, &distinguished, &incidence, &negate).unwrap();
    assert_eq!(
        pinning.check(&[1], &[1, 1], &[1], &[1]).unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        pinning.check(&[1, 1], &[1, 1], &[1, 1], &[1]).unwrap_err(),
        LatticeError::DimensionMismatch
    );
}

#[test]
fn zero_shapes_and_entry_reduction_are_explicit() {
    // No indices and no columns: every condition is vacuous and the empty
    // pairing is pinned. The scaled norm still has to hold, so the rows stay.
    let shape = PinningShape {
        rows: 2,
        cols: 0,
        indices: 0,
    };
    assert_eq!(rank_one_pinning_cost(shape).unwrap(), 4);
    let pinning = RankOnePinning::new(2, shape, &[1, 1], &[1, 1], &[], &[]).unwrap();
    assert_eq!(
        pinning.check(&[], &[], &[], &[]).unwrap(),
        RankOneVerdict::Pinned
    );

    // With no rows the self-product is zero, which is not L times a unit.
    let flat = PinningShape {
        rows: 0,
        cols: 0,
        indices: 0,
    };
    let pinning = RankOnePinning::new(2, flat, &[], &[], &[], &[]).unwrap();
    assert_eq!(
        pinning.check(&[], &[], &[], &[]).unwrap(),
        RankOneVerdict::PremiseUnmet(RankOnePremise::ScaledNorm)
    );

    // Entries are reduced on read, in both rings: an array entry given modulo
    // nothing is judged by its residue modulo the square, and a scalar by its
    // residue modulo L.
    let shape = PinningShape {
        rows: 2,
        cols: 1,
        indices: 2,
    };
    let plain = RankOnePinning::new(2, shape, &[1, 1], &[1, 1], &[1, 3, 1, 3], &[0, 1]).unwrap();
    let raised =
        RankOnePinning::new(2, shape, &[5, 9], &[13, 17], &[21, 7, 5, 31], &[0, 1]).unwrap();
    assert_eq!(
        plain.check(&[1, 1], &[1, 1], &[1], &[1]).unwrap(),
        RankOneVerdict::Pinned
    );
    assert_eq!(
        raised.check(&[3, 5], &[7, 9], &[3], &[5]).unwrap(),
        RankOneVerdict::Pinned
    );
}
