//! Coefficients for finite filtered pages. Keep the existing rational wire and
//! pivot order. In a prime field the same storage holds integer residues only.
use super::*;

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Field {
    Rational,
    Prime(u32),
}

impl Field {
    pub(crate) fn page(g: &V) -> R<Self> {
        match text(&g["ring"])? {
            "Q" if g.get("prime").is_none() => Ok(Self::Rational),
            "F_p" => {
                let p = nat(&g["prime"], 65521)? as u32;
                need(
                    p >= 2 && !(2..).take_while(|i| i * i <= p).any(|i| p % i == 0),
                    "prime required",
                )?;
                Ok(Self::Prime(p))
            }
            _ => Err("expected Q or F_p with prime".into()),
        }
    }

    pub(crate) fn page_limit(self) -> usize {
        match self {
            Self::Rational => 12,
            Self::Prime(_) => 36,
        }
    }

    pub(super) fn matrix(self, v: &V, n: usize, m: usize, b: &Meter) -> R<Mat> {
        let mut a = mat(v, n, m, b)?;
        if let Self::Prime(p) = self {
            need((p.ilog2() as usize) < b.max_bits, "budget")?;
            for x in a.iter_mut().flatten() {
                need(x.is_integer(), "F_p requires integer coefficients")?;
                self.normalize(x);
            }
        }
        Ok(a)
    }

    pub(super) fn normalize(self, x: &mut Q) {
        if let Self::Prime(p) = self {
            debug_assert!(x.is_integer());
            if !x.is_zero() {
                *x = Q::from_integer(((x.numer() % p) + p) % p);
            }
        }
    }

    pub(super) fn inverse(self, x: &Q) -> R<Q> {
        match self {
            Self::Rational => Ok(x.recip()),
            Self::Prime(p) => x
                .numer()
                .modinv(&Z::from(p))
                .map(Q::from_integer)
                .ok_or_else(|| "noninvertible pivot".into()),
        }
    }

    pub(super) fn apply(self, a: &Mat, x: &Col, rows: usize) -> Col {
        let mut y = apply(a, x, rows);
        for v in &mut y {
            self.normalize(v);
        }
        y
    }

    pub(super) fn compose(self, a: &Mat, d: &Mat, rows: usize) -> Mat {
        d.iter().map(|x| self.apply(a, x, rows)).collect()
    }

    pub(super) fn reduction(self, a: &[Col], b: &mut Meter) -> R<Reduction> {
        Reduction::over(self, a, b)
    }

    pub(super) fn image(self, a: &[Col], b: &mut Meter) -> R<Mat> {
        Ok(cols(a, &self.reduction(a, b)?.independent))
    }

    pub(super) fn kernel(self, a: &[Col], b: &mut Meter) -> R<Mat> {
        Ok(self.reduction(a, b)?.free)
    }

    pub(super) fn quotient(self, z: &[Col], d: &[Col], b: &mut Meter) -> R<Mat> {
        let all = [d, z].concat();
        let r = self.reduction(&all, b)?;
        need(
            r.basis.len() == self.reduction(z, b)?.basis.len(),
            "denominator outside numerator",
        )?;
        Ok(r.independent
            .iter()
            .filter(|&&i| i >= d.len())
            .map(|&i| all[i].clone())
            .collect())
    }
}
