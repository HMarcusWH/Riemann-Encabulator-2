use riemann_encabulator::{
    elimination::{
        check_rank_certificate, rank_with_certificate, rank_workspace_size, EliminationError,
        RankCertificate, RankVerdict, RankWorkspace, Stage,
    },
    solve::{
        check_inconsistency_witness, check_kernel_basis, check_solution, nullspace_basis_into,
        prepare_linear_system, solve_into, SolveError, SolveOutcome,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn q(value: &str) -> Q {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn values(field: &str) -> Vec<Q> {
    if field == "-" {
        return Vec::new();
    }
    field.split(',').map(q).collect()
}

#[test]
fn p20b_exact_systems() {
    for line in include_str!("data/p20b.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [key, m, n, entries, rhs, rank, consistent] = fields.as_slice() else {
            panic!("bad system fixture");
        };
        let (m, n): (usize, usize) = (m.parse().unwrap(), n.parse().unwrap());
        let rank: usize = rank.parse().unwrap();
        let data = values(entries);
        let b = values(rhs);
        let a = Matrix::new(m, n, &data).unwrap();
        let size = rank_workspace_size(m, n).unwrap();
        let certificate = &mut vec![Q::ZERO; size.rationals];
        let index = &mut vec![0; size.indices];
        let integers = &mut vec![0; size.integers];
        let profile = rank_with_certificate(
            a,
            RankWorkspace {
                integers,
                indices: index,
                rationals: certificate,
            },
        )
        .unwrap();
        assert_eq!(profile.rank(), rank, "{key}");
        let mut lu = vec![Q::ZERO; rank * rank];
        let mut permutation = vec![0; rank];
        let plan = prepare_linear_system(a, profile, &mut lu, &mut permutation).unwrap();
        assert_eq!(plan.rank(), rank, "{key}");
        let mut x = vec![Q::ONE; n];
        let mut y = vec![Q::ONE; m];
        let mut scratch = vec![Q::ZERO; rank];
        let verdict = solve_into(&plan, &b, &mut x, &mut y, &mut scratch).unwrap();
        if *consistent == "1" {
            assert_eq!(verdict, SolveOutcome::Consistent, "{key}");
            assert!(check_solution(a, &b, &x).unwrap(), "{key}");
            assert!(y.iter().all(|&entry| entry == Q::ONE), "{key}");
        } else {
            assert_eq!(verdict, SolveOutcome::Inconsistent, "{key}");
            assert!(check_inconsistency_witness(a, &b, &y).unwrap(), "{key}");
            assert!(x.iter().all(|&entry| entry == Q::ONE), "{key}");
        }
        let nullity = n - rank;
        let mut basis = vec![Q::ZERO; n * nullity];
        nullspace_basis_into(&plan, &mut basis).unwrap();
        let basis = Matrix::new(n, nullity, &basis).unwrap();
        assert!(
            check_kernel_basis(
                &plan,
                basis,
                &mut vec![Q::ZERO; nullity * nullity],
                &mut vec![0; nullity],
            )
            .unwrap(),
            "{key}"
        );
        println!("RUST_REFERENCE_CASE {key}: PASS");
    }
}

#[test]
fn p20b_reuses_pivoted_minor_of_rectangular_transpose() {
    // Pivot two swaps rows with different stored multipliers in column one.
    let data = values("1,2,0,1,2,1,0,1,1,2,4,1");
    let a = Matrix::new(4, 3, &data).unwrap().transpose();
    let rank = RankCertificate {
        row_indices: &[0, 1, 2],
        column_indices: &[0, 1, 2],
        coefficients: &[Q::ONE, Q::ONE, Q::ZERO],
    };
    let mut lu = [Q::ZERO; 9];
    let mut order = [0; 3];
    assert_eq!(
        check_rank_certificate(a, rank, &mut lu),
        Ok(RankVerdict::Verified)
    );
    let plan = prepare_linear_system(a, rank, &mut lu, &mut order).unwrap();
    for rhs in [values("3,5,1"), values("-2,4,6")] {
        let mut x = [Q::ZERO; 4];
        assert_eq!(
            solve_into(&plan, &rhs, &mut x, &mut [Q::ZERO; 3], &mut [Q::ZERO; 3]),
            Ok(SolveOutcome::Consistent)
        );
        assert_eq!(check_solution(a, &rhs, &x), Ok(true));
    }
    assert_eq!(order, [0, 2, 1]);
}

#[test]
fn p20b_minor_verification_preserves_rejection_and_failure_stage() {
    let rank = RankCertificate {
        row_indices: &[0, 1],
        column_indices: &[0, 1],
        coefficients: &[],
    };
    let large = [Q::ONE, Q::from_i128(i128::MAX), Q::from_i128(2), Q::ZERO];
    let a = Matrix::new(2, 2, &large).unwrap();
    let mut lu = [Q::ZERO; 4];
    let mut order = [0; 2];
    let capacity = EliminationError::Capacity(Stage::MinorVerification);
    assert_eq!(check_rank_certificate(a, rank, &mut lu), Err(capacity));
    assert_eq!(
        prepare_linear_system(a, rank, &mut lu, &mut order).err(),
        Some(SolveError::Elimination(capacity))
    );
    assert_eq!(
        prepare_linear_system(a, rank, &mut lu[..3], &mut order).err(),
        Some(SolveError::DimensionMismatch)
    );
    assert_eq!(
        prepare_linear_system(a, rank, &mut lu, &mut order[..1]).err(),
        Some(SolveError::DimensionMismatch)
    );
    let invalid = RankCertificate {
        row_indices: &[0, 0],
        ..rank
    };
    let singular = Matrix::new(2, 2, &[Q::ONE; 4]).unwrap();
    for (matrix, claim) in [(a, invalid), (singular, rank)] {
        assert_eq!(
            prepare_linear_system(matrix, claim, &mut lu, &mut order).err(),
            Some(SolveError::RankCertificateRejected)
        );
    }
    let span = RankCertificate {
        column_indices: &[0],
        row_indices: &[0],
        coefficients: &[Q::from_i128(2)],
    };
    let data = [Q::from_i128(i128::MAX), Q::ZERO];
    assert_eq!(
        prepare_linear_system(Matrix::new(1, 2, &data).unwrap(), span, &mut lu, &mut order).err(),
        Some(SolveError::Elimination(EliminationError::Capacity(
            Stage::SpanVerification
        )))
    );
}

#[test]
fn p20b_reject_incomplete_dependent_and_wrong_dimension() {
    let data = [Q::ONE, Q::ZERO, Q::ZERO];
    let a = Matrix::new(1, 3, &data).unwrap();
    let mut lu = [Q::ZERO];
    let mut permutation = [0];
    let rank = RankCertificate {
        row_indices: &[0],
        column_indices: &[0],
        coefficients: &[Q::ZERO, Q::ZERO],
    };
    let plan = prepare_linear_system(a, rank, &mut lu, &mut permutation).unwrap();
    let mut scratch = [Q::ZERO; 4];
    let mut indices = [0; 2];
    let incomplete = Matrix::new(3, 1, &[Q::ZERO, Q::ONE, Q::ZERO]).unwrap();
    let dependent =
        Matrix::new(3, 2, &[Q::ZERO, Q::ZERO, Q::ONE, Q::ONE, Q::ZERO, Q::ZERO]).unwrap();
    let not_in_kernel =
        Matrix::new(3, 2, &[Q::ONE, Q::ZERO, Q::ONE, Q::ZERO, Q::ZERO, Q::ONE]).unwrap();
    let valid_other_basis =
        Matrix::new(3, 2, &[Q::ZERO, Q::ZERO, Q::ONE, Q::ONE, Q::ONE, Q::ZERO]).unwrap();
    for invalid in [incomplete, dependent, not_in_kernel] {
        assert_eq!(
            check_kernel_basis(&plan, invalid, &mut scratch, &mut indices),
            Ok(false)
        );
    }
    assert_eq!(
        check_kernel_basis(&plan, valid_other_basis, &mut scratch, &mut indices),
        Ok(true)
    );
    assert_eq!(
        check_inconsistency_witness(a, &[Q::ONE], &[Q::ONE]),
        Ok(false)
    );
    assert_eq!(
        check_solution(a, &[Q::ONE], &[Q::ONE, Q::ONE, Q::ONE]),
        Ok(true)
    );
}

#[test]
fn p20b_reject_forged_rank_and_workspace_without_verdict() {
    let a = Matrix::new(1, 2, &[Q::ONE, Q::ONE]).unwrap();
    let mut lu = [Q::ZERO];
    let mut permutation = [0];
    let forged = RankCertificate {
        row_indices: &[0],
        column_indices: &[0],
        coefficients: &[Q::ZERO],
    };
    assert!(matches!(
        prepare_linear_system(a, forged, &mut lu, &mut permutation),
        Err(SolveError::RankCertificateRejected)
    ));
    let actual = RankCertificate {
        coefficients: &[Q::ONE],
        ..forged
    };
    let plan = prepare_linear_system(a, actual, &mut lu, &mut permutation).unwrap();
    let mut x = [Q::ONE; 2];
    let mut y = [Q::ONE];
    assert_eq!(
        solve_into(&plan, &[Q::ONE], &mut x, &mut y, &mut []),
        Err(SolveError::DimensionMismatch)
    );
    assert_eq!(x, [Q::ONE; 2]);
    assert_eq!(y, [Q::ONE]);
}
