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
    // Norm 4, action 24, orthogonality 16, swap 8, minors 8. The swap charges
    // the one unordered index pair for the one unordered column pair, at two
    // sums of two terms and two multiplications a term.
    assert_eq!(rank_one_pinning_cost(small).unwrap(), 4 + 24 + 16 + 8 + 8);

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
    // four terms sum to 16,770,772, which clears the ceiling; the minors take
    // the total to 16,796,764, which does not.
    let boundary = PinningShape {
        rows: 2,
        cols: 26,
        indices: 114,
    };
    assert_eq!(
        rank_one_pinning_cost(boundary).unwrap_err(),
        LatticeError::Capacity
    );
    let under = PinningShape {
        rows: 2,
        cols: 26,
        indices: 113,
    };
    assert_eq!(rank_one_pinning_cost(under).unwrap(), 16_502_298);
    assert!(rank_one_pinning_cost(under).unwrap() <= MAX_PINNING_WORK);
}

/// The published figure is a bound, so it must never undercount a real check.
///
/// The actual count is computable once the negation map is known: `2 * rows`
/// for the norm; `2 * indices * rows * (cols + 1)` for the two row actions;
/// `2 * indices * cols * rows` for the orthogonality; `2 * rows * cols *
/// (cols - 1)` for each *unordered* index pair the swap does not skip; and
/// `2 * indices^2` for the minors. Only the swap term differs from the
/// published figure, which charges every unordered pair.
///
/// The `cols == 0` shapes are the ones that matter here. The row action still
/// computes an expected value per index and row with no columns to sum, so a
/// term proportional to `cols` reports less work than the check performs.
#[test]
fn the_cost_preflight_never_undercounts_a_complete_check() {
    fn performed(shape: PinningShape, negate: &[usize]) -> u64 {
        let (rows, cols, indices) = (shape.rows as u64, shape.cols as u64, shape.indices as u64);
        let pairs = (0..shape.indices)
            .flat_map(|left| ((left + 1)..shape.indices).map(move |right| (left, right)))
            .filter(|&(left, right)| !(left == negate[right] && right == negate[left]))
            .count() as u64;
        2 * rows
            + 2 * indices * rows * (cols + 1)
            + 2 * indices * cols * rows
            + 2 * rows * cols * cols.saturating_sub(1) * pairs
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
        (2, 26, 113),
        // A negation map that is not an involution exempts an ordered pair
        // without exempting its reverse, so the unordered count must not drop
        // a pair the ordered sweep asked for.
        (3, 3, 5),
    ] {
        let shape = PinningShape {
            rows,
            cols,
            indices,
        };
        let identity: Vec<usize> = (0..indices).collect();
        let paired: Vec<usize> = (0..indices).map(|index| index ^ 1).collect();
        // Not an involution: the successor map exempts `(i, i + 1)` without
        // exempting `(i + 1, i)`, so the unordered sweep still owes that pair.
        let successor: Vec<usize> = (0..indices).map(|index| (index + 1) % indices).collect();
        let bound = rank_one_pinning_cost(shape).unwrap();
        for negate in [identity, paired, successor] {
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

/// The unordered sweep must decide the swap exactly as the ordered one did.
///
/// `entry(i, j, x, y)` and `entry(j, i, y, x)` are the same sum written the
/// other way round, so the criterion's equality at `(i, j, x, y)` is the same
/// equality as at `(j, i, x, y)` and as at `(i, j, y, x)`. Visiting unordered
/// pairs only is therefore the same predicate, and this states that rather than
/// sampling it. The ordered sweep below is transcribed from the criterion's own
/// words, not from the implementation.
///
/// The instances are built so that conditions 1 to 4 hold for *every* choice of
/// the free data, which leaves the swap as the only condition that can fail:
/// two rows, weights `[L, 1]`, distinguished `[1, 0]`, and the first row of
/// every incidence array a multiple of `L`. The norm is then `L` times the
/// unit, each product against the distinguished vector is `L` times a multiple
/// of `L`, the row action holds with zero scalars and zero vectors, and the
/// minors of the zero pair vanish — so the verdict is `Pinned` exactly when the
/// swap holds.
///
/// The negation map is swept over an involution, the identity and a successor
/// map that is *not* an involution. That last one is the case a naive
/// deduplication gets wrong: it exempts `(i, i + 1)` while leaving `(i + 1, i)`
/// owed, and the ordered sweep asked for that equality through the orientation
/// that is not exempt.
#[test]
fn the_unordered_swap_sweep_decides_exactly_what_the_ordered_one_did() {
    fn ordered_swap_holds(
        shape: PinningShape,
        square: u128,
        weight: &[u128],
        incidence: &[u128],
        negate: &[usize],
    ) -> bool {
        let at = |index: usize, row: usize, column: usize| -> u128 {
            incidence[(index * shape.rows + row) * shape.cols + column] % square
        };
        let entry = |left: usize, right: usize, column: usize, other: usize| -> u128 {
            let mut total = 0u128;
            for (row, &scale) in weight.iter().enumerate().take(shape.rows) {
                // Every factor is below `square`, which is at most 49 here, so
                // each product is exact in a `u128` with no reduction needed
                // between the two multiplications.
                let term = (scale % square) * at(left, row, column) % square;
                total = (total + term * at(right, row, other)) % square;
            }
            total
        };
        for left in 0..shape.indices {
            for (right, &negated) in negate.iter().enumerate().take(shape.indices) {
                if left == right || left == negated {
                    continue;
                }
                for column in 0..shape.cols {
                    for other in 0..shape.cols {
                        if entry(left, right, column, other) != entry(right, left, column, other) {
                            return false;
                        }
                    }
                }
            }
        }
        true
    }

    let mut state = 0x2545_F491_4F6C_DD1Du64;
    let mut next = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        state
    };
    let mut agreed = 0usize;
    let mut pinned = 0usize;
    let mut refused = 0usize;
    for modulus in [2u128, 3, 5, 7] {
        let square = modulus * modulus;
        for indices in 1..=5usize {
            for cols in 0..=3usize {
                let shape = PinningShape {
                    rows: 2,
                    cols,
                    indices,
                };
                let weight = [modulus, 1u128];
                let distinguished = [1u128, 0];
                for trial in 0..24 {
                    let mut incidence = vec![0u128; indices * 2 * cols];
                    for index in 0..indices {
                        for column in 0..cols {
                            // Row 0 a multiple of L keeps the orthogonality; row
                            // 1 is free and is what the swap sees.
                            incidence[(index * 2) * cols + column] =
                                modulus * (u128::from(next()) % square);
                            incidence[(index * 2 + 1) * cols + column] =
                                u128::from(next()) % square;
                        }
                    }
                    let maps: [Vec<usize>; 3] = [
                        (0..indices).map(|i| i ^ 1).map(|i| i % indices).collect(),
                        (0..indices).collect(),
                        (0..indices).map(|i| (i + 1) % indices).collect(),
                    ];
                    for negate in maps {
                        let pinning = RankOnePinning::new(
                            modulus,
                            shape,
                            &weight,
                            &distinguished,
                            &incidence,
                            &negate,
                        )
                        .expect("shape and modulus are admissible");
                        let first = vec![0u128; indices];
                        let second = vec![0u128; indices];
                        let vector = vec![0u128; cols];
                        let verdict = pinning
                            .check(&first, &second, &vector, &vector)
                            .expect("lengths match the shape");
                        let expected =
                            if ordered_swap_holds(shape, square, &weight, &incidence, &negate) {
                                pinned += 1;
                                RankOneVerdict::Pinned
                            } else {
                                refused += 1;
                                RankOneVerdict::PremiseUnmet(RankOnePremise::Swap)
                            };
                        assert_eq!(
                            verdict, expected,
                            "modulus {modulus}, {indices} indices, {cols} cols, trial {trial}, \
                             negate {negate:?}"
                        );
                        agreed += 1;
                    }
                }
            }
        }
    }
    assert_eq!(
        agreed,
        4 * 5 * 4 * 24 * 3,
        "every configuration is compared"
    );
    assert!(pinned > 0, "the sweep must cover acceptance");
    assert!(refused > 0, "the sweep must cover refusal");
}
