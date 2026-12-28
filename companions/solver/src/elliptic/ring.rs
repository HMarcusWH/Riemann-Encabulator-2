//! Exact affine coordinate ring of y²=x³+17 and modular open-condition witnesses.
use super::*;
pub(super) type P = Vec<Z>;
#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd, Default)]
pub(super) struct F(pub P, pub P);

pub(super) fn gcd(mut a: Z, mut b: Z) -> Z {
    while !b.is_zero() {
        let r = a % &b;
        a = b;
        b = r;
    }
    a.abs()
}
pub(super) fn primitive(mut x: P) -> Res<P> {
    let z = x
        .iter()
        .find(|t| !t.is_zero())
        .ok_or("zero projective coordinate")?;
    let d = x.iter().fold(Z::zero(), |d, t| gcd(d, t.clone())) * z.signum();
    for t in &mut x {
        *t /= &d;
    }
    Ok(x)
}
fn trim(mut p: P) -> P {
    while p.last().is_some_and(Zero::is_zero) {
        p.pop();
    }
    p
}
pub(super) fn add(mut p: P, q: &[Z], s: &Z) -> P {
    p.resize(p.len().max(q.len()), Z::zero());
    for (x, y) in p.iter_mut().zip(q) {
        *x += s * y;
    }
    trim(p)
}
fn mul(p: &[Z], q: &[Z]) -> P {
    if p.is_empty() || q.is_empty() {
        return vec![];
    }
    let mut v = vec![Z::zero(); p.len() + q.len() - 1];
    for (i, x) in p.iter().enumerate() {
        for (j, y) in q.iter().enumerate() {
            v[i + j] += x * y;
        }
    }
    trim(v)
}
fn cubic(b: &[Z]) -> P {
    mul(b, &[Z::from(17), Z::zero(), Z::zero(), Z::one()])
}
pub(super) fn numlist(xs: &[Z]) -> String {
    format!(
        "[{}]",
        xs.iter()
            .map(ToString::to_string)
            .collect::<Vec<_>>()
            .join(",")
    )
}
impl F {
    pub fn raw(&self) -> String {
        format!("[{},{}]", numlist(&self.0), numlist(&self.1))
    }
    pub fn parse(v: &Value, m: &Meter) -> Res<Self> {
        let p = list(v, 2)?;
        let read = |a: &Value| -> Res<P> {
            let a = arr(a, 4)?;
            let r = a.iter().map(|x| int(x, m)).collect::<Res<P>>()?;
            require(!r.last().is_some_and(Zero::is_zero), "trailing zero")?;
            Ok(r)
        };
        let f = Self(read(&p[0])?, read(&p[1])?);
        require(f.degree() <= 7, "unsupported pole order")?;
        Ok(f)
    }
    pub fn fits(&self, m: &Meter) -> bool {
        self.0
            .iter()
            .chain(&self.1)
            .all(|x| x.bits() <= m.max_bits.min(4096) as u64)
    }
    pub fn norm(&self) -> Res<Self> {
        let mut x = primitive([&self.0[..], &self.1[..]].concat())?;
        let b = x.split_off(self.0.len());
        Ok(Self(x, b))
    }
    pub fn degree(&self) -> usize {
        (self.0.len().saturating_sub(1) * 2).max(if self.1.is_empty() {
            0
        } else {
            self.1.len() * 2 + 1
        })
    }
    pub fn lead(&self, n: usize) -> Z {
        if n % 2 == 0 {
            self.0.get(n / 2)
        } else if n >= 3 {
            self.1.get((n - 3) / 2)
        } else {
            None
        }
        .cloned()
        .unwrap_or_default()
    }
    pub fn invert(&self) -> Self {
        Self(self.0.clone(), self.1.iter().map(|z| -z).collect())
    }
    pub fn plus(&self, b: &Self, s: &Z) -> Self {
        Self(add(self.0.clone(), &b.0, s), add(self.1.clone(), &b.1, s))
    }
    pub fn scale(&self, s: &Z) -> Self {
        Self::default().plus(self, s)
    }
    pub fn mul(&self, b: &Self) -> Self {
        Self(
            add(mul(&self.0, &b.0), &cubic(&mul(&self.1, &b.1)), &Z::one()),
            add(mul(&self.1, &b.0), &mul(&self.0, &b.1), &Z::one()),
        )
    }
    // Monic pole-order-six h. The six residual coordinates are 1,x,x²,y,xy,x²y.
    pub fn divmod(&self, h: &Self) -> Res<(Self, Self)> {
        require(
            h.degree() == 6 && h.lead(6).is_one(),
            "pivot must be monic of order six",
        )?;
        let mut r = self.clone();
        let mut q = Self::default();
        while r.0.len() > 3 || r.1.len() > 3 {
            let i = if r.1.len() > 3 && (r.0.len() <= 3 || 2 * r.1.len() + 1 > 2 * r.0.len() - 2) {
                1
            } else {
                0
            };
            let p = if i == 0 { &r.0 } else { &r.1 };
            let mut t = vec![Z::zero(); p.len() - 4];
            t.push(p[p.len() - 1].clone());
            let x = if i == 0 {
                Self(t, vec![])
            } else {
                Self(vec![], t)
            };
            q = q.plus(&x, &Z::one());
            r = r.plus(&h.mul(&x), &Z::from(-1));
        }
        Ok((q, r))
    }
    pub fn div(&self, h: &Self) -> Res<Self> {
        let (q, r) = self.divmod(h)?;
        require(r == Self::default(), "nonintegral frame quotient")?;
        Ok(q)
    }
    // At an integral affine point (a,b), b != 0, x-a is a uniformizer.
    // After stripping its common power from P,Q, at most one conjugate
    // can vanish. The multiplicity of the norm then determines that order.
    pub fn valuation(&self, a: &Z, b: &Z) -> Res<usize> {
        let initial = |p: &P| {
            let mut u = vec![];
            for z in p.iter().rev() {
                u = mul(&u, &[a.clone(), Z::one()]);
                u = add(u, std::slice::from_ref(z), &Z::one());
            }
            u.into_iter().enumerate().find(|(_, x)| !x.is_zero())
        };
        let f = initial(&self.0);
        let g = initial(&self.1);
        let order = f
            .iter()
            .chain(&g)
            .map(|(i, _)| *i)
            .min()
            .ok_or("zero minor")?;
        let coeff = |t: Option<(usize, Z)>| {
            t.filter(|(i, _)| *i == order)
                .map(|(_, x)| x)
                .unwrap_or_default()
        };
        if !(coeff(f) + b * coeff(g)).is_zero() {
            return Ok(order);
        }
        let total = initial(&self.norm_poly()).ok_or("zero norm")?.0;
        total
            .checked_sub(order)
            .ok_or("invalid divisor order".into())
    }
    fn norm_poly(&self) -> P {
        add(
            mul(&self.0, &self.0),
            &cubic(&mul(&self.1, &self.1)),
            &Z::from(-1),
        )
    }
    pub fn witness(&self) -> Res<Vec<i64>> {
        let f = modp(&self.norm_poly());
        require(f.len() == self.degree() + 1, "degree loss in reduction")?;
        let df: Vec<i64> = f
            .iter()
            .enumerate()
            .skip(1)
            .map(|(i, x)| i as i64 * x % MOD)
            .collect();
        coprime(&f, &df)?;
        if !self.1.is_empty() {
            coprime(&f, &modp(&self.1))?;
        }
        Ok(f)
    }
    pub fn pairs(&self, cols: &[&F]) -> Res<()> {
        let f = self.witness()?;
        require(f.len() == 6, "order-five determinant required")?;
        let mut reps: Vec<P> = vec![];
        for c in cols {
            let v = add(mul(&c.0, &self.1), &mul(&c.1, &self.0), &Z::from(-1));
            coprime(&f, &modp(&v))?;
            for w in &reps {
                let mut rows = vec![];
                for (a, b) in [(&v, &v), (&v, w), (w, w)] {
                    let mut t = rem(modp(&mul(a, b)), &f);
                    t.resize(5, 0);
                    rows.push(t);
                }
                require(rank_mod(rows) == 3, "stabilizer not certified")?;
            }
            reps.push(v);
        }
        Ok(())
    }
}
const MOD: i64 = 2147483647;
fn modp(x: &[Z]) -> Vec<i64> {
    let mut y = x
        .iter()
        .map(|v| (v % MOD).to_i64().unwrap_or_default().rem_euclid(MOD))
        .collect::<Vec<_>>();
    while y.last() == Some(&0) {
        y.pop();
    }
    y
}
fn inv(mut x: i64) -> i64 {
    let mut y = 1;
    let mut n = MOD - 2;
    while n > 0 {
        if n % 2 != 0 {
            y = y * x % MOD;
        }
        x = x * x % MOD;
        n /= 2;
    }
    y
}
fn rem(mut x: Vec<i64>, y: &[i64]) -> Vec<i64> {
    let h = inv(y[y.len() - 1]);
    while x.len() >= y.len() {
        let k = x.len() - y.len();
        let c = h * x[x.len() - 1] % MOD;
        for (i, b) in y.iter().enumerate() {
            x[i + k] = (x[i + k] - b * c).rem_euclid(MOD);
        }
        while x.last() == Some(&0) {
            x.pop();
        }
    }
    x
}
pub(super) fn coprime(a: &[i64], b: &[i64]) -> Res<()> {
    let (mut a, mut b) = (a.to_vec(), b.to_vec());
    while !b.is_empty() {
        let r = rem(a, &b);
        a = b;
        b = r;
    }
    require(
        a.len() == 1,
        "nonseparability or common factor at control prime",
    )
}
fn rank_mod(mut rows: Vec<Vec<i64>>) -> usize {
    let mut k = 0;
    for j in 0..rows[0].len() {
        if let Some(i) = (k..rows.len()).find(|&i| rows[i][j] != 0) {
            rows.swap(i, k);
            let p = inv(rows[k][j]);
            let row = rows[k].clone();
            for r in &mut rows[k + 1..] {
                let c = p * r[j] % MOD;
                for (a, b) in r.iter_mut().zip(&row) {
                    *a = (*a - c * b).rem_euclid(MOD);
                }
            }
            k += 1;
        }
    }
    k
}
pub(super) fn det(m: &[P]) -> Z {
    if m.is_empty() {
        return Z::one();
    }
    // Fraction-free Bareiss elimination.
    let mut a = m.to_vec();
    let n = a.len();
    let mut d = Z::one();
    let mut s = 1;
    for k in 0..n - 1 {
        let Some(i) = (k..n).find(|&i| !a[i][k].is_zero()) else {
            return Z::zero();
        };
        if i != k {
            a.swap(i, k);
            s = -s;
        }
        let pivot = a[k].clone();
        for row in &mut a[k + 1..] {
            for j in k + 1..n {
                row[j] = (&row[j] * &pivot[k] - &row[k] * &pivot[j]) / &d;
            }
        }
        d = pivot[k].clone();
    }
    &a[n - 1][n - 1] * s
}

pub(super) fn pivot_witness(h: &F) -> Res<Vec<i64>> {
    if !h.1.is_empty() {
        return h.witness();
    }
    require(h.0.len() == 4 && h.0[3].is_one(), "invalid pivot")?;
    let f = modp(&h.0);
    let d: Vec<i64> = f
        .iter()
        .enumerate()
        .skip(1)
        .map(|(i, x)| i as i64 * x % MOD)
        .collect();
    coprime(&f, &d)?;
    coprime(&f, &[17, 0, 0, 1])?;
    Ok(f)
}
