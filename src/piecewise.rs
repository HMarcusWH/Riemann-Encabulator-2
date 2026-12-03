//! Exact rational polynomial cells, one-sided jets, and finite integrals.

use crate::{
    jets::{jet_product_into, normalized_jets_into},
    signed_atoms::{CanonicalAtoms, WeightedMass},
    wide::{Rational128, WideError},
};

type Q = Rational128;

/// Local polynomial coefficients in `t = (x-left)/(right-left)`. Knots
/// must be strictly increasing and there must be at least one cell.
/// The last endpoint belongs to the last cell and interior values use
/// the right cell. Outside the represented interval there is no value.
pub struct PolynomialCells<'a> {
    knots: &'a [Rational128],
    cells: &'a [&'a [Rational128]],
}

impl<'a> PolynomialCells<'a> {
    /// Validate the complete interval and ordered sequence of cells.
    pub fn new(
        knots: &'a [Rational128],
        cells: &'a [&'a [Rational128]],
    ) -> Result<Self, WideError> {
        if cells.is_empty() || cells.len().checked_add(1) != Some(knots.len()) {
            return Err(WideError::DimensionMismatch);
        }
        if knots.windows(2).any(|pair| pair[0] >= pair[1]) {
            return Err(WideError::InvalidDomain);
        }
        Ok(Self { knots, cells })
    }

    /// The exact ordered bounds, including the terminal endpoint.
    pub const fn knots(&self) -> &'a [Rational128] {
        self.knots
    }

    /// The local normalized coefficients in knot order.
    pub const fn coefficients(&self) -> &'a [&'a [Rational128]] {
        self.cells
    }

    fn width(&self, cell: usize) -> Result<Q, WideError> {
        self.knots[cell + 1].checked_sub(self.knots[cell])
    }

    fn max_length(&self) -> usize {
        self.cells
            .iter()
            .map(|poly| active(poly).len())
            .max()
            .unwrap_or(0)
    }
}

/// An endpoint approached from the specified cell.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Side {
    Left,
    Right,
}

fn active(poly: &[Q]) -> &[Q] {
    let count = poly
        .iter()
        .rposition(|&x| x != Q::ZERO)
        .map_or(0, |i| i + 1);
    &poly[..count]
}

fn eval_polynomial(poly: &[Q], x: Q) -> Result<Q, WideError> {
    active(poly).iter().rev().try_fold(Q::ZERO, |value, &term| {
        value.checked_mul(x)?.checked_add(term)
    })
}

/// Evaluate at an exact point in the represented interval.
pub fn eval(
    cells: &PolynomialCells<'_>,
    point: Rational128,
) -> Result<Option<Rational128>, WideError> {
    if point < cells.knots[0] || point > cells.knots[cells.cells.len()] {
        return Ok(None);
    }
    let position = cells.knots.partition_point(|&knot| knot <= point);
    let cell = (position - 1).min(cells.cells.len() - 1);
    let local = if point == cells.knots[cell] {
        Q::ZERO
    } else if point == cells.knots[cell + 1] {
        Q::ONE
    } else {
        point
            .checked_sub(cells.knots[cell])?
            .checked_div(cells.width(cell)?)?
    };
    Ok(Some(eval_polynomial(cells.cells[cell], local)?))
}

/// A factorial-normalized one-sided jet at a knot in physical coordinates.
/// The caller selects the side and output order. Reject a nonexistent side.
/// A late arithmetic failure invalidates the output.
pub fn endpoint_jet_into(
    cells: &PolynomialCells<'_>,
    knot: usize,
    side: Side,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let (index, local) = match side {
        Side::Left if (1..=cells.cells.len()).contains(&knot) => (knot - 1, Q::ONE),
        Side::Right if knot < cells.cells.len() => (knot, Q::ZERO),
        _ => return Err(WideError::InvalidDomain),
    };
    let poly = active(cells.cells[index]);
    normalized_jets_into(poly, local, out)?;
    if out.len().min(poly.len()) <= 1 {
        return Ok(());
    }
    let width = cells.width(index)?;
    for (order, value) in out.iter_mut().take(poly.len()).enumerate().skip(1) {
        divide_power(value, width, order)?;
    }
    Ok(())
}

fn divide_power(value: &mut Q, scale: Q, order: usize) -> Result<(), WideError> {
    if *value != Q::ZERO {
        for _ in 0..order {
            *value = value.checked_div(scale)?;
        }
    }
    Ok(())
}

/// Check every interior join through the requested factorial-normalized
/// order. The equal nonempty scratch lengths are one more than that order.
pub fn check_gluing(
    cells: &PolynomialCells<'_>,
    left: &mut [Rational128],
    right: &mut [Rational128],
) -> Result<bool, WideError> {
    if left.is_empty() || left.len() != right.len() {
        return Err(WideError::DimensionMismatch);
    }
    for i in 1..cells.cells.len() {
        endpoint_jet_into(cells, i, Side::Left, left)?;
        endpoint_jet_into(cells, i, Side::Right, right)?;
        if left != right {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Scratch for a product integral over the exact union of all three knot
/// sequences. Each slice must accommodate the corresponding active local
/// coefficients. The product needs at most `left + right - 1` entries
/// when both factors have a nonzero polynomial somewhere.
pub struct IntegralWorkspace<'a> {
    pub left: &'a mut [Rational128],
    pub right: &'a mut [Rational128],
    pub product: &'a mut [Rational128],
    pub weight: &'a mut [Rational128],
}

fn product_count(left: usize, right: usize) -> Result<usize, WideError> {
    if left == 0 || right == 0 {
        return Ok(0);
    }
    left.checked_add(right - 1).ok_or(WideError::Overflow)
}

fn transform<'a>(
    cells: &PolynomialCells<'_>,
    cell: usize,
    start: Q,
    width: Q,
    scratch: &'a mut [Q],
) -> Result<&'a [Q], WideError> {
    let poly = active(cells.cells[cell]);
    let out = &mut scratch[..poly.len()];
    if poly.len() <= 1 {
        out.copy_from_slice(poly);
        return Ok(out);
    }
    let outer_width = cells.width(cell)?;
    let offset = start
        .checked_sub(cells.knots[cell])?
        .checked_div(outer_width)?;
    normalized_jets_into(poly, offset, out)?;
    if poly.len() > 1 {
        let scale = width.checked_div(outer_width)?;
        let mut power = scale;
        for i in 1..out.len() {
            out[i] = out[i].checked_mul(power)?;
            if i + 1 < out.len() {
                power = power.checked_mul(scale)?;
            }
        }
    }
    Ok(out)
}

fn integrate_coefficients(p: &[Q], w: &[Q]) -> Result<Q, WideError> {
    let mut total = Q::ZERO;
    for (i, &a) in p.iter().enumerate() {
        if a == Q::ZERO {
            continue;
        }
        for (j, &b) in w.iter().enumerate() {
            if b == Q::ZERO {
                continue;
            }
            let order = i
                .checked_add(j)
                .and_then(|n| n.checked_add(1))
                .ok_or(WideError::Overflow)?;
            total =
                total.checked_add(a.checked_mul(b)?.checked_div(Q::from_i128(order as i128))?)?;
        }
    }
    Ok(total)
}

/// Integrate the product exactly over both domains. An optional weight
/// is a third supplied finite polynomial function on that same interval
/// and may be signed. Cell endpoint conventions affect point evaluations
/// only. Failed arithmetic may modify scratch. For a nonnegative Gram
/// interpretation separately verify the whole weight using
/// [`bernstein_bounds_hold`].
pub fn integrate_product(
    left: &PolynomialCells<'_>,
    right: &PolynomialCells<'_>,
    weight: Option<&PolynomialCells<'_>>,
    workspace: IntegralWorkspace<'_>,
) -> Result<Rational128, WideError> {
    let (start, end) = (left.knots[0], left.knots[left.cells.len()]);
    let same_domain = |cells: &PolynomialCells<'_>| {
        cells.knots[0] == start && cells.knots[cells.cells.len()] == end
    };
    if !same_domain(right) || weight.is_some_and(|cells| !same_domain(cells)) {
        return Err(WideError::InvalidDomain);
    }
    let (m, n) = (left.max_length(), right.max_length());
    if m == 0 || n == 0 || weight.is_some_and(|cells| cells.max_length() == 0) {
        return Ok(Q::ZERO);
    }
    if workspace.left.len() < m
        || workspace.right.len() < n
        || workspace.product.len() < product_count(m, n)?
        || weight.is_some_and(|cells| workspace.weight.len() < cells.max_length())
    {
        return Err(WideError::DimensionMismatch);
    }
    let mut current = start;
    let (mut i, mut j, mut k) = (0, 0, 0);
    let mut total = Q::ZERO;
    while current < end {
        let terminal = left.knots[i + 1]
            .min(right.knots[j + 1])
            .min(weight.map_or(end, |cells| cells.knots[k + 1]));
        let width = terminal.checked_sub(current)?;
        let p = transform(left, i, current, width, workspace.left)?;
        let q = transform(right, j, current, width, workspace.right)?;
        let product = &mut workspace.product[..product_count(p.len(), q.len())?];
        jet_product_into(p, q, product)?;
        let unweighted = [Q::ONE];
        let w = match weight {
            Some(cells) => transform(cells, k, current, width, workspace.weight)?,
            None => &unweighted,
        };
        total = total.checked_add(integrate_coefficients(product, w)?.checked_mul(width)?)?;
        if terminal == left.knots[i + 1] {
            i += 1;
        }
        if terminal == right.knots[j + 1] {
            j += 1;
        }
        if weight.is_some_and(|cells| terminal == cells.knots[k + 1]) {
            k += 1;
        }
        current = terminal;
    }
    Ok(total)
}

fn bounds(
    degree: usize,
    coefficient: impl Fn(usize) -> Result<Q, WideError>,
    lower: Q,
    upper: Q,
) -> Result<bool, WideError> {
    let constant = coefficient(0)?;
    for i in 0..=degree {
        let mut sum = constant;
        let mut ratio = Q::ONE;
        for j in 0..i {
            ratio = ratio.checked_mul(Q::new((i - j) as i128, (degree - j) as i128)?)?;
            sum = sum.checked_add(ratio.checked_mul(coefficient(j + 1)?)?)?;
        }
        if sum < lower || sum > upper {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Verify a sufficient whole-cell bound in the Bernstein basis. A false
/// result means this sufficient bound was inconclusive on the given cells.
pub fn bernstein_bounds_hold(
    cells: &PolynomialCells<'_>,
    lower: Rational128,
    upper: Rational128,
) -> Result<bool, WideError> {
    if lower > upper {
        return Err(WideError::InvalidDomain);
    }
    for &poly in cells.cells {
        let poly = active(poly);
        if !bounds(
            poly.len().saturating_sub(1),
            |i| Ok(poly.get(i).copied().unwrap_or(Q::ZERO)),
            lower,
            upper,
        )? {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Check continuity and a sufficient Bernstein bound on the actual
/// physical derivative. Success proves the stated global Lipschitz bound.
pub fn check_lipschitz(cells: &PolynomialCells<'_>, limit: Rational128) -> Result<bool, WideError> {
    if limit < Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    for (i, &poly) in cells.cells.iter().enumerate() {
        let poly = active(poly);
        if i > 0
            && eval_polynomial(cells.cells[i - 1], Q::ONE)?
                != poly.first().copied().unwrap_or(Q::ZERO)
        {
            return Ok(false);
        }
        if poly.len() < 2 {
            continue;
        }
        let width = cells.width(i)?;
        if !bounds(
            poly.len() - 2,
            |j| {
                poly[j + 1]
                    .checked_div(width)?
                    .checked_mul(Q::from_i128((j + 1) as i128))
            },
            limit.checked_neg()?,
            limit,
        )? {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Linear interpolation at the supplied point and the conditional Lipschitz
/// error allowance on a nondegenerate closed cell.
pub fn tent_interpolation_budget(
    bounds: [Rational128; 2],
    endpoint_values: [Rational128; 2],
    point: Rational128,
    lipschitz: Rational128,
) -> Result<(Rational128, Rational128), WideError> {
    let [a, b] = bounds;
    if a >= b || point < a || point > b || lipschitz < Q::ZERO {
        return Err(WideError::InvalidDomain);
    }
    let width = b.checked_sub(a)?;
    let t = point.checked_sub(a)?.checked_div(width)?;
    let complement = Q::ONE.checked_sub(t)?;
    let [left, right] = endpoint_values;
    let value = complement
        .checked_mul(left)?
        .checked_add(t.checked_mul(right)?)?;
    let error = t
        .checked_mul(complement)?
        .checked_mul(width)?
        .checked_mul(lipschitz)?;
    Ok((value, error.checked_add(error)?))
}

/// Pair an exact integer-grid tent with the canonical finite atom table.
/// `center` is the integer tent peak and the zero extensions are exact.
/// The variation is the sum of absolute weighted masses.
pub fn tent_pairing(table: &CanonicalAtoms<'_>, center: i128) -> Result<WeightedMass, WideError> {
    let (mut signed, mut variation) = (Q::ZERO, Q::ZERO);
    let lower = center.checked_sub(1).map(Q::from_i128);
    let upper = center.checked_add(1).map(Q::from_i128);
    let center = Q::from_i128(center);
    let first = lower.map_or(0, |bound| {
        table
            .entries()
            .partition_point(|atom| atom.coordinate <= bound)
    });
    let last = upper.map_or(table.entries().len(), |bound| {
        table
            .entries()
            .partition_point(|atom| atom.coordinate < bound)
    });
    for atom in &table.entries()[first..last] {
        let distance = if atom.coordinate < center {
            center.checked_sub(atom.coordinate)?
        } else {
            atom.coordinate.checked_sub(center)?
        };
        let term = Q::ONE.checked_sub(distance)?.checked_mul(atom.mass)?;
        signed = signed.checked_add(term)?;
        variation = if term < Q::ZERO {
            variation.checked_sub(term)?
        } else {
            variation.checked_add(term)?
        };
    }
    Ok(WeightedMass { signed, variation })
}

/// Construct a whole symmetric product Gram on the common cell domain.
/// An optional weight must pass the sufficient whole-cell Bernstein
/// nonnegativity test. If that test is inconclusive, return false before
/// writing the output. A late arithmetic failure invalidates output.
pub fn weighted_gram_into(
    fields: &[PolynomialCells<'_>],
    weight: Option<&PolynomialCells<'_>>,
    out: &mut [Rational128],
    workspace: IntegralWorkspace<'_>,
) -> Result<bool, WideError> {
    let n = fields.len();
    if out.len() != n.checked_mul(n).ok_or(WideError::Overflow)? {
        return Err(WideError::DimensionMismatch);
    }
    if let Some(first) = fields.first() {
        let domain = (first.knots.first(), first.knots.last());
        let agrees =
            |field: &PolynomialCells<'_>| (field.knots.first(), field.knots.last()) == domain;
        if fields.iter().any(|field| !agrees(field)) || weight.is_some_and(|field| !agrees(field)) {
            return Err(WideError::InvalidDomain);
        }
    }
    if let Some(weight) = weight {
        if !bernstein_bounds_hold(weight, Q::ZERO, Q::from_i128(i128::MAX))? {
            return Ok(false);
        }
    }
    let need = fields
        .iter()
        .map(PolynomialCells::max_length)
        .max()
        .unwrap_or(0);
    if need > 0
        && (workspace.left.len() < need
            || workspace.right.len() < need
            || workspace.product.len() < product_count(need, need)?
            || weight.is_some_and(|field| workspace.weight.len() < field.max_length()))
    {
        return Err(WideError::DimensionMismatch);
    }
    for (i, left) in fields.iter().enumerate() {
        for (j, right) in fields.iter().enumerate().skip(i) {
            let scratch = IntegralWorkspace {
                left: workspace.left,
                right: workspace.right,
                product: workspace.product,
                weight: workspace.weight,
            };
            let value = integrate_product(left, right, weight, scratch)?;
            out[i * n + j] = value;
            out[j * n + i] = value;
        }
    }
    Ok(true)
}
