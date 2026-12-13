//! Exhaustive additive discovery over squarefree monomials on binary rings.
//! Self-contained research adapter, build with overflow checks on.
#![forbid(unsafe_code)]
use std::time::Instant;
type R = [i64; 4];
const MON: [usize; 4] = [1, 3, 5, 7];
fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        (a, b) = (b, a % b)
    }
    a.abs()
}
fn primitive(v: &mut R) {
    if let Some(first) = v.iter().copied().find(|x| *x != 0) {
        let g = first.signum() * v.iter().copied().fold(0, gcd);
        for x in v {
            *x /= g
        }
    }
}
fn kernel(mut rows: Vec<R>, d: usize) -> Vec<R> {
    // Fraction-free elimination, canonical pivots; tiny integer tables only.
    let mut piv = vec![];
    for c in 0..d {
        let k = piv.len();
        if let Some(i) = (k..rows.len()).find(|&i| rows[i][c] != 0) {
            rows.swap(i, k);
            primitive(&mut rows[k]);
            let p = rows[k];
            for (j, v) in rows.iter_mut().enumerate() {
                if j == k || v[c] == 0 {
                    continue;
                }
                let s = v[c];
                for t in 0..d {
                    v[t] = p[c] * v[t] - s * p[t]
                }
                primitive(v)
            }
            piv.push(c)
        }
    }
    (0..d)
        .filter(|j| !piv.contains(j))
        .map(|j| {
            let mut v = [0; 4];
            v[j] = piv.iter().enumerate().map(|(i, &k)| rows[i][k]).product();
            for (i, &k) in piv.iter().enumerate() {
                v[k] = -rows[i][j] * (v[j] / rows[i][k])
            }
            primitive(&mut v);
            v
        })
        .collect()
}
fn bit(r: usize, w: usize) -> usize {
    (r >> (((w & 1) << 2) | (w & 2) | ((w & 4) >> 2))) & 1
}
fn diff(r: usize, x: usize, width: usize) -> R {
    let y = (0..width).fold(0, |a, i| a | (bit(r, x >> i) << i));
    let mut v = [0; 4];
    for (j, &m) in MON.iter().enumerate().take(1 << (width - 1)) {
        v[j] = ((y & m) == m) as i64 - (((x >> 1) & m) == m) as i64
    }
    v
}
fn local(r: usize, width: usize) -> Vec<R> {
    let n = 1 << (width + 2);
    let mut t: Vec<_> = (0..n).map(|x| diff(r, x, width)).collect();
    for k in 0..width + 2 {
        let b = 1 << k;
        for x in 0..n {
            if x & b != 0 {
                for j in 0..4 {
                    t[x][j] -= t[x ^ b][j]
                }
            }
        }
    }
    let mut canonical = vec![[0; 4]; n];
    for (i, row) in t.iter().enumerate() {
        let k = if i == 0 { 0 } else { i >> i.trailing_zeros() };
        for j in 0..4 {
            canonical[k][j] += row[j]
        }
    }
    canonical
}
fn samples(r: usize, width: usize, n: usize) -> Vec<R> {
    (0usize..1 << n)
        .map(|x| {
            let y = x | (x << n) | (x << (2 * n));
            let mut v = [0; 4];
            for k in 0..n {
                for (u, z) in v.iter_mut().zip(diff(r, y >> k, width)) {
                    *u += z
                }
            }
            v
        })
        .collect()
}
fn sweep(mode: &str) {
    for r in 0..256 {
        for w in 1..=3 {
            let start = Instant::now();
            let rows = match mode {
                "local" => local(r, w),
                "finite" => samples(r, w, 9),
                "prefix" => samples(r, w, 3),
                _ => panic!("mode"),
            };
            let dim = rows.len();
            let out = kernel(rows, 1 << (w - 1));
            let ns = start.elapsed().as_nanos();
            println!("[{r},{w},{ns},{dim},{out:?}]")
        }
    }
}
#[inline(always)]
fn site(i: usize) -> usize {
    let mut z = 0xdcd45b7329096d61u64.wrapping_add(i as u64);
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((z ^ (z >> 31)) & 1) as usize
}
fn run(n: usize, p: usize, q: usize, a: i64, b: i64, mode: &str) -> i64 {
    // The independent orientation counts ones and losses to the right.
    if mode == "reverse" {
        let (mut ones, mut losses) = (0i64, 0i64);
        let mut y = site(0);
        for i in (0..n).rev() {
            let x = site(i);
            ones += x as i64;
            losses += (x > y) as i64;
            y = x
        }
        return (a + b) * ones - b * losses;
    }
    if mode == "generate" {
        return (0..n).map(|i| site(i) as i64).sum();
    }
    let mut total = 0;
    if mode == "scan" {
        let mut x = site(0);
        for i in 1..=n {
            let y = site(i & (n - 1));
            total += a * x as i64 + b * (x * y) as i64;
            x = y
        }
    } else {
        assert_eq!(mode, "direct");
        let mut h = 0usize;
        for i in 0..n + 5 {
            h = (h >> 1) | (site(i & (n - 1)) << 5);
            if i < 5 {
                continue;
            }
            let t =
                bit(p, h) | (bit(p, h >> 1) << 1) | (bit(p, h >> 2) << 2) | (bit(p, h >> 3) << 3);
            let x = bit(q, t);
            let y = bit(q, t >> 1);
            total += a * x as i64 + b * (x * y) as i64;
        }
    }
    total
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    if args.len() == 2 {
        sweep(&args[1]);
        return;
    }
    assert_eq!(args.len(), 7);
    let p = args[2].parse().unwrap();
    let q = args[3].parse().unwrap();
    let a = args[4].parse().unwrap();
    let b = args[5].parse().unwrap();
    let e: u32 = args[6].parse().unwrap();
    assert!(e <= 28 && p < 256 && q < 256);
    let start = Instant::now();
    let z = run(1 << e, p, q, a, b, &args[1]);
    println!("[{z},{}]", start.elapsed().as_nanos())
}
