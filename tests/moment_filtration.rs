use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::moment_filtration::{
    centered_zero_extend, check_centered_energy_embedding, check_centered_principal_block,
    check_cubic_chart, cubic_chart_into, cubic_shell_corrections_into, filtration_workspace_size,
    moment_filtration_into, CubicShellOutput, FiltrationError, FiltrationWorkspace, MomentRows,
};
use riemann_encabulator::moment_space::Parity;
use riemann_encabulator::moments::{boundary_flat_project_into, centered_moment};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError};

fn integer(n: i128) -> Q {
    Q::from_i128(n)
}
fn fraction(n: i128, d: i128) -> Q {
    Q::new(n, d).unwrap()
}

fn rational(field: &str) -> Q {
    let (n, d) = field.split_once('/').unwrap_or((field, "1"));
    fraction(n.parse().unwrap(), d.parse().unwrap())
}

fn vector(field: &str) -> Vec<Q> {
    if field == "-" {
        return Vec::new();
    }
    field.split(',').map(rational).collect()
}

struct Scratch {
    constraints: Vec<Q>,
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Q>,
}

impl Scratch {
    fn new(k: usize, parity: Option<Parity>, rows: MomentRows<'_>) -> (Self, usize) {
        let size = filtration_workspace_size(k, parity, rows).unwrap();
        (
            Self {
                constraints: vec![Q::ZERO; size.constraints],
                integers: vec![0; size.rank.integers],
                indices: vec![0; size.rank.indices],
                rationals: vec![Q::ZERO; size.rank.rationals],
            },
            size.basis_capacity,
        )
    }
    fn borrow(&mut self) -> FiltrationWorkspace<'_> {
        FiltrationWorkspace {
            constraints: &mut self.constraints,
            rank: RankWorkspace {
                integers: &mut self.integers,
                indices: &mut self.indices,
                rationals: &mut self.rationals,
            },
        }
    }
}

#[test]
fn exact_moment_kernels_match_the_unbounded_reference() {
    let fixture = include_str!("fixtures/x02_moments.tsv");
    for (id, line) in fixture
        .lines()
        .enumerate()
        .filter(|(_, line)| line.starts_with("basis\t"))
    {
        let fields: Vec<_> = line.split('\t').collect();
        let cutoff: usize = fields[1].parse().unwrap();
        let parity = match fields[2] {
            "full" => None,
            "even" => Some(Parity::Even),
            "odd" => Some(Parity::Odd),
            other => panic!("unknown parity {other}"),
        };
        let (mode, descriptor) = fields[3].split_at(1);
        let orders: Vec<_> = descriptor
            .split(',')
            .map(|value| value.parse::<usize>().unwrap())
            .collect();
        let rows = if mode == "c" {
            MomentRows::Consecutive(orders[0])
        } else {
            MomentRows::Orders(&orders)
        };
        let (mut scratch, capacity) = Scratch::new(cutoff, parity, rows);
        let mut out = vec![integer(17); capacity + 1];
        let result = moment_filtration_into(cutoff, parity, rows, &mut out, scratch.borrow())
            .unwrap_or_else(|error| panic!("{line}: {error}"));
        assert_eq!(result.rank, fields[4].parse::<usize>().unwrap(), "{line}");
        assert_eq!(
            (result.basis.rows(), result.basis.cols()),
            (2 * cutoff + 1, fields[5].parse().unwrap()),
            "{line}"
        );
        let flat: Vec<_> = (0..result.basis.rows())
            .flat_map(|i| (0..result.basis.cols()).map(move |j| result.basis.get(i, j).unwrap()))
            .collect();
        assert_eq!(flat, vector(fields[6]), "{line}");
        assert_eq!(out[flat.len()], integer(17), "untouched tail");
        println!("RUST_REFERENCE_CASE REF-X02-{id:03}: PASS");
    }
}

#[test]
fn cubic_chart_and_normalized_shells_match_independent_moment_equations() {
    let fixture = include_str!("fixtures/x02_moments.tsv");
    for (id, line) in fixture
        .lines()
        .enumerate()
        .filter(|(_, line)| line.starts_with("shell\t"))
    {
        let fields: Vec<_> = line.split('\t').collect();
        let predecessor: usize = fields[1].parse().unwrap();
        let cutoff = predecessor + 1;
        let mut cubic = vec![Q::ZERO; 2 * cutoff + 1];
        let slope = cubic_chart_into(cutoff, &mut cubic).unwrap();
        assert_eq!(slope, rational(fields[2]), "K={cutoff}");
        assert_eq!(cubic, vector(fields[3]));
        assert!(check_cubic_chart(cutoff, &cubic).unwrap());
        println!("RUST_REFERENCE_CASE REF-X02-CUBIC-{id:03}: PASS");
        let mut even_shell = vec![Q::ZERO; cubic.len()];
        let mut odd_shell = even_shell.clone();
        let mut a = even_shell.clone();
        let mut delta = even_shell.clone();
        let ratio = cubic_shell_corrections_into(
            predecessor,
            CubicShellOutput {
                even_shell: &mut even_shell,
                odd_shell: &mut odd_shell,
                cubic_correction: &mut a,
                transport_correction: &mut delta,
            },
        )
        .unwrap();
        assert_eq!(even_shell, vector(fields[4]));
        assert_eq!(odd_shell, vector(fields[5]));
        assert_eq!(a, vector(fields[6]));
        assert_eq!(delta, vector(fields[7]));
        assert_eq!(ratio, fraction(2 * predecessor as i128 - 1, 6));
        assert_eq!(a[0], Q::ZERO);
        assert_eq!(*a.last().unwrap(), Q::ZERO);
        assert_eq!(delta[0], Q::ZERO);
        assert_eq!(*delta.last().unwrap(), Q::ZERO);
        println!("RUST_REFERENCE_CASE REF-X02-{id:03}: PASS");
    }
}

#[test]
fn centered_embeddings_match_exact_vectors_moments_and_quadratics() {
    for (id, line) in include_str!("fixtures/x02_moments.tsv")
        .lines()
        .enumerate()
        .filter(|(_, line)| line.starts_with("embedding\t"))
    {
        let fields: Vec<_> = line.split('\t').collect();
        let large_width: usize = fields[1].parse().unwrap();
        let input = vector(fields[2]);
        let width = input.len();
        let offset = (large_width - width) / 2;
        let mut lifted = vec![Q::ONE; large_width];
        centered_zero_extend(&input, &mut lifted).unwrap();
        assert_eq!(lifted, vector(fields[3]));
        for (order, expected) in vector(fields[4]).into_iter().enumerate() {
            assert_eq!(centered_moment(&input, order), Ok(expected));
            assert_eq!(centered_moment(&lifted, order), Ok(expected));
        }

        let mut small_form = vec![Q::ZERO; width * width];
        let mut small_metric = small_form.clone();
        let mut large_form = vec![integer(17); large_width * large_width];
        let mut large_metric = vec![integer(-7); large_width * large_width];
        for i in 0..width {
            for j in 0..width {
                let small_index = i * width + j;
                let large_index = (i + offset) * large_width + j + offset;
                let sign = if (i + j) % 2 == 0 { 1 } else { -1 };
                let value = integer(sign * (i + j + 1) as i128);
                let weight = integer(if i == j { (i + 2) as i128 } else { 0 });
                small_form[small_index] = value;
                small_metric[small_index] = weight;
                large_form[large_index] = value;
                large_metric[large_index] = weight;
            }
        }
        let small = Matrix::new(width, width, &small_form).unwrap();
        let large = Matrix::new(large_width, large_width, &large_form).unwrap();
        let metric = Matrix::new(width, width, &small_metric).unwrap();
        let lifted_metric = Matrix::new(large_width, large_width, &large_metric).unwrap();
        assert!(check_centered_principal_block(small, large).unwrap());
        assert!(
            check_centered_energy_embedding(small, large, Some((metric, lifted_metric))).unwrap()
        );
        assert_eq!(small.quadratic(&input), Ok(rational(fields[5])));
        assert_eq!(large.quadratic(&lifted), Ok(rational(fields[5])));
        assert_eq!(metric.quadratic(&input), Ok(rational(fields[6])));
        assert_eq!(lifted_metric.quadratic(&lifted), Ok(rational(fields[6])));
        println!("RUST_REFERENCE_CASE REF-X02-{id:03}: PASS");
    }
}

#[test]
fn zero_extension_preserves_moments_and_uses_actual_form_and_metric_blocks() {
    let input = [integer(-2), Q::ONE, integer(3)];
    let mut lifted = [Q::ONE; 7];
    centered_zero_extend(&input, &mut lifted).unwrap();
    assert_eq!(lifted, [0, 0, -2, 1, 3, 0, 0].map(integer));
    for j in 0..7 {
        assert_eq!(centered_moment(&input, j), centered_moment(&lifted, j));
    }
    let mut too_short = [Q::ONE];
    assert_eq!(
        centered_zero_extend(&input, &mut too_short),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(too_short, [Q::ONE]);
    let small_form = [3, -4, 2, -4, 7, 9, 2, 9, -2].map(integer);
    let small_metric = [2, 0, 0, 0, 2, 0, 0, 0, 3].map(integer);
    let small = Matrix::new(3, 3, &small_form).unwrap();
    let metric = Matrix::new(3, 3, &small_metric).unwrap();
    let mut big_form = [integer(-20); 49];
    let mut big_metric = [Q::ONE; 49];
    for i in 0..3 {
        for j in 0..3 {
            big_form[(i + 2) * 7 + j + 2] = small_form[i * 3 + j];
            big_metric[(i + 2) * 7 + j + 2] = small_metric[i * 3 + j];
        }
    }
    let large = Matrix::new(7, 7, &big_form).unwrap();
    assert!(check_centered_energy_embedding(
        small,
        large,
        Some((metric, Matrix::new(7, 7, &big_metric).unwrap()))
    )
    .unwrap());
    assert_eq!(small.quadratic(&input), large.quadratic(&lifted));
    big_metric[3 * 7 + 3] = Q::ZERO;
    assert!(!check_centered_energy_embedding(
        small,
        large,
        Some((metric, Matrix::new(7, 7, &big_metric).unwrap()))
    )
    .unwrap());
    assert!(check_centered_principal_block(small, large).unwrap());
    big_form[3 * 7 + 3] = Q::ZERO;
    assert!(
        !check_centered_energy_embedding(small, Matrix::new(7, 7, &big_form).unwrap(), None)
            .unwrap()
    );
}

#[test]
fn shell_preflight_preserves_buffers_on_inconsistent_shape() {
    let mut even_shell = [Q::ONE; 5];
    let mut odd_shell = [Q::ONE; 3];
    let mut cubic_correction = [Q::ONE; 5];
    let mut transport_correction = [Q::ONE; 5];
    let result = cubic_shell_corrections_into(
        1,
        CubicShellOutput {
            even_shell: &mut even_shell,
            odd_shell: &mut odd_shell,
            cubic_correction: &mut cubic_correction,
            transport_correction: &mut transport_correction,
        },
    );
    assert_eq!(result, Err(WideError::DimensionMismatch));
    assert_eq!(even_shell, [Q::ONE; 5]);
    assert_eq!(odd_shell, [Q::ONE; 3]);
    assert_eq!(cubic_correction, [Q::ONE; 5]);
    assert_eq!(transport_correction, [Q::ONE; 5]);
}

#[test]
fn zero_dimensions_invalid_shapes_and_projection_conventions() {
    assert_eq!(
        filtration_workspace_size(1, None, MomentRows::Consecutive(4)),
        Err(FiltrationError::Arithmetic(WideError::InvalidDomain))
    );
    let huge_orders = [usize::MAX];
    let huge = MomentRows::Orders(&huge_orders);
    let (mut scratch, capacity) = Scratch::new(2, None, huge);
    let mut sentinel = vec![integer(99); capacity];
    assert_eq!(
        moment_filtration_into(2, None, huge, &mut sentinel, scratch.borrow()).unwrap_err(),
        FiltrationError::Arithmetic(WideError::Overflow)
    );
    assert!(sentinel.iter().all(|&x| x == integer(99)));
    let (mut scratch, capacity) = Scratch::new(2, Some(Parity::Even), huge);
    let mut even = vec![Q::ZERO; capacity];
    let result =
        moment_filtration_into(2, Some(Parity::Even), huge, &mut even, scratch.borrow()).unwrap();
    assert_eq!(result.rank, 0); // Opposite-parity moment cancels without taking enormous powers.
    assert_eq!(result.basis.cols(), 3);
    let mut zero = [Q::ONE; 3];
    assert_eq!(cubic_chart_into(1, &mut zero), Ok(Q::ONE));
    assert_eq!(zero, [Q::ZERO; 3]);
    let mut one = [Q::ONE];
    assert_eq!(cubic_chart_into(0, &mut one), Err(WideError::InvalidDomain));
    assert_eq!(one, [Q::ONE]);
    let raw = [-8, -1, 0, 1, 8].map(integer);
    let mut oblique = [Q::ZERO; 5];
    boundary_flat_project_into(&raw, &mut oblique).unwrap();
    assert_eq!(oblique[4], integer(8));
    let mut cubic = [Q::ZERO; 5];
    assert_eq!(cubic_chart_into(2, &mut cubic), Ok(fraction(17, 5)));
    assert_eq!(cubic[4], fraction(6, 5));
    assert!(!check_cubic_chart(2, &oblique).unwrap());
}
