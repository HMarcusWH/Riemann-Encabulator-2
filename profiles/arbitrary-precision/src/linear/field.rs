//! Prime-field arithmetic for elimination and a deterministic primality test.

use num_bigint::BigInt;
use num_integer::Integer;
use num_traits::{Signed, ToPrimitive, Zero};

/// Largest supported modulus. Products of two residues fit in `u128`.
pub const MAX_MODULUS: u64 = (1 << 63) - 1;

/// Reduction for one prime modulus. Moduli below 2³² use Barrett reduction on
/// `u64`; larger moduli use a `u128` remainder.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Field {
    p: u64,
    barrett: u64,
}

impl Field {
    /// Accept a prime modulus from 2 to `MAX_MODULUS`.
    pub fn new(p: u64) -> Option<Self> {
        if !(2..=MAX_MODULUS).contains(&p) || !is_prime(p) {
            return None;
        }
        let barrett = if p < (1 << 32) {
            ((1u128 << 64) / u128::from(p)) as u64
        } else {
            0
        };
        Some(Self { p, barrett })
    }

    pub const fn modulus(self) -> u64 {
        self.p
    }

    pub(crate) const fn small(self) -> bool {
        self.barrett != 0
    }

    /// Reduce a value below 2⁶⁴ for a modulus below 2³².
    #[inline(always)]
    pub(crate) fn reduce_small(self, x: u64) -> u64 {
        let q = ((u128::from(x) * u128::from(self.barrett)) >> 64) as u64;
        let mut r = x - q * self.p;
        if r >= self.p {
            r -= self.p;
        }
        r
    }

    #[inline]
    pub fn mul(self, a: u64, b: u64) -> u64 {
        if self.small() {
            self.reduce_small(a * b)
        } else {
            (u128::from(a) * u128::from(b) % u128::from(self.p)) as u64
        }
    }

    #[inline]
    pub fn add(self, a: u64, b: u64) -> u64 {
        let s = u128::from(a) + u128::from(b);
        (if s >= u128::from(self.p) {
            s - u128::from(self.p)
        } else {
            s
        }) as u64
    }

    #[inline]
    pub fn neg(self, a: u64) -> u64 {
        if a == 0 {
            0
        } else {
            self.p - a
        }
    }

    pub fn pow(self, mut base: u64, mut exp: u64) -> u64 {
        let mut acc = 1 % self.p;
        while exp > 0 {
            if exp & 1 == 1 {
                acc = self.mul(acc, base);
            }
            base = self.mul(base, base);
            exp >>= 1;
        }
        acc
    }

    /// Inverse of a nonzero residue by Fermat's little theorem.
    pub fn inv(self, a: u64) -> u64 {
        debug_assert!(a != 0);
        self.pow(a, self.p - 2)
    }

    /// Residue of an integer.
    pub fn residue(self, value: &BigInt) -> u64 {
        let r = value.mod_floor(&BigInt::from(self.p));
        r.to_u64().unwrap_or(0)
    }

    /// Residue of `numerator / denominator`, or `None` when p divides the denominator.
    pub fn ratio(self, numerator: &BigInt, denominator: &BigInt) -> Option<u64> {
        let d = self.residue(denominator);
        if d == 0 {
            return None;
        }
        Some(self.mul(self.residue(numerator), self.inv(d)))
    }

    /// Represent a residue as the symmetric integer in (-p/2, p/2].
    pub fn signed(self, a: u64) -> BigInt {
        if a > self.p / 2 {
            BigInt::from(a) - BigInt::from(self.p)
        } else {
            BigInt::from(a)
        }
    }
}

fn mul_mod(a: u64, b: u64, m: u64) -> u64 {
    (u128::from(a) * u128::from(b) % u128::from(m)) as u64
}

fn pow_mod(mut base: u64, mut exp: u64, m: u64) -> u64 {
    let mut acc = 1 % m;
    base %= m;
    while exp > 0 {
        if exp & 1 == 1 {
            acc = mul_mod(acc, base, m);
        }
        base = mul_mod(base, base, m);
        exp >>= 1;
    }
    acc
}

/// Deterministic Miller–Rabin for every `u64`.
/// The first twelve prime bases are sufficient below 3.3·10²⁴.
pub fn is_prime(n: u64) -> bool {
    const BASES: [u64; 12] = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37];
    if n < 2 {
        return false;
    }
    for p in BASES {
        if n % p == 0 {
            return n == p;
        }
    }
    let mut d = n - 1;
    let mut s = 0;
    while d % 2 == 0 {
        d /= 2;
        s += 1;
    }
    'witness: for a in BASES {
        let mut x = pow_mod(a, d, n);
        if x == 1 || x == n - 1 {
            continue;
        }
        for _ in 1..s {
            x = mul_mod(x, x, n);
            if x == n - 1 {
                continue 'witness;
            }
        }
        return false;
    }
    true
}

/// Primes below 2³¹ in descending order, for multimodular reconstruction.
pub(crate) struct Primes {
    next: u64,
}

impl Primes {
    pub(crate) const fn new() -> Self {
        Self {
            next: (1 << 31) - 1,
        }
    }
}

impl Iterator for Primes {
    type Item = Field;

    fn next(&mut self) -> Option<Field> {
        while self.next > (1 << 30) {
            let candidate = self.next;
            self.next -= 2;
            if let Some(field) = Field::new(candidate) {
                return Some(field);
            }
        }
        None
    }
}

/// Rational reconstruction of `x mod m` as `a/b` with |a|, b ≤ √(m/2).
pub(crate) fn reconstruct(x: &BigInt, m: &BigInt) -> Option<(BigInt, BigInt)> {
    let bound = (m >> 1usize).sqrt();
    let (mut r0, mut r1) = (m.clone(), x.mod_floor(m));
    let (mut t0, mut t1) = (BigInt::zero(), BigInt::from(1));
    while r1 > bound {
        let (q, r) = r0.div_rem(&r1);
        r0 = std::mem::replace(&mut r1, r);
        let t = &t0 - &q * &t1;
        t0 = std::mem::replace(&mut t1, t);
    }
    if t1.is_zero() || t1.abs() > bound {
        return None;
    }
    let (a, b) = if t1.is_negative() {
        (-r1, -t1)
    } else {
        (r1, t1)
    };
    if !a.gcd(&b).eq(&BigInt::from(1)) {
        return None;
    }
    Some((a, b))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn primality_matches_trial_division() {
        for n in 0..5000u64 {
            let trial = n >= 2 && (2..n).take_while(|d| d * d <= n).all(|d| n % d != 0);
            assert_eq!(is_prime(n), trial, "{n}");
        }
        assert!(is_prime((1 << 61) - 1));
        assert!(is_prime((1 << 31) - 1));
        assert!(!is_prime(3_215_031_751)); // strong pseudoprime to bases 2, 3, 5, 7
        assert!(!is_prime(MAX_MODULUS));
    }

    #[test]
    fn barrett_and_wide_reduction_agree() {
        let small = Field::new((1 << 31) - 1).unwrap();
        let wide = Field::new((1 << 61) - 1).unwrap();
        for (a, b) in [(0, 5), (12345, 67890), (2_147_483_646, 2_147_483_646)] {
            assert_eq!(small.mul(a, b), mul_mod(a, b, small.modulus()));
            assert_eq!(wide.mul(a, b), mul_mod(a, b, wide.modulus()));
        }
        assert_eq!(small.mul(small.inv(77), 77), 1);
        assert_eq!(wide.mul(wide.inv(77), 77), 1);
        assert!(Field::new(91).is_none());
    }

    #[test]
    fn reconstruct_small_fractions() {
        let m = BigInt::from(2_147_483_647u64) * BigInt::from(2_147_483_629u64);
        let field_value = |a: i64, b: i64| {
            let inv = BigInt::from(b).modinv(&m).unwrap();
            (BigInt::from(a) * inv).mod_floor(&m)
        };
        for (a, b) in [(1, 1), (-3, 7), (22, 15), (0, 1)] {
            let x = field_value(a, b);
            assert_eq!(
                reconstruct(&x, &m),
                Some((BigInt::from(a), BigInt::from(b)))
            );
        }
    }
}
