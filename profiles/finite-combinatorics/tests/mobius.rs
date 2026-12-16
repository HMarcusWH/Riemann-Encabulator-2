use riemann_encabulator::mobius::mobius_sieve_into;
use riemann_encabulator_finite_combinatorics::{mobius::SignedPrefixPlan, WideError};

#[test]
fn strict_cells_match_independent_direct_sums() {
    for h in [4, 8, 16, 128] {
        for (p, q) in [
            (9, 8),
            (5, 4),
            (10, 8),
            (17, 16),
            (33, 32),
            (6, 5),
            (u32::MAX, u32::MAX - 1),
        ] {
            let plan = SignedPrefixPlan::new(h, p, q).unwrap();
            let end = plan.sieve_len();
            let mut reference = vec![0; end];
            mobius_sieve_into(&mut reference);
            let mut sieve = vec![123; end];
            let mut cells = vec![-123; h];
            plan.fill(&mut sieve, &mut cells).unwrap();
            assert_eq!(sieve, reference);
            for (k, &actual) in cells.iter().enumerate() {
                let v: i64 = reference
                    .iter()
                    .enumerate()
                    .skip(k * k)
                    .take_while(|(i, _)| {
                        (*i as u64 + 1) * u64::from(q) < u64::from(p) * (k * k) as u64
                    })
                    .map(|(_, x)| i64::from(*x))
                    .sum();
                assert_eq!(v, actual);
            }
            assert_eq!(plan.payload_bytes(), (end + 8 * h) as u64);
            assert_eq!(
                plan.work_bound(),
                ((4 + 2 * end.ilog2() as usize) * end + 2 * h) as u64
            );
        }
    }
}

#[test]
fn shape_refusal_precedes_writes() {
    for h in [0, 2, 7, 8192, usize::MAX] {
        assert_eq!(
            SignedPrefixPlan::new(h, 9, 8),
            Err(WideError::InvalidDomain)
        );
    }
    for (p, q) in [(0, 0), (1, 0), (1, 1), (3, 2), (4, 5)] {
        assert_eq!(
            SignedPrefixPlan::new(8, p, q),
            Err(WideError::InvalidDomain)
        );
    }
    let plan = SignedPrefixPlan::new(8, 9, 8).unwrap();
    let mut sieve = [7; 55];
    let mut cells = [5; 8];
    assert_eq!(
        plan.fill(&mut sieve[..54], &mut cells),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        plan.fill(&mut sieve, &mut cells[..7]),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(sieve, [7; 55]);
    assert_eq!(cells, [5; 8]);
}
