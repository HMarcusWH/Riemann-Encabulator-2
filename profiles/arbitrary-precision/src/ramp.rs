//! Directed integration of a logarithmic ramp with discrete changes of slope.
//!
//! The input iterator supplies strictly increasing (position, base) pairs.
//! Each adds ln(base) (x/position - 1) from that position onwards.
//! The caller owns the provenance and completeness of this event stream.
//! For example, an empty stream really means no events.
use num_bigint::BigInt as Z;
use num_integer::Integer;
use num_traits::{One, Zero};

const P: usize = 192;
pub const LOG_ERROR: usize = 65_536;
const DEPTH: usize = 18;

/// Closed integer endpoints in units of one quadrillionth.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Enclosure(pub Z, pub Z);

/// Results retain both the initial split and the refined positive part.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Energy {
    pub full: Enclosure,
    pub positive: Enclosure,
    pub coarse: Enclosure,
    pub through_start: usize,
    pub through_end: usize,
    pub at_end: bool,
    pub cells: usize,
    pub nonpositive: usize,
    pub ambiguous: usize,
    pub subdivisions: usize,
    pub work: usize,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    Domain,
    Capacity,
    Budget,
    Mismatch,
}

// One bin per 1/256, with 1 <= a/b <= 2. Positive terms are rounded
// down. The missing tail after 66 terms is below one unit at 192 bits.
// In a residual bin u < 1/512, so 12 terms suffice. Even allowing 16
// units per term and 26 copies of log(2), total error is < LOG_ERROR.
fn partial(a: u64, b: u64, n: usize) -> Z {
    let mut term = (Z::from(a - b) << P) / (a + b);
    let step = (&term * &term) >> P;
    let mut total = Z::zero();
    for j in 0..n {
        total += &term / (2 * j + 1);
        term = (term * &step) >> P;
    }
    total << 1
}
/// Reusable table of directed integer logarithms on a 192-bit grid.
pub struct Logs {
    bin: Vec<Z>,
    unit: Z,
}
impl Default for Logs {
    fn default() -> Self {
        Self::new()
    }
}
impl Logs {
    /// Allocate the fixed reduction table once per stream.
    pub fn new() -> Self {
        Self {
            bin: (256..=512).map(|a| partial(a, 256, 66)).collect(),
            unit: Z::one() << P,
        }
    }
    /// Enclose ln(x) in units of 2^-192. The same domain as the
    /// integer event stream makes the absolute rounding allowance uniform.
    pub fn integer(&self, x: u64) -> Result<(Z, Z), Error> {
        if !(1..1 << 26).contains(&x) {
            return Err(Error::Domain);
        }
        let l = self.at(x, 0);
        let h = &l + LOG_ERROR;
        Ok((l, h))
    }
    /// Recompute both endpoints at the original argument.
    pub fn review_integer(&self, x: u64, endpoints: &(Z, Z)) -> Result<(), Error> {
        if self.integer(x)? == *endpoints {
            Ok(())
        } else {
            Err(Error::Mismatch)
        }
    }
    fn at(&self, x: u64, shift: usize) -> Z {
        let exponent = x.ilog2() as usize;
        let bin = (x << 8) >> exponent;
        &self.bin[256] * (exponent - shift)
            + &self.bin[bin as usize - 256]
            + partial(x << 8, bin << exponent, 12)
    }
    // Harmonic sum and signed Euler–Maclaurin corrections at n=1024.
    // The first omitted term |B20|/(20 n^20) < 2^-192. The initial
    // uncertainty includes 1024 floors, nine corrections and log(n).
    fn intercept(&self) -> Z {
        let mut y = &self.unit - (&self.unit >> 11usize) - self.at(1024, 0) - LOG_ERROR - 1;
        for i in 1..=1024 {
            y += &self.unit / i;
        }
        let bern: [(i32, i32); 9] = [
            (1, 6),
            (-1, 30),
            (1, 42),
            (-1, 30),
            (5, 66),
            (-691, 2730),
            (7, 6),
            (-3617, 510),
            (43867, 798),
        ];
        for (i, (a, b)) in bern.into_iter().enumerate() {
            let k = 2 * (i + 1);
            y += (&self.unit * a).div_floor(&((Z::from(b) * k) << (10 * k)));
        }
        y
    }
}
struct State<'a> {
    log: &'a Logs,
    c: Z,
    b: Z,
    count: usize,
    subdivisions: usize,
    remaining: usize,
}
struct Endpoint {
    f: Z,
    upper: Z,
    ratio: Z,
    high_ratio: Z,
}
#[derive(Default)]
struct Cell {
    full: [Z; 2],
    positive: [Z; 2],
    coarse: [Z; 2],
    negative: usize,
    ambiguous: usize,
}
impl State<'_> {
    fn charge(&mut self, work: usize) -> Result<(), Error> {
        self.remaining = self.remaining.checked_sub(work).ok_or(Error::Budget)?;
        Ok(())
    }
    fn endpoint(&self, x: u64, shift: usize, lx: &Z) -> Result<Endpoint, Error> {
        let t = &self.log.unit;
        let lo = &self.c - lx - LOG_ERROR;
        let hi = &self.c - lx + LOG_ERROR + 1040 + self.count * (LOG_ERROR + 1);
        if lo <= Z::zero() {
            return Err(Error::Domain);
        }
        let high_b = &self.b + self.count * LOG_ERROR;
        let primitive = |d: &Z, b: &Z, other: &Z| {
            ((((d + t).pow(2) + t * t) * x) >> (P + shift)) + ((b * d * d) >> (2 * P))
                - ((((other * other) << shift) / x) >> P)
        };
        Ok(Endpoint {
            f: primitive(&lo, &self.b, &high_b) - 1,
            upper: primitive(&hi, &high_b, &self.b) + 2,
            ratio: lo - ((&high_b << shift) / x) - 1,
            high_ratio: hi - ((&self.b << shift) / x),
        })
    }
    fn cell(&mut self, u: u64, v: u64, a: &Z, b: &Z, s: usize) -> Result<Cell, Error> {
        let left = self.endpoint(u, s, a)?;
        let right = self.endpoint(v, s, b)?;
        let full = [
            (&right.f - &left.upper).max(Z::zero()),
            right.upper - left.f,
        ];
        if full[1] < full[0] {
            return Err(Error::Domain);
        }
        let mut out = Cell {
            full,
            ..Cell::default()
        };
        if left.ratio.min(right.ratio) >= Z::zero() {
            out.positive = out.full.clone();
            out.coarse = out.full.clone();
        } else if left.high_ratio.max(right.high_ratio) * 8 * u * u
            + (&self.log.unit * (v - u) * (v - u))
            <= Z::zero()
        {
            out.negative = 1;
        } else {
            out.ambiguous = 1;
            out.coarse[1] = out.full[1].clone();
            if s == DEPTH {
                out.positive = out.coarse.clone();
            } else {
                self.charge(32)?;
                self.subdivisions += 1;
                let mid = self.log.at(u + v, s + 1);
                let l = self.cell(2 * u, u + v, a, &mid, s + 1)?;
                let r = self.cell(u + v, 2 * v, &mid, b, s + 1)?;
                out.positive = [
                    &l.positive[0] + &r.positive[0],
                    (&l.positive[1] + &r.positive[1]).min(out.full[1].clone()),
                ];
                if out.positive[0] > out.positive[1] {
                    return Err(Error::Domain);
                }
            }
        }
        Ok(out)
    }
}

fn display([a, b]: [Z; 2]) -> Enclosure {
    let d = 1_000_000_000_000_000u64;
    Enclosure((a * d) >> P, (b * d).div_ceil(&(Z::one() << P)))
}

/// Integrate G²/x² and max(G,0)²/x² on `[start,end]` for the supplied events.
/// G begins at x(1+γ−ln x). The fixed 192-bit grid requires a 768-bit
/// intermediate budget. Refuse an unsupported sign in the primitive bound.
///
/// ~~~
/// use riemann_encabulator_arbitrary_precision::ramp::{integrate, review};
/// let events = [(2,2),(3,3),(4,2),(5,5),(7,7),(8,2)];
/// let e = integrate(4,8,events,768,10000).unwrap();
/// assert_eq!(e.cells, 3);
/// review(4,8,events,768,10000,&e).unwrap();
/// ~~~
pub fn integrate(
    start: u64,
    end: u64,
    events: impl IntoIterator<Item = (u64, u64)>,
    bits: usize,
    work: usize,
) -> Result<Energy, Error> {
    if start == 0 || start >= end || end >= 1 << 26 {
        return Err(Error::Domain);
    }
    if bits < 768 {
        return Err(Error::Capacity);
    }
    let remaining = work.checked_sub(2048).ok_or(Error::Budget)?;
    let log = Logs::new();
    let mut state = State {
        log: &log,
        c: log.intercept(),
        b: Z::zero(),
        count: 0,
        subdivisions: 0,
        remaining,
    };
    let mut total = Cell::default();
    let mut first = 0;
    let mut at_end = false;
    let mut prev = 0;
    let mut last_log = log.at(start, 0);
    let mut cells = 0;
    // A final synthetic sentinel closes the last cell but is never an event.
    for event in events.into_iter().map(Some).chain([None]) {
        let (n, p) = event.unwrap_or((end + 1, 0));
        if event.is_some() && n > end {
            return Err(Error::Domain);
        }
        if n <= prev || n > end + 1 || (n <= end && !(2..=n).contains(&p)) || (n > end && p != 0) {
            return Err(Error::Domain);
        }
        state.charge(20)?;
        let v = n.min(end);
        let u = start.max(prev);
        let l = log.at(v, 0);
        if u < v {
            let part = state.cell(u, v, &last_log, &l, 0)?;
            for i in 0..2 {
                total.full[i] += &part.full[i];
                total.positive[i] += &part.positive[i];
                total.coarse[i] += &part.coarse[i];
            }
            total.negative += part.negative;
            total.ambiguous += part.ambiguous;
            cells += 1;
            last_log = l.clone();
        }
        if n > end {
            continue;
        }
        let weight = if p == n { l } else { log.at(p, 0) };
        state.c += &weight / n;
        state.b += weight;
        state.count += 1;
        if n <= start {
            first += 1;
        }
        at_end = n == end;
        prev = n;
    }
    Ok(Energy {
        full: display(total.full),
        positive: display(total.positive),
        coarse: display(total.coarse),
        through_start: first,
        through_end: state.count,
        at_end,
        cells,
        nonpositive: total.negative,
        ambiguous: total.ambiguous,
        subdivisions: state.subdivisions,
        work: work - state.remaining,
    })
}

/// Recheck original events, budgets, seam counts and all six endpoints.
pub fn review(
    start: u64,
    end: u64,
    events: impl IntoIterator<Item = (u64, u64)>,
    bits: usize,
    work: usize,
    claim: &Energy,
) -> Result<(), Error> {
    if &integrate(start, end, events, bits, work)? != claim {
        return Err(Error::Mismatch);
    }
    Ok(())
}
