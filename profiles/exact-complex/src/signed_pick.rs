//! Signed Pick forms from real pole inventories and complex samples.

use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{CongruenceCertificate, InertiaError},
};

pub use riemann_encabulator::atomic_spectral::RealPoleTable;

use crate::{
    inertia::{check_hermitian_inertia, Inertia},
    matrix::product,
    GaussianRational as G, HermitianMatrix, Rational128 as Q, Rational128Matrix, WideError,
};

fn real(value: Q) -> G {
    G::new(value, Q::ZERO)
}

fn check_samples(table: &RealPoleTable<'_>, samples: &[G]) -> Result<(), WideError> {
    for &sample in samples {
        if sample.imaginary() == Q::ZERO
            && table
                .atoms()
                .binary_search_by_key(&sample.real(), |atom| atom.pole)
                .is_ok()
        {
            return Err(WideError::DivisionByZero);
        }
    }
    Ok(())
}

fn signed_response(table: &RealPoleTable<'_>, sample: G) -> Result<G, WideError> {
    table.atoms().iter().try_fold(G::ZERO, |sum, atom| {
        sum.checked_add(real(atom.residue).checked_div(real(atom.pole).checked_sub(sample)?)?)
    })
}

fn signed_derivative(table: &RealPoleTable<'_>, sample: G) -> Result<G, WideError> {
    table.atoms().iter().try_fold(G::ZERO, |sum, atom| {
        let factor = real(atom.pole).checked_sub(sample)?.checked_recip()?;
        sum.checked_add(
            real(atom.residue)
                .checked_mul(factor)?
                .checked_mul(factor)?,
        )
    })
}

/// Construct `C* diag(residues) C` for `C[k,j]=1/(pole[k]-sample[j])`.
/// Scratch needs at least the number of pole-sample pairs. Discard both
/// buffers on arithmetic failure.
pub fn signed_pick_gram_into<'a>(
    table: &RealPoleTable<'_>,
    samples: &[G],
    out: &'a mut [G],
    scratch: &mut [G],
) -> Result<HermitianMatrix<'a>, WideError> {
    let n = samples.len();
    let cells = product(table.atoms().len(), n)?;
    if out.len() != product(n, n)? || scratch.len() < cells {
        return Err(WideError::DimensionMismatch);
    }
    check_samples(table, samples)?;
    for (row, atom) in table.atoms().iter().enumerate() {
        for (col, &sample) in samples.iter().enumerate() {
            scratch[row * n + col] = real(atom.pole).checked_sub(sample)?.checked_recip()?;
        }
    }
    for i in 0..n {
        for j in i..n {
            let mut value = G::ZERO;
            for (row, atom) in table.atoms().iter().enumerate() {
                let left = scratch[row * n + i].checked_conj()?;
                let right = scratch[row * n + j];
                value =
                    value.checked_add(real(atom.residue).checked_mul(left)?.checked_mul(right)?)?;
            }
            out[i * n + j] = value;
            out[j * n + i] = value.checked_conj()?;
        }
    }
    HermitianMatrix::new(n, out)
}

/// Independently check every entry by the signed divided-difference identity
/// `(F(z_j)-F(conj(z_i)))/(z_j-conj(z_i))`, using the actual derivative
/// when the two arguments coincide.
pub fn check_signed_pick_gram(
    table: &RealPoleTable<'_>,
    samples: &[G],
    candidate: HermitianMatrix<'_>,
) -> Result<bool, WideError> {
    if candidate.order() != samples.len() {
        return Ok(false);
    }
    check_samples(table, samples)?;
    let matrix = candidate.as_matrix();
    for (i, &left) in samples.iter().enumerate() {
        let conjugate_left = left.checked_conj()?;
        let left_value = signed_response(table, left)?.checked_conj()?;
        for (j, &right) in samples.iter().enumerate().skip(i) {
            let value = if right == conjugate_left {
                signed_derivative(table, right)?
            } else {
                signed_response(table, right)?
                    .checked_sub(left_value)?
                    .checked_div(right.checked_sub(conjugate_left)?)?
            };
            if matrix.entry(i, j) != value {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Complete evidence for the sampled Hermitian form and its real congruence.
#[derive(Clone, Copy, Debug)]
pub struct PickInertiaCertificate<'a> {
    pub gram: HermitianMatrix<'a>,
    pub realification: Rational128Matrix<'a>,
    pub congruence: CongruenceCertificate<'a>,
}

/// Verify the original sampled form, its complete inertia, and the sign
/// bounds from the actual real residue inventory.
pub fn check_signed_pick_inertia(
    table: &RealPoleTable<'_>,
    samples: &[G],
    certificate: PickInertiaCertificate<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<Option<Inertia>, InertiaError> {
    if !check_signed_pick_gram(table, samples, certificate.gram)
        .map_err(InertiaError::Arithmetic)?
    {
        return Ok(None);
    }
    let counts = check_hermitian_inertia(
        certificate.gram,
        certificate.realification,
        certificate.congruence,
        workspace,
    )?;
    let positive = table
        .atoms()
        .iter()
        .filter(|atom| atom.residue > Q::ZERO)
        .count();
    let negative = table
        .atoms()
        .iter()
        .filter(|atom| atom.residue < Q::ZERO)
        .count();
    Ok(counts.filter(|counts| counts.positive <= positive && counts.negative <= negative))
}
