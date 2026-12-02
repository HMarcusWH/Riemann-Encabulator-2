use riemann_encabulator::{
    moment_jets::{
        check_riesz_step, check_seam_jets, polynomial_moment_contraction,
        scaled_ordinary_moment_jet, RieszChannels, RieszContext, RieszEndpoint, RieszLedger,
    },
    wide::{Rational128, WideError},
};

type Q = Rational128;

fn integer(value: i128) -> Q {
    Q::from_i128(value)
}

fn rational(text: &str) -> Q {
    let (n, d) = text.split_once('/').unwrap_or((text, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn rationals(text: &str) -> Vec<Q> {
    text.split(',').map(rational).collect()
}

fn fixture(identity: &str) -> Vec<&'static str> {
    include_str!("fixtures/x03_moment_jets.tsv")
        .lines()
        .find(|row| row.split_once('\t').unwrap().0 == identity)
        .unwrap()
        .split('\t')
        .collect()
}

fn check_moment_jet(identity: &str) {
    let row = fixture(identity);
    let r: usize = row[1].parse().unwrap();
    let weights = rationals(row[2]);
    let mut scratch = vec![integer(11); r + 2];
    let jet = scaled_ordinary_moment_jet(&weights, r, &mut scratch).unwrap();
    assert_eq!(jet.order(), row[3].parse().unwrap());
    assert_eq!(jet.ordinary(), rational(row[4]));
    assert_eq!(jet.taylor().unwrap(), rational(row[5]));
    assert_eq!(scratch[r + 1], integer(11));
    println!("RUST_REFERENCE_CASE {identity}: PASS");
}

#[test]
fn ninth_derivative_factorial() {
    check_moment_jet("REF-X03-MOMENT-NINE");
}

#[test]
fn odd_moment_sign() {
    check_moment_jet("REF-X03-MOMENT-ODD");
}

#[test]
fn permitted_zero_selected_moment() {
    check_moment_jet("REF-X03-MOMENT-ZERO");
}

#[test]
fn signed_minimum_is_representable() {
    check_moment_jet("REF-X03-MOMENT-SIGNED-MIN");
}

#[test]
fn independent_polynomial_contraction() {
    let id = "REF-X03-CONTRACTION";
    let row = fixture(id);
    let weights = rationals(row[1]);
    let polynomial = rationals(row[2]);
    let mut scratch = [Q::ZERO; 4];
    assert_eq!(
        polynomial_moment_contraction(&weights, &polynomial, &mut scratch),
        Ok(rational(row[3]))
    );
    assert_eq!(
        polynomial_moment_contraction(&weights, &[], &mut []),
        Ok(Q::ZERO)
    );
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

fn context() -> RieszContext<'static> {
    RieszContext {
        aperture: Q::ONE,
        cutoff: 1,
        coordinates: &[Q::ZERO, Q::ONE, Q::ZERO],
        source: b"signed-forward-ledger",
        channels: RieszChannels {
            archimedean_diagonal: Q::ONE,
            archimedean_off_diagonal: Q::ZERO,
            scalar_correction: Q::ONE,
        },
    }
}

fn boundary_rows() -> (RieszLedger<'static>, RieszLedger<'static>, RieszEndpoint) {
    let row = fixture("REF-X03-RIESZ-SIGNED");
    let order: usize = row[1].parse().unwrap();
    let corrections = rationals(row[2]);
    let endpoint = rationals(row[3]);
    let mut shared = context();
    shared.channels = RieszChannels {
        archimedean_diagonal: corrections[0],
        archimedean_off_diagonal: corrections[1],
        scalar_correction: corrections[2],
    };
    (
        RieszLedger {
            context: shared,
            order,
            pole_prime: rational(row[4]),
            total: rational(row[5]),
        },
        RieszLedger {
            context: shared,
            order: order + 1,
            pole_prime: rational(row[6]),
            total: rational(row[7]),
        },
        RieszEndpoint {
            derivative_order: order + 1,
            factor: endpoint[0],
            jet: endpoint[1],
        },
    )
}

#[test]
fn signed_boundary_with_all_three_channels() {
    let (previous, next, endpoint) = boundary_rows();
    assert_eq!(check_riesz_step(previous, next, endpoint), Ok(true));
    println!("RUST_REFERENCE_CASE REF-X03-RIESZ-SIGNED: PASS");
}

#[test]
fn supplied_seam_range() {
    let id = "REF-X03-SEAM-RANGE";
    let row = fixture(id);
    assert_eq!(
        check_seam_jets(&rationals(row[1]), &rationals(row[2]), &rationals(row[3])),
        Ok(true)
    );
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn reject_omitted_moment_and_invalid_window() {
    let mut scratch = [Q::ZERO; 3];
    let weights = [integer(-1), Q::ZERO, Q::ONE];
    assert_eq!(
        scaled_ordinary_moment_jet(&weights, 2, &mut scratch),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        scaled_ordinary_moment_jet(&weights, 1, &mut scratch[..1]),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        scaled_ordinary_moment_jet(&weights[..2], 1, &mut scratch),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        scaled_ordinary_moment_jet(&weights, usize::MAX, &mut scratch),
        Err(WideError::Overflow)
    );
    assert_eq!(
        scaled_ordinary_moment_jet(&[integer(i128::MAX)], 0, &mut scratch),
        Err(WideError::Overflow)
    );
}

#[test]
fn reject_dropped_endpoint_wrong_jet_order_and_unshared_channels() {
    let (previous, next, endpoint) = boundary_rows();
    assert_eq!(
        check_riesz_step(
            previous,
            next,
            RieszEndpoint {
                factor: Q::ZERO,
                ..endpoint
            }
        ),
        Ok(false)
    );
    assert_eq!(
        check_riesz_step(
            previous,
            next,
            RieszEndpoint {
                derivative_order: endpoint.derivative_order + 1,
                ..endpoint
            }
        ),
        Ok(false)
    );
    let replaced = RieszChannels {
        archimedean_diagonal: Q::ZERO,
        archimedean_off_diagonal: integer(-1),
        scalar_correction: integer(2),
    };
    let unshared = RieszLedger {
        context: RieszContext {
            channels: replaced,
            ..next.context
        },
        ..next
    };
    assert_eq!(check_riesz_step(previous, unshared, endpoint), Ok(false));
    for changed in [
        RieszContext {
            source: b"other-source",
            ..next.context
        },
        RieszContext {
            aperture: integer(2),
            ..next.context
        },
        RieszContext {
            coordinates: &[Q::ONE, Q::ZERO, Q::ZERO],
            ..next.context
        },
    ] {
        assert_eq!(
            check_riesz_step(
                previous,
                RieszLedger {
                    context: changed,
                    ..next
                },
                endpoint
            ),
            Ok(false)
        );
    }
    assert_eq!(
        check_riesz_step(
            previous,
            RieszLedger {
                total: Q::ZERO,
                ..next
            },
            endpoint
        ),
        Ok(false)
    );
    let malformed = RieszLedger {
        context: RieszContext {
            cutoff: 2,
            ..next.context
        },
        ..next
    };
    assert_eq!(
        check_riesz_step(previous, malformed, endpoint),
        Err(WideError::DimensionMismatch)
    );
}

#[test]
fn check_both_seam_arrays_and_entering_update() {
    let jets = [Q::ONE, integer(-2), Q::ZERO];
    assert_eq!(
        check_seam_jets(&jets, &[Q::ONE, integer(-2), Q::ONE], &[Q::ZERO; 3]),
        Ok(false)
    );
    assert_eq!(
        check_seam_jets(&jets, &jets, &[Q::ZERO, Q::ZERO, Q::ONE]),
        Ok(false)
    );
    assert_eq!(
        check_seam_jets(&jets, &jets[..2], &[Q::ZERO; 3]),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        check_seam_jets(&[], &[], &[]),
        Err(WideError::DimensionMismatch)
    );
}
