use riemann_encabulator::charpoly::{
    characteristic_polynomial_into, characteristic_workspace_size, check_characteristic_bezout,
    check_characteristic_polynomial, check_regular_shift, select_regular_shift,
    CharacteristicWorkspace, RegularShift, ShiftError, ShiftedForm, VerifiedCharacteristic,
};
use riemann_encabulator::elimination::{determinant_with_workspace, RankWorkspace};
use riemann_encabulator::inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock};
use riemann_encabulator::pencil::{check_generalized_pair, GeneralizedPair};
use riemann_encabulator::sylvester::{
    check_sylvester_kernel_witness, sylvester_matrix_into, KernelVerdict,
};
use riemann_encabulator::wide::{Rational128, Rational128Matrix};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn shift_matrix(n: usize, h: &[Rational128]) -> ShiftedForm<'_> {
    ShiftedForm::Identity(Rational128Matrix::new(n, n, h).unwrap())
}

fn characteristic<'a>(
    input: ShiftedForm<'_>,
    points: &[Rational128],
    output: &'a mut [Rational128],
) -> VerifiedCharacteristic<'a> {
    let size = characteristic_workspace_size(points.len() - 1).unwrap();
    let mut matrix = vec![Rational128::ZERO; size.matrix];
    let mut integers = vec![0; size.integers];
    let mut indices = vec![0; size.indices];
    let mut interpolation = vec![Rational128::ZERO; size.interpolation];
    characteristic_polynomial_into(
        input,
        points,
        output,
        CharacteristicWorkspace {
            matrix: &mut matrix,
            integers: &mut integers,
            indices: &mut indices,
            interpolation: &mut interpolation,
        },
    )
    .unwrap()
}

fn generalized<'a>(n: usize, h: &'a [Rational128], g: &'a [Rational128]) -> GeneralizedPair<'a> {
    let size = congruence_workspace_size(n).unwrap();
    check_generalized_pair(
        Rational128Matrix::new(n, n, h).unwrap(),
        Rational128Matrix::new(n, n, g).unwrap(),
        CongruenceOutput {
            permutation: &mut vec![0; size.permutation],
            lower: &mut vec![Rational128::ZERO; size.lower],
            pivots: &mut vec![PivotBlock::Zero; size.pivots],
        },
        RankWorkspace {
            integers: &mut vec![0; size.scratch.integers],
            indices: &mut vec![0; size.scratch.indices],
            rationals: &mut vec![Rational128::ZERO; size.scratch.rationals],
        },
    )
    .unwrap()
}

#[test]
fn precise_sampling_handles_repeated_roots_and_identity_not_all_ones() {
    let h = [1, 0, 0, 0, 1, 0, 0, 0, 2].map(integer);
    let input = shift_matrix(3, &h);
    let points = [1, 2, 0, 3].map(integer);
    let mut matrix = [Rational128::ZERO; 9];
    let mut integer_scratch = [0; 9];
    let mut rows = [0; 3];
    let regular =
        select_regular_shift(input, &points, &mut matrix, &mut integer_scratch, &mut rows).unwrap();
    assert_eq!(
        regular,
        RegularShift {
            index: 2,
            point: integer(0)
        }
    );
    let mut coefficients = [Rational128::ZERO; 4];
    assert_eq!(
        characteristic(input, &points, &mut coefficients).coefficients(),
        &[2, -5, 4, -1].map(integer)
    );

    let h = [0, 1, 1, 0].map(integer);
    let input = shift_matrix(2, &h);
    assert_eq!(
        check_regular_shift(input, integer(1), &mut matrix, &mut rows),
        Ok(false)
    );
    let all_ones_shift = [-1, 0, 0, -1].map(integer);
    let matrix = Rational128Matrix::new(2, 2, &all_ones_shift).unwrap();
    assert_eq!(
        determinant_with_workspace(matrix, &mut [0; 6]),
        Ok(integer(1))
    );
}

#[test]
fn regularity_does_not_need_representable_determinant() {
    let small = Rational128::new(1, i128::MAX).unwrap();
    let h = [small, integer(0), integer(0), small];
    let input = shift_matrix(2, &h);
    assert_eq!(
        select_regular_shift(
            input,
            &[0, 1, 2].map(integer),
            &mut [integer(0); 4],
            &mut [0; 4],
            &mut [0; 2]
        ),
        Ok(RegularShift {
            index: 0,
            point: integer(0)
        })
    );
}

#[test]
fn verified_polynomial_rejects_stale_interior_leading_and_sample_data() {
    let h = [0, 1, 1, 1].map(integer);
    let input = shift_matrix(2, &h);
    let points = [-1, 0, 3].map(integer);
    let mut output = [Rational128::ZERO; 3];
    let verified = characteristic(input, &points, &mut output);
    assert_eq!(verified.coefficients(), &[-1, -1, 1].map(integer));
    let mut matrix = [Rational128::ZERO; 4];
    let mut rows = [0; 2];
    assert_eq!(
        check_characteristic_polynomial(
            input,
            &points,
            &[-1, 0, 1].map(integer),
            &mut matrix,
            &mut rows
        ),
        Ok(None)
    );
    assert_eq!(
        check_characteristic_polynomial(
            input,
            &points,
            &[-1, -1, 0].map(integer),
            &mut matrix,
            &mut rows
        ),
        Ok(None)
    );
    assert_eq!(
        check_characteristic_polynomial(
            input,
            &[-1, -1, 3].map(integer),
            &output,
            &mut matrix,
            &mut rows
        ),
        Err(ShiftError::DuplicateShift)
    );
    assert_eq!(
        check_characteristic_polynomial(input, &points[..2], &output, &mut matrix, &mut rows),
        Err(ShiftError::ShiftCount)
    );
    let h_stale = [0, 1, 1, 0].map(integer);
    assert_eq!(
        check_characteristic_polynomial(
            shift_matrix(2, &h_stale),
            &points,
            &output,
            &mut matrix,
            &mut rows
        ),
        Ok(None)
    );
}

#[test]
fn preserves_actual_metric_polynomial_and_verified_bezout() {
    let h = [0, 1, 1, 1].map(integer);
    let g = [2, 0, 0, 3].map(integer);
    let input = ShiftedForm::PhysicalMetric(generalized(2, &h, &g));
    let mut output = [Rational128::ZERO; 3];
    assert_eq!(
        characteristic(input, &[-2, 0, 3].map(integer), &mut output).coefficients(),
        &[-1, -2, 6].map(integer)
    );

    let h = [integer(2)];
    let ge = [integer(1)];
    let go = [integer(2)];
    let domain = generalized(1, &h, &ge);
    let codomain = generalized(1, &h, &go);
    let mut dense = [integer(0)];
    let sylvester = sylvester_matrix_into(domain, codomain, 1, &mut dense).unwrap();
    assert_eq!(
        determinant_with_workspace(sylvester, &mut [0; 2]),
        Ok(integer(-2))
    );
    let pe = ShiftedForm::PhysicalMetric(domain);
    let po = ShiftedForm::PhysicalMetric(codomain);
    let mut left = [integer(0); 2];
    let mut right = [integer(0); 2];
    let points = [0, 2].map(integer);
    let pe = characteristic(pe, &points, &mut left);
    let po = characteristic(po, &points, &mut right);
    assert_eq!(
        check_characteristic_bezout(pe, po, &[integer(2)], &[integer(-1)], integer(2)),
        Ok(true)
    );
    assert_eq!(
        check_characteristic_bezout(pe, po, &[integer(2)], &[integer(-1)], integer(1)),
        Ok(false)
    );

    let shared = [0, 1, 1, 1].map(integer);
    let metric = [1, 0, 0, 1].map(integer);
    let pair = generalized(2, &shared, &metric);
    let witness = Rational128Matrix::new(2, 2, &metric).unwrap();
    assert_eq!(
        check_sylvester_kernel_witness(pair, pair, witness),
        Ok(KernelVerdict::Verified)
    );
    let mut output = [integer(0); 3];
    let irrational = characteristic(
        ShiftedForm::PhysicalMetric(pair),
        &[-1, 0, 1].map(integer),
        &mut output,
    );
    assert_eq!(
        check_characteristic_bezout(
            irrational,
            irrational,
            &[integer(1)],
            &[integer(-1)],
            integer(1)
        ),
        Ok(false)
    );
}

#[test]
fn independent_three_by_three_principal_minor_expansion() {
    let points = [-2, -1, 0, 3].map(integer);
    let mut seed = 0x7d13e971_u64;
    for _ in 0..128 {
        let values = std::array::from_fn(|_| {
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
            i128::from((seed >> 32) % 7) - 3
        });
        let [a, b, c, d, e, f, g, h, i] = values;
        let trace = a + e + i;
        let minors = a * e - b * d + a * i - c * g + e * i - f * h;
        let determinant = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g);
        let exact = [determinant, -minors, trace, -1].map(integer);
        let entries = values.map(integer);
        let mut output = [integer(0); 4];
        assert_eq!(
            characteristic(shift_matrix(3, &entries), &points, &mut output).coefficients(),
            &exact
        );
    }
}

#[test]
fn empty_polynomial_and_preflight() {
    let empty = shift_matrix(0, &[]);
    let mut out = [integer(0)];
    assert_eq!(
        characteristic(empty, &[integer(8)], &mut out).coefficients(),
        &[integer(1)]
    );
    assert_eq!(
        select_regular_shift(empty, &[integer(8)], &mut [], &mut [], &mut []),
        Ok(RegularShift {
            index: 0,
            point: integer(8)
        })
    );
    assert_eq!(
        characteristic_workspace_size(usize::MAX),
        Err(ShiftError::SizeOverflow)
    );
    let h = [integer(1)];
    let mut output = [integer(99); 2];
    let mut matrix = [integer(99)];
    assert_eq!(
        characteristic_polynomial_into(
            shift_matrix(1, &h),
            &[0, 1].map(integer),
            &mut output,
            CharacteristicWorkspace {
                matrix: &mut matrix,
                integers: &mut [0; 2],
                indices: &mut [0; 2],
                interpolation: &mut [integer(0); 5],
            }
        ),
        Err(ShiftError::InsufficientWorkspace)
    );
    assert_eq!(output, [integer(99); 2]);
    assert_eq!(matrix, [integer(99)]);
}
