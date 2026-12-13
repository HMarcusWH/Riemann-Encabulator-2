//! Two checked local polynomial engines with identical host interface and buffers.
//! The caller supplies one flat array of 8 signed 64-bit entries per site.
//! Output has four signed 64-bit entries per site. Both arrays must be aligned,
//! disjoint, and valid throughout the call.
use enc::{
    charpoly::{characteristic_polynomial_into, CharacteristicWorkspace, ShiftedForm},
    numeric::{add, mul},
    wide::{Rational128 as R, Rational128Matrix},
};

fn process(z: &[i64], core: bool) -> Option<[i64; 4]> {
    let [a, b, c, d, h, j, x, y]: [i128; 8] = <[i64; 8]>::try_from(z).ok()?.map(i128::from);
    let (tr, det) = if core {
        let data = [a, b, c, d].map(R::from_i128);
        let v = Rational128Matrix::new(2, 2, &data).ok()?;
        let mut result = [R::ZERO; 3];
        let workspace = CharacteristicWorkspace {
            matrix: &mut [R::ZERO; 4],
            integers: &mut [0; 32],
            indices: &mut [0; 3],
            interpolation: &mut [R::ZERO; 9],
        };
        let certificate = characteristic_polynomial_into(
            ShiftedForm::Identity(v),
            &[R::ZERO, R::ONE, R::from_i128(-1)],
            &mut result,
            workspace,
        )
        .ok()?;
        let q = certificate.coefficients();
        if q[2] != R::ONE || q[0].denominator() != 1 || q[1].denominator() != 1 {
            return None;
        }
        (q[1].numerator().checked_neg()?, q[0].numerator())
    } else {
        (
            a.checked_add(d)?,
            a.checked_mul(d)?.checked_sub(b.checked_mul(c)?)?,
        )
    };
    let dot = |s, t, u, v| add(mul(s, u).ok()?, mul(t, v).ok()?).ok();
    let z0 = dot(h, j, x, y)?;
    let z1 = dot(h, j, dot(a, b, x, y)?, dot(c, d, x, y)?)?;
    Some([
        tr.try_into().ok()?,
        det.try_into().ok()?,
        z0.try_into().ok()?,
        z1.try_into().ok()?,
    ])
}

#[no_mangle]
pub unsafe extern "C" fn local(n: usize, src: *const i64, dst: *mut i64, core: u8) -> i32 {
    if n == 0 || n > 65536 || src.is_null() || dst.is_null() {
        return -1;
    }
    let x = std::slice::from_raw_parts(src, 8 * n);
    let out = std::slice::from_raw_parts_mut(dst, 4 * n);
    for (i, z) in x.chunks_exact(8).enumerate() {
        let Some(y) = process(z, core != 0) else {
            return 1;
        };
        out[4 * i..4 * i + 4].copy_from_slice(&y);
    }
    0
}
