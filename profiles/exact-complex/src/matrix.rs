//! Borrowed Gaussian rational matrices and exact finite Gram forms.

use crate::{
    GaussianRational as G, HermitianMatrix, Rational128 as Q, Rational128Matrix, WideError,
};

/// A borrowed row-major matrix over the Gaussian rationals.
#[derive(Clone, Copy, Debug)]
pub struct ComplexMatrix<'a> {
    rows: usize,
    cols: usize,
    entries: &'a [G],
}

pub(crate) fn product(rows: usize, cols: usize) -> Result<usize, WideError> {
    rows.checked_mul(cols).ok_or(WideError::Overflow)
}

impl<'a> ComplexMatrix<'a> {
    /// Borrow exactly `rows*cols` entries. Either dimension may be zero.
    pub fn new(rows: usize, cols: usize, entries: &'a [G]) -> Result<Self, WideError> {
        if product(rows, cols)? != entries.len() {
            return Err(WideError::DimensionMismatch);
        }
        Ok(Self {
            rows,
            cols,
            entries,
        })
    }

    pub(crate) const fn from_hermitian(matrix: HermitianMatrix<'a>) -> Self {
        Self {
            rows: matrix.order,
            cols: matrix.order,
            entries: matrix.entries,
        }
    }

    /// Return the row count.
    pub const fn rows(self) -> usize {
        self.rows
    }

    /// Return the column count.
    pub const fn cols(self) -> usize {
        self.cols
    }

    /// Return the entry at a valid coordinate.
    pub fn get(self, row: usize, col: usize) -> Option<G> {
        if row >= self.rows || col >= self.cols {
            return None;
        }
        Some(self.entry(row, col))
    }

    pub(crate) fn entry(self, row: usize, col: usize) -> G {
        self.entries[row * self.cols + col]
    }

    /// Write the bilinear transpose into exact-size row-major storage.
    pub fn transpose_into(self, out: &mut [G]) -> Result<(), WideError> {
        self.transformed_into(false, out)
    }

    /// Write the Hermitian adjoint into exact-size row-major storage.
    /// Discard the output on arithmetic overflow.
    pub fn adjoint_into(self, out: &mut [G]) -> Result<(), WideError> {
        self.transformed_into(true, out)
    }

    fn transformed_into(self, conjugate: bool, out: &mut [G]) -> Result<(), WideError> {
        if out.len() != self.entries.len() {
            return Err(WideError::DimensionMismatch);
        }
        for (index, &entry) in self.entries.iter().enumerate() {
            let row = index / self.cols;
            let col = index % self.cols;
            out[col * self.rows + row] = if conjugate {
                entry.checked_conj()?
            } else {
                entry
            };
        }
        Ok(())
    }

    /// Return `(2*rows, 2*cols, output_entries)` for block realification.
    pub fn realification_size(self) -> Result<(usize, usize, usize), WideError> {
        let rows = product(2, self.rows)?;
        let cols = product(2, self.cols)?;
        Ok((rows, cols, product(rows, cols)?))
    }

    /// Write `[[Re(A), -Im(A)], [Im(A), Re(A)]]`.
    /// Shape and negation checks complete before any write.
    pub fn realification_into(self, out: &mut [Q]) -> Result<Rational128Matrix<'_>, WideError> {
        let (rows, cols, entries) = self.realification_size()?;
        if entries != out.len() {
            return Err(WideError::DimensionMismatch);
        }
        for &entry in self.entries {
            entry.imaginary().checked_neg()?;
        }
        for (index, &entry) in self.entries.iter().enumerate() {
            let row = index / self.cols;
            let col = index % self.cols;
            let top = row * cols + col;
            let bottom = (row + self.rows) * cols + col;
            out[top] = entry.real();
            out[top + self.cols] = entry.imaginary().checked_neg()?;
            out[bottom] = entry.imaginary();
            out[bottom + self.cols] = entry.real();
        }
        Rational128Matrix::new(rows, cols, out)
    }

    pub(crate) fn row_dot(self, row: usize, vector: &[G]) -> Result<G, WideError> {
        vector
            .iter()
            .enumerate()
            .try_fold(G::ZERO, |sum, (col, &value)| {
                let entry = self.entry(row, col);
                if entry == G::ZERO || value == G::ZERO {
                    return Ok(sum);
                }
                sum.checked_add(entry.checked_mul(value)?)
            })
    }

    /// Write the exact image of a supplied vector.
    /// Shape errors leave the output untouched. Discard it on arithmetic error.
    pub fn apply_into(self, vector: &[G], out: &mut [G]) -> Result<(), WideError> {
        if vector.len() != self.cols || out.len() != self.rows {
            return Err(WideError::DimensionMismatch);
        }
        for (row, slot) in out.iter_mut().enumerate() {
            *slot = self.row_dot(row, vector)?;
        }
        Ok(())
    }

    fn gram_entry(self, left: usize, right: usize) -> Result<G, WideError> {
        (0..self.rows).try_fold(G::ZERO, |sum, row| {
            let a = self.entry(row, left);
            let b = self.entry(row, right);
            let term = if left == right {
                G::new(a.checked_norm_squared()?, Q::ZERO)
            } else {
                a.checked_conj()?.checked_mul(b)?
            };
            sum.checked_add(term)
        })
    }

    /// Write `A* A` in exact-size row-major storage and return a verified
    /// Hermitian view. Discard the output on arithmetic error.
    pub fn gram_into(self, out: &mut [G]) -> Result<HermitianMatrix<'_>, WideError> {
        if out.len() != product(self.cols, self.cols)? {
            return Err(WideError::DimensionMismatch);
        }
        for left in 0..self.cols {
            for right in left..self.cols {
                let value = self.gram_entry(left, right)?;
                out[left * self.cols + right] = value;
                out[right * self.cols + left] = value.checked_conj()?;
            }
        }
        HermitianMatrix::new(self.cols, out)
    }

    /// Check all entries of a supplied Hermitian Gram in the original coordinates.
    pub fn check_gram(self, claimed: HermitianMatrix<'_>) -> Result<bool, WideError> {
        if claimed.order() != self.cols {
            return Ok(false);
        }
        let candidate = claimed.as_matrix();
        for left in 0..self.cols {
            for right in left..self.cols {
                if self.gram_entry(left, right)? != candidate.entry(left, right) {
                    return Ok(false);
                }
            }
        }
        Ok(true)
    }
}

/// A borrowed Gaussian rational matrix with exact bilinear symmetry.
#[derive(Clone, Copy, Debug)]
pub struct SymmetricMatrix<'a>(ComplexMatrix<'a>);

impl<'a> SymmetricMatrix<'a> {
    /// Check square shape and equality with the plain transpose.
    pub fn new(order: usize, entries: &'a [G]) -> Result<Self, WideError> {
        let matrix = ComplexMatrix::new(order, order, entries)?;
        for row in 0..order {
            for col in 0..row {
                if matrix.entry(row, col) != matrix.entry(col, row) {
                    return Err(WideError::InvalidDomain);
                }
            }
        }
        Ok(Self(matrix))
    }

    /// Borrow the verified entries as a general complex matrix.
    pub const fn as_matrix(self) -> ComplexMatrix<'a> {
        self.0
    }

    /// Write `C^T A C` with the plain transpose. The caller supplies
    /// `A.rows()` scratch entries and exactly `C.cols()^2` output entries.
    pub fn pullback_into<'b>(
        self,
        transform: ComplexMatrix<'_>,
        out: &'b mut [G],
        scratch: &mut [G],
    ) -> Result<SymmetricMatrix<'b>, WideError> {
        pullback_into(self.0, transform, false, out, scratch)?;
        SymmetricMatrix::new(transform.cols, out)
    }

    /// Verify the supplied bilinear pullback entry by entry.
    pub fn check_pullback(
        self,
        transform: ComplexMatrix<'_>,
        candidate: SymmetricMatrix<'_>,
        scratch: &mut [G],
    ) -> Result<bool, WideError> {
        check_pullback(self.0, transform, false, candidate.0, scratch)
    }
}

impl HermitianMatrix<'_> {
    /// Write `C* A C` with the conjugate transpose. The caller supplies
    /// `A.order()` scratch entries and exactly `C.cols()^2` output entries.
    pub fn pullback_into<'b>(
        self,
        transform: ComplexMatrix<'_>,
        out: &'b mut [G],
        scratch: &mut [G],
    ) -> Result<HermitianMatrix<'b>, WideError> {
        pullback_into(self.as_matrix(), transform, true, out, scratch)?;
        HermitianMatrix::new(transform.cols, out)
    }

    /// Verify a supplied Hermitian pullback entry by entry.
    pub fn check_pullback(
        self,
        transform: ComplexMatrix<'_>,
        candidate: HermitianMatrix<'_>,
        scratch: &mut [G],
    ) -> Result<bool, WideError> {
        check_pullback(
            self.as_matrix(),
            transform,
            true,
            candidate.as_matrix(),
            scratch,
        )
    }
}

fn form_image(
    form: ComplexMatrix<'_>,
    transform: ComplexMatrix<'_>,
    col: usize,
    image: &mut [G],
) -> Result<(), WideError> {
    for (row, slot) in image.iter_mut().enumerate() {
        *slot = (0..form.cols).try_fold(G::ZERO, |sum, k| {
            sum.checked_add(form.entry(row, k).checked_mul(transform.entry(k, col))?)
        })?;
    }
    Ok(())
}

fn pullback_entry(
    transform: ComplexMatrix<'_>,
    col: usize,
    conjugate: bool,
    image: &[G],
) -> Result<G, WideError> {
    image
        .iter()
        .enumerate()
        .try_fold(G::ZERO, |sum, (row, &right)| {
            let left = transform.entry(row, col);
            let left = if conjugate {
                left.checked_conj()?
            } else {
                left
            };
            sum.checked_add(left.checked_mul(right)?)
        })
}

fn pullback_into(
    form: ComplexMatrix<'_>,
    transform: ComplexMatrix<'_>,
    conjugate: bool,
    out: &mut [G],
    scratch: &mut [G],
) -> Result<(), WideError> {
    let order = transform.cols;
    if form.rows != transform.rows
        || scratch.len() < form.rows
        || out.len() != product(order, order)?
    {
        return Err(WideError::DimensionMismatch);
    }
    let image = &mut scratch[..form.rows];
    for right in 0..order {
        form_image(form, transform, right, image)?;
        for left in 0..=right {
            let value = pullback_entry(transform, left, conjugate, image)?;
            out[left * order + right] = value;
            out[right * order + left] = if conjugate {
                value.checked_conj()?
            } else {
                value
            };
        }
    }
    Ok(())
}

fn check_pullback(
    form: ComplexMatrix<'_>,
    transform: ComplexMatrix<'_>,
    conjugate: bool,
    candidate: ComplexMatrix<'_>,
    scratch: &mut [G],
) -> Result<bool, WideError> {
    if form.rows != transform.rows || scratch.len() < form.rows {
        return Err(WideError::DimensionMismatch);
    }
    let order = transform.cols;
    if candidate.rows != order || candidate.cols != order {
        return Ok(false);
    }
    let image = &mut scratch[..form.rows];
    for right in 0..order {
        form_image(form, transform, right, image)?;
        for left in 0..=right {
            if pullback_entry(transform, left, conjugate, image)? != candidate.entry(left, right) {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Write the block diagonal conjugate-pair map `H = L E` where each
/// pair in E is `(z, conjugate(z))` and the corresponding H entries are
/// `(Re(z), Im(z))`. The unpaired real coordinates are leading.
pub fn conjugate_pair_map_into(
    leading_real: usize,
    pairs: usize,
    out: &mut [G],
) -> Result<ComplexMatrix<'_>, WideError> {
    let order = leading_real
        .checked_add(product(2, pairs)?)
        .ok_or(WideError::Overflow)?;
    if out.len() != product(order, order)? {
        return Err(WideError::DimensionMismatch);
    }
    let half = Q::new(1, 2)?;
    let re = G::new(half, Q::ZERO);
    let im = G::new(Q::ZERO, half);
    let minus_im = im.checked_neg()?;
    out.fill(G::ZERO);
    for index in 0..leading_real {
        out[index * order + index] = G::ONE;
    }
    for pair in 0..pairs {
        let index = leading_real + 2 * pair;
        out[index * order + index] = re;
        out[index * order + index + 1] = re;
        out[(index + 1) * order + index] = minus_im;
        out[(index + 1) * order + index + 1] = im;
    }
    ComplexMatrix::new(order, order, out)
}

/// Check the declared leading real entries and adjacent conjugate pairs and
/// verify their exact conversion to rational real/imaginary coordinates.
pub fn check_conjugate_pair_coordinates(
    leading_real: usize,
    expanded: &[G],
    coordinates: &[Q],
) -> Result<bool, WideError> {
    if expanded.len() != coordinates.len()
        || leading_real > expanded.len()
        || (expanded.len() - leading_real) % 2 != 0
    {
        return Err(WideError::DimensionMismatch);
    }
    for (&value, &coordinate) in expanded[..leading_real].iter().zip(coordinates) {
        if value.real() != coordinate || value.imaginary() != Q::ZERO {
            return Ok(false);
        }
    }
    let pairs = expanded[leading_real..].chunks_exact(2);
    let cartesian = coordinates[leading_real..].chunks_exact(2);
    for (pair, components) in pairs.zip(cartesian) {
        if pair[0].checked_conj()? != pair[1]
            || pair[0].real() != components[0]
            || pair[0].imaginary() != components[1]
        {
            return Ok(false);
        }
    }
    Ok(true)
}
