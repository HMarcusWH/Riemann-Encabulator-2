//! S0–S3 for split polynomials in `Q[x,y]`. All degree caps are strict.
//! A profile is a finite map from distinct rational sites to multiplicities.
//! Input profiles have total multiplicity at most 16. Zero terms are omitted.
//! Review checks identities and normal forms without rerunning long division.
use super::bands::{q, scalar};
use crate::Meter;
use num_rational::BigRational as Q;
use num_traits::{One, Zero};
use std::collections::BTreeMap;

pub type Polynomial = BTreeMap<(u16, u16), Q>;
pub type Profile = BTreeMap<Q, u16>;
type R<T> = Result<T, String>;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Axis {
    X,
    Y,
}

impl Axis {
    fn index(self) -> usize {
        if self == Self::X {
            0
        } else {
            1
        }
    }
    fn other(self) -> Self {
        if self == Self::X {
            Self::Y
        } else {
            Self::X
        }
    }
    fn exponents(self, (i, j): (u16, u16)) -> (u16, u16) {
        if self == Self::X {
            (i, j)
        } else {
            (j, i)
        }
    }
    fn form(self) -> [Q; 2] {
        let mut f = [q(0), q(0)];
        f[self.index()] = q(1);
        f
    }
}

fn require(ok: bool, msg: &str) -> R<()> {
    if ok {
        Ok(())
    } else {
        Err(msg.to_string())
    }
}

fn profile(p: &Profile, b: &mut Meter) -> R<u16> {
    require(p.len() <= 16, "too many sites")?;
    let mut total = 0;
    for (site, &m) in p {
        scalar(site, 96, b)?;
        require(m > 0 && m <= 16 - total, "invalid site multiplicity")?;
        total += m;
    }
    Ok(total)
}

fn cap(s: u16) -> R<()> {
    require(s <= 33, "degree cap above 33")
}

fn polynomial(p: &Polynomial, limit: usize, b: &mut Meter) -> R<()> {
    require(p.len() <= 561, "too many monomials")?;
    b.charge(1 + p.len())?;
    for (&(i, j), v) in p {
        require(i <= 32 && j <= 32 - i && !v.is_zero(), "invalid monomial")?;
        scalar(v, limit, b)?;
    }
    Ok(())
}

fn degree(p: &Polynomial) -> Option<u16> {
    p.keys().map(|(i, j)| i + j).max()
}

fn below(p: &Polynomial, s: u16) -> bool {
    degree(p).is_none_or(|d| d < s)
}

fn reduced(p: &Polynomial, axis: Axis, d: u16) -> bool {
    p.keys().all(|&a| axis.exponents(a).0 < d)
}

fn term(i: u16, j: u16, v: Q) -> Polynomial {
    if v.is_zero() {
        Polynomial::new()
    } else {
        Polynomial::from([((i, j), v)])
    }
}

fn accumulate(p: &mut Polynomial, ij: (u16, u16), value: Q, b: &mut Meter) -> R<()> {
    scalar(&value, 4096, b)?;
    let v = p.entry(ij).or_default();
    *v += value;
    scalar(v, 4096, b)?;
    if v.is_zero() {
        p.remove(&ij);
    }
    Ok(())
}

fn add(mut p: Polynomial, r: &Polynomial, b: &mut Meter) -> R<Polynomial> {
    b.charge(1 + r.len())?;
    for (&ij, v) in r {
        accumulate(&mut p, ij, v.clone(), b)?;
    }
    Ok(p)
}

fn mul(p: &Polynomial, r: &Polynomial, b: &mut Meter) -> R<Polynomial> {
    b.charge(1 + p.len() * r.len())?;
    let mut out = Polynomial::new();
    for (&(i, j), v) in p {
        for (&(k, l), w) in r {
            accumulate(&mut out, (i + k, j + l), v * w, b)?;
        }
    }
    Ok(out)
}

fn omega(form: &[Q; 2], p: &Profile, b: &mut Meter) -> R<Polynomial> {
    let mut out = term(0, 0, q(1));
    for (t, &m) in p {
        let mut linear = term(0, 0, -t);
        accumulate(&mut linear, (1, 0), form[0].clone(), b)?;
        accumulate(&mut linear, (0, 1), form[1].clone(), b)?;
        for _ in 0..m {
            out = mul(&out, &linear, b)?;
        }
    }
    Ok(out)
}

// Monic in the designated coordinate with leading exponent equal to
// total degree. Each step strictly decreases the leading exponent pair.
fn divide(
    p: &Polynomial,
    h: &Polynomial,
    axis: Axis,
    b: &mut Meter,
) -> R<(Polynomial, Polynomial)> {
    let d = degree(h).ok_or("zero divisor")?;
    require(
        h.get(&axis.exponents((d, 0))) == Some(&Q::one()),
        "not monic",
    )?;
    let mut quotient = Polynomial::new();
    let mut remainder = p.clone();
    loop {
        b.charge(1 + remainder.len())?;
        let Some((i, j)) = remainder.keys().map(|&ij| axis.exponents(ij)).max() else {
            break;
        };
        if i < d {
            break;
        }
        let c = remainder[&axis.exponents((i, j))].clone();
        let (u, v) = axis.exponents((i - d, j));
        accumulate(&mut quotient, (u, v), c.clone(), b)?;
        for (&(k, l), w) in h {
            accumulate(&mut remainder, (u + k, v + l), -(&c * w), b)?;
        }
    }
    Ok((quotient, remainder))
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Form {
    pub coefficients: [Q; 2],
    pub axis: Axis,
    pub sites: Profile,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Normalization {
    pub coefficients: [Q; 2],
    pub sites: Profile,
    /// Original product = multiplier times monic product.
    pub multiplier: Q,
    pub monic: Polynomial,
}

impl Form {
    fn validate(&self, b: &mut Meter) -> R<u16> {
        for c in &self.coefficients {
            scalar(c, 96, b)?;
        }
        require(
            !self.coefficients[self.axis.index()].is_zero(),
            "zero pivot coefficient",
        )?;
        profile(&self.sites, b)
    }

    /// S0. Normalize by the indicated nonzero coordinate, transporting
    /// each site by its inverse, even for a negative pivot.
    pub fn normalize(&self, b: &mut Meter) -> R<Normalization> {
        let d = self.validate(b)?;
        let c = &self.coefficients[self.axis.index()];
        let coefficients = self.coefficients.clone().map(|x| x / c);
        for x in &coefficients {
            scalar(x, 4096, b)?;
        }
        let mut sites = Profile::new();
        for (t, &m) in &self.sites {
            let site = t / c;
            scalar(&site, 4096, b)?;
            sites.insert(site, m);
        }
        let multiplier = c.pow(i32::from(d));
        scalar(&multiplier, 4096, b)?;
        let monic = omega(&coefficients, &sites, b)?;
        Ok(Normalization {
            coefficients,
            sites,
            multiplier,
            monic,
        })
    }

    pub fn check_normalization(&self, n: &Normalization, b: &mut Meter) -> R<()> {
        let d = self.validate(b)?;
        polynomial(&n.monic, 4096, b)?;
        scalar(&n.multiplier, 4096, b)?;
        let c = &self.coefficients[self.axis.index()];
        for (x, y) in self.coefficients.iter().zip(&n.coefficients) {
            scalar(y, 4096, b)?;
            require(c * y == *x, "wrong normalized coefficient")?;
        }
        require(n.sites.len() == self.sites.len(), "site count")?;
        for (t, m) in &n.sites {
            scalar(t, 4096, b)?;
            require(self.sites.get(&(t * c)) == Some(m), "site transport")?;
        }
        require(n.multiplier == c.pow(i32::from(d)), "wrong unit")?;
        let original = omega(&self.coefficients, &self.sites, b)?;
        require(
            n.monic == omega(&n.coefficients, &n.sites, b)?
                && mul(&term(0, 0, n.multiplier.clone()), &n.monic, b)? == original,
            "invalid monic associate",
        )
    }
}

/// S1. Divide the input by the monic associate. Both pieces must
/// preserve the independent product in the other variable.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Split {
    pub divisor: Form,
    pub input: Polynomial,
    pub independent: Profile,
    pub cap: u16,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct SplitProof {
    pub quotient: Polynomial,
    pub remainder: Polynomial,
    pub quotient_cofactor: Polynomial,
    pub remainder_cofactor: Polynomial,
}

impl Split {
    fn prepare(&self, b: &mut Meter) -> R<(Polynomial, Polynomial)> {
        cap(self.cap)?;
        polynomial(&self.input, 96, b)?;
        require(below(&self.input, self.cap), "input above degree cap")?;
        profile(&self.independent, b)?;
        let factor = omega(&self.divisor.axis.other().form(), &self.independent, b)?;
        let n = self.divisor.normalize(b)?;
        self.divisor.check_normalization(&n, b)?;
        Ok((n.monic, factor))
    }

    pub fn prove(&self, b: &mut Meter) -> R<SplitProof> {
        let (h, factor) = self.prepare(b)?;
        let axis = self.divisor.axis;
        let (quotient, remainder) = divide(&self.input, &h, axis, b)?;
        let (quotient_cofactor, r1) = divide(&quotient, &factor, axis.other(), b)?;
        let (remainder_cofactor, r2) = divide(&remainder, &factor, axis.other(), b)?;
        require(
            r1.is_empty() && r2.is_empty(),
            "input lacks independent factor",
        )?;
        Ok(SplitProof {
            quotient,
            remainder,
            quotient_cofactor,
            remainder_cofactor,
        })
    }

    pub fn check(&self, w: &SplitProof, b: &mut Meter) -> R<()> {
        let (h, factor) = self.prepare(b)?;
        for p in [
            &w.quotient,
            &w.remainder,
            &w.quotient_cofactor,
            &w.remainder_cofactor,
        ] {
            polynomial(p, 4096, b)?;
        }
        let product = mul(&w.quotient, &h, b)?;
        let deg = degree(&self.input);
        require(
            degree(&product) <= deg
                && degree(&w.remainder) <= deg
                && reduced(
                    &w.remainder,
                    self.divisor.axis,
                    degree(&h).ok_or("zero product")?,
                ),
            "split degree or directness",
        )?;
        require(
            add(product, &w.remainder, b)? == self.input,
            "split identity",
        )?;
        require(
            mul(&factor, &w.quotient_cofactor, b)? == w.quotient
                && mul(&factor, &w.remainder_cofactor, b)? == w.remainder,
            "independent factor lost",
        )
    }
}

/// S2. Both factors use precisely the same nonzero linear form.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Intersection {
    pub sites: Profile,
    pub generator: Polynomial,
}

impl Form {
    pub fn intersection(&self, other: &Profile, b: &mut Meter) -> R<Intersection> {
        self.validate(b)?;
        profile(other, b)?;
        let mut sites = self.sites.clone();
        for (t, &m) in other {
            let current = sites.entry(t.clone()).or_default();
            *current = (*current).max(m);
        }
        let generator = omega(&self.coefficients, &sites, b)?;
        Ok(Intersection { sites, generator })
    }

    pub fn check_intersection(&self, other: &Profile, w: &Intersection, b: &mut Meter) -> R<()> {
        self.validate(b)?;
        profile(other, b)?;
        polynomial(&w.generator, 4096, b)?;
        require(w.sites.len() <= 32, "too many intersection sites")?;
        for (t, &m) in &w.sites {
            scalar(t, 96, b)?;
            let a = self.sites.get(t).copied().unwrap_or(0);
            let c = other.get(t).copied().unwrap_or(0);
            require(
                m > 0 && m >= a && m >= c && (m == a || m == c),
                "wrong intersection order",
            )?;
        }
        require(
            self.sites
                .keys()
                .chain(other.keys())
                .all(|t| w.sites.contains_key(t)),
            "missing shared factor",
        )?;
        require(
            omega(&self.coefficients, &w.sites, b)? == w.generator,
            "wrong intersection polynomial",
        )
    }
}

/// S3. Test the generator C(y)D(x+y) modulo A(x) and B(y)C(y).
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Inclusion {
    pub a: Profile,
    pub b: Profile,
    pub c: Profile,
    pub d: Profile,
    pub cap: u16,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Outcome {
    Vacuous,
    Included {
        first: Polynomial,
        second: Polynomial,
    },
    Obstructed {
        first: Polynomial,
        second: Polynomial,
        remainder: Polynomial,
    },
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Decision {
    /// Sharp orders at occupied sums. A collision uses the maximum.
    pub required: Profile,
    pub upstream_sufficient: bool,
    pub outcome: Outcome,
}

impl Inclusion {
    fn orders(&self, b: &mut Meter) -> R<(Profile, bool, bool)> {
        cap(self.cap)?;
        profile(&self.a, b)?;
        profile(&self.b, b)?;
        let degree = profile(&self.c, b)? + profile(&self.d, b)?;
        let mut required = Profile::new();
        let mut upstream = true;
        for (u, &a) in &self.a {
            for (v, &c) in &self.b {
                let t = u + v;
                scalar(&t, 4096, b)?;
                upstream &= self.d.get(&t).copied().unwrap_or(0) >= a + c;
                let entry = required.entry(t).or_default();
                *entry = (*entry).max(a + c - 1);
            }
        }
        Ok((required, upstream, degree >= self.cap))
    }

    fn generators(&self, b: &mut Meter) -> R<(Polynomial, Polynomial, Polynomial)> {
        let a = omega(&Axis::X.form(), &self.a, b)?;
        let f = omega(&Axis::Y.form(), &self.b, b)?;
        let c = omega(&Axis::Y.form(), &self.c, b)?;
        let d = omega(&[q(1), q(1)], &self.d, b)?;
        Ok((a, mul(&f, &c, b)?, mul(&d, &c, b)?))
    }

    pub fn decide(&self, b: &mut Meter) -> R<Decision> {
        let (required, upstream_sufficient, vacuous) = self.orders(b)?;
        let outcome = if vacuous {
            Outcome::Vacuous
        } else {
            let (a, bc, g) = self.generators(b)?;
            let (first, r) = divide(&g, &a, Axis::X, b)?;
            let (second, remainder) = divide(&r, &bc, Axis::Y, b)?;
            if remainder.is_empty() {
                Outcome::Included { first, second }
            } else {
                Outcome::Obstructed {
                    first,
                    second,
                    remainder,
                }
            }
        };
        Ok(Decision {
            required,
            upstream_sufficient,
            outcome,
        })
    }

    /// Check the identity, the two separate degree bounds, uniqueness of
    /// the sequential normal form, and the independent local-order test.
    pub fn check(&self, w: &Decision, b: &mut Meter) -> R<()> {
        let (required, upstream, vacuous) = self.orders(b)?;
        require(w.required.len() <= 256, "oversized order table")?;
        for site in w.required.keys() {
            scalar(site, 4096, b)?;
        }
        require(
            w.required == required && w.upstream_sufficient == upstream,
            "wrong order table",
        )?;
        if vacuous {
            return require(w.outcome == Outcome::Vacuous, "expected vacuity");
        }
        let zero = Polynomial::new();
        let (first, second, rem) = match &w.outcome {
            Outcome::Vacuous => return Err("nonvacuous generator".into()),
            Outcome::Included { first, second } => (first, second, &zero),
            Outcome::Obstructed {
                first,
                second,
                remainder,
            } => {
                require(!remainder.is_empty(), "zero obstruction")?;
                (first, second, remainder)
            }
        };
        for p in [first, second, rem] {
            polynomial(p, 4096, b)?;
        }
        let (a, bc, g) = self.generators(b)?;
        let dx = degree(&a).ok_or("zero A")?;
        let dy = degree(&bc).ok_or("zero BC")?;
        require(
            reduced(second, Axis::X, dx) && reduced(rem, Axis::X, dx) && reduced(rem, Axis::Y, dy),
            "unreduced certificate",
        )?;
        let left = mul(&a, first, b)?;
        let right = mul(&bc, second, b)?;
        for p in [&left, &right, rem] {
            require(
                below(p, self.cap) && degree(p) <= degree(&g),
                "degree growth",
            )?;
        }
        require(
            add(add(left, &right, b)?, rem, b)? == g,
            "invalid quotient identity",
        )?;
        let local = required
            .iter()
            .all(|(t, &m)| self.d.get(t).copied().unwrap_or(0) >= m);
        require(local == rem.is_empty(), "local order disagreement")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn meter() -> Meter {
        Meter::new(1_000_000, 256)
    }
    fn half() -> Q {
        Q::new(1.into(), 2.into())
    }
    fn origin(m: u16) -> Profile {
        if m == 0 {
            Profile::new()
        } else {
            Profile::from([(q(0), m)])
        }
    }
    fn diagonal(sites: Profile) -> Form {
        Form {
            sites,
            axis: Axis::X,
            coefficients: [q(1), q(1)],
        }
    }

    #[test]
    fn negative_scale_and_wrong_site() {
        let c = Q::new((-2).into(), 3.into());
        let f = Form {
            coefficients: [&c * q(2), c.clone()],
            axis: Axis::Y,
            sites: Profile::from([(c.clone(), 3)]),
        };
        let mut w = f.normalize(&mut meter()).unwrap();
        f.check_normalization(&w, &mut meter()).unwrap();
        assert_eq!(w.sites, Profile::from([(q(1), 3)]));
        assert_eq!(w.coefficients, [q(2), q(1)]);
        assert_eq!(w.multiplier, c.pow(3));
        w.sites = Profile::from([(q(-1), 3)]);
        assert!(f.check_normalization(&w, &mut meter()).is_err());
        let mut bad = f.clone();
        bad.coefficients = [q(0), q(0)];
        assert!(bad.normalize(&mut meter()).is_err());
        assert_eq!(f.normalize(&mut Meter::new(1, 256)).unwrap_err(), "budget");
    }

    #[test]
    fn y_split_preserves_an_x_factor() {
        // The monic associate of 2x - 2y + 2 in y is y - x - 1.
        let problem = Split {
            divisor: Form {
                coefficients: [q(2), q(-2)],
                axis: Axis::Y,
                sites: Profile::from([(q(-2), 1)]),
            },
            input: term(1, 2, q(1)),
            independent: origin(1),
            cap: 4,
        };
        let mut proof = problem.prove(&mut meter()).unwrap();
        problem.check(&proof, &mut meter()).unwrap();
        assert_eq!(
            proof.quotient,
            Polynomial::from([((1, 1), q(1)), ((2, 0), q(1)), ((1, 0), q(1))])
        );
        assert_eq!(
            proof.remainder,
            Polynomial::from([((3, 0), q(1)), ((2, 0), q(2)), ((1, 0), q(1))])
        );
        proof.quotient_cofactor.clear();
        assert!(problem.check(&proof, &mut meter()).is_err());
    }

    #[test]
    fn basis_splits_preserve_independent_factors() {
        let divisor = diagonal(Profile::from([(q(0), 2), (half(), 1)]));
        let mut count = 0;
        for independent in [Profile::new(), Profile::from([(q(1), 2)])] {
            let g = omega(&Axis::Y.form(), &independent, &mut meter()).unwrap();
            let limit = 8 - degree(&g).unwrap();
            for i in 0..limit {
                for j in 0..limit - i {
                    let input = mul(&g, &term(i, j, q(1)), &mut meter()).unwrap();
                    let problem = Split {
                        divisor: divisor.clone(),
                        independent: independent.clone(),
                        input,
                        cap: 8,
                    };
                    let mut w = problem.prove(&mut meter()).unwrap();
                    problem.check(&w, &mut meter()).unwrap();
                    w.remainder = term(3, 0, q(1));
                    assert!(problem.check(&w, &mut meter()).is_err());
                    count += 1;
                }
            }
        }
        assert_eq!(count, 57);
        let mut s = Split {
            divisor,
            input: term(0, 0, q(1)),
            independent: origin(1),
            cap: 1,
        };
        assert!(s.prove(&mut meter()).is_err());
        s.independent.clear();
        s.cap = 0;
        assert!(s.prove(&mut meter()).is_err());
    }

    #[test]
    fn max_orders_intersect_overlapping_factors() {
        let mut profiles = vec![];
        for i in 0..3 {
            for j in 0..3 {
                let mut p = origin(i);
                if j > 0 {
                    p.insert(half(), j);
                }
                profiles.push(p);
            }
        }
        for a in &profiles {
            let f = diagonal(a.clone());
            for c in &profiles {
                let mut w = f.intersection(c, &mut meter()).unwrap();
                f.check_intersection(c, &w, &mut meter()).unwrap();
                for h in &profiles {
                    let target = omega(&f.coefficients, h, &mut meter()).unwrap();
                    let rem = divide(&target, &w.generator, Axis::X, &mut meter())
                        .unwrap()
                        .1;
                    let divides =
                        |p: &Profile| p.iter().all(|(t, &m)| h.get(t).copied().unwrap_or(0) >= m);
                    assert_eq!(rem.is_empty(), divides(a) && divides(c));
                }
                w.sites.insert(q(3), 1);
                assert!(f.check_intersection(c, &w, &mut meter()).is_err());
            }
        }
    }

    #[test]
    fn sharp_split_bound_and_nonzero_remainder() {
        let mut count = 0;
        for a in 1..=4 {
            for m in 1..=4 {
                for c in 0..=2 {
                    for d in 0..=a + m {
                        let p = Inclusion {
                            a: origin(a),
                            b: origin(m),
                            c: origin(c),
                            d: origin(d),
                            cap: c + d + 1,
                        };
                        let w = p.decide(&mut meter()).unwrap();
                        p.check(&w, &mut meter()).unwrap();
                        assert_eq!(
                            matches!(w.outcome, Outcome::Included { .. }),
                            d >= a + m - 1
                        );
                        assert_eq!(w.upstream_sufficient, d >= a + m);
                        count += 1;
                    }
                }
            }
        }
        assert_eq!(count, 288);
        let p = Inclusion {
            a: origin(2),
            b: origin(2),
            c: origin(0),
            d: origin(2),
            cap: 4,
        };
        let mut w = p.decide(&mut meter()).unwrap();
        if let Outcome::Obstructed { remainder, .. } = &mut w.outcome {
            assert_eq!(remainder, &term(1, 1, q(2)));
            remainder.clear();
        } else {
            panic!("expected obstruction");
        }
        assert!(p.check(&w, &mut meter()).is_err());
    }

    #[test]
    fn collision_uses_largest_order_and_vacuity_depends_on_cap() {
        let mut p = Inclusion {
            a: Profile::from([(q(0), 2), (q(1), 1)]),
            b: Profile::from([(q(0), 1), (q(1), 2)]),
            c: Profile::from([(half(), 2)]),
            d: Profile::from([(q(0), 2), (q(1), 3), (q(2), 2)]),
            cap: 10,
        };
        let mut w = p.decide(&mut meter()).unwrap();
        p.check(&w, &mut meter()).unwrap();
        assert_eq!(w.required[&q(1)], 3);
        assert!(matches!(w.outcome, Outcome::Included { .. }));
        assert!(!w.upstream_sufficient);
        if let Outcome::Included { first, .. } = &mut w.outcome {
            first.clear();
        }
        assert!(p.check(&w, &mut meter()).is_err());
        p.d.insert(q(1), 2);
        p.cap = 9;
        let w = p.decide(&mut meter()).unwrap();
        p.check(&w, &mut meter()).unwrap();
        assert!(matches!(w.outcome, Outcome::Obstructed { .. }));
        p.cap = 8;
        assert!(p.check(&w, &mut meter()).is_err());
        let w = p.decide(&mut meter()).unwrap();
        p.check(&w, &mut meter()).unwrap();
        assert_eq!(w.outcome, Outcome::Vacuous);
        p.cap = 34;
        assert!(p.decide(&mut meter()).is_err());
    }
}
