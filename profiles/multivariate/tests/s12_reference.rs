use riemann_encabulator::wide::Rational128 as Q;
use riemann_encabulator_multivariate::{residue, sparse};
use sparse::{Limits, Polynomial, SubstitutionScratch, Term};

const LIMITS: Limits = Limits {
    degree: 4,
    terms: 48,
    work: 1_000_000,
};

fn rational(value: &str) -> Q {
    let (numerator, denominator) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn powers(value: &str) -> [u32; 3] {
    value
        .split(',')
        .map(|part| part.parse().unwrap())
        .collect::<Vec<_>>()
        .try_into()
        .unwrap()
}

fn terms(value: &str) -> Vec<Term<3>> {
    if value == "-" {
        return Vec::new();
    }
    value
        .split(';')
        .map(|term| {
            let (exponents, coefficient) = term.split_once(':').unwrap();
            Term {
                exponents: powers(exponents),
                coefficient: rational(coefficient),
            }
        })
        .collect()
}

#[test]
fn three_variable_substitutions_match_exact_multinomial_expansion() {
    let mut fixtures = include_str!("fixtures/linear.tsv").lines();
    assert_eq!(fixtures.next(), Some("case\tpolynomial\tmatrix\timage"));
    let mut checked = 0;
    for fixture in fixtures {
        let fields = fixture.split('\t').collect::<Vec<_>>();
        let [id, input, matrix, image] = fields.as_slice() else {
            panic!("invalid S12 substitution row");
        };
        let input_terms = terms(input);
        let input = Polynomial::new(&input_terms, LIMITS).unwrap();
        let image_terms = terms(image);
        let image = Polynomial::new(&image_terms, LIMITS).unwrap();
        let entries = matrix.split(',').map(rational).collect::<Vec<_>>();
        assert_eq!(entries.len(), 9);
        let matrix = core::array::from_fn(|i| core::array::from_fn(|j| entries[3 * i + j]));
        let mut out = [Term::ZERO; 48];
        let mut first = [Term::ZERO; 48];
        let mut second = [Term::ZERO; 48];
        let written = sparse::linear_substitute_into(
            input,
            &matrix,
            &mut out,
            SubstitutionScratch {
                first: &mut first,
                second: &mut second,
            },
            LIMITS,
        )
        .unwrap();
        assert_eq!(&out[..written], image.terms(), "{id}");
        assert!(
            sparse::verify_linear_substitution(input, &matrix, image, LIMITS).unwrap(),
            "{id}"
        );
        if !image.terms().is_empty() {
            let zero = Polynomial::new(&[], LIMITS).unwrap();
            assert!(
                !sparse::verify_linear_substitution(input, &matrix, zero, LIMITS).unwrap(),
                "{id}"
            );
        }
        checked += 1;
    }
    assert_eq!(checked, 24);
}

#[test]
fn prime_power_weights_match_exhaustive_congruence_search() {
    let mut fixtures = include_str!("fixtures/residue-weight.tsv").lines();
    assert_eq!(
        fixtures.next(),
        Some("prime\texponent\tcutoff\tpowers\tweight")
    );
    let mut checked = 0;
    for fixture in fixtures {
        let fields = fixture.split('\t').collect::<Vec<_>>();
        let [prime, exponent, cutoff, exponents, weight] = fields.as_slice() else {
            panic!("invalid S12 residue weight row");
        };
        let ring = residue::PrimePower::new(prime.parse().unwrap(), exponent.parse().unwrap(), 64)
            .unwrap();
        assert_eq!(
            residue::normalized_monomial_weight(
                &powers(exponents),
                cutoff.parse().unwrap(),
                ring,
                10_000,
            ),
            Ok(weight.parse().unwrap()),
            "{fixture}"
        );
        checked += 1;
    }
    assert_eq!(checked, 354);
}
