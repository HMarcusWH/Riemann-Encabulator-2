//! Integer lifts of the two finite models in zeta-23-lean, PR 346.
//! Integer arithmetic also encloses the literal energy on each unit cell.
use super::*;

fn gcd(mut a: usize, mut b: usize) -> usize {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn lcm(limit: usize) -> Z {
    let mut n = Z::one();
    for k in 2..=limit {
        let residue = usize::try_from(&n % k).expect("residue below k");
        n *= k / gcd(k, residue);
    }
    n
}

fn mu(limit: usize) -> Vec<i8> {
    let mut sieve = vec![0; limit + 1];
    enc_core::mobius::mobius_sieve_into(&mut sieve[1..]);
    sieve
}

fn six(n: &Z, d: &Z) -> String {
    let t = (n.abs() * 2_000_000u32 + d) / (d * 2u32);
    let whole = &t / 1_000_000u32;
    let rest = u32::try_from(&t % 1_000_000u32).expect("fractional digits");
    format!(
        "{}{whole}.{rest:06}",
        if n.is_negative() { "-" } else { "" }
    )
}

// Evaluate the truncated atanh series over the common denominator
// lcm(1,...,2k) * b^(2k-1) by descending Horner steps.
fn series(a: usize, b: usize, k: usize, m: &Z) -> Q {
    let mut t = Z::zero();
    let mut scale = Z::one();
    for i in (0..k).rev() {
        t = t * (a * a) + (m / (2 * i + 1)) * &scale;
        scale *= b * b;
    }
    Q::new(t * (2 * a), scale / b * m)
}

fn logs(limit: usize, k: usize) -> (Vec<Z>, Vec<Z>) {
    let mut ell = vec![Z::zero(); limit + 1];
    let mut lambda = ell.clone();
    let m = lcm(2 * k);
    let two = series(1, 3, k, &m);
    for p in 2..=limit {
        if !ell[p].is_zero() {
            continue;
        }
        let e = p.ilog2();
        let base = 1usize << e;
        let v = &two * Z::from(e) + series(p - base, p + base, k, &m);
        let lp = (v.numer() << k) / v.denom();
        let mut power = p;
        while power <= limit {
            lambda[power] = lp.clone();
            for n in (power..=limit).step_by(power) {
                ell[n] += &lp;
            }
            power *= p;
        }
    }
    (ell, lambda)
}

// D = N^3 * A^2 * (T-1)(2T-1), A=2^K, N=lcm(1,...,T).
// D clears all normalization factors, and even the divisors in H once
// x^2 is supplied. This avoids rational arithmetic in the sample loop.
struct Scale {
    d: Z,
    u: Z,
    a: Z,
    c: Z,
    b: Z,
}
fn scale(t: usize, den: &Z, n: &Z, h: &[Z], ell: &[Z], weighted: &[Z]) -> Scale {
    let na = n * den;
    let gamma = &h[t] * den - n * &ell[t];
    let alpha = &na + &gamma;
    let c = &weighted[t] * &na * 2u32 - (&ell[t] * n).pow(2) + gamma.pow(2);
    let mut integral = Z::zero();
    for i in 1..=t {
        let v = t - i;
        let log = &ell[t] - &ell[i];
        let first = (&ell[i] * n + &alpha) * (&log * t - den * v) * n * (2 * t);
        let second = (&log * n * t).pow(2);
        integral += (first - second - &c * (2 * v * v)) * (n / i);
    }
    let factor = (t - 1) * (2 * t - 1);
    let d = na.pow(2) * n * factor;
    Scale {
        u: &d / den,
        a: alpha * na * n * factor,
        c: c * n * factor,
        b: integral * 3u32,
        d,
    }
}

pub(super) fn window(goal: &Value, meter: &mut Meter) -> Response {
    object(goal, &["kind", "format", "level"])?;
    let l = index(&goal["level"], 2, 10)?;
    let t = l.pow(3);
    let k = 8 * (t.ilog2() + 1) as usize;
    meter.charge(t * (2 * k + t * 4))?;
    require(meter.max_bits >= 16 * t + 8 * k + 512, "budget")?;
    let n = lcm(t);
    require(
        meter.max_bits >= 12 * n.bits() as usize + 4 * k + 192,
        "budget",
    )?;
    let (ell, lambda) = logs(t, k);
    let mu = mu(t);
    let mut h = vec![Z::zero()];
    let mut weighted = h.clone();
    let mut logsum = h.clone();
    for i in 1..=t {
        let unit = &n / i;
        h.push(&h[i - 1] + &unit);
        weighted.push(&weighted[i - 1] + &ell[i] * unit);
        logsum.push(&logsum[i - 1] + &ell[i]);
    }
    let Scale { u, a, c, b, d } = scale(t, &(Z::one() << k), &n, &h, &ell, &weighted);
    let mut signed = Z::zero();
    let mut diagonal = Z::zero();
    let mut positive = Z::zero();
    // Interval for G(t)/t on each unit cell. Harmonic sums and logarithm
    // endpoints are scaled by N*A. The prime-power term increases on the cell.
    let a_log = Z::one() << k;
    let unit = &n * &a_log;
    let err = 2 * (t.ilog2() + 1);
    let alpha_upper = &unit + &h[t] * &a_log - &ell[t] * &n;
    let alpha_lower = &alpha_upper - &n * err - &unit / t;
    let mut bounds: [Z; 4] = Default::default();
    let mut pairs = 0usize;
    let stride = (&u / &n) / &n;
    let alpha = (&a / &n) / &n;
    let u_log: Vec<_> = ell.iter().map(|e| &stride * e).collect();
    let constant: Vec<_> = (0..=t).map(|m| &u * &logsum[m] + &a * m).collect();
    let harmonic: Vec<_> = (0..=t)
        .map(|m| &stride * &weighted[m] * 2u32 + &alpha * &h[m])
        .collect();
    let mut prime0 = Z::zero();
    let mut prime1 = Z::zero();
    for x in 1..t {
        if !lambda[x].is_zero() {
            prime0 += &lambda[x] * (&n / x);
            prime1 += &lambda[x];
        }
        if x < l * l {
            continue;
        }
        let lo = &prime0 - &prime1 * (&n / x) + &alpha_lower - (&ell[x + 1] + err) * &n;
        let hi = &prime0 - &prime1 * (&n / (x + 1)) + &alpha_upper - &ell[x] * &n + &h[t] * err;
        require(lo <= hi, "invalid ramp enclosure")?;
        bounds[0] += if lo.is_positive() {
            lo.pow(2)
        } else if hi.is_negative() {
            hi.pow(2)
        } else {
            Z::zero()
        };
        bounds[1] += lo.pow(2).max(hi.pow(2));
        if lo.is_positive() {
            bounds[2] += lo.pow(2);
        }
        if hi.is_positive() {
            bounds[3] += hi.pow(2);
        }
        let x2 = Z::from(x * x);
        let x3 = &x2 * x;
        let direct = (&prime0 * x - &prime1 * &n) * (&u / &n) * &x2;
        let f = (&ell[x] * &u * x - &a * (x - 1)) * &x2 + &c * (2 * x * (x - 1))
            - &b * ((x - 1) * (x - 3));
        let mut kernels = vec![Z::zero(); x + 1];
        for i in 1..=x {
            let m = x / i;
            let p = m * (m + 1) / 2;
            let q = m * (m + 1) * (2 * m + 1) / 6;
            // Keep the sign of the quadratic correction, even when it is negative.
            let quad = &x2 * m + Z::from(q) * i * i * 3u32 - Z::from(p) * i * x * 4u32;
            kernels[i] = (&harmonic[m] + (&u_log[i] - &u_log[x]) * &h[m]) * (&n / i) * &x3
                - &constant[m] * &x2
                - &c * (2u32) * (&x2 * m - Z::from(p) * i * x)
                + &b * quad;
        }
        let mut cache = BTreeMap::new();
        let mut kernel_sum = |step: usize| -> Z {
            cache
                .entry(step)
                .or_insert_with(|| kernels[step..].iter().step_by(step).sum::<Z>())
                .clone()
        };
        let nz: Vec<_> = (1..=x.isqrt()).filter(|&i| mu[i] != 0).collect();
        let mut head = Z::zero();
        let mut raw = Z::zero();
        let mut blocks: BTreeMap<usize, Z> = BTreeMap::new();
        for (i, &r) in nz.iter().enumerate() {
            head += &kernels[r] * (2 * mu[r]) - kernel_sum(r * r);
            for &s in &nz[i + 1..] {
                let key = r * s / gcd(r, s).pow(2);
                let term = kernel_sum(r * s);
                raw += &term * (mu[r] * mu[s]);
                *blocks.entry(key).or_default() += term;
                pairs += 1;
            }
        }
        let grouped: Z = blocks.iter().map(|(key, v)| v * mu[*key]).sum();
        require(
            grouped == raw && direct - f == head - &raw * 2u32,
            "signed convolution failed",
        )?;
        let w = (&n / x).pow(6);
        signed += raw.pow(2) * &w;
        diagonal += blocks.values().map(|v| v.pow(2)).sum::<Z>() * &w;
        positive += blocks.values().sum::<Z>().pow(2) * w;
    }
    let cell_den = unit.pow(2);
    let outward: Vec<_> = bounds
        .iter()
        .enumerate()
        .map(|(i, v)| {
            let extra = if i % 2 == 0 {
                Z::zero()
            } else {
                &cell_den - 1u32
            };
            ((v * 1_000_000u32 + extra) / &cell_den).to_string()
        })
        .collect();
    let subwindow = if (&ell[t] + err).pow(2) <= a_log.pow(2) * l {
        "contained"
    } else if ell[t].pow(2) > a_log.pow(2) * l {
        "outside"
    } else {
        "unresolved"
    };
    let denom = (&d * n.pow(3)).pow(2);
    let cross = &signed - &diagonal;
    let fingerprint = digest(
        format!("{signed:x}\n{diagonal:x}\n{cross:x}\n{positive:x}\n{denom:x}\n").as_bytes(),
    );
    Ok(response(
        "squarefree_sum",
        "finite_dyadic_window",
        json!({
        "type":"signed_window","level":l,"samples":t-l*l,"pairs":pairs,
        "energy":six(&signed,&denom),"diagonal":six(&diagonal,&denom),
        "cross":six(&cross,&denom),"positive_signs":six(&positive,&denom),
        "literal_full_millionths":&outward[..2],"literal_positive_millionths":&outward[2..],
        "s5_subwindow":subwindow}),
        json!({"model":"dyadic-atanh-v1","bits":k,"exact_totals_sha256":fingerprint}),
    ))
}

fn binomial(n: usize, k: usize) -> Z {
    if k > n {
        return Z::zero();
    }
    (1..=k).fold(Z::one(), |s, i| s * (n + 1 - i) / i)
}

// Successive partial sums of impulses of (1-z^width)^m give the
// cumulative tuple counts. Advance once per index after the shift.
fn update_cutoff(state: &mut [Z], choose: &[Z], offset: usize, width: usize) {
    if offset % width == 0 {
        let i = offset / width;
        if i % 2 == 0 {
            state[0] += &choose[i];
        } else {
            state[0] -= &choose[i];
        }
    }
    for i in 1..state.len() {
        let (left, right) = state.split_at_mut(i);
        right[0] += &left[i - 1];
    }
}

// Keep the unrepaired part and the two repair blocks separate until the
// last contraction. At large levels the denominators dwarf the integer sums.
pub(super) fn prefix(goal: &Value, meter: &mut Meter) -> Response {
    object(goal, &["kind", "format", "n"])?;
    let level = index(&goal["n"], 2, 7)?;
    let j = 4usize.pow(level as u32);
    let m = 2 * level;
    let blocks = (8 * m).next_power_of_two().ilog2() as usize;
    let end = j << blocks;
    meter.charge(end * (40 + 5 * m) + j * m)?;
    require(meter.max_bits >= 3 * j + 1024, "budget")?;
    let den = lcm(2 * j);
    require(meter.max_bits >= den.bits() as usize + 1024, "budget")?;
    let mu = mu(j);
    let mass: i64 = mu.iter().map(|i| i64::from(*i)).sum();
    let mut moments: [Z; 3] = Default::default();
    let mut sums = vec![[0_i32; 3]; end];
    for (d, raw) in mu
        .iter()
        .copied()
        .chain(std::iter::repeat_n(0, j))
        .enumerate()
        .skip(1)
    {
        let (group, weight) = if d <= j {
            (0, i32::from(raw))
        } else if d <= j + j / 2 {
            (1, 1)
        } else {
            (2, 1)
        };
        if weight == 0 {
            continue;
        }
        moments[group] += (&den / d) * weight;
        for i in (d..end).step_by(d) {
            sums[i][group] += weight;
        }
    }
    for i in 1..end {
        let prev = sums[i - 1];
        for (v, x) in sums[i].iter_mut().zip(prev) {
            *v += x;
        }
        if i <= j {
            require(sums[i] == [1, 0, 0], "prefix residual did not vanish")?;
        }
    }
    let gap = &moments[1] - &moments[2];
    require(gap.is_positive(), "nonpositive repair gap")?;
    let unit = &gap * j;
    let w1 = -&moments[0] * j + &moments[2] * (2 * (mass + 2));
    let w2 = &moments[0] * j - &moments[1] * (2 * (mass + 2));
    require(
        (&w1 + &w2) * (j / 2) + &unit * mass == -&unit * 2u32,
        "mass mismatch",
    )?;
    // Cancel the positive harmonic gap before multiplying the two long integers.
    require(
        &moments[0] * j + &w1 == &moments[2] * (2 * (mass + 2)),
        "moment mismatch",
    )?;
    let total = Z::from(4 * j).pow(m as u32);
    let choose: Vec<_> = (0..=m).map(|k| binomial(m, k)).collect();
    let mut state = vec![Z::zero(); m + 1];
    let mut worst = Z::zero();
    let mut at = [0, 0];
    let mut trace = Sha256::new();
    let mut push = |v: &Z| {
        trace.update(v.to_str_radix(16).as_bytes());
        trace.update(b"\n");
    };
    for v in [&w1, &w2, &unit] {
        push(v);
    }
    let common = &unit * &total * Z::from(end).pow(m as u32);
    for b in 0..blocks {
        let a = j << b;
        let mut accum = vec![[Z::zero(), Z::zero(), Z::zero()]; m];
        for (k, &[raw, t1, t2]) in sums.iter().enumerate().skip(a).take(a) {
            if k >= 8 * j * m {
                break;
            }
            if k >= 4 * j * m {
                update_cutoff(&mut state, &choose, k - 4 * j * m, 4 * j);
            }
            let mut factor = &total - &state[m];
            require(
                factor >= Z::zero() && factor <= total,
                "invalid cutoff count",
            )?;
            let coord = (2 * k + 1) as i64 - (3 * a) as i64;
            for row in &mut accum {
                row[0] += &factor * (1 - raw);
                row[1] += &factor * t1;
                row[2] += &factor * t2;
                factor *= coord;
            }
        }
        for (r, terms) in accum.iter().enumerate() {
            let val = (&terms[0] * &unit - &terms[1] * &w1 - &terms[2] * &w2)
                * (Z::from(end).pow(m as u32) / Z::from(a).pow((r + 1) as u32));
            push(&val);
            if val.abs() > worst {
                worst = val.abs();
                at = [b, r];
            }
        }
    }
    push(&common);
    Ok(response(
        "same_level_moments",
        "finite_prefix",
        json!({
        "type":"prefix_moments","n":level,"J":j,"tests":blocks*m,"mass":"-2","reciprocal_moment":"0",
        "zero_through":j,"max_abs":six(&worst,&common),"argmax":at}),
        json!({"model":"zero-tail-v1","moments_sha256":format!("{:x}",trace.finalize())}),
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn small_tuple_counts() {
        for width in 1..=4usize {
            let choose: Vec<_> = (0..=4).map(|i| binomial(4, i)).collect();
            let mut observed = vec![Z::zero(); 5];
            let mut frequencies = vec![0usize; 4 * width];
            for i in 0..width.pow(4) {
                let mut n = i;
                let mut sum = 0;
                for _ in 0..4 {
                    sum += n % width;
                    n /= width;
                }
                frequencies[sum] += 1;
            }
            let mut total = 0;
            for (offset, amount) in frequencies.iter().enumerate() {
                update_cutoff(&mut observed, &choose, offset, width);
                total += amount;
                assert_eq!(observed[4], Z::from(total));
            }
        }
    }
}
