//! Public explicit signed transition arrays, no labels or generator interface.
#![forbid(unsafe_code)]
use enc::{
    elimination::determinant_with_workspace,
    numeric::dot,
    wide::{Rational128 as F, Rational128Matrix},
};
use std::{
    hint::black_box,
    io::{self, Read},
    time::Instant,
};
const K: usize = 1_000_000_000_039;
fn start(a: &[u8]) -> usize {
    (a[a.len() - 8..].iter().find(|&&v| v & 8 != 0).unwrap() & 7) as usize
}
fn step(a: &[u8], i: usize) -> usize {
    let v = a[i] as usize;
    (((i & !7) + (v & 8)) & (a.len() - 1)) | (v & 7)
}
fn sign(v: u8) -> i64 {
    1 - ((v >> 4) & 1) as i64 * 2
}
fn candidate(a: &[u8]) -> (usize, usize) {
    let mut i = start(a);
    let mut at = 32;
    for j in 0..32 {
        if a[i] & 32 != 0 {
            if at < 32 {
                return (j - at, at);
            }
            at = j;
        }
        i = step(a, i);
    }
    (0, at)
}
// The census is linear in n. Each block must be an eight-vertex chain.
#[inline(never)]
fn scan<const PROJECT: bool>(
    a: &[u8],
    proposed: (usize, usize),
) -> (usize, usize, usize, [i64; 16]) {
    let (d, h) = proposed;
    let good = (1..=16).contains(&d) && d.is_power_of_two() && h < d;
    let mask = if good { d - 1 } else { 0 };
    let mut y = [0i64; 16];
    let mut seen = 0usize;
    let mut neg = 0u8;
    let mut bad = false;
    let mut chain = false;
    let first = start(a);
    let mut i = first;
    for (b, chunk) in a.chunks_exact(8).enumerate() {
        let mut used = 0u8;
        for j in 0..8 {
            used |= 1 << i;
            let v = chunk[i];
            let r = (8 * b + j) & mask;
            let c = (v >> 5) & 1;
            seen += c as usize;
            chain |= (v & 8 != 0) != (j == 7);
            bad |= ((r == h) != (c == 1)) || (c != 0 && neg & 16 != 0);
            if PROJECT {
                y[r] += sign(neg) * ((v >> 6) as i64);
            }
            neg ^= v;
            i = (v & 7) as usize;
        }
        assert_eq!(used, 255);
    }
    // Check advance bits independently of whether the period hypothesis held.
    assert_eq!(first, i);
    assert!(seen != 0 && !chain);
    if neg & 16 != 0 {
        return (a.len(), 0, seen, [0; 16]);
    }
    assert!(good && !bad);
    (d, h, seen, y)
}
#[inline(never)]
fn project(a: &[u8], d: usize) -> [i64; 16] {
    let mut i = start(a);
    let mut word = 0u8;
    let mut out = [0i64; 16];
    for (b, c) in a.chunks_exact(8).enumerate() {
        for j in 0..8 {
            let v = c[i];
            out[(8 * b + j) & (d - 1)] += sign(word) * (v >> 6) as i64;
            i = (v & 7) as usize;
            word ^= v;
        }
    }
    out
}
// A separate check of the first d columns of the actual row histories.
fn minor(a: &[u8], d: usize, h: usize, checked: bool) {
    let mut m = [F::ZERO; 256];
    let mut col = start(a);
    for j in 0..d {
        let mut i = col;
        let mut s = 1i128;
        for t in 0..d {
            let v = a[i];
            let x = s * ((v >> 5) & 1) as i128;
            assert_eq!(x.abs(), i128::from((j + t) % d == h));
            if checked {
                m[d * t + j] = F::from_i128(x);
            }
            s *= sign(v) as i128;
            i = step(a, i);
        }
        col = step(a, col);
    }
    if checked {
        let result = determinant_with_workspace(
            Rational128Matrix::new(d, d, &m[..d * d]).unwrap(),
            &mut [0; 272],
        )
        .unwrap();
        assert!(result.numerator().abs() == 1 && result.denominator() == 1);
    }
}
#[inline(never)]
fn direct3(a: &[u8]) -> i64 {
    let mut out = 0;
    for (i, &v) in a.iter().enumerate() {
        let j = step(a, i);
        let k = step(a, j);
        let z = step(a, k);
        out += (v >> 6) as i64 * sign(v) * sign(a[j]) * sign(a[k]) * ((a[z] >> 5) & 1) as i64;
    }
    out
}
#[inline(never)]
fn query(y: &[i64; 16], d: usize, h: usize, t: usize, checked: bool) -> i64 {
    let idx = (h + d - t % d) % d;
    if !checked {
        return y[idx];
    }
    let mut row = [0; 16];
    row[idx] = 1;
    dot(&row[..d], &y[..d]).unwrap().try_into().unwrap()
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let e: usize = args[1].parse().unwrap();
    assert!([8, 12, 16, 20, 24, 28].contains(&e));
    let rev = args[2] == "2";
    let mut a = vec![0; 1usize << e];
    let input = Instant::now();
    io::stdin().lock().read_exact(&mut a).unwrap();
    let input_ns = input.elapsed().as_nanos();
    let repeats = if e == 28 { 1 } else { 5 };
    let mut fresh = None;
    for r in 0..=repeats {
        if r == 0 && e == 28 {
            continue;
        }
        let t = Instant::now();
        let short = direct3(black_box(&a));
        let direct = t.elapsed().as_nanos();
        let mut low = None;
        for checked in [rev ^ (r % 2 != 0), !rev ^ (r % 2 != 0)] {
            let t = Instant::now();
            let hypothesis = candidate(black_box(&a));
            let s = t.elapsed().as_nanos();
            let (d, h, count, y) = scan::<true>(&a, hypothesis);
            if d < a.len() {
                minor(&a, d, h, checked);
            }
            let v = t.elapsed().as_nanos();
            let ans = if d == a.len() {
                [direct3(&a), 0, 0]
            } else {
                low = Some((d, h, y));
                [3, 37, K].map(|k| query(&y, d, h, k, checked))
            };
            let total = t.elapsed().as_nanos();
            assert_eq!(ans[0], short);
            let outcome = (d, h, count, ans);
            assert_eq!(*fresh.get_or_insert(outcome), outcome);
            let mut batch = 0;
            if d < a.len() {
                let begin = Instant::now();
                for j in 0..4096 {
                    black_box(query(black_box(&y), d, h, black_box(K + j), checked));
                }
                batch = begin.elapsed().as_nanos();
            }
            if r > 0 {
                println!(
                    "T,{},{r},{s},{},{},{total},{batch}",
                    if checked { "enc" } else { "ordinary" },
                    v - s,
                    total - v
                );
            }
        }
        let probe = Instant::now();
        let result = scan::<false>(&a, candidate(&a));
        assert_eq!(result.0, fresh.unwrap().0);
        let verify = probe.elapsed().as_nanos();
        let mut prepare = 0;
        if let Some((d, _, y)) = low {
            let t = Instant::now();
            assert_eq!(project(&a, d), y);
            prepare = t.elapsed().as_nanos();
        }
        if r > 0 {
            println!("D,{r},{direct},{verify},{prepare}");
        }
    }
    let (d, h, count, ans) = fresh.unwrap();
    println!("P,{d},{h},{count},{},{},{}", ans[0], ans[1], ans[2]);
    println!("I,{input_ns}");
    if let Ok(s) = std::fs::read_to_string("/proc/self/status") {
        for line in s.lines().filter(|line| line.starts_with("VmHWM:")) {
            println!("M,{}", line.split_whitespace().nth(1).unwrap());
        }
    }
}
