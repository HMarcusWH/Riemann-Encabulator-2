//! Linear-memory dyadic action for an integer divided-difference matrix.
//!
//! The diagonal is supplied separately. Off the diagonal entry (i,j) is
//! `(psi[i] - psi[j]) / (i-j)`. Two linearly padded products implement
//! `diag(d)v + diag(psi) Hv - H diag(psi)v` with `H[i,j] = 1/(i-j)`.
use num_bigint::{BigInt as Z, BigUint};
use num_integer::Integer;
use num_traits::{One, Signed, Zero};

/// Maximum order of a divided-difference action, including both ends
/// of the centered basis for a spectral cutoff of 21,000.
pub const MAX_DIMENSION: usize = 2 * 21_000 + 1;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    Shape,
    Capacity,
    Budget,
    Mismatch,
}

/// The exact output lies in [(center-radius)/2^bits, (center+radius)/2^bits].
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Action {
    pub center: Vec<Z>,
    pub radius: Vec<Z>,
    pub bits: usize,
    pub work: usize,
}

// Shift each digit to a nonnegative value before packing. The digit size
// includes growth from all n products. Undo the two affine shifts with
// sliding sums on the central n coefficients. No cyclic wrap or carries.
fn pack(values: &[Z], bias: &Z, width: usize) -> BigUint {
    let mut bytes = vec![0; values.len() * width];
    for (x, slot) in values.iter().zip(bytes.chunks_exact_mut(width)) {
        let (_, v) = (x + bias).to_bytes_le();
        slot[..v.len()].copy_from_slice(&v);
    }
    BigUint::from_bytes_le(&bytes)
}
fn middle(kernel: &[Z], v: &[Z]) -> Vec<Z> {
    let n = v.len();
    let shift_h = Z::one() << kernel.iter().map(Z::bits).max().unwrap() as usize;
    let shift_v = Z::one() << v.iter().map(Z::bits).max().unwrap() as usize;
    let width =
        (shift_h.bits() as usize + shift_v.bits() as usize + n.ilog2() as usize + 1).div_ceil(8);
    let mut product = (pack(kernel, &shift_h, width) * pack(v, &shift_v, width)).to_bytes_le();
    product.resize((3 * n - 2) * width, 0);
    let constant = &shift_h * (v.iter().sum::<Z>() + &shift_v * n);
    let mut moving = kernel[..n].iter().sum::<Z>();
    let mut output = Vec::with_capacity(n);
    for i in 0..n {
        let start = (n - 1 + i) * width;
        let digit = Z::from(BigUint::from_bytes_le(&product[start..start + width]));
        output.push(digit - &constant - &shift_v * &moving);
        if i + 1 < n {
            moving += &kernel[i + n] - &kernel[i];
        }
    }
    output
}

/// Evaluate all coordinates. The bit bound applies to each scalar, including
/// the largest accumulated numerator. Packed digit storage is bounded by the
/// length and charged separately. No dense matrix is allocated.
///
/// ~~~
/// use num_bigint::BigInt as Z;
/// use riemann_encabulator_arbitrary_precision::secant::{action, review};
/// let d = [1,1,1].map(Z::from);
/// let psi = [-1,0,1].map(Z::from);
/// let v = [1,2,3].map(Z::from);
/// let r = action(&d,&psi,&v,64,256,10000).unwrap();
/// assert_eq!(r.center[0],Z::from(6)<<64);
/// review(&d,&psi,&v,64,256,10000,&r).unwrap();
/// ~~~
pub fn action(
    d: &[Z],
    psi: &[Z],
    v: &[Z],
    bits: usize,
    limit: usize,
    work: usize,
) -> Result<Action, Error> {
    let n = v.len();
    if n == 0 || n > MAX_DIMENSION || d.len() != n || psi.len() != n {
        return Err(Error::Shape);
    }
    if !(1..=512).contains(&bits) {
        return Err(Error::Capacity);
    }
    let scalar = d.iter().chain(psi).chain(v).map(Z::bits).max().unwrap() as usize;
    let precision = bits + 2 * scalar + n.ilog2() as usize + 6;
    if precision > limit.min(2048) {
        return Err(Error::Capacity);
    }
    let cost = n * (2 + n.ilog2() as usize) * precision.div_ceil(32) * 2;
    if work < cost {
        return Err(Error::Budget);
    }
    let unit = Z::one() << bits;
    let kernel: Vec<_> = (1 - n as i64..n as i64)
        .map(|t| {
            if t == 0 {
                Z::zero()
            } else {
                unit.div_floor(&Z::from(t))
            }
        })
        .collect();
    let w: Vec<_> = psi.iter().zip(v).map(|(p, x)| p * x).collect();
    let a = middle(&kernel, v);
    let b = middle(&kernel, &w);
    let center = (0..n)
        .map(|i| &unit * &d[i] * &v[i] + &psi[i] * &a[i] - &b[i])
        .collect();
    let norm = v.iter().map(Z::abs).sum::<Z>();
    let mixed = w.iter().map(Z::abs).sum::<Z>();
    let radius = psi.iter().map(|p| p.abs() * &norm + &mixed).collect();
    Ok(Action {
        center,
        radius,
        bits,
        work: cost,
    })
}

/// Check the action against the original three vectors and caller limits.
pub fn review(
    d: &[Z],
    psi: &[Z],
    v: &[Z],
    bits: usize,
    limit: usize,
    work: usize,
    result: &Action,
) -> Result<(), Error> {
    if &action(d, psi, v, bits, limit, work)? != result {
        return Err(Error::Mismatch);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn centered_basis_limit_precedes_multiplication() {
        let v = vec![Z::zero(); MAX_DIMENSION + 1];
        let good = &v[..MAX_DIMENSION];
        assert_eq!(action(good, good, good, 8, 256, 0), Err(Error::Budget));
        assert_eq!(action(&v, &v, &v, 8, 256, 0), Err(Error::Shape));
    }

    #[test]
    fn exact_small_products_and_budget_edges() {
        for n in 1..=32 {
            let d: Vec<_> = (0..n).map(|j| Z::from(j - 7)).collect();
            let psi: Vec<_> = (0..n).map(|j| Z::from(j * j - 9)).collect();
            let v: Vec<_> = (0..n).map(|j| Z::from(j % 7 - 4)).collect();
            let mut r = action(&d, &psi, &v, 73, 256, 1_000_000).unwrap();
            for i in 0..v.len() {
                let direct =
                    (0..v.len())
                        .filter(|&j| j != i)
                        .fold((&d[i] * &v[i]) << 73, |z, j| {
                            z + (&psi[i] - &psi[j])
                                * &v[j]
                                * (Z::one() << 73usize).div_floor(&(Z::from(i) - Z::from(j)))
                        });
                assert_eq!(direct, r.center[i]);
            }
            assert_eq!(
                action(&d, &psi, &v, 73, 256, r.work - 1),
                Err(Error::Budget)
            );
            assert_eq!(action(&d, &psi, &v, 73, 32, r.work), Err(Error::Capacity));
            r.radius[0] += 1;
            assert_eq!(
                review(&d, &psi, &v, 73, 256, r.work, &r),
                Err(Error::Mismatch)
            );
        }
    }
}
