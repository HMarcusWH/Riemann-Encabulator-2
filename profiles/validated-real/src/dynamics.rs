//! Exact rational box enclosures and finite certificates for polynomial dynamics.

use core::fmt;

use crate::{Interval, Rational128, WideError};

/// A signed rational coefficient and nonnegative exponents in variable order.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PolynomialTerm<'a> {
    pub coefficient: Rational128,
    pub exponents: &'a [u32],
}

/// A complete polynomial map with one finite term slice per output coordinate.
///
/// An empty component is zero. Repeated monomials denote a sum in supplied
/// order. Terms need exactly one exponent per input coordinate.
#[derive(Clone, Copy, Debug)]
pub struct PolynomialMap<'a> {
    input_dimension: usize,
    components: &'a [&'a [PolynomialTerm<'a>]],
}

impl<'a> PolynomialMap<'a> {
    pub fn new(
        input_dimension: usize,
        components: &'a [&'a [PolynomialTerm<'a>]],
    ) -> Result<Self, WideError> {
        if components
            .iter()
            .flat_map(|terms| terms.iter())
            .any(|term| term.exponents.len() != input_dimension)
        {
            return Err(WideError::DimensionMismatch);
        }
        Ok(Self {
            input_dimension,
            components,
        })
    }

    pub const fn input_dimension(self) -> usize {
        self.input_dimension
    }

    pub const fn output_dimension(self) -> usize {
        self.components.len()
    }
}

/// A checked dimensional, arithmetic, or work-limit failure.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum DynamicsError {
    Arithmetic(WideError),
    WorkLimit,
}

impl From<WideError> for DynamicsError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl fmt::Display for DynamicsError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Arithmetic(error) => fmt::Display::fmt(error, out),
            Self::WorkLimit => out.write_str("polynomial box work limit exceeded"),
        }
    }
}

impl core::error::Error for DynamicsError {}

/// A uniform self-map and strict contraction on the exact supplied closed box.
///
/// In the infinity norm, the map has Lipschitz bound `lipschitz()`. The box
/// contains a unique fixed point and every exact orbit starting in it stays
/// inside and converges to that fixed point.
#[derive(Clone, Copy, Debug)]
pub struct PolynomialContraction<'a> {
    map: PolynomialMap<'a>,
    domain: &'a [Interval],
    lipschitz: Rational128,
}

impl<'a> PolynomialContraction<'a> {
    pub const fn map(self) -> PolynomialMap<'a> {
        self.map
    }

    pub const fn domain(self) -> &'a [Interval] {
        self.domain
    }

    pub const fn lipschitz(self) -> Rational128 {
        self.lipschitz
    }
}

/// Enclose every component of the map over the entire input box.
///
/// Input and output widths must match the declared map. A shape error
/// leaves output unchanged. An arithmetic or work error may leave a
/// partial enclosure and invalidates the output as a whole.
pub fn enclose_polynomial_map(
    map: PolynomialMap<'_>,
    domain: &[Interval],
    output: &mut [Interval],
    work_limit: usize,
) -> Result<(), DynamicsError> {
    if domain.len() != map.input_dimension() || output.len() != map.output_dimension() {
        return Err(WideError::DimensionMismatch.into());
    }
    let mut work = Work(work_limit);
    let mut powers = BoxPowers::new(domain);
    for (terms, bound) in map.components.iter().zip(output) {
        *bound = component_range(terms, &mut powers, None, &mut work)?;
    }
    Ok(())
}

/// Verify every adjacent transition of the supplied finite box trajectory.
///
/// For each pair, the whole image of the earlier box must be enclosed by
/// the next box. The map is square and every box has its declared width.
/// One box represents a zero-step trajectory. An empty sequence is invalid.
/// A false result means this enclosure did not certify the inclusion.
pub fn check_polynomial_trajectory(
    map: PolynomialMap<'_>,
    boxes: &[&[Interval]],
    work_limit: usize,
) -> Result<bool, DynamicsError> {
    let order = map.input_dimension();
    if boxes.is_empty() || map.output_dimension() != order {
        return Err(WideError::DimensionMismatch.into());
    }
    let mut work = Work(work_limit);
    for domain in boxes {
        work.take(1)?;
        if domain.len() != order {
            return Err(WideError::DimensionMismatch.into());
        }
    }
    for pair in boxes.windows(2) {
        work.take(1)?;
        if !check_image(map, &mut BoxPowers::new(pair[0]), pair[1], &mut work)? {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Check that the entire output enclosure lies in the same closed box.
///
/// Equality at a boundary is admitted. A false result leaves invariance
/// undecided because interval evaluation can overestimate the image.
pub fn check_polynomial_invariant(
    map: PolynomialMap<'_>,
    domain: &[Interval],
    work_limit: usize,
) -> Result<bool, DynamicsError> {
    check_square_box(map, domain)?;
    check_image(
        map,
        &mut BoxPowers::new(domain),
        domain,
        &mut Work(work_limit),
    )
}

/// Check self-mapping and a strict Jacobian row-sum bound on the same box.
///
/// Each partial derivative is enclosed over the full box. The maximum row
/// sum of absolute upper bounds dominates the infinity operator norm of
/// every Jacobian on the box. Convexity then gives the Lipschitz bound.
/// Returns `None` if inclusion cannot be certified or the bound is at
/// least one. This can be inconclusive for an actual contraction.
pub fn certify_polynomial_contraction<'a>(
    map: PolynomialMap<'a>,
    domain: &'a [Interval],
    work_limit: usize,
) -> Result<Option<PolynomialContraction<'a>>, DynamicsError> {
    check_square_box(map, domain)?;
    let mut work = Work(work_limit);
    let mut powers = BoxPowers::new(domain);
    if !check_image(map, &mut powers, domain, &mut work)? {
        return Ok(None);
    }

    let mut lipschitz = Rational128::ZERO;
    for terms in map.components {
        let mut row = Rational128::ZERO;
        for column in 0..map.input_dimension() {
            let partial = component_range(terms, &mut powers, Some(column), &mut work)?;
            work.take(2)?;
            row = row.checked_add(partial.max_abs()?)?;
        }
        lipschitz = lipschitz.max(row);
    }
    if lipschitz >= Rational128::ONE {
        return Ok(None);
    }
    Ok(Some(PolynomialContraction {
        map,
        domain,
        lipschitz,
    }))
}

struct Work(usize);

impl Work {
    fn take(&mut self, units: usize) -> Result<(), DynamicsError> {
        self.0 = self.0.checked_sub(units).ok_or(DynamicsError::WorkLimit)?;
        Ok(())
    }
}

fn check_square_box(map: PolynomialMap<'_>, domain: &[Interval]) -> Result<(), DynamicsError> {
    if domain.len() != map.input_dimension() || domain.len() != map.output_dimension() {
        return Err(WideError::DimensionMismatch.into());
    }
    Ok(())
}

fn check_image(
    map: PolynomialMap<'_>,
    powers: &mut BoxPowers<'_>,
    target: &[Interval],
    work: &mut Work,
) -> Result<bool, DynamicsError> {
    for (terms, enclosure) in map.components.iter().zip(target) {
        let (lower, upper) = component_range(terms, powers, None, work)?.endpoints();
        let (target_lower, target_upper) = enclosure.endpoints();
        if lower < target_lower || upper > target_upper {
            return Ok(false);
        }
    }
    Ok(true)
}

fn component_range(
    terms: &[PolynomialTerm<'_>],
    powers: &mut BoxPowers<'_>,
    derivative: Option<usize>,
    work: &mut Work,
) -> Result<Interval, DynamicsError> {
    work.take(1)?;
    let mut result = Interval::point(Rational128::ZERO);
    for term in terms {
        work.take(1)?;
        if term.coefficient == Rational128::ZERO {
            continue;
        }
        let coefficient = if let Some(column) = derivative {
            let exponent = term.exponents[column];
            if exponent == 0 {
                continue;
            }
            work.take(1)?;
            term.coefficient
                .checked_mul(Rational128::from_i128(i128::from(exponent)))?
        } else {
            term.coefficient
        };
        let mut value = Interval::point(coefficient);
        for (index, &exponent) in term.exponents.iter().enumerate() {
            work.take(1)?;
            let exponent = exponent - u32::from(derivative == Some(index));
            if exponent != 0 {
                let raised = powers.get(index, exponent, work)?;
                work.take(1)?;
                value = value.checked_mul(raised)?;
            }
        }
        work.take(1)?;
        result = result.checked_add(value)?;
    }
    Ok(result)
}

#[derive(Clone, Copy)]
struct CachedPower {
    coordinate: usize,
    exponent: u32,
    value: Interval,
    cost: usize,
}

struct BoxPowers<'a> {
    domain: &'a [Interval],
    entries: [Option<CachedPower>; 16],
}

impl<'a> BoxPowers<'a> {
    fn new(domain: &'a [Interval]) -> Self {
        Self {
            domain,
            entries: [None; 16],
        }
    }

    fn get(
        &mut self,
        coordinate: usize,
        exponent: u32,
        work: &mut Work,
    ) -> Result<Interval, DynamicsError> {
        if exponent == 1 {
            return Ok(self.domain[coordinate]);
        }
        let slot =
            (coordinate.wrapping_mul(31).wrapping_add(exponent as usize)) % self.entries.len();
        let entry = &mut self.entries[slot];
        if let Some(power) = entry {
            if power.coordinate == coordinate && power.exponent == exponent {
                work.take(power.cost)?;
                return Ok(power.value);
            }
        }
        let before = work.0;
        let value = interval_power(self.domain[coordinate], exponent, work)?;
        *entry = Some(CachedPower {
            coordinate,
            exponent,
            value,
            cost: before - work.0,
        });
        Ok(value)
    }
}

fn interval_power(
    base: Interval,
    exponent: u32,
    work: &mut Work,
) -> Result<Interval, DynamicsError> {
    if exponent == 1 {
        return Ok(base);
    }
    if exponent == 2 {
        work.take(1)?;
        return Ok(base.checked_square()?);
    }

    let (left, right) = base.endpoints();
    let left_value = scalar_power(left, exponent, work)?;
    let right_value = scalar_power(right, exponent, work)?;
    let lower = if exponent % 2 == 0 && left <= Rational128::ZERO && right >= Rational128::ZERO {
        Rational128::ZERO
    } else {
        left_value.min(right_value)
    };
    Ok(Interval::new(lower, left_value.max(right_value))?)
}

fn scalar_power(
    mut base: Rational128,
    mut exponent: u32,
    work: &mut Work,
) -> Result<Rational128, DynamicsError> {
    let mut value = Rational128::ONE;
    while exponent != 0 {
        if exponent & 1 != 0 {
            work.take(1)?;
            value = value.checked_mul(base)?;
        }
        exponent >>= 1;
        if exponent != 0 {
            work.take(1)?;
            base = base.checked_mul(base)?;
        }
    }
    Ok(value)
}
