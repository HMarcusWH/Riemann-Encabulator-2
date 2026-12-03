//! Principal complex square root on rectangles disjoint from its branch cut.

use crate::{ComplexRectangle, Interval, Rational128, WideError};

const ZERO: Rational128 = Rational128::ZERO;
const MINUS_ONE: Rational128 = Rational128::from_i128(-1);

impl ComplexRectangle {
    /// Enclose the principal square root of every point in the rectangle.
    ///
    /// The closed rectangle must be disjoint from the nonpositive real axis,
    /// including the origin. A rectangle touching the cut returns `Ok(None)`.
    /// Checked arithmetic failures return an error. Each directed real root
    /// bracket uses at most `steps` bisections at each endpoint.
    pub fn sqrt_principal(self, steps: u16) -> Result<Option<Self>, WideError> {
        let (real, imaginary) = self.coordinates();
        let (x_lower, x_upper) = real.endpoints();
        let (y_lower, y_upper) = imaginary.endpoints();
        let includes_real_axis = y_lower <= ZERO && y_upper >= ZERO;
        if x_lower <= ZERO && includes_real_axis {
            return Ok(None);
        }

        let half = Rational128::new(1, 2)?;
        let abs_lower = absolute(y_lower)?;
        let abs_upper = absolute(y_upper)?;
        let min_magnitude = if includes_real_axis {
            ZERO
        } else {
            abs_lower.min(abs_upper)
        };

        // For w >= 0, sqrt((sqrt(x*x + w*w) + x)/2) is nondecreasing
        // in both x and w. The real part uses w = |y|.
        let real_lower = positive_component(x_lower, min_magnitude, half, steps)?;
        let real_upper = positive_component(x_upper, abs_lower.max(abs_upper), half, steps)?;
        let real = Interval::new(real_lower.endpoints().0, real_upper.endpoints().1)?;

        // The signed imaginary part is nondecreasing in y. For fixed
        // y > 0 its magnitude decreases in x, and for y < 0 the signed
        // value increases in x.
        let lower_x = if y_lower < ZERO { x_lower } else { x_upper };
        let upper_x = if y_upper > ZERO { x_lower } else { x_upper };
        let lower = signed_imaginary(lower_x, y_lower, half, steps)?;
        let upper = signed_imaginary(upper_x, y_upper, half, steps)?;
        let imaginary = Interval::new(lower.endpoints().0, upper.endpoints().1)?;
        Ok(Some(Self::new(real, imaginary)))
    }
}

fn absolute(value: Rational128) -> Result<Rational128, WideError> {
    if value < ZERO {
        value.checked_neg()
    } else {
        Ok(value)
    }
}

fn positive_component(
    horizontal: Rational128,
    vertical: Rational128,
    half: Rational128,
    steps: u16,
) -> Result<Interval, WideError> {
    if vertical == ZERO {
        return Interval::point(horizontal.max(ZERO)).sqrt(steps);
    }
    let modulus = if horizontal == ZERO {
        Interval::point(vertical)
    } else {
        ComplexRectangle::new(Interval::point(horizontal), Interval::point(vertical))
            .checked_norm_squared()?
            .sqrt(steps)?
    };
    let radicand = modulus
        .checked_add(Interval::point(horizontal))?
        .checked_scale(half)?;
    let (lower, upper) = radicand.endpoints();
    // The true radicand is nonnegative. Directed modulus bounds may
    // extend below zero after adding the horizontal coordinate.
    Interval::new(lower.max(ZERO), upper)?.sqrt(steps)
}

fn signed_imaginary(
    x: Rational128,
    y: Rational128,
    half: Rational128,
    steps: u16,
) -> Result<Interval, WideError> {
    if y == ZERO {
        return Ok(Interval::point(ZERO));
    }
    let magnitude = positive_component(x.checked_neg()?, absolute(y)?, half, steps)?;
    if y < ZERO {
        magnitude.checked_scale(MINUS_ONE)
    } else {
        Ok(magnitude)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn q(numerator: i128, denominator: i128) -> Rational128 {
        Rational128::new(numerator, denominator).unwrap()
    }

    fn interval(lower: Rational128, upper: Rational128) -> Interval {
        Interval::new(lower, upper).unwrap()
    }

    fn integer_rectangle(
        x_lower: i128,
        x_upper: i128,
        y_lower: i128,
        y_upper: i128,
    ) -> ComplexRectangle {
        ComplexRectangle::new(
            interval(q(x_lower, 1), q(x_upper, 1)),
            interval(q(y_lower, 1), q(y_upper, 1)),
        )
    }

    fn contains(interval: Interval, value: Rational128) -> bool {
        let (lower, upper) = interval.endpoints();
        lower <= value && value <= upper
    }

    #[test]
    fn exact_principal_points_use_positive_real_and_signed_imaginary_parts() {
        for (x, y, u, v) in [
            (3, 4, 2, 1),
            (3, -4, 2, -1),
            (-3, 4, 1, 2),
            (-3, -4, 1, -2),
            (4, 0, 2, 0),
            (0, 2, 1, 1),
            (0, -2, 1, -1),
        ] {
            let input = integer_rectangle(x, x, y, y);
            let expected = integer_rectangle(u, u, v, v);
            assert_eq!(input.sqrt_principal(0), Ok(Some(expected)));
        }
    }

    #[test]
    fn coordinate_extrema_use_opposite_horizontal_edges() {
        let input = integer_rectangle(-3, 3, 4, 4);
        assert_eq!(
            input.sqrt_principal(0),
            Ok(Some(integer_rectangle(1, 2, 1, 2)))
        );
        let reflected = integer_rectangle(-3, 3, -4, -4);
        assert_eq!(
            reflected.sqrt_principal(0),
            Ok(Some(integer_rectangle(1, 2, -2, -1)))
        );
        let crosses_axis = integer_rectangle(3, 3, -4, 4);
        let bounds = crosses_axis.sqrt_principal(8).unwrap().unwrap();
        let (real, imaginary) = bounds.coordinates();
        let (real_lower, real_upper) = real.endpoints();
        assert!(q(17, 10) < real_lower && real_lower < q(7, 4));
        assert_eq!(real_upper, q(2, 1));
        assert_eq!(imaginary, interval(q(-1, 1), q(1, 1)));
    }

    #[test]
    fn cut_rejection_checks_all_occupied_points_including_boundary() {
        for input in [
            integer_rectangle(-2, 2, -1, 1),
            integer_rectangle(-2, -1, -1, 0),
            integer_rectangle(-2, -1, 0, 1),
            integer_rectangle(-2, -2, 0, 0),
            integer_rectangle(0, 2, 0, 1),
            integer_rectangle(0, 0, 0, 0),
            integer_rectangle(0, i128::MAX, -1, 1),
        ] {
            assert_eq!(input.sqrt_principal(12), Ok(None));
        }
    }

    #[test]
    fn full_box_enclosures_contain_exact_roots_from_independent_squares() {
        for input in [
            ComplexRectangle::new(interval(q(1, 2), q(4, 1)), interval(q(-3, 1), q(5, 1))),
            ComplexRectangle::new(interval(q(-8, 1), q(2, 1)), interval(q(1, 4), q(4, 1))),
            ComplexRectangle::new(interval(q(-6, 1), q(-1, 1)), interval(q(-4, 1), q(-1, 4))),
        ] {
            let bounds = input.sqrt_principal(9).unwrap().unwrap();
            let (x, y) = input.coordinates();
            let (u_bound, v_bound) = bounds.coordinates();
            let mut inside = 0;
            for i in 1..=16 {
                for j in -16..=16 {
                    let u = q(i, 4);
                    let v = q(j, 4);
                    let squared_real = q(i * i - j * j, 16);
                    let squared_imaginary = q(i * j, 8);
                    if contains(x, squared_real) && contains(y, squared_imaginary) {
                        assert!(contains(u_bound, u));
                        assert!(contains(v_bound, v));
                        inside += 1;
                    }
                }
            }
            assert!(inside > 8);
        }
    }

    #[test]
    fn directed_radicand_clamping_and_checked_capacity_remain_distinct() {
        let near_axis = ComplexRectangle::new(
            Interval::point(q(3, 1)),
            interval(q(1, 100), q(1, 20)),
        );
        let coarse = near_axis.sqrt_principal(0).unwrap().unwrap();
        let fine = near_axis.sqrt_principal(9).unwrap().unwrap();
        let (coarse_real, coarse_imaginary) = coarse.coordinates();
        let (fine_real, fine_imaginary) = fine.coordinates();
        for (outer, inner) in [(coarse_real, fine_real), (coarse_imaginary, fine_imaginary)] {
            let (lower, upper) = inner.endpoints();
            assert!(contains(outer, lower));
            assert!(contains(outer, upper));
        }
        assert_eq!(coarse_imaginary.endpoints().0, ZERO);
        assert!(fine_imaginary.endpoints().1 < q(1, 8));

        let large = integer_rectangle(i128::MAX, i128::MAX, 1, 1);
        assert_eq!(large.sqrt_principal(5), Err(WideError::Overflow));
    }
}
