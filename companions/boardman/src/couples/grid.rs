//! Two commuting recurrences define the differential, not just its samples.
use super::*;

pub(super) struct Grid {
    p: i64,
    u: Vec<i64>,
    v: Vec<i64>,
    seed: Vec<Vec<i64>>,
    degree: i64,
}
fn vector(x: &V, p: i64) -> R<Vec<i64>> {
    let a = x.as_array().ok_or("expected recurrence vector")?;
    require((1..=8).contains(&a.len()), "order must be 1 through 8")?;
    a.iter().map(|z| integer(z, 0, p - 1)).collect()
}
/// Evaluate x^n in the quotient by x^d - sum(c_i x^i).
fn power(c: &[i64], mut n: i64, p: i64) -> Vec<i64> {
    let d = c.len();
    let product = |a: &[i64], b: &[i64]| {
        let mut r = vec![0; 2 * d - 1];
        for (i, &x) in a.iter().enumerate() {
            for (j, &y) in b.iter().enumerate() {
                r[i + j] = (r[i + j] + x * y) % p
            }
        }
        for i in (d..2 * d - 1).rev() {
            let x = r[i];
            for (j, &k) in c.iter().enumerate() {
                r[i - d + j] = (r[i - d + j] + x * k) % p
            }
        }
        r.truncate(d);
        r
    };
    let mut a = vec![0; d];
    a[0] = 1;
    let mut x = vec![0; d];
    if d == 1 {
        x[0] = c[0]
    } else {
        x[1] = 1
    }
    while n > 0 {
        if n % 2 == 1 {
            a = product(&a, &x)
        }
        x = product(&x, &x);
        n /= 2;
    }
    a
}
impl Grid {
    pub(super) fn parse(b: &V, reverse: bool) -> R<Self> {
        fields(b, &["model", "degree", "prime", "u", "v", "seed"], &[])?;
        let p = integer(&b["prime"], 2, 65521)?;
        module(&json!({"prime":p}))?;
        let u = vector(&b["u"], p)?;
        let v = vector(&b["v"], p)?;
        let rows = b["seed"].as_array().ok_or("seed matrix")?;
        require(rows.len() == u.len(), "seed height")?;
        let seed = rows.iter().map(|r| vector(r, p)).collect::<R<Vec<_>>>()?;
        require(seed.iter().all(|r| r.len() == v.len()), "seed width")?;
        let d = integer(&b["degree"], -10000, 10000)?;
        Ok(Self {
            p,
            u,
            v,
            seed,
            degree: if reverse { -d } else { d },
        })
    }
    fn value(&self, u: i64, v: i64) -> i64 {
        let x = power(&self.u, u - 1, self.p);
        let y = power(&self.v, v - 1, self.p);
        let mut a = 0;
        for (i, r) in self.seed.iter().enumerate() {
            for (j, &b) in r.iter().enumerate() {
                a = (a + x[i] * b * y[j]) % self.p;
            }
        }
        a
    }
    pub(super) fn probe(&self, x: &V) -> R<V> {
        fields(x, &["bar", "u", "v", "s", "page", "depth"], &[])?;
        let u = integer(&x["u"], 1, 1_000_000)?;
        let v = integer(&x["v"], 1, 1_000_000)?;
        let c = self.value(u, v);
        let bar = Bar {
            model: Model::Interval,
            once: true,
            degree: [self.degree + 1, 0, 0],
            left: Some([1 - u, 0, 0]),
            right: Some([v, 0, 0]),
            // Validate probe limits even for a missing summand. In that case
            // no interval and hence no page differential is returned.
            signs: [1, 1, c.max(1)],
        };
        let result = bar.probe(&json!({"n":0,"page":x["page"],"depth":x["depth"],"s":x["s"]}))?;
        Ok(json!({"coordinate":c,"summand":(c!=0).then_some(result)}))
    }
    pub(super) fn row(&self) -> V {
        let (d, e) = (self.u.len() as i64, self.v.len() as i64);
        let mut delays = Vec::new();
        let (mut long_u, mut long_v) = (false, false);
        let mut tail = Vec::new();
        // After d (respectively e) shifts the companion operator acts
        // invertibly on its stable image. Nonzero states there recur.
        for u in 1..=2 * d {
            let mut line = vec![];
            for v in 1..=2 * e {
                let c = self.value(u, v);
                if u > d && v > e {
                    line.push(c)
                }
                if c != 0 {
                    long_u |= u > d;
                    long_v |= v > e;
                    if u <= d && v <= e {
                        delays.push(u + v)
                    }
                }
            }
            if u > d {
                tail.push(line)
            }
        }
        let zero = tail.iter().flatten().all(|&x| x == 0);
        let finite = !long_u && !long_v;
        json!({"exactness":"recurrence_grid","source_degree":self.degree,
           "shifted_seed":tail,"unbounded_u":long_u,"unbounded_v":long_v,
           "min_delay":delays.iter().min(),"max_delay":if finite{delays.iter().max()}else{None},
           "limit":"zero","colimit":"zero","ML":!long_v,
           "derived_limit":if long_v{"tail_cokernel"}else{"zero"},
           "RE":if long_v{"persistent_vertical"}else{"zero"},
           "inner_lim1":if long_v{"tail_cokernel"}else{"zero"},
           "outer_map":if !zero{"surviving_diagonal"}else if long_v{"killed_below_stripes"}else{"zero"},
           "W":if zero{"zero"}else{"nonzero"},
           "nested_crossing_cap":zero.then_some(d.max(e)),
           "crossing_bounds":zero.then_some([[d+1,0,0],[e+1,0,0]])})
    }
}
