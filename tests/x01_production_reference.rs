//! Public X01 margins and equal-diagonal forms against exact dense fixtures.

use riemann_encabulator::{
    gram_witness::{BlockInertia, SignedBlock},
    translate2::EqualDiagonalBlock,
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn rational(value: &str) -> Q {
    let (a, b) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}

fn values(raw: &str) -> Vec<Q> {
    raw.split(',').map(rational).collect()
}

fn margin(id: &str, args: &[&str], expected: &str) {
    let [x, y, weight, background, target] = args else {
        panic!("invalid margin data");
    };
    let (x, y, background, target) = (values(x), values(y), values(background), values(target));
    let block = SignedBlock::new(&x, &y, rational(weight)).unwrap();
    let mut negative = vec![Q::ZERO; x.len()];
    let claim = block.witness_into(&mut negative).unwrap();
    let check = block.check_witness(claim, &negative).unwrap();
    let mut positive = vec![Q::ZERO; x.len()];
    let result = check
        .positive_into(&mut positive, &mut vec![Q::ZERO; x.len()])
        .unwrap();
    let (scalars, direction) = expected.split_once(';').unwrap();
    let scalars: Vec<_> = scalars.split(',').collect();
    assert_eq!(positive, values(direction), "{id}");
    assert_eq!(result.squared_norm, rational(scalars[0]), "{id}");
    assert_eq!(result.magnitude, rational(scalars[1]), "{id}");
    assert_eq!(block.energy(&positive), Ok(rational(scalars[2])), "{id}");
    assert_eq!(check.check_positive(&positive).unwrap(), result, "{id}");
    assert_eq!(
        result.inertia,
        BlockInertia {
            positive: 1,
            negative: 1,
            zero: scalars[7].parse().unwrap(),
        },
        "{id}"
    );
    let n = x.len();
    let background = Matrix::new(n, n, &background).unwrap();
    let target = Matrix::new(n, n, &target).unwrap();
    let comparison = check.compare_background(background).unwrap();
    assert_eq!(comparison.frobenius_squared, rational(scalars[3]), "{id}");
    assert_eq!(comparison.background_energy, rational(scalars[4]), "{id}");
    assert_eq!(comparison.target_energy, rational(scalars[5]), "{id}");
    assert_eq!(
        comparison.frobenius_certifies_negative,
        scalars[6] == "1",
        "{id}"
    );
    assert_eq!(
        check.full_target_energy(target),
        Ok(comparison.target_energy),
        "{id}"
    );
    assert_eq!(
        check.background_energy(background),
        Ok((comparison.background_energy, comparison.target_energy)),
        "{id}"
    );
}

fn rank_one(id: &str, args: &[&str], expected: &str) {
    let [x, y, weight] = args else {
        panic!("invalid rank-one data");
    };
    let (x, y) = (values(x), values(y));
    let block = SignedBlock::new(&x, &y, rational(weight)).unwrap();
    let result = block.negative_rank_one_witness().unwrap();
    if expected == "None" {
        assert!(result.is_none(), "{id}");
        return;
    }
    let (direction, energy) = expected.split_once(';').unwrap();
    let checked = result.unwrap();
    assert_eq!(checked.direction, values(direction), "{id}");
    assert_eq!(checked.energy, rational(energy), "{id}");
    assert_eq!(
        checked.inertia,
        BlockInertia {
            positive: 0,
            negative: 1,
            zero: x.len() - 1
        },
        "{id}"
    );
}

fn translate(id: &str, args: &[&str], expected: &str) {
    let [diagonal, coupling] = args else {
        panic!("invalid translate data");
    };
    let (diagonal, coupling) = (rational(diagonal), rational(coupling));
    let entries = [diagonal, coupling, coupling, diagonal];
    let block = EqualDiagonalBlock::from_matrix(Matrix::new(2, 2, &entries).unwrap()).unwrap();
    let (scalars, witness) = expected.split_once(';').unwrap();
    let scalars: Vec<_> = scalars.split(',').collect();
    let report = block.classify().unwrap();
    assert_eq!(report.determinant, rational(scalars[0]), "{id}");
    assert_eq!(
        report.inertia,
        BlockInertia {
            positive: scalars[1].parse().unwrap(),
            negative: scalars[2].parse().unwrap(),
            zero: scalars[3].parse().unwrap(),
        },
        "{id}"
    );
    assert_eq!(block.is_psd(), report.inertia.negative == 0, "{id}");
    let result = block.negative_witness().unwrap();
    if witness == "None" {
        assert!(result.is_none(), "{id}");
        return;
    }
    let values = values(witness);
    let actual = result.unwrap();
    assert_eq!(actual.direction, [values[0], values[1]], "{id}");
    assert_eq!(actual.energy, values[2], "{id}");
    assert_eq!(block.energy(actual.direction), Ok(values[2]), "{id}");
    assert_eq!(block.check_negative_witness(actual), Ok(true), "{id}");
}

#[test]
fn x01_shared_exact_reference() {
    let mut ids = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/x01-production.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, kind, args, expected] = fields.as_slice() else {
            panic!("invalid X01 fixture");
        };
        assert!(ids.insert(*id), "duplicate {id}");
        let args: Vec<_> = args.split(';').collect();
        match *kind {
            "margin" => margin(id, &args, expected),
            "rank_one" => rank_one(id, &args, expected),
            "translate" => translate(id, &args, expected),
            _ => panic!("unknown X01 operation"),
        }
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
    assert_eq!(ids.len(), 34);
}
