//! Direct order-one Green estimate on the actual real horizon. A rational
//! six-coordinate background is proposed by a Gram solve. Its residual is
//! then integrated again, with all rounding charged, as a global candidate.
use super::range::{hi, ln, I};
use super::*;
use enc_arbitrary::ramp::Logs;

const BITS: usize = 192;
const GRID: i64 = 1_000_000_000_000;
#[derive(Clone, Default)]
struct Ball(Z, Z);

impl Ball {
    fn integer(x: usize) -> Self {
        let z = Z::from(x) << BITS;
        Self(z.clone(), z)
    }
    fn enclose(a: &Q, b: &Q) -> Self {
        let t = int(Z::one() << BITS);
        Self((a * &t).floor().to_integer(), (b * &t).ceil().to_integer())
    }
    fn exact(x: &Q) -> Self {
        Self::enclose(x, x)
    }
    fn center(&self) -> Q {
        frac(&self.0 + &self.1, Z::one() << (BITS + 1))
    }
    fn high(&self) -> Q {
        frac(self.1.clone(), Z::one() << BITS)
    }
    fn add(&self, x: &Self) -> Self {
        Self(&self.0 + &x.0, &self.1 + &x.1)
    }
    fn sub(&self, x: &Self) -> Self {
        Self(&self.0 - &x.1, &self.1 - &x.0)
    }
    fn times(&self, x: &Self) -> Self {
        let a = &self.0 * &x.0;
        let b = &self.0 * &x.1;
        let c = &self.1 * &x.0;
        let d = &self.1 * &x.1;
        let lo = (&a).min(&b).min(&c).min(&d);
        let h = (&a).max(&b).max(&c).max(&d);
        Self(lo >> BITS, -((-h) >> BITS))
    }
    fn by(&self, k: i32) -> Self {
        if k >= 0 {
            Self(&self.0 * k, &self.1 * k)
        } else {
            Self(&self.1 * k, &self.0 * k)
        }
    }
    fn div(&self, n: usize) -> Self {
        let d = Z::from(n);
        let z = &d - 1;
        let a = if self.0.is_negative() {
            (&self.0 - &z) / &d
        } else {
            &self.0 / &d
        };
        let b = if self.1.is_positive() {
            (&self.1 + &z) / &d
        } else {
            &self.1 / &d
        };
        Self(a, b)
    }
    fn tick(&self) -> Q {
        ceil_tick(&self.high())
    }
}
fn ceil_tick(v: &Q) -> Q {
    (v * int(GRID)).ceil() / int(GRID)
}

// Three rows contain integrals of t^k, e^t t^k and e^-t t^k. Reuse
// each boundary across adjacent cells and every entry of the normal matrix.
#[derive(Clone, Default)]
struct Table([[Ball; 5]; 3]);
impl Table {
    fn primitive(x: &Ball, recip: &Ball, t: &Ball) -> Self {
        let mut a = Self::default();
        let mut z = Ball::integer(1);
        let (mut pos, mut neg) = (Ball::default(), Ball::default());
        for i in 0..5 {
            let k = i as i32;
            pos = z.sub(&pos.by(k));
            neg = z.add(&neg.by(k));
            a.0[1][i] = pos.times(x);
            a.0[2][i] = neg.times(recip).by(-1);
            z = z.times(t);
            a.0[0][i] = z.div(i + 1);
        }
        a
    }
    fn diff(&self, other: &Self) -> Self {
        Self(std::array::from_fn(|i| {
            std::array::from_fn(|j| self.0[i][j].sub(&other.0[i][j]))
        }))
    }
    fn get(&self, i: usize, j: usize) -> &Ball {
        let row = if i < 3 && j < 3 {
            1
        } else if i >= 3 && j >= 3 {
            2
        } else {
            0
        };
        &self.0[row][i % 3 + j % 3]
    }
    fn product(&self, coeff: &[(usize, &Ball)], j: usize) -> Ball {
        coeff.iter().fold(Ball::default(), |s, (i, a)| {
            s.add(&self.get(*i, j).times(a))
        })
    }
}
struct State {
    normal: Table,
    rhs: [Ball; 6],
    norm: Ball,
    extra: Ball,
}
impl State {
    fn background(&self) -> Res<Vec<Q>> {
        let gram: matrix::Mat = (0..6)
            .map(|i| (0..6).map(|j| self.normal.get(i, j).center()).collect())
            .collect();
        let rhs: Vec<_> = self.rhs.iter().map(Ball::center).collect();
        let p = matrix::apply(&matrix::inverse(gram)?, &rhs);
        Ok(p.iter().map(ceil_tick).collect())
    }
    fn residual(&self, fit: &[Q]) -> Q {
        let b: Vec<_> = fit.iter().map(Ball::exact).collect();
        let keys: Vec<_> = b.iter().enumerate().collect();
        let mut norm = self.norm.clone();
        for (i, u) in b.iter().enumerate() {
            let v = self.normal.product(&keys, i).sub(&self.rhs[i].by(2));
            norm = norm.add(&v.times(u));
        }
        norm.tick()
    }
}
fn integrate(y: usize, x: usize, lo: usize, cap: usize, start: Table) -> Res<State> {
    let logs = Logs::new();
    let mut table = vec![Ball::default()];
    for i in 1..=x {
        let (l, h) = logs.integer(i as u64).map_err(|_| "log table range")?;
        table.push(Ball(l, h))
    }
    let mut short = vec![Ball::default(); x + 1];
    let mu = green::mobius(cap);
    for (m, &u) in mu.iter().enumerate().skip(1) {
        if u != 0 {
            for k in 1..=x / m {
                short[k * m] = short[k * m].add(&table[k].by(u))
            }
        }
    }
    let mut local = vec![Ball::default(); y + 1];
    for (n, p) in energy::events(y) {
        local[n as usize] = table[p as usize].clone()
    }
    let (gl, gh) = arithmetic::gamma()?;
    let mut c = Ball::integer(1).add(&Ball::enclose(&gl, &gh));
    let mut d = Ball::default();
    let (mut a, mut b) = (Ball::default(), Ball::default());
    let mut last = start.clone();
    let mut state = State {
        normal: Table::default(),
        rhs: Default::default(),
        norm: Ball::default(),
        extra: Ball::default(),
    };
    let minus = Ball::integer(1).by(-1);
    for n in 1..x {
        if n < y {
            c = c.add(&local[n].div(n));
            d = d.sub(&local[n])
        }
        if n < lo {
            continue;
        }
        if n > lo {
            a = a.add(&short[n].div(n));
            b = b.sub(&short[n])
        }
        let right = Table::primitive(
            &Ball::integer(n + 1),
            &Ball::integer(1).div(n + 1),
            &table[n + 1],
        );
        let cell = right.diff(&last);
        let entries = [(0, &a), (3, &b)];
        for j in 0..6 {
            let v = cell.product(&entries, j);
            state.rhs[j] = state.rhs[j].add(&v);
            if j == 0 || j == 3 {
                state.norm = state.norm.add(&v.times(if j == 0 { &a } else { &b }))
            }
        }
        if n < y {
            let f = [(0, &c), (1, &minus), (3, &d)];
            for (j, u) in f {
                state.extra = state.extra.add(&u.times(&cell.product(&f, j)))
            }
        }
        last = right;
    }
    state.normal = last.diff(&start);
    Ok(state)
}
#[allow(clippy::too_many_arguments)]
pub(super) fn project(
    window: &V,
    energy: &V,
    lx: &I,
    a: &Q,
    b: &Q,
    lo: usize,
    cap: usize,
    m: &mut Meter,
) -> Res<(Q, V)> {
    let (y, x) = energy::window(window)?;
    need(
        (125..=21952).contains(&x) && lo < y && b < &int(lo + 1) && a > &int(lo),
        "finite projection domain",
    )?;
    need(m.max_bits >= 4096, "capacity")?;
    m.charge(6144 + x * 96)?;
    let span_lo = ln(&lx.0)?.0 * int(2);
    let span_hi = ln(&lx.1)?.1 * int(2);
    let start = Table::primitive(
        &Ball::enclose(a, b),
        &Ball::enclose(&b.recip(), &a.recip()),
        &Ball::enclose(&(&lx.0 - &span_hi), &(&lx.1 - span_lo)),
    );
    let state = integrate(y, x, lo, cap, start)?;
    let fit = state.background()?;
    let extra = state.extra.tick();
    let residual = state.residual(&fit);
    let (low, high) = interval(energy)?;
    need(
        low >= int(0) && extra >= int(0) && residual >= int(0),
        "nonnegative squared costs",
    )?;
    let full = ceil_tick(&high);
    let local = green::root(&(&span_hi * (&full + &extra)), true);
    let short = green::root(&(&span_hi * &residual), true);
    let upper = ceil_tick(&(&local + &short));
    let w = json!({"method":"projected_cells","order":1,"M":cap,"floor_A":lo,"A":dyadic(a,b,96),
        "energy_start":y,"full":energy,"parent_upper":full.to_string(),"extra":extra.to_string(),
        "fit":fit.iter().map(ToString::to_string).collect::<Vec<_>>(),"short_squared":residual.to_string(),
        "local":local.to_string(),"short":short.to_string(),"span_upper":hi(&span_hi).to_string(),
        "degree_cap":2,"strict_left":true,"H_through":lo,"long_background":"local-short",
        "local_background":"(x*(log(x)-1-gamma)-H_A(x))/sqrt(x)","grid":GRID});
    Ok((upper, w))
}
