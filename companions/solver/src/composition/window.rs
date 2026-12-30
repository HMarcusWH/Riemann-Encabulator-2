//! Bound a requested common window before any child or integration starts.
use super::{exact, Res, V};

fn bounded(v: &V, low: usize, high: usize) -> Res<usize> {
    v.as_u64()
        .and_then(|n| usize::try_from(n).ok())
        .filter(|n| (low..=high).contains(n))
        .ok_or_else(|| "invalid common window selection".into())
}

fn selected(d: &V) -> Res<Option<usize>> {
    let p = &d["selection"];
    exact(p, &["origin", "stride", "cap", "after_X"])?;
    let start = bounded(&p["origin"], 5, 400)?;
    let step = bounded(&p["stride"], 1, 2_000_000)?;
    let cap = bounded(&p["cap"], 2, 400)?;
    let after = bounded(&p["after_X"], 0, 400usize.pow(3))?;
    let n = bounded(&d["n"], 1, 1_000_000)?;
    // First integer above exp((n+2)/2). The reviewer derives these
    // cutoffs from rational Taylor intervals. For n >= 10 none fits.
    let aperture = [5, 8, 13, 21, 34, 55, 91, 149, 245, 404][n.min(10) - 1];
    let (lo, hi) = match d["method"].as_str() {
        Some("direct_cells") => (4, 16),
        Some("projected_cells") => (5, 28),
        Some("finite_bernoulli") => (289, 400),
        _ => return Err("unsupported common window method".into()),
    };
    Ok((start..=cap.min(hi))
        .step_by(step)
        .find(|&r| r >= lo.max(aperture) && r.pow(3) > after))
}

// Count primes through x using the distinct quotients floor(x/i).
// On the p pass remove multiples whose least prime divisor is p.
// The table has at most 2*sqrt(x) entries, even for the largest window.
fn primes_through(x: usize) -> usize {
    let n = x.isqrt();
    let mut small: Vec<_> = (0..=n).map(|k| k.saturating_sub(1)).collect();
    let mut large: Vec<_> = (0..=n).map(|i| x / i.max(1) - 1).collect();
    for p in 2..=n {
        let prior = small[p - 1];
        if small[p] == prior {
            continue;
        }
        for i in 1..=n.min(x / (p * p)) {
            let t = x / (i * p);
            let remaining = if t <= n { small[t] } else { large[i * p] };
            large[i] -= remaining - prior;
        }
        for k in (p * p..=n).rev() {
            small[k] -= small[k / p] - prior;
        }
    }
    large[1]
}

pub(super) fn estimate(
    s: &V,
    slots: usize,
    bytes: usize,
    limits: &V,
    missing: &mut Vec<String>,
) -> Res<usize> {
    let d = &s["data"];
    let overhead = slots * (32 + bytes.div_ceil(16));
    let Some(r) = selected(d)? else {
        missing.push("no_common_hit".into());
        return Ok(overhead);
    };
    let x = r.pow(3);
    // A lower bound only. Further prime powers, cells, final framing
    // and the other leaves are still charged in full at replay time.
    let pass = x + 2048 + 20 * primes_through(x);
    let shared = s["layout"] == "shared_cells_v1";
    let floor = if shared {
        // The common energy leaf and both outer witnesses.
        overhead + 3 * pass
    } else {
        let width = crate::calculus::window_dimension(r)?;
        let children = if d["method"] == "finite_bernoulli" {
            7 * (1_000_000 + 5 * x / 2) + 128 * (width + r * r)
        } else {
            let factor = if d["method"] == "projected_cells" {
                512
            } else {
                2048
            };
            8192 + 12 * x + 20_000 + 8 * x + 128 * width + 131_072 + factor * x
        };
        overhead + children + 2 * pass
    };
    if !shared && floor > 1_000_000_000 {
        missing.push("expanded_budget_try_shared_cells_v1".into());
    } else if d["method"] == "finite_bernoulli" {
        for key in ["replay_work", "construct_work"] {
            if floor > bounded(&limits[key], 1, 1_000_000_000)? {
                missing.push(key.into());
            }
        }
    }
    Ok(floor)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn count_matches_the_first_impossible_expansion() {
        for (x, expected) in [(125, 30), (10_000, 1229), (354usize.pow(3), 2_681_911)] {
            assert_eq!(primes_through(x), expected);
        }
    }
}
