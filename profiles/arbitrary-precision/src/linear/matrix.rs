//! Sparse rational matrices in the `encabulator/sparse-matrix-v1` form.

use super::LinearError;
use num_bigint::BigInt;
use num_integer::Integer;
use num_rational::BigRational;
use num_traits::{One, Signed, Zero};

/// Identifier written in canonical matrix bytes.
pub const SPARSE_MATRIX_FORMAT: &str = "encabulator/sparse-matrix-v1";

/// A rational matrix stored as sorted, unique, nonzero `(row, column, value)` triples.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct SparseMatrix {
    rows: usize,
    columns: usize,
    entries: Vec<(usize, usize, BigRational)>,
}

impl SparseMatrix {
    /// Validate triples in row-major order with no repeats, zeros or out-of-range indices.
    pub fn new(
        rows: usize,
        columns: usize,
        entries: Vec<(usize, usize, BigRational)>,
    ) -> Result<Self, LinearError> {
        let mut previous: Option<(usize, usize)> = None;
        for (row, column, value) in &entries {
            if *row >= rows || *column >= columns {
                return Err(LinearError::InvalidMatrix("entry index outside the shape"));
            }
            if value.is_zero() {
                return Err(LinearError::InvalidMatrix("stored entries must be nonzero"));
            }
            if previous.is_some_and(|p| p >= (*row, *column)) {
                return Err(LinearError::InvalidMatrix(
                    "entries must be sorted by row, then column, without repeats",
                ));
            }
            previous = Some((*row, *column));
        }
        Ok(Self {
            rows,
            columns,
            entries,
        })
    }

    /// Build from dense rows, dropping zeros.
    pub fn from_dense(rows: &[Vec<BigRational>]) -> Result<Self, LinearError> {
        let columns = rows.first().map_or(0, Vec::len);
        if rows.iter().any(|row| row.len() != columns) {
            return Err(LinearError::InvalidMatrix("rows differ in length"));
        }
        let entries = rows
            .iter()
            .enumerate()
            .flat_map(|(i, row)| {
                row.iter()
                    .enumerate()
                    .filter(|(_, v)| !v.is_zero())
                    .map(move |(j, v)| (i, j, v.clone()))
            })
            .collect();
        Self::new(rows.len(), columns, entries)
    }

    /// Build from integer columns given as dense vectors of equal length.
    pub fn from_columns(rows: usize, columns: &[Vec<BigRational>]) -> Result<Self, LinearError> {
        if columns.iter().any(|c| c.len() != rows) {
            return Err(LinearError::InvalidMatrix("columns differ in length"));
        }
        let mut entries = Vec::new();
        for i in 0..rows {
            for (j, column) in columns.iter().enumerate() {
                if !column[i].is_zero() {
                    entries.push((i, j, column[i].clone()));
                }
            }
        }
        Self::new(rows, columns.len(), entries)
    }

    pub const fn rows(&self) -> usize {
        self.rows
    }

    pub const fn columns(&self) -> usize {
        self.columns
    }

    pub fn entries(&self) -> &[(usize, usize, BigRational)] {
        &self.entries
    }

    pub fn nonzeros(&self) -> usize {
        self.entries.len()
    }

    /// Canonical JSON bytes. Values are reduced decimal strings "p" or "p/q" with q > 1.
    pub fn canonical(&self) -> String {
        let mut out = format!(
            "{{\"format\":\"{SPARSE_MATRIX_FORMAT}\",\"rows\":{},\"columns\":{},\"entries\":[",
            self.rows, self.columns
        );
        for (k, (i, j, v)) in self.entries.iter().enumerate() {
            if k > 0 {
                out.push(',');
            }
            out.push_str(&format!("[{i},{j},\"{}\"]", rational_text(v)));
        }
        out.push_str("]}");
        out
    }

    pub fn transpose(&self) -> Self {
        let mut entries: Vec<_> = self
            .entries
            .iter()
            .map(|(i, j, v)| (*j, *i, v.clone()))
            .collect();
        entries.sort_by_key(|e| (e.0, e.1));
        Self {
            rows: self.columns,
            columns: self.rows,
            entries,
        }
    }

    /// Keep the listed columns in the given order.
    pub fn select_columns(&self, keep: &[usize]) -> Result<Self, LinearError> {
        let mut position = vec![usize::MAX; self.columns];
        for (new, &old) in keep.iter().enumerate() {
            if old >= self.columns || position[old] != usize::MAX {
                return Err(LinearError::InvalidMatrix(
                    "column selection repeats or leaves the shape",
                ));
            }
            position[old] = new;
        }
        let mut entries: Vec<_> = self
            .entries
            .iter()
            .filter(|(_, j, _)| position[*j] != usize::MAX)
            .map(|(i, j, v)| (*i, position[*j], v.clone()))
            .collect();
        entries.sort_by_key(|e| (e.0, e.1));
        Self::new(self.rows, keep.len(), entries)
    }

    /// Append dense columns on the right.
    pub fn append_columns(&self, extra: &[Vec<BigRational>]) -> Result<Self, LinearError> {
        if extra.iter().any(|c| c.len() != self.rows) {
            return Err(LinearError::InvalidMatrix(
                "appended columns differ in length",
            ));
        }
        let mut entries = self.entries.clone();
        for (k, column) in extra.iter().enumerate() {
            for (i, v) in column.iter().enumerate() {
                if !v.is_zero() {
                    entries.push((i, self.columns + k, v.clone()));
                }
            }
        }
        entries.sort_by_key(|e| (e.0, e.1));
        Self::new(self.rows, self.columns + extra.len(), entries)
    }

    /// Each row multiplied by the least common multiple of its denominators.
    /// Row scaling preserves rank, kernel and the solution set of a scaled system.
    pub fn integer_rows(&self) -> (Vec<Vec<(usize, BigInt)>>, Vec<BigInt>) {
        let mut scale = vec![BigInt::one(); self.rows];
        for (i, _, v) in &self.entries {
            if !v.denom().is_one() {
                scale[*i] = scale[*i].lcm(v.denom());
            }
        }
        let mut rows = vec![Vec::new(); self.rows];
        for (i, j, v) in &self.entries {
            rows[*i].push((*j, scaled_numerator(v, &scale[*i])));
        }
        (rows, scale)
    }

    /// Exact product with a dense rational vector.
    pub fn apply(&self, x: &[BigRational]) -> Vec<BigRational> {
        let mut out = vec![BigRational::zero(); self.rows];
        for (i, j, v) in &self.entries {
            if !x[*j].is_zero() {
                add_product(&mut out[*i], v, &x[*j]);
            }
        }
        out
    }

    /// Exact product yᵀA with a dense rational vector of length `rows`.
    pub fn apply_left(&self, y: &[BigRational]) -> Vec<BigRational> {
        let mut out = vec![BigRational::zero(); self.columns];
        for (i, j, v) in &self.entries {
            if !y[*i].is_zero() {
                add_product(&mut out[*j], v, &y[*i]);
            }
        }
        out
    }

    /// Largest absolute numerator or denominator bit length, for budgets.
    pub fn max_bits(&self) -> u64 {
        self.entries
            .iter()
            .map(|(_, _, v)| v.numer().bits().max(v.denom().bits()))
            .max()
            .unwrap_or(0)
    }
}

/// Reduced decimal text "p" or "p/q".
pub fn rational_text(v: &BigRational) -> String {
    if v.denom().is_one() {
        v.numer().to_string()
    } else {
        format!("{}/{}", v.numer(), v.denom())
    }
}

/// Parse reduced decimal text "p" or "p/q" with q > 1, as written by [`rational_text`].
pub fn parse_rational(text: &str, max_bits: u64) -> Result<BigRational, LinearError> {
    let (numerator, denominator) = match text.split_once('/') {
        Some((n, d)) => (n, Some(d)),
        None => (text, None),
    };
    let integer = |part: &str, signed: bool| -> Result<BigInt, LinearError> {
        let digits = if signed {
            part.strip_prefix('-').unwrap_or(part)
        } else {
            part
        };
        let canonical = !digits.is_empty()
            && digits.bytes().all(|b| b.is_ascii_digit())
            && (digits == "0" || !digits.starts_with('0'))
            && !(part.starts_with('-') && digits == "0");
        if !canonical {
            return Err(LinearError::InvalidMatrix(
                "values must be canonical decimal integers or reduced fractions",
            ));
        }
        // Three bits per digit is a lower bound on the magnitude.
        if (digits.len() as u64).saturating_sub(1).saturating_mul(3) >= max_bits {
            return Err(LinearError::Capacity);
        }
        let value: BigInt = part
            .parse()
            .map_err(|_| LinearError::InvalidMatrix("invalid integer"))?;
        if value.bits() > max_bits {
            return Err(LinearError::Capacity);
        }
        Ok(value)
    };
    let n = integer(numerator, true)?;
    let Some(d) = denominator else {
        return Ok(BigRational::from_integer(n));
    };
    let d = integer(d, false)?;
    if d <= BigInt::one() || !n.gcd(&d).is_one() {
        return Err(LinearError::InvalidMatrix(
            "fractions must be reduced with a denominator above 1",
        ));
    }
    Ok(BigRational::new_raw(n, d))
}

// Exact sparse products often have integer coefficients. Avoid the
// fraction cross-cancellation gcds when both denominators are one.
pub(super) fn add_product(sum: &mut BigRational, a: &BigRational, b: &BigRational) {
    if a.denom().is_one() && b.denom().is_one() {
        let product = a.numer() * b.numer();
        if sum.denom().is_one() {
            *sum = BigRational::from_integer(sum.numer() + product);
        } else {
            *sum += product;
        }
    } else {
        *sum += a * b;
    }
}

// Integer presentations are common. Scaling by the stored denominator
// just copies the numerator, even for a non-integral entry.
fn scaled_numerator(v: &BigRational, scale: &BigInt) -> BigInt {
    if scale == v.denom() {
        v.numer().clone()
    } else {
        v.numer() * (scale / v.denom())
    }
}

/// Least common denominator of a vector and its integer multiple.
pub fn integer_vector(v: &[BigRational]) -> (Vec<BigInt>, BigInt) {
    let mut d = BigInt::one();
    for x in v {
        if !x.denom().is_one() {
            d = d.lcm(x.denom());
        }
    }
    let ints = v.iter().map(|x| scaled_numerator(x, &d)).collect();
    (ints, d)
}

/// Sparse `(index, value)` form of a dense vector.
pub fn sparse_vector(v: &[BigRational]) -> Vec<(usize, BigRational)> {
    v.iter()
        .enumerate()
        .filter(|(_, x)| !x.is_zero())
        .map(|(i, x)| (i, x.clone()))
        .collect()
}

/// Dense vector from sorted unique `(index, value)` pairs.
pub fn dense_vector(
    length: usize,
    pairs: &[(usize, BigRational)],
) -> Result<Vec<BigRational>, LinearError> {
    let mut out = vec![BigRational::zero(); length];
    let mut previous = None;
    for (i, v) in pairs {
        if *i >= length || previous.is_some_and(|p| p >= *i) || v.is_zero() {
            return Err(LinearError::InvalidMatrix(
                "vector entries must be sorted, unique, nonzero and in range",
            ));
        }
        previous = Some(*i);
        out[*i] = v.clone();
    }
    Ok(out)
}

/// The sign-normalised absolute value used for sizes in reports.
pub fn bit_length(v: &BigRational) -> u64 {
    v.numer().abs().bits().max(v.denom().bits())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn q(n: i64, d: i64) -> BigRational {
        BigRational::new(n.into(), d.into())
    }

    #[test]
    fn canonical_text_and_validation() {
        let m = SparseMatrix::new(2, 3, vec![(0, 1, q(-2, 3)), (1, 0, q(4, 1))]).unwrap();
        assert_eq!(
            m.canonical(),
            "{\"format\":\"encabulator/sparse-matrix-v1\",\"rows\":2,\"columns\":3,\
             \"entries\":[[0,1,\"-2/3\"],[1,0,\"4\"]]}"
        );
        assert!(SparseMatrix::new(2, 2, vec![(1, 0, q(1, 1)), (0, 0, q(1, 1))]).is_err());
        assert!(SparseMatrix::new(2, 2, vec![(0, 0, q(0, 1))]).is_err());
        assert!(SparseMatrix::new(2, 2, vec![(0, 2, q(1, 1))]).is_err());
        let (rows, scale) = m.integer_rows();
        assert_eq!(scale, vec![BigInt::from(3), BigInt::from(1)]);
        assert_eq!(rows[0], vec![(1, BigInt::from(-2))]);
    }

    #[test]
    fn parse_rejects_noncanonical_values() {
        assert_eq!(parse_rational("-7/4", 64).unwrap(), q(-7, 4));
        for bad in ["", "+1", "01", "-0", "2/4", "1/1", "1/-2", "1/0", "x"] {
            assert!(parse_rational(bad, 64).is_err(), "{bad}");
        }
        assert_eq!(
            parse_rational("340282366920938463463374607431768211456", 64),
            Err(LinearError::Capacity)
        );
    }
}
