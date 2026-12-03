use riemann_encabulator::{
    schur_jets::{
        check_schur_series, cubic_schur_response, schur_series_into, schur_series_workspace_size,
        SchurSeries, SchurSeriesError, SchurSeriesWorkspace,
    },
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

fn integer(value: i128) -> Q {
    Q::from_i128(value)
}

fn rationals(text: &str) -> Vec<Q> {
    text.split(',')
        .filter(|part| !part.is_empty())
        .map(|part| {
            let (n, d) = part.split_once('/').unwrap_or((part, "1"));
            Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
        })
        .collect()
}

fn matrix(order: usize, entries: &[Q]) -> Rational128Matrix<'_> {
    Rational128Matrix::new(order, order, entries).unwrap()
}

fn solve_scratch<'a>(
    factor: &'a mut [Q],
    permutation: &'a mut [usize],
    vector: &'a mut [Q],
) -> SchurSeriesWorkspace<'a> {
    SchurSeriesWorkspace {
        factor,
        permutation,
        vector,
    }
}

fn run_case(identity: &str) {
    let rows = include_str!("fixtures/p22c_schur_series.tsv");
    let row = rows
        .lines()
        .find(|row| row.split_once('\t').unwrap().0 == identity)
        .unwrap()
        .split('\t')
        .collect::<Vec<_>>();
    assert_eq!(row.len(), 8);
    let order: usize = row[1].parse().unwrap();
    let matrix_entries = rationals(row[2]);
    let couplings = rationals(row[3]);
    let scalars = rationals(row[4]);
    let matrices = (0..scalars.len())
        .map(|degree| {
            matrix(
                order,
                &matrix_entries[degree * order * order..(degree + 1) * order * order],
            )
        })
        .collect::<Vec<_>>();
    let series = SchurSeries {
        matrices: &matrices,
        couplings: &couplings,
        scalars: &scalars,
    };
    let mut response = vec![integer(40); couplings.len()];
    let mut values = vec![integer(40); scalars.len()];
    let size = schur_series_workspace_size(order).unwrap();
    let mut factor = vec![integer(41); size.factor + 1];
    let mut indices = vec![42; size.permutation + 1];
    let mut vector = vec![integer(43); size.vector + 1];
    schur_series_into(
        series,
        &mut response,
        &mut values,
        solve_scratch(&mut factor, &mut indices, &mut vector),
    )
    .unwrap();
    assert_eq!(response, rationals(row[5]));
    assert_eq!(values, rationals(row[6]));
    assert!(check_schur_series(series, &response, &values, &mut factor, &mut indices).unwrap());
    if row[7] != "-" {
        let twice_b2 = couplings[2 * order..3 * order]
            .iter()
            .map(|&x| x.checked_mul(integer(2)).unwrap())
            .collect::<Vec<_>>();
        let expected = rationals(row[7])[0];
        let actual = cubic_schur_response(
            matrices[0],
            matrices[1],
            &couplings[..order],
            &couplings[order..2 * order],
            &twice_b2,
            scalars[3].checked_mul(integer(6)).unwrap(),
            solve_scratch(&mut factor, &mut indices, &mut vector),
        )
        .unwrap();
        assert_eq!(actual, expected);
        assert_eq!(actual, values[3].checked_mul(integer(6)).unwrap());
    }
    assert_eq!(factor[size.factor], integer(41));
    assert_eq!(indices[size.permutation], 42);
    assert_eq!(vector[size.vector], integer(43));
    println!("RUST_REFERENCE_CASE {identity}: PASS");
}

#[test]
fn scalar_stationary_cubic() {
    run_case("REF-P22C-SERIES-SCALAR");
}

#[test]
fn pivoted_nonsymmetric_higher_jet() {
    run_case("REF-P22C-SERIES-PIVOT");
}

#[test]
fn ordinary_mixed_cubic() {
    run_case("REF-P22C-SERIES-MIXED-CUBIC");
}

#[test]
fn three_dimensional_series() {
    run_case("REF-P22C-SERIES-THREE");
}

#[test]
fn zero_order_constant_space() {
    run_case("REF-P22C-SERIES-ZERO-ORDER");
}

#[test]
fn reject_wrong_response_and_wrong_scalar_coefficient() {
    let h = [integer(2)];
    let b = [integer(1)];
    let a = [integer(3)];
    let matrices = [matrix(1, &h)];
    let series = SchurSeries {
        matrices: &matrices,
        couplings: &b,
        scalars: &a,
    };
    let mut factor = [Q::ZERO];
    let mut indices = [0];
    let half = Q::new(1, 2).unwrap();
    let expected = Q::new(5, 2).unwrap();
    assert!(check_schur_series(series, &[half], &[expected], &mut factor, &mut indices).unwrap());
    assert!(!check_schur_series(series, &[Q::ONE], &[Q::ONE], &mut factor, &mut indices).unwrap());
    assert!(!check_schur_series(series, &[half], &[Q::ONE], &mut factor, &mut indices).unwrap());
}

#[test]
fn reject_singular_and_nonsymmetric_constants() {
    let singular = [Q::ONE; 4];
    let nonsymmetric = [Q::ONE, Q::ONE, Q::ZERO, Q::ONE];
    for (entries, err) in [
        (singular, SchurSeriesError::SingularConstant),
        (nonsymmetric, SchurSeriesError::NonsymmetricConstant),
    ] {
        let matrices = [matrix(2, &entries)];
        let series = SchurSeries {
            matrices: &matrices,
            couplings: &[Q::ZERO; 2],
            scalars: &[Q::ZERO],
        };
        let mut factor = [Q::ZERO; 4];
        let mut indices = [0; 2];
        let mut vector = [Q::ZERO; 2];
        let mut responses = [Q::ONE; 2];
        let mut value = [Q::ONE];
        assert_eq!(
            schur_series_into(
                series,
                &mut responses,
                &mut value,
                solve_scratch(&mut factor, &mut indices, &mut vector)
            ),
            Err(err)
        );
        assert_eq!(responses, [Q::ONE; 2]);
        assert_eq!(value, [Q::ONE]);
        assert_eq!(
            check_schur_series(series, &[Q::ZERO; 2], &[Q::ZERO], &mut factor, &mut indices),
            Err(err)
        );
    }
}

#[test]
fn reject_nonzero_initial_coupling_in_cubic() {
    let h0 = [Q::ONE];
    let h1 = [Q::ZERO];
    let mut factor = [Q::ZERO];
    let mut indices = [0];
    let mut vector = [Q::ZERO];
    assert_eq!(
        cubic_schur_response(
            matrix(1, &h0),
            matrix(1, &h1),
            &[Q::ONE],
            &[Q::ZERO],
            &[Q::ZERO],
            Q::ZERO,
            solve_scratch(&mut factor, &mut indices, &mut vector)
        ),
        Err(SchurSeriesError::NonzeroInitialCoupling)
    );
}

#[test]
fn reject_missing_coefficients_shape_and_resources() {
    let mut response = [Q::ONE];
    let mut value = [Q::ONE];
    let mut factor = [integer(6)];
    let mut indices = [6];
    let mut vector = [integer(6)];
    for (matrices, couplings, err) in [
        (&[][..], &[][..], SchurSeriesError::MissingConstant),
        (
            &[matrix(1, &[Q::ONE])][..],
            &[][..],
            SchurSeriesError::DimensionMismatch,
        ),
    ] {
        let series = SchurSeries {
            matrices,
            couplings,
            scalars: &[Q::ZERO],
        };
        assert_eq!(
            schur_series_into(
                series,
                &mut response,
                &mut value,
                solve_scratch(&mut factor, &mut indices, &mut vector)
            ),
            Err(err)
        );
    }
    assert_eq!(factor, [integer(6)]);
    assert_eq!(indices, [6]);
    assert_eq!(vector, [integer(6)]);
    assert_eq!(response, [Q::ONE]);
    assert_eq!(value, [Q::ONE]);
    let matrices = [matrix(1, &[Q::ONE])];
    let series = SchurSeries {
        matrices: &matrices,
        couplings: &[Q::ONE],
        scalars: &[Q::ZERO],
    };
    assert_eq!(
        schur_series_into(
            series,
            &mut response,
            &mut value,
            solve_scratch(&mut [], &mut indices, &mut vector)
        ),
        Err(SchurSeriesError::DimensionMismatch)
    );
    assert_eq!(
        schur_series_workspace_size(usize::MAX),
        Err(SchurSeriesError::Arithmetic(WideError::Overflow))
    );
}

#[test]
fn arithmetic_failure_is_not_a_certificate_rejection() {
    let matrices = [matrix(1, &[Q::ONE])];
    let coupling = [integer(i128::MAX)];
    let series = SchurSeries {
        matrices: &matrices,
        couplings: &coupling,
        scalars: &[Q::ZERO],
    };
    let mut response = [Q::ZERO];
    let mut value = [Q::ZERO];
    let mut factor = [Q::ZERO];
    let mut indices = [0];
    let mut vector = [Q::ZERO];
    assert_eq!(
        schur_series_into(
            series,
            &mut response,
            &mut value,
            solve_scratch(&mut factor, &mut indices, &mut vector)
        ),
        Err(SchurSeriesError::Arithmetic(WideError::Overflow))
    );
    assert_eq!(
        check_schur_series(series, &coupling, &value, &mut factor, &mut indices),
        Err(SchurSeriesError::Arithmetic(WideError::Overflow))
    );
}
