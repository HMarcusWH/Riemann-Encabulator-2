//! Segmented prime-power stream. A cell ends before its right event is applied.
use super::*;
use enc_arbitrary::ramp::{self, Enclosure};

pub(super) fn events(limit: usize) -> impl Iterator<Item = (u64, u64)> {
    let mut primes: Vec<usize> = Vec::new();
    for p in 2..=limit.isqrt() {
        if primes
            .iter()
            .take_while(|&&d| d * d <= p)
            .all(|d| p % d != 0)
        {
            primes.push(p);
        }
    }
    const SEGMENT: usize = 1 << 16;
    (2..=limit).step_by(SEGMENT).flat_map(move |start| {
        let end = (start + SEGMENT).min(limit + 1);
        let mut bases = vec![1u32; end - start];
        for &p in &primes {
            if p * p >= end {
                break;
            }
            for n in (start.div_ceil(p).max(p) * p..end).step_by(p) {
                bases[n - start] = 0;
            }
        }
        // Restore proper powers only after all composite markings.
        for &p in &primes {
            if p * p >= end {
                break;
            }
            let mut n = p * p;
            while n < end {
                if n >= start {
                    bases[n - start] = p as u32;
                }
                if n > limit / p {
                    break;
                }
                n *= p;
            }
        }
        bases.into_iter().enumerate().filter_map(move |(j, base)| {
            let n = (start + j) as u64;
            match base {
                0 => None,
                1 => Some((n, n)),
                p => Some((n, p as u64)),
            }
        })
    })
}

pub(super) fn window(v: &V) -> Res<(usize, usize)> {
    exact(v, &["level", "Y", "X"])?;
    let r = count(&v["level"], 2, 400)?;
    need(
        v["Y"] == r * r && v["X"] == r * r * r,
        "inconsistent cubic window",
    )?;
    Ok((r * r, r * r * r))
}
pub(super) fn pair(e: &Enclosure) -> V {
    let d = 1_000_000_000_000_000u64;
    bounds(&frac(e.0.clone(), d), &frac(e.1.clone(), d))
}
pub(super) fn integrate(v: &V, m: &mut Meter) -> Res<ramp::Energy> {
    let (a, b) = window(v)?;
    integrate_on(a, b, m)
}
pub(super) fn integrate_on(a: usize, b: usize, m: &mut Meter) -> Res<ramp::Energy> {
    m.charge(b)?;
    let e =
        ramp::integrate(a as u64, b as u64, events(b), m.max_bits, m.remaining()).map_err(|e| {
            match e {
                ramp::Error::Budget => "budget",
                ramp::Error::Capacity => "capacity",
                _ => "unsupported ramp domain",
            }
        })?;
    m.charge(e.work)?;
    Ok(e)
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    need(
        g["formula"] == "literalG-v1",
        "expected the continuous literal ramp",
    )?;
    count(&g["precision_bits"], 1, 192)?;
    let e = integrate(&g["window"], m)?;
    let mut c = json!({"cell_counts":{"cells":e.cells,"nonpositive":e.nonpositive,
      "unresolved":e.ambiguous,"nonnegative":e.cells-e.nonpositive-e.ambiguous}});
    if g["op"] != "positive" {
        c["full"] = pair(&e.full);
    }
    if g["op"] != "full" {
        c["positive"] = pair(&e.positive);
    }
    let width = (&e.positive.1 - &e.positive.0).max(&e.full.1 - &e.full.0);
    c["error"] = json!(frac(width, 1_000_000_000_000_000u64).to_string());
    answer(
        c,
        json!({"through_Y":e.through_start,"through_X":e.through_end,
        "event_at_X":e.at_end,"coarse_positive":pair(&e.coarse),"subdivisions":e.subdivisions,
        "grid_bits":192,"max_depth":18}),
        "enclosed",
    )
}
