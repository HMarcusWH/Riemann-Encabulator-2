//! Separate stream generator. Labels go to stderr only.
#![forbid(unsafe_code)]
use std::io::{self, BufWriter, Write};
fn rand(s: &mut u64) -> u64 {
    *s = s.wrapping_add(0x9e3779b97f4a7c15);
    let mut v = *s;
    v = (v ^ (v >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    v = (v ^ (v >> 27)).wrapping_mul(0x94d049bb133111eb);
    v ^ (v >> 31)
}
fn perm(seed: &mut u64) -> [u8; 8] {
    let mut a = [0, 1, 2, 3, 4, 5, 6, 7];
    for j in (1..8).rev() {
        a.swap(j, (rand(seed) % (j + 1) as u64) as usize);
    }
    a
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let mut s = args[1].parse::<u64>().unwrap();
    let n = 1usize << args[2].parse::<usize>().unwrap();
    let family = args[3].as_str();
    let d = 4 << ((rand(&mut s) & 1) as usize);
    let phase = rand(&mut s) as usize % d;
    let flip = rand(&mut s) as usize % n;
    let mut bytes = BufWriter::with_capacity(1 << 18, io::stdout().lock());
    let mut totals = [0i64; 8];
    let mut initial = [[0i64; 3]; 3];
    let mut queue = [0i64; 3];
    let mut exact3 = 0i64;
    let first = perm(&mut s);
    let mut this = first;
    let mut neg = false;
    let mut parity = false;
    for b in 0..n / 8 {
        let next = if (b + 1) * 8 == n {
            first
        } else {
            perm(&mut s)
        };
        let mut block = [0; 8];
        for j in 0..8 {
            let i = b * 8 + j;
            let word = rand(&mut s);
            let x = (word & 3) as i64;
            let marked = if family == "random" {
                word & 8 != 0 || i == 0
            } else {
                i % d == phase
            };
            let nextneg = word & 4 != 0 && (i + 1) % d != phase && i + 1 < n;
            let negative = if family == "random" {
                if i + 1 == n {
                    !parity
                } else {
                    word & 16 != 0
                }
            } else {
                neg ^ nextneg ^ (family == "flip" && i == flip)
            };
            parity ^= negative;
            totals[i % d] += if neg { -x } else { x };
            neg = nextneg;
            let jump = if j < 7 { this[j + 1] } else { next[0] | 8 };
            block[this[j] as usize] =
                jump | (negative as u8) << 4 | (marked as u8) << 5 | (x as u8) << 6;
            let sign = if negative { -1 } else { 1 };
            if i < 3 {
                initial[i] = [x, sign, marked as i64];
            }
            if marked {
                exact3 += queue[0];
            }
            queue = [queue[1] * sign, queue[2] * sign, x * sign];
        }
        bytes.write_all(&block).unwrap();
        this = next;
    }
    bytes.flush().unwrap();
    for [_, sign, mark] in initial {
        exact3 += mark * queue[0];
        queue = [queue[1] * sign, queue[2] * sign, 0];
    }
    if family == "low" {
        assert!(!parity);
        let val = |t: usize| totals[(phase + d - t % d) % d];
        assert_eq!(val(3), exact3);
        eprintln!("{d} {exact3} {} {}", val(37), val(1_000_000_000_039));
    } else {
        assert!(parity);
        eprintln!("{n} {exact3} - -");
    }
}
