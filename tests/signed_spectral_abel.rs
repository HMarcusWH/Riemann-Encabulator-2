use std::collections::BTreeMap;

use riemann_encabulator::abel::prefix_abel;
use riemann_encabulator::signed_spectral::{
    group_residues_into, response, response_derivative, signed_gap_budget, SpectralAtom,
    SpectralError,
};
use riemann_encabulator::wide::{Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;
const ONE: Rational128 = Rational128::ONE;
const OVERFLOW: SpectralError = SpectralError::Arithmetic(WideError::Overflow);

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn fraction(numerator: i128, denominator: i128) -> Rational128 {
    if denominator < 0 {
        return Rational128::new(-numerator, -denominator).unwrap();
    }
    Rational128::new(numerator, denominator).unwrap()
}

fn atom(pole: i128, residue: i128) -> SpectralAtom {
    SpectralAtom {
        pole: integer(pole),
        residue: integer(residue),
    }
}

fn fixture_values(field: &str) -> Vec<Rational128> {
    field
        .split(',')
        .filter(|value| !value.is_empty())
        .map(|value| match value.split_once('/') {
            Some((numerator, denominator)) => {
                fraction(numerator.parse().unwrap(), denominator.parse().unwrap())
            }
            None => integer(value.parse().unwrap()),
        })
        .collect()
}

fn fixture_atoms(values: &[Rational128]) -> Vec<SpectralAtom> {
    assert_eq!(values.len() % 2, 0);
    values
        .chunks_exact(2)
        .map(|pair| SpectralAtom {
            pole: pair[0],
            residue: pair[1],
        })
        .collect()
}

#[test]
fn exact_spectral_and_abel_fixtures() {
    let bit = |value| integer(i128::from(value));
    for row in include_str!("fixtures/p23b.tsv").lines() {
        let fields: Vec<_> = row.split('|').collect();
        let [id, family, left, right, expected] = fields.as_slice() else {
            panic!("wrong fixture row: {row}");
        };
        let left = fixture_values(left);
        let right = fixture_values(right);
        let observed = match *family {
            "ABEL" => {
                let result = prefix_abel(&left, &right).unwrap();
                vec![
                    result.direct_sum,
                    result.final_prefix,
                    result.terminal_term,
                    result.difference_sum,
                    result.reconstructed_sum,
                    bit(result.identity_holds),
                    bit(result.all_prefixes_nonnegative),
                    bit(result.kernel_nonincreasing),
                    bit(result.terminal_nonnegative),
                    bit(result.certifies_nonnegative),
                ]
            }
            "GROUP" => {
                let atoms = fixture_atoms(&left);
                let mut out = vec![atom(0, 0); atoms.len()];
                let count = group_residues_into(&atoms, &mut out).unwrap();
                out[..count]
                    .iter()
                    .flat_map(|atom| [atom.pole, atom.residue])
                    .collect()
            }
            "RESPONSE" => vec![response(&fixture_atoms(&left), right[0]).unwrap()],
            "DERIVATIVE" => vec![response_derivative(&fixture_atoms(&left), right[0]).unwrap()],
            "BUDGET" => {
                let result = signed_gap_budget(&fixture_atoms(&left), right[0], right[1]).unwrap();
                vec![
                    result.gap,
                    result.scaled_response,
                    result.positive_mass,
                    bit(result.within_budget),
                    bit(result.certifies_response_below_one),
                ]
            }
            _ => panic!("unknown P23b fixture family: {family}"),
        };
        assert_eq!(observed, fixture_values(expected), "{id}");
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}

#[test]
fn grouping_retains_every_pole_and_cancels_signed_residues() {
    let input = [
        atom(4, 2),
        atom(1, 3),
        SpectralAtom {
            pole: fraction(8, 2),
            residue: fraction(-4, 2),
        },
        atom(-2, 1),
        atom(1, -6),
        atom(3, 0),
    ];
    let mut sentinel = [atom(9, 9); 5];
    assert_eq!(
        group_residues_into(&input, &mut sentinel),
        Err(SpectralError::DimensionMismatch)
    );
    assert_eq!(sentinel, [atom(9, 9); 5]);
    let mut out = [atom(9, 9); 6];
    let count = group_residues_into(&input, &mut out).unwrap();
    let grouped = &out[..count];
    assert_eq!(grouped, &[atom(-2, 1), atom(1, -3), atom(3, 0), atom(4, 0)]);
    assert_eq!(response(&input, ZERO), response(grouped, ZERO));
    assert_eq!(
        response_derivative(&input, ZERO),
        response_derivative(grouped, ZERO)
    );
    assert_eq!(
        response(grouped, integer(4)),
        Err(SpectralError::ShiftAtPole { index: 3 })
    );
    assert_eq!(
        response_derivative(&[atom(7, 0)], integer(7)),
        Err(SpectralError::ShiftAtPole { index: 0 })
    );
    assert_eq!(group_residues_into(&[], &mut []).unwrap(), 0);
    assert_eq!(response(&[], integer(7)).unwrap(), ZERO);
    assert_eq!(response_derivative(&[], integer(7)).unwrap(), ZERO);
}

#[test]
fn grouping_matches_an_independent_map_for_all_small_inputs() {
    let choices = [(1_i128, -1_i128), (1, 3), (2, 0), (2, -2), (-1, 2)];
    for first in choices {
        for second in choices {
            for third in choices {
                for fourth in choices {
                    let pairs = [first, second, third, fourth];
                    let input = pairs.map(|(pole, residue)| SpectralAtom {
                        pole: fraction(pole, 3),
                        residue: fraction(residue, 2),
                    });
                    let mut oracle = BTreeMap::new();
                    for (pole, residue) in pairs {
                        *oracle.entry(pole).or_insert(0) += residue;
                    }
                    let expected: Vec<_> = oracle
                        .into_iter()
                        .map(|(pole, residue)| SpectralAtom {
                            pole: fraction(pole, 3),
                            residue: fraction(residue, 2),
                        })
                        .collect();
                    let mut output = [atom(0, 0); 4];
                    let count = group_residues_into(&input, &mut output).unwrap();
                    assert_eq!(&output[..count], &expected);
                }
            }
        }
    }
}

#[test]
fn grouping_uses_a_total_pole_order_and_cancels_wide_signed_terms() {
    let max = i128::MAX;
    let wide_lo = fraction(max - 2, max - 1);
    let wide_hi = fraction(max - 1, max);
    let ordered = [
        SpectralAtom {
            pole: wide_hi,
            residue: ONE,
        },
        SpectralAtom {
            pole: wide_lo,
            residue: ONE,
        },
    ];
    let mut out = [atom(0, 0); 2];
    assert_eq!(group_residues_into(&ordered, &mut out).unwrap(), 2);
    assert_eq!(out.map(|a| a.pole), [wide_lo, wide_hi]);
    let cancellation = [
        atom(3, max),
        atom(3, -max),
        atom(3, 1),
        atom(3, max),
        atom(3, i128::MIN),
    ];
    let mut cancelled = [atom(0, 0); 5];
    assert_eq!(
        group_residues_into(&cancellation, &mut cancelled).unwrap(),
        1
    );
    assert_eq!(cancelled[0], atom(3, 0));
    assert_eq!(
        group_residues_into(&[atom(3, max), atom(3, 1)], &mut out),
        Err(OVERFLOW)
    );
}

#[test]
fn response_and_derivative_match_a_symbolic_rational_function() {
    let atoms = [atom(-2, -3), atom(1, 5), atom(4, -2)];
    // Expanding the single rational function gives N = 3x - 48 and
    // D = -x^3 + 3x^2 + 6x - 8. Differentiate using (N'D - ND') / D^2.
    let mut saw_negative_derivative = false;
    let mut saw_positive_derivative = false;
    for j in -12_i128..=12 {
        let x = fraction(j, 2);
        let numerator_twice = 3 * j - 96;
        let denominator_eightfold = -j.pow(3) + 6 * j * j + 24 * j - 64;
        let denominator_derivative_fourfold = -3 * j * j + 12 * j + 24;
        if denominator_eightfold == 0 {
            assert!(matches!(
                response(&atoms, x),
                Err(SpectralError::ShiftAtPole { .. })
            ));
            continue;
        }
        assert_eq!(
            response(&atoms, x).unwrap(),
            fraction(4 * numerator_twice, denominator_eightfold)
        );
        let derivative = response_derivative(&atoms, x).unwrap();
        assert_eq!(
            derivative,
            fraction(
                8 * (3 * denominator_eightfold - numerator_twice * denominator_derivative_fourfold),
                denominator_eightfold.pow(2),
            )
        );
        saw_negative_derivative |= derivative < ZERO;
        saw_positive_derivative |= derivative > ZERO;
    }
    assert!(saw_negative_derivative && saw_positive_derivative);
}

#[test]
fn near_pole_derivative_cancels_before_squaring_and_checks_capacity() {
    let denominator = 1_i128 << 100;
    let tiny = fraction(1, denominator);
    let scaled = SpectralAtom {
        pole: tiny,
        residue: tiny,
    };
    let unscaled = SpectralAtom {
        residue: ONE,
        ..scaled
    };
    assert_eq!(response(&[scaled], ZERO), Ok(ONE));
    assert_eq!(
        response_derivative(&[scaled], ZERO),
        Ok(integer(denominator))
    );
    assert_eq!(response_derivative(&[unscaled], ZERO), Err(OVERFLOW));
    let exact_zero_pole = atom(0, 0);
    assert_eq!(
        response_derivative(&[unscaled, exact_zero_pole], ZERO),
        Err(SpectralError::ShiftAtPole { index: 1 })
    );
}

#[test]
fn gap_budgets_retain_sign_and_require_a_strict_margin() {
    let mixed = [atom(2, 1), atom(3, -3)];
    let budget = signed_gap_budget(&mixed, ZERO, integer(2)).unwrap();
    assert_eq!(budget.gap, integer(2));
    assert_eq!(budget.scaled_response, integer(-1));
    assert_eq!(budget.positive_mass, ONE);
    assert!(budget.within_budget && budget.certifies_response_below_one);
    let equality = signed_gap_budget(&[atom(2, 2)], ZERO, integer(2)).unwrap();
    assert_eq!(equality.scaled_response, integer(2));
    assert_eq!(equality.positive_mass, equality.gap);
    assert!(equality.within_budget && !equality.certifies_response_below_one);
    assert_eq!(
        signed_gap_budget(&[atom(1, 0)], ZERO, integer(2)),
        Err(SpectralError::InvalidGap)
    );
    assert_eq!(
        signed_gap_budget(&[], ONE, ONE),
        Err(SpectralError::InvalidGap)
    );
    let empty = signed_gap_budget(&[], ZERO, ONE).unwrap();
    assert_eq!(empty.scaled_response, ZERO);
    assert!(empty.certifies_response_below_one);
}

#[test]
fn abel_matches_direct_dot_products_with_signed_kernels() {
    let grid = [-2_i128, -1, 0, 1, 2];
    for a in grid {
        for b in grid {
            for x in grid {
                for y in grid {
                    for z in grid {
                        let residues = [a, b].map(|n| fraction(n, 2));
                        let kernel = [x, y, z].map(|n| fraction(n, 3));
                        let out = prefix_abel(&residues, &kernel).unwrap();
                        let direct = fraction(a * x + b * y, 6);
                        let terminal = fraction((a + b) * z, 6);
                        assert_eq!(out.direct_sum, direct);
                        assert_eq!(out.reconstructed_sum, direct);
                        assert_eq!(out.terminal_term, terminal);
                        assert_eq!(out.final_prefix, fraction(a + b, 2));
                        assert_eq!(out.difference_sum, fraction(a * x + b * y - (a + b) * z, 6));
                        assert!(out.identity_holds);
                        assert_eq!(out.all_prefixes_nonnegative, a >= 0 && a + b >= 0);
                        assert_eq!(out.kernel_nonincreasing, x >= y && y >= z);
                        assert_eq!(out.terminal_nonnegative, z >= 0);
                        assert_eq!(
                            out.certifies_nonnegative,
                            a >= 0 && a + b >= 0 && x >= y && y >= z && z >= 0
                        );
                    }
                }
            }
        }
    }
}

#[test]
fn abel_requires_the_endpoint_and_checks_all_prefixes() {
    let negative_prefix =
        prefix_abel(&[integer(-1), integer(3)], &[integer(3), integer(2), ONE]).unwrap();
    assert_eq!(negative_prefix.direct_sum, integer(3));
    assert_eq!(negative_prefix.final_prefix, integer(2));
    assert!(!negative_prefix.all_prefixes_nonnegative && !negative_prefix.certifies_nonnegative);
    assert_eq!(
        prefix_abel(&[ONE], &[ONE]),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(prefix_abel(&[], &[]), Err(WideError::DimensionMismatch));
    let empty_negative_terminal = prefix_abel(&[], &[integer(-1)]).unwrap();
    assert_eq!(empty_negative_terminal.direct_sum, ZERO);
    assert!(
        empty_negative_terminal.identity_holds && !empty_negative_terminal.certifies_nonnegative
    );
    let explicit_endpoint = prefix_abel(&[ONE], &[integer(3), integer(2)]).unwrap();
    assert_eq!(explicit_endpoint.terminal_term, integer(2));
    assert_eq!(explicit_endpoint.difference_sum, ONE);
    assert_eq!(explicit_endpoint.reconstructed_sum, integer(3));
    let no_residue = prefix_abel(&[ZERO], &[integer(i128::MAX), integer(i128::MIN)]).unwrap();
    assert_eq!(no_residue.reconstructed_sum, ZERO);
    assert!(no_residue.kernel_nonincreasing);
    assert_eq!(
        prefix_abel(&[integer(i128::MAX)], &[integer(2), ONE]),
        Err(WideError::Overflow)
    );
}

#[test]
fn the_gap_certificate_only_applies_to_the_supplied_atoms() {
    let floor = integer(2);
    let subset = [atom(2, 1)];
    let local = signed_gap_budget(&subset, ZERO, floor).unwrap();
    assert!(local.certifies_response_below_one);
    assert_eq!(response(&subset, ZERO), Ok(fraction(1, 2)));
    let extended = [subset[0], atom(1, 2)];
    assert_eq!(response(&extended, ZERO), Ok(fraction(5, 2)));
    assert_eq!(
        signed_gap_budget(&extended, ZERO, floor),
        Err(SpectralError::InvalidGap)
    );
    // A missing pole can also respect the floor but exhaust the positive budget.
    let same_floor = [subset[0], atom(3, 3)];
    assert_eq!(response(&same_floor, ZERO), Ok(fraction(3, 2)));
    assert!(
        !signed_gap_budget(&same_floor, ZERO, floor)
            .unwrap()
            .certifies_response_below_one
    );
}
