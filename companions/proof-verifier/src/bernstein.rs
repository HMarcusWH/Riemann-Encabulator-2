//! Exact positivity on [-1,1] for the bounds rule. A certificate provides a
//! factorization and a subdivision shape. Every leaf coefficient is recomputed.
use crate::arithmetic::{integer, Arithmetic, Scalar, Vector};
use crate::wire::{array, fields, index, string, MAX_DIMENSION};
use crate::{require, Result, Status, VerificationError};
use num_traits::{One, Signed, Zero};
use serde_json::Value;

const TREE_NODES: usize = 4095;
const TREE_DEPTH: usize = 30;

// Chebyshev coefficients, binomial coefficients and powers of two below
// depend only on the bounded degree. They fit in i32 through degree 23.
const _: () = assert!(MAX_DIMENSION <= 24);

pub(crate) fn check(coeffs: &[Scalar], witness: &Value, a: &mut Arithmetic) -> Result<()> {
    require(
        coeffs[0].is_one(),
        Status::Rejected,
        "constant coefficient must equal one",
    )?;
    let [kind, left, right, square, residual, tree] = fields(
        witness,
        ["kind", "left", "right", "square", "residual", "tree"],
    )?;
    require(
        string(kind)? == "bernsteinV1",
        Status::Unsupported,
        "unknown boundary proof",
    )?;
    let (left, right) = (index(left)?, index(right)?);
    let len = array(square)?.len();
    let d = coeffs.len();
    require(
        left < d && right < d && (1..=d).contains(&len),
        Status::InvalidInput,
        "invalid boundary factor shape",
    )?;
    let removed = left + right + 2 * (len - 1);
    require(
        removed < d,
        Status::InvalidInput,
        "boundary factors exceed degree",
    )?;
    let square = a.vector(square, len)?;
    require(
        !square[len - 1].is_zero(),
        Status::InvalidInput,
        "square factor has trailing zero",
    )?;
    let residual = a.vector(residual, d - removed)?;
    let bits = string(tree)?.as_bytes();
    require(
        bits.len() <= TREE_NODES,
        Status::ResourceLimit,
        "Bernstein tree length exceeded",
    )?;
    require(
        !bits.is_empty() && bits.iter().all(|c| matches!(c, b'0' | b'1')),
        Status::InvalidInput,
        "expected a binary subdivision tree",
    )?;

    // P(x) = (1+x)^left (1-x)^right S(x)^2 R(x). Only R needs a cover.
    let p = power_basis(coeffs, a)?;
    let mut product = convolve(&square, &square, a)?;
    product = convolve(&product, &residual, a)?;
    for (count, sign) in [(left, 1), (right, -1)] {
        let factor = [integer(1), integer(sign)];
        for _ in 0..count {
            product = convolve(&product, &factor, a)?;
        }
    }
    require(
        product == p,
        Status::Rejected,
        "incorrect boundary factorization",
    )?;
    let controls = bernstein_basis(&residual, a)?;
    cover(bits, controls, a)
}

// Expand sum a_j T_j(x) via T_0=1, T_1=x and T_{j+1}=2x T_j - T_{j-1}.
fn power_basis(coeffs: &[Scalar], a: &mut Arithmetic) -> Result<Vector> {
    let mut out = vec![Scalar::zero(); coeffs.len()];
    let (mut prev, mut cur) = (vec![1], vec![0, 1]);
    for (j, weight) in coeffs.iter().enumerate() {
        if j >= 2 {
            let mut next = vec![0; j + 1];
            for (k, &v) in cur.iter().enumerate() {
                next[k + 1] = 2 * v;
            }
            for (k, &v) in prev.iter().enumerate() {
                next[k] -= v;
            }
            (prev, cur) = (cur, next);
        }
        let row = if j == 0 { &prev } else { &cur };
        for (sum, &c) in out.iter_mut().zip(row) {
            let term = a.mul(weight, &integer(c))?;
            *sum = a.add(sum, &term)?;
        }
    }
    Ok(out)
}

fn convolve(x: &[Scalar], y: &[Scalar], a: &mut Arithmetic) -> Result<Vector> {
    let mut out = vec![Scalar::zero(); x.len() + y.len() - 1];
    for (i, xi) in x.iter().enumerate() {
        for (j, yj) in y.iter().enumerate() {
            let term = a.mul(xi, yj)?;
            out[i + j] = a.add(&out[i + j], &term)?;
        }
    }
    Ok(out)
}

// Substitute x=2t-1. In degree n the Bernstein coefficients of t^k are
// binom(i,k) / binom(n,k) for i>=k, zero otherwise.
fn bernstein_basis(residual: &[Scalar], a: &mut Arithmetic) -> Result<Vector> {
    let n = residual.len() - 1;
    let mut choose = vec![vec![1]];
    for j in 1..=n {
        let mut row = vec![1; j + 1];
        for (k, pair) in choose[j - 1].windows(2).enumerate() {
            row[k + 1] = pair[0] + pair[1];
        }
        choose.push(row);
    }
    let mut coeffs = Vec::with_capacity(n + 1);
    for k in 0..=n {
        let mut sum = Scalar::zero();
        for j in k..=n {
            let factor = if (j - k) % 2 == 0 {
                choose[j][k]
            } else {
                -choose[j][k]
            };
            let term = a.mul(&residual[j], &integer(factor))?;
            sum = a.add(&sum, &term)?;
        }
        coeffs.push(a.mul(&integer(1 << k), &sum)?);
    }
    let mut out = Vec::with_capacity(n + 1);
    for row in &choose {
        let mut sum = Scalar::zero();
        for (k, &c) in row.iter().enumerate() {
            let num = a.mul(&coeffs[k], &integer(c))?;
            let term = a.div(&num, &integer(choose[n][k]))?;
            sum = a.add(&sum, &term)?;
        }
        out.push(sum);
    }
    Ok(out)
}

fn cover(bits: &[u8], controls: Vector, a: &mut Arithmetic) -> Result<()> {
    let mut pending = vec![(controls, 0)];
    let two = integer(2);
    for &bit in bits {
        a.tick()?;
        let (mut row, depth) = pending.pop().ok_or_else(|| {
            VerificationError::new(Status::InvalidInput, "trailing Bernstein subtree")
        })?;
        if bit == b'0' {
            require(
                row.iter().all(|v| !v.is_negative()),
                Status::Rejected,
                "negative Bernstein control",
            )?;
            continue;
        }
        require(
            depth < TREE_DEPTH,
            Status::ResourceLimit,
            "Bernstein subdivision depth exceeded",
        )?;
        // De Casteljau at t=1/2. Keep the two edges of the triangle and
        // discard each interior row. Preorder visits the left child first.
        let mut left = Vec::with_capacity(row.len());
        let mut right = Vec::with_capacity(row.len());
        while !row.is_empty() {
            left.push(row[0].clone());
            right.push(row[row.len() - 1].clone());
            for i in 0..row.len() - 1 {
                let sum = a.add(&row[i], &row[i + 1])?;
                row[i] = a.div(&sum, &two)?;
            }
            row.pop();
        }
        right.reverse();
        pending.push((right, depth + 1));
        pending.push((left, depth + 1));
    }
    require(
        pending.is_empty(),
        Status::InvalidInput,
        "incomplete Bernstein cover",
    )
}
