//! Untimed capacity diagnostic for the inherited exact rational verifier.

use riemann_encabulator::{
    certificate::{verify_rational_positive_factor, Verdict},
    matrix::RationalMatrix,
    rational::Rational,
    Error,
};

fn main() {
    for (numerator, denominator) in [(1, 1), (1, 2), (1, 13)] {
        let shift = Rational::new(numerator, denominator).unwrap();
        let mut first_overflow = None;
        for order in 1..=13 {
            let entries: Vec<_> = (0..order)
                .flat_map(|row| (0..order).map(move |column| row + column + 1))
                .map(|denominator| Rational::new(1, denominator as i64).unwrap())
                .collect();
            let matrix = RationalMatrix::new(order, order, &entries).unwrap();
            let factor = RationalMatrix::new(order, 0, &[]).unwrap();
            let result = verify_rational_positive_factor(matrix, factor, shift);
            match result {
                Err(Error::Overflow) => {
                    first_overflow.get_or_insert(order);
                }
                Ok(Verdict::Inconclusive | Verdict::Certified) => {}
                other => panic!("unexpected certificate result: {other:?}"),
            }
        }
        assert_eq!(first_overflow, Some(13));
        println!("shift {numerator}/{denominator}, first overflow at order 13");
    }
}
