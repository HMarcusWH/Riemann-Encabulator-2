use crate::gram_energy::accepts;
use num_rational::BigRational;
use num_traits::Signed;

#[test]
fn scalar_gate_agrees_with_strict_negative_rational_equality() {
    let mut operands = Vec::new();
    for numerator in -4..=4 {
        for denominator in [-3, -2, -1, 1, 2, 3] {
            operands.push(BigRational::new(numerator.into(), denominator.into()));
        }
    }
    for energy in &operands {
        for magnitude in &operands {
            assert_eq!(
                accepts(energy, magnitude),
                energy.is_negative() && *energy == -magnitude
            );
        }
    }
}
