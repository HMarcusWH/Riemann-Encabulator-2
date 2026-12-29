//! Selection for an automatic (zero prescribed rank) causal input. All
//! coordinates refer to one validated matrix in its original ordering.
use super::*;

fn combinations(n: usize, p: usize) -> Vec<Vec<usize>> {
    let mut sets: Vec<_> = (1usize..1 << n)
        .filter(|mask| mask.count_ones() as usize == p)
        .map(|mask| (0..n).filter(|i| mask & (1 << i) != 0).collect::<Vec<_>>())
        .collect();
    // Numeric mask order would test [1, 2] before [0, 3].
    sets.sort_unstable();
    sets
}

fn pivot_first(selected: &[usize], n: usize) -> Vec<usize> {
    let mut order = selected.to_vec();
    order.extend((0..n).filter(|i| !selected.contains(i)));
    order
}

fn mask(indices: &[usize]) -> usize {
    indices.iter().fold(0, |m, i| m | (1 << i))
}

/// Memoize constant determinants within a single pivot search. Source and
/// original row/column order are immutable while the table exists. At most
/// 2^7 × 2^7 slots, with only equal-cardinality pairs actually populated.
struct Minors<'a> {
    matrix: &'a Matrix,
    values: Vec<Option<Z>>,
}

impl<'a> Minors<'a> {
    fn new(matrix: &'a Matrix) -> Self {
        Self {
            matrix,
            values: vec![None; 1 << (matrix.width + matrix.rows.len())],
        }
    }

    fn at_zero(&mut self, rows: usize, cols: usize) -> Z {
        let index = (rows << self.matrix.width) | cols;
        if let Some(value) = self.values[index].as_ref() {
            return value.clone();
        }
        let i = rows.trailing_zeros() as usize;
        let mut det = Z::zero();
        let mut remaining = cols;
        let mut positive = true;
        while remaining != 0 {
            let j = remaining.trailing_zeros() as usize;
            let coefficient = self.matrix.rows[i][j].coefficient(0);
            if !coefficient.is_zero() {
                let v = if rows.is_power_of_two() {
                    coefficient
                } else {
                    coefficient * self.at_zero(rows & (rows - 1), cols ^ (1 << j))
                };
                if positive {
                    det += v
                } else {
                    det -= v
                }
            }
            positive = !positive;
            remaining &= remaining - 1;
        }
        self.values[index] = Some(det.clone());
        det
    }
}

impl Input {
    pub(super) fn choose(&mut self, choice: &Value) -> Result<()> {
        let (x, y) = (self.d.width, self.d.rows.len());
        let index = |z: &Value, n: usize| {
            z.as_u64()
                .filter(|v| *v < n as u64)
                .map(|v| v as usize)
                .ok_or_else(|| "invalid pivot coordinate".to_owned())
        };
        if let Some(pair) = choice.as_array() {
            require(pair.len() == 2, "scalar pivot arity")?;
            self.d.rows.swap(0, index(&pair[0], y)?);
            let col = index(&pair[1], x)?;
            for row in &mut self.d.rows {
                row.swap(0, col);
            }
            self.p = 1;
        } else {
            let axes = |a: &Value, n: usize| -> Result<Vec<usize>> {
                let v = array(a)?
                    .iter()
                    .map(|z| index(z, n))
                    .collect::<Result<Vec<_>>>()?;
                require(
                    v.len() >= 2 && v.windows(2).all(|w| w[0] < w[1]),
                    "invalid pivot order",
                )?;
                Ok(v)
            };
            let rows = axes(&choice["rows"], y)?;
            let cols = axes(&choice["columns"], x)?;
            require(
                rows.len() == cols.len() && choice == &json!({"rows":rows,"columns":cols}),
                "invalid block",
            )?;
            self.p = rows.len();
            let order = pivot_first(&cols, x);
            self.d.rows = pivot_first(&rows, y)
                .into_iter()
                .map(|r| order.iter().map(|&c| self.d.rows[r][c].clone()).collect())
                .collect();
        }
        Ok(())
    }

    /// In source proofs a legal minor can still leave an unrecognized
    /// residual. Resume after that minor, in the same order as select().
    /// Return at most one more proposal than can fit in the attempt budget.
    pub(crate) fn alternatives(&self, after: Option<&Value>, limit: usize) -> Vec<Value> {
        if self.p != 0 || limit == 0 {
            return vec![];
        }
        let mut out = Vec::new();
        let mut passed = after.is_none();
        let mut visit = |candidate: Value| {
            if passed {
                out.push(candidate);
            } else {
                passed = after == Some(&candidate);
            }
            out.len() == limit
        };
        let (x, y) = (self.d.width, self.d.rows.len());
        for (i, row) in self.d.rows.iter().enumerate() {
            for (j, a) in row.iter().enumerate() {
                if a.coefficient(0).abs().is_one()
                    && (!self.finite_support || a.0.len() == 1)
                    && visit(json!([i, j]))
                {
                    return out;
                }
            }
        }
        let mut minors = Minors::new(&self.d);
        let polynomial = self.finite_support && self.d.length() > 1;
        for p in 2..=x.min(y) {
            let columns = combinations(x, p);
            for rows in combinations(y, p) {
                for cols in &columns {
                    let (r, c) = (mask(&rows), mask(cols));
                    if minors.at_zero(r, c).abs().is_one()
                        && (!polynomial || self.d.minor(r, c).0.len() == 1)
                        && visit(json!({"rows":rows,"columns":cols}))
                    {
                        return out;
                    }
                }
            }
        }
        out
    }

    /// Preserve the v1 scalar swaps and the stable order outside a block.
    /// No selected pivot is trusted across a construction/replay boundary.
    pub(super) fn select(&mut self) -> Option<Value> {
        #[cfg(test)]
        crate::ic::measurements::SEARCHES.set(crate::ic::measurements::SEARCHES.get() + 1);
        let pick = self.alternatives(None, 1).pop()?;
        self.choose(&pick).ok()?;
        Some(pick)
    }
}
