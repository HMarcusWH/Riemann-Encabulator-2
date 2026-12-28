//! Row-major integral matrices. Carry the column count even for a zero target.
use super::*;
use num_rational::BigRational;

pub(super) fn integer(v: &V, bits: usize) -> R<Z> {
    let text = v.as_str().ok_or("expected a decimal integer string")?;
    need(text.len() <= 1235, "budget")?;
    let x = text.parse::<Z>().map_err(|_| "invalid integer")?;
    need(x.to_string() == text, "noncanonical integer")?;
    bounded(&x, bits)?;
    Ok(x)
}

pub(super) fn bounded(x: &Z, bits: usize) -> R<()> {
    need(x.bits() <= bits.min(4096) as u64, "budget")
}

pub(super) fn vector(v: &V, n: usize, bits: usize) -> R<Vec<Z>> {
    let xs = array(v)?;
    need(xs.len() == n, "vector dimension")?;
    xs.iter().map(|x| integer(x, bits)).collect()
}

pub(super) fn encode(xs: &[Z]) -> V {
    json!(xs.iter().map(Z::to_string).collect::<Vec<_>>())
}

pub(super) fn rows(data: &[Vec<Z>]) -> V {
    V::Array(data.iter().map(|x| encode(x)).collect())
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub(super) struct Mat {
    data: Vec<Vec<Z>>,
    cols: usize,
}

impl Mat {
    pub fn parse(v: &V, m: usize, n: usize, bits: usize) -> R<Self> {
        let a = array(v)?;
        need(a.len() == m, "matrix row count")?;
        Ok(Self {
            data: a.iter().map(|r| vector(r, n, bits)).collect::<R<_>>()?,
            cols: n,
        })
    }
    pub fn zero(m: usize, n: usize) -> Self {
        Self {
            data: vec![vec![Z::zero(); n]; m],
            cols: n,
        }
    }
    pub fn identity(n: usize) -> Self {
        let mut a = Self::zero(n, n);
        for (i, row) in a.data.iter_mut().enumerate() {
            row[i] = Z::one();
        }
        a
    }
    pub fn column(v: &[Z]) -> Self {
        Self {
            data: v.iter().map(|x| vec![x.clone()]).collect(),
            cols: 1,
        }
    }
    pub fn row(v: &[Z]) -> Self {
        Self {
            data: vec![v.to_vec()],
            cols: v.len(),
        }
    }
    pub fn dense(&self) -> &[Vec<Z>] {
        &self.data
    }
    pub fn into_dense(self) -> Vec<Vec<Z>> {
        self.data
    }
    pub fn nrows(&self) -> usize {
        self.data.len()
    }
    pub fn ncols(&self) -> usize {
        self.cols
    }
    pub fn json(&self) -> V {
        rows(&self.data)
    }
    pub fn sparse(&self) -> R<lin::SparseMatrix> {
        let entries = self
            .data
            .iter()
            .enumerate()
            .flat_map(|(i, row)| {
                row.iter()
                    .enumerate()
                    .filter(|(_, x)| !x.is_zero())
                    .map(move |(j, x)| (i, j, BigRational::from_integer(x.clone())))
            })
            .collect();
        lin::SparseMatrix::new(self.nrows(), self.cols, entries).map_err(|e| e.to_string())
    }
    pub fn submatrix(&self, ri: &[usize], ci: &[usize]) -> Self {
        Self {
            data: ri
                .iter()
                .map(|&i| ci.iter().map(|&j| self.data[i][j].clone()).collect())
                .collect(),
            cols: ci.len(),
        }
    }
    /// Install a square change of basis at the specified original coordinates.
    pub fn embed(&mut self, idx: &[usize], a: &[Vec<Z>]) {
        for (&i, row) in idx.iter().zip(a) {
            for (&j, x) in idx.iter().zip(row) {
                self.data[i][j] = x.clone();
            }
        }
    }
    pub fn filtered(&self, from: &[i64], to: &[i64]) -> bool {
        self.nrows() == to.len()
            && self.cols == from.len()
            && self
                .data
                .iter()
                .zip(to)
                .all(|(row, y)| row.iter().zip(from).all(|(a, x)| a.is_zero() || x <= y))
    }
    pub fn mul(&self, rhs: &Self, b: &mut Meter) -> R<Self> {
        need(self.cols == rhs.nrows(), "incompatible product")?;
        b.charge(self.nrows() * self.cols * rhs.cols)?;
        let mut product = Self::zero(self.nrows(), rhs.cols);
        for (out, left) in product.data.iter_mut().zip(&self.data) {
            for (a, row) in left.iter().zip(&rhs.data) {
                if a.is_zero() {
                    continue;
                }
                for (y, x) in out.iter_mut().zip(row) {
                    if !x.is_zero() {
                        *y += a * x;
                    }
                }
            }
            for x in out {
                bounded(x, b.max_bits)?;
            }
        }
        Ok(product)
    }
    pub fn sub(mut self, rhs: &Self, b: &mut Meter) -> R<Self> {
        need(
            self.nrows() == rhs.nrows() && self.cols == rhs.cols,
            "incompatible difference",
        )?;
        b.charge(self.nrows() * self.cols)?;
        for (x, y) in self
            .data
            .iter_mut()
            .flatten()
            .zip(rhs.data.iter().flatten())
        {
            *x -= y;
            bounded(x, b.max_bits)?;
        }
        Ok(self)
    }
    /// A filtered pivot after same-weight Smith normalization is lower
    /// unitriangular. Forward substitution is integral even across long gaps.
    pub fn inverse_unit_lower(&self, b: &mut Meter) -> R<Self> {
        let n = self.nrows();
        need(n == self.cols, "nonsquare pivot")?;
        b.charge(n * n * n)?;
        let mut inverse = Self::identity(n);
        for (i, row) in self.data.iter().enumerate() {
            need(
                row[i].is_one() && row[i + 1..].iter().all(Zero::is_zero),
                "pivot not lower unitriangular",
            )?;
            let (done, tail) = inverse.data.split_at_mut(i);
            for (x, prev) in row.iter().zip(done.iter()) {
                if x.is_zero() {
                    continue;
                }
                for (y, a) in tail[0].iter_mut().zip(prev) {
                    *y -= x * a;
                }
            }
            for x in &tail[0] {
                bounded(x, b.max_bits)?;
            }
        }
        Ok(inverse)
    }
    pub fn is_zero(&self) -> bool {
        self.data.iter().flatten().all(Zero::is_zero)
    }
}
