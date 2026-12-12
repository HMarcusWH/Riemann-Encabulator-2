use riemann_encabulator::{
    canonical_response::{
        canonical_response_into, check_canonical_response, prepare_canonical_response,
        CanonicalWorkspace,
    },
    elimination::RankCertificate,
    schur_construct::{
        check_negative_witness, regular_witness_into, resonant_witness_into, schur_complement_into,
    },
    solve::{
        check_inconsistency_witness, prepare_linear_system, LinearSystem, SolveError, SolveOutcome,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn reference(id: &str) -> Vec<&'static str> {
    let line = include_str!("fixtures/p21a.tsv")
        .lines()
        .find(|line| line.split('|').next() == Some(id))
        .unwrap();
    line.split('|').skip(1).collect()
}

fn rational_field(values: &[Q]) -> String {
    values
        .iter()
        .map(ToString::to_string)
        .collect::<Vec<_>>()
        .join(",")
}

fn int(n: i128) -> Q {
    Q::from_i128(n)
}

fn or_zero() -> [Q; 2] {
    [Q::ZERO; 2]
}

type RankOneResponse = (SolveOutcome, [Q; 2], [Q; 1], [Q; 2]);

fn canonical(plan: &LinearSystem<'_>, rhs: &[Q; 2]) -> Result<RankOneResponse, SolveError> {
    let mut x = [Q::ZERO; 2];
    let mut coordinates = [Q::ZERO];
    let mut obstruction = [Q::ZERO; 2];
    let outcome = canonical_response_into(
        plan,
        rhs,
        &mut x,
        &mut coordinates,
        &mut obstruction,
        CanonicalWorkspace {
            rationals: &mut [Q::ZERO; 2],
            indices: &mut [0],
        },
    )?;
    Ok((outcome, x, coordinates, obstruction))
}

#[test]
fn canonical_rank_one_matches_independent_rank_one_formula() {
    for u in -4..=4 {
        for v in -4..=4 {
            if u == 0 && v == 0 {
                continue;
            }
            let entries = [int(u * u), int(u * v), int(u * v), int(v * v)];
            let a = Matrix::new(2, 2, &entries).unwrap();
            let pivots = [usize::from(u == 0)];
            let dependency = [if u == 0 {
                Q::ZERO
            } else {
                Q::new(v * u.signum(), u.abs()).unwrap()
            }];
            let rank = RankCertificate {
                row_indices: &pivots,
                column_indices: &pivots,
                coefficients: &dependency,
            };
            let mut work = [Q::ZERO];
            let mut index = [0];
            let plan = prepare_linear_system(a, rank, &mut work, &mut index).unwrap();
            let mut gram = [Q::ZERO];
            let mut pivots = [0];
            let prepared = prepare_canonical_response(&plan, &mut gram, &mut pivots).unwrap();
            for c in -3..=3 {
                let b = [int(c * u), int(c * v)];
                let mut x = [Q::ZERO; 2];
                let mut coordinates = [Q::ZERO];
                let mut obstruction = [int(99); 2];
                let outcome = prepared
                    .apply_into(
                        &b,
                        &mut x,
                        &mut coordinates,
                        &mut obstruction,
                        &mut [Q::ZERO],
                    )
                    .unwrap();
                let expected = canonical(&plan, &b).unwrap();
                assert_eq!(
                    (outcome, x, coordinates),
                    (expected.0, expected.1, expected.2)
                );
                assert_eq!(outcome, SolveOutcome::Consistent);
                let norm = u * u + v * v;
                assert_eq!(
                    x,
                    [Q::new(c * u, norm).unwrap(), Q::new(c * v, norm).unwrap()]
                );
                assert!(check_canonical_response(&plan, &b, &x, &coordinates).unwrap());
                assert_eq!(obstruction, [int(99); 2]);
            }
            let b = [int(-v), int(u)];
            let mut obstruction = [Q::ZERO; 2];
            assert_eq!(
                prepared.apply_into(
                    &b,
                    &mut [Q::ZERO; 2],
                    &mut [Q::ZERO],
                    &mut obstruction,
                    &mut [Q::ZERO],
                ),
                Ok(SolveOutcome::Inconsistent)
            );
            assert!(check_inconsistency_witness(a, &b, &obstruction).unwrap());
        }
    }
}

#[test]
fn exact_schur_scalar_and_resonant_energy_use_full_target() {
    let data = [int(2), Q::ZERO, Q::ZERO, Q::ZERO];
    let a = Matrix::new(2, 2, &data).unwrap();
    let rank = RankCertificate {
        row_indices: &[0],
        column_indices: &[0],
        coefficients: &[Q::ZERO],
    };
    let mut work = [Q::ZERO];
    let mut index = [0];
    let plan = prepare_linear_system(a, rank, &mut work, &mut index).unwrap();
    let b = [int(4), Q::ZERO];
    let (kind, x, weights, _) = canonical(&plan, &b).unwrap();
    assert_eq!(kind, SolveOutcome::Consistent);
    let expected = reference("REF-P21A-KERNEL-ROW-RANGE");
    assert_eq!(expected, [rational_field(&x)]);
    println!("RUST_REFERENCE_CASE REF-P21A-KERNEL-ROW-RANGE: PASS");
    assert!(!check_canonical_response(&plan, &b, &[int(2), int(7)], &weights).unwrap());
    let regular = [
        int(2),
        Q::ZERO,
        int(4),
        Q::ZERO,
        Q::ZERO,
        Q::ZERO,
        int(4),
        Q::ZERO,
        Q::ZERO,
    ];
    let mut w = [Q::ZERO; 3];
    let full = Matrix::new(3, 3, &regular).unwrap();
    let regular_energy = regular_witness_into(&plan, full, &b, &x, &weights, &mut w)
        .unwrap()
        .unwrap();
    assert_eq!(w, [int(-2), Q::ZERO, Q::ONE]);
    assert!(check_negative_witness(full, &w).unwrap());

    let b = [int(4), Q::ONE];
    let (kind, x, weights, z) = canonical(&plan, &b).unwrap();
    assert_eq!(kind, SolveOutcome::Inconsistent);
    assert!(matches!(
        regular_witness_into(&plan, full, &b, &x, &weights, &mut w),
        Err(SolveError::Arithmetic(WideError::InvalidDomain))
    ));
    let resonant = [
        int(2),
        Q::ZERO,
        int(4),
        Q::ZERO,
        Q::ZERO,
        Q::ONE,
        int(4),
        Q::ONE,
        Q::ZERO,
    ];
    let full = Matrix::new(3, 3, &resonant).unwrap();
    let resonant_energy = resonant_witness_into(&plan, full, &b, &z, &mut w).unwrap();
    let expected = reference("REF-P21A-WITNESS-ENERGIES");
    assert_eq!(
        expected,
        [regular_energy.to_string(), resonant_energy.to_string()]
    );
    println!("RUST_REFERENCE_CASE REF-P21A-WITNESS-ENERGIES: PASS");
    assert_eq!(w, [Q::ZERO, int(-1), int(2)]);
}

#[test]
fn exact_block_complement_uses_verified_responses() {
    let a = Matrix::new(1, 1, &[Q::ONE]).unwrap();
    let rank = RankCertificate {
        row_indices: &[0],
        column_indices: &[0],
        coefficients: &[],
    };
    let mut work = [Q::ZERO];
    let mut index = [0];
    let plan = prepare_linear_system(a, rank, &mut work, &mut index).unwrap();
    let b = [int(2), int(3)];
    let target = [
        Q::ONE,
        b[0],
        b[1],
        b[0],
        int(5),
        int(7),
        b[1],
        int(7),
        int(8),
    ];
    let full = Matrix::new(3, 3, &target).unwrap();
    let mut s = [Q::ZERO; 4];
    schur_complement_into(&plan, full, &b, &b, &b, &mut s).unwrap();
    let expected = reference("REF-P21A-BLOCK-COMPLEMENT");
    assert_eq!(expected, [rational_field(&s)]);
    println!("RUST_REFERENCE_CASE REF-P21A-BLOCK-COMPLEMENT: PASS");
    assert!(schur_complement_into(&plan, full, &b, &or_zero(), &b, &mut s).is_err());
}
