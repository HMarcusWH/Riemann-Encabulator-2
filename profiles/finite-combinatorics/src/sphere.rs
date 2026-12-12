//! Exact counts for equal-squared-norm buckets in a finite integer box.

use core::fmt;

/// Resource ceilings for one exact count certificate and an individual unrank.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SphereBudget {
    pub table_entries: usize,
    pub transition_checks: usize,
    pub count_bits: u32,
}

/// A domain, resource or arithmetic failure in the sphere computation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SphereError {
    InvalidParameters,
    ModulusTooSmall { required: u128, supplied: u128 },
    BudgetExceeded { required: SphereBudget },
    Shape { expected: usize, supplied: usize },
    RankOutOfRange,
    Capacity,
}

impl fmt::Display for SphereError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::InvalidParameters => out.write_str("sphere parameters must be positive"),
            Self::ModulusTooSmall { required, supplied } => {
                write!(out, "cyclic modulus {supplied} is below {required}")
            }
            Self::BudgetExceeded { required } => write!(out, "sphere budget below {required:?}"),
            Self::Shape { expected, supplied } => {
                write!(out, "expected {expected} entries, got {supplied}")
            }
            Self::RankOutOfRange => out.write_str("rank outside the selected sphere"),
            Self::Capacity => out.write_str("sphere arithmetic capacity exceeded"),
        }
    }
}

impl core::error::Error for SphereError {}

/// A finite integer box `[0, alphabet-1]^dimension` and its checked budgets.
///
/// The target cyclic group is `Z/modulus`. Its modulus must cover all
/// integers below `(max_ratio * alphabet)^dimension`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SpherePlan {
    dimension: usize,
    alphabet: usize,
    radix: u128,
    max_square: usize,
    row_width: usize,
    packed: bool,
    box_count: u128,
    budget: SphereBudget,
}

fn checked_power(mut base: u128, mut exponent: usize) -> Option<u128> {
    let mut result = 1u128;
    while exponent != 0 {
        if exponent % 2 == 1 {
            result = result.checked_mul(base)?;
        }
        exponent /= 2;
        if exponent != 0 {
            base = base.checked_mul(base)?;
        }
    }
    Some(result)
}

fn packed_extent(rows: usize, max_square: usize) -> Option<usize> {
    if max_square == 0 || rows == 0 {
        return Some(rows);
    }
    let pairs = if rows % 2 == 0 {
        (rows / 2).checked_mul(rows - 1)?
    } else {
        rows.checked_mul(rows / 2)?
    };
    pairs.checked_mul(max_square)?.checked_add(rows)
}

impl SpherePlan {
    /// Validate the domain and preflight all bit, storage and transition costs.
    pub fn new(
        dimension: usize,
        alphabet: usize,
        max_ratio: u128,
        modulus: u128,
        budget: SphereBudget,
    ) -> Result<Self, SphereError> {
        Self::with_layout(dimension, alphabet, max_ratio, modulus, budget, false)
    }

    /// Validate a packed count layout whose row at dimension `d` holds
    /// exactly `d * (alphabet - 1)^2 + 1` entries. Omitted suffix entries
    /// are provably zero. This layout is distinct from the full-size table.
    pub fn new_packed(
        dimension: usize,
        alphabet: usize,
        max_ratio: u128,
        modulus: u128,
        budget: SphereBudget,
    ) -> Result<Self, SphereError> {
        Self::with_layout(dimension, alphabet, max_ratio, modulus, budget, true)
    }

    fn with_layout(
        dimension: usize,
        alphabet: usize,
        max_ratio: u128,
        modulus: u128,
        budget: SphereBudget,
        packed: bool,
    ) -> Result<Self, SphereError> {
        if dimension == 0 || alphabet == 0 || max_ratio == 0 || modulus == 0 {
            return Err(SphereError::InvalidParameters);
        }
        let capacity = SphereError::Capacity;
        let radix = max_ratio.checked_mul(alphabet as u128).ok_or(capacity)?;
        let bound = checked_power(radix, dimension).ok_or(capacity)?;
        if modulus < bound {
            return Err(SphereError::ModulusTooSmall {
                required: bound,
                supplied: modulus,
            });
        }

        let max_digit = alphabet - 1;
        let max_square = max_digit.checked_mul(max_digit).ok_or(capacity)?;
        let max_norm = max_square.checked_mul(dimension).ok_or(capacity)?;
        let row_width = max_norm.checked_add(1).ok_or(capacity)?;
        let rows = dimension.checked_add(1).ok_or(capacity)?;
        let table_entries = if packed {
            packed_extent(rows, max_square)
        } else {
            rows.checked_mul(row_width)
        }
        .ok_or(capacity)?;
        let target_slots = if packed {
            table_entries - 1
        } else {
            dimension.checked_mul(row_width).ok_or(capacity)?
        };
        let transition_checks = target_slots.checked_mul(alphabet).ok_or(capacity)?;
        let box_count = checked_power(alphabet as u128, dimension).ok_or(capacity)?;
        let required = SphereBudget {
            table_entries,
            transition_checks,
            count_bits: u128::BITS - box_count.leading_zeros(),
        };
        if required.table_entries > budget.table_entries
            || required.transition_checks > budget.transition_checks
            || required.count_bits > budget.count_bits
        {
            return Err(SphereError::BudgetExceeded { required });
        }

        Ok(Self {
            dimension,
            alphabet,
            radix,
            max_square,
            row_width,
            packed,
            box_count,
            budget: required,
        })
    }

    fn row_start(self, dimension: usize) -> usize {
        if self.packed {
            packed_extent(dimension, self.max_square).expect("preflighted table extent")
        } else {
            dimension * self.row_width
        }
    }

    /// Return the exact table extent and upper bounds on recurrence work and
    /// cardinality width. One unrank takes at most `dimension * alphabet`
    /// transition checks, within the same bound.
    pub const fn cost(self) -> SphereBudget {
        self.budget
    }

    /// Return a guaranteed lower bound for the largest bucket's cardinality.
    pub fn pigeonhole_lower_bound(self) -> u128 {
        self.box_count.div_ceil(self.row_width as u128)
    }

    fn check_table_shape(self, table: &[u128]) -> Result<(), SphereError> {
        let expected = self.budget.table_entries;
        if table.len() == expected {
            Ok(())
        } else {
            Err(SphereError::Shape {
                expected,
                supplied: table.len(),
            })
        }
    }

    fn select(self, table: &[u128]) -> Sphere<'_> {
        let row = &table[self.row_start(self.dimension)..];
        let mut squared_norm = 0;
        let mut cardinality = 0;
        for (norm, &count) in row.iter().enumerate() {
            if count > cardinality {
                squared_norm = norm;
                cardinality = count;
            }
        }
        Sphere {
            plan: self,
            table,
            squared_norm,
            cardinality,
        }
    }

    /// Construct all dynamic-programming rows and select the largest bucket.
    /// The smallest squared norm wins ties. Use the table layout selected
    /// at preflight. A shape error leaves the table untouched. Discard its
    /// contents if checked arithmetic fails.
    pub fn construct(self, table: &mut [u128]) -> Result<Sphere<'_>, SphereError> {
        self.check_table_shape(table)?;
        table.fill(0);
        table[0] = 1;
        for dimension in 1..=self.dimension {
            let start = self.row_start(dimension);
            let (prior, following) = table.split_at_mut(start);
            let previous = &prior[self.row_start(dimension - 1)..];
            let next = &mut following[..self.row_start(dimension + 1) - start];
            let previous_max = (dimension - 1) * self.max_square;
            for (sum, &count) in previous[..=previous_max]
                .iter()
                .enumerate()
                .filter(|(_, count)| **count != 0)
            {
                for digit in 0..self.alphabet {
                    let cell = &mut next[sum + digit * digit];
                    *cell = cell.checked_add(count).ok_or(SphereError::Capacity)?;
                }
            }
        }
        Ok(self.select(table))
    }

    /// Verify every supplied table entry using the backward count recurrence,
    /// then derive the canonical largest bucket from the verified counts.
    pub fn verify_counts(self, table: &[u128]) -> Result<Option<Sphere<'_>>, SphereError> {
        self.check_table_shape(table)?;
        if table[0] != 1 || table[1..self.row_start(1)].iter().any(|&count| count != 0) {
            return Ok(None);
        }
        for dimension in 1..=self.dimension {
            let start = self.row_start(dimension);
            let previous_start = self.row_start(dimension - 1);
            let previous_width = (dimension - 1) * self.max_square + 1;
            let previous = &table[previous_start..previous_start + previous_width];
            let next = &table[start..self.row_start(dimension + 1)];
            let (reachable, suffix) = next.split_at(dimension * self.max_square + 1);
            // The first digit with sum - digit² < previous_width is monotone.
            // At the last digit, digit² + previous_width equals reachable.len(),
            // so preflight bounds both this cursor and the addition.
            let mut first = 0usize;
            for (sum, &claimed) in reachable.iter().enumerate() {
                while first * first + previous_width <= sum {
                    first += 1;
                }
                let mut expected = 0u128;
                for digit in first..self.alphabet {
                    let square = digit * digit;
                    if square > sum {
                        break;
                    }
                    expected = expected
                        .checked_add(previous[sum - square])
                        .ok_or(SphereError::Capacity)?;
                }
                if claimed != expected {
                    return Ok(None);
                }
            }
            if suffix.iter().any(|&count| count != 0) {
                return Ok(None);
            }
        }
        Ok(Some(self.select(table)))
    }
}

/// A complete count table with a selected squared-norm bucket.
#[derive(Clone, Copy, Debug)]
pub struct Sphere<'a> {
    plan: SpherePlan,
    table: &'a [u128],
    squared_norm: usize,
    cardinality: u128,
}

impl<'a> Sphere<'a> {
    /// Return the count certificate in the plan's row-major layout.
    pub const fn counts(self) -> &'a [u128] {
        self.table
    }

    /// Return the selected squared norm.
    pub const fn squared_norm(self) -> usize {
        self.squared_norm
    }

    /// Return the exactly counted cardinality of the selected bucket.
    pub const fn cardinality(self) -> u128 {
        self.cardinality
    }

    /// Return the count of one squared-norm bucket of the full-dimensional box.
    pub fn bucket_count(self, squared_norm: usize) -> Option<u128> {
        self.table[self.plan.row_start(self.plan.dimension)..]
            .get(squared_norm)
            .copied()
    }

    /// Write the zero-based lexicographic member at `rank` and return its
    /// base-radix encoding, with the first coordinate as the highest digit.
    /// A shape or rank error leaves the output untouched.
    pub fn member_into(self, mut rank: u128, output: &mut [usize]) -> Result<u128, SphereError> {
        let plan = self.plan;
        if output.len() != plan.dimension {
            return Err(SphereError::Shape {
                expected: plan.dimension,
                supplied: output.len(),
            });
        }
        if rank >= self.cardinality {
            return Err(SphereError::RankOutOfRange);
        }

        let mut sum = self.squared_norm;
        let mut encoding = 0u128;
        for (position, coordinate) in output.iter_mut().enumerate() {
            let suffix_dimension = plan.dimension - position - 1;
            let suffix_start = plan.row_start(suffix_dimension);
            let suffix_width = suffix_dimension * plan.max_square + 1;
            let suffix = &self.table[suffix_start..suffix_start + suffix_width];
            let digit = (0..plan.alphabet)
                .take_while(|digit| digit * digit <= sum)
                .find(|&digit| {
                    let count = suffix.get(sum - digit * digit).copied().unwrap_or(0);
                    if rank < count {
                        true
                    } else {
                        rank -= count;
                        false
                    }
                })
                .ok_or(SphereError::RankOutOfRange)?;
            *coordinate = digit;
            sum -= digit * digit;
            // The plan checked radix^dimension, which bounds each prefix.
            encoding = encoding * plan.radix + digit as u128;
        }
        Ok(encoding)
    }
}
