//! Standalone exact replay of the explicit graph. No solver or generator imports.
#![forbid(unsafe_code)]
use std::io::{self, Read};
fn edge(g: &[u8], i: usize) -> (usize, i64) {
    let v = g[i];
    let block = (i / 8 + usize::from(v & 8 != 0)) % (g.len() / 8);
    (
        8 * block + usize::from(v % 8),
        if v & 16 == 0 { 1 } else { -1 },
    )
}
fn c(v: u8) -> i64 {
    if v & 32 == 0 {
        0
    } else {
        1
    }
}
fn chain(g: &[u8]) -> Option<usize> {
    // Recover each block's route backwards from its unique exit and then
    // match all incoming endpoints. A partial route or a subcycle is invalid.
    let (mut first, mut next) = (8, 8);
    for block in g.chunks_exact(8) {
        let mut prev = [8usize; 8];
        let mut end = 8;
        for (i, &v) in block.iter().enumerate() {
            let dest = (v & 7) as usize;
            if v & 8 != 0 {
                if end != 8 {
                    return None;
                }
                end = i;
            } else {
                if prev[dest] != 8 {
                    return None;
                }
                prev[dest] = i;
            }
        }
        if end == 8 {
            return None;
        }
        let mut start = end;
        for _ in 0..7 {
            start = prev[start];
            if start == 8 {
                return None;
            }
        }
        if prev[start] != 8 {
            return None;
        }
        if first == 8 {
            first = start
        } else if start != next {
            return None;
        }
        next = (block[end] & 7) as usize;
    }
    (next == first).then_some(first)
}
fn prove(g: &[u8]) -> [i64; 6] {
    let n = g.len();
    let first = chain(g).expect("cycle");
    let mut pos = first;
    for _ in 0..16 {
        if c(g[pos]) == 1 {
            break;
        }
        pos = edge(g, pos).0;
    }
    assert_eq!(c(g[pos]), 1);
    let d = if g.iter().fold(0, |a, b| a ^ b) & 16 != 0 {
        n
    } else {
        (1..=16)
            .find(|_| {
                pos = edge(g, pos).0;
                c(g[pos]) == 1
            })
            .unwrap()
    };
    let mut parity = 1;
    let mut nonzero = 0;
    let mut rowmass = [0i64; 16];
    let mut support = 0u32;
    let mut short = 0;
    for i in 0..n {
        let sign = if g[i] & 16 == 0 { 1 } else { -1 };
        parity *= sign;
        nonzero += c(g[i]);
        let mut pos = i;
        let mut s = 1;
        let x = (g[i] >> 6) as i64;
        if d <= 16 {
            // Check every column of C A^d=C and collect its d exact row
            // actions directly. Products need no basis guessed by the solver.
            let mut occurrences = 0;
            for (k, y) in rowmass[..d].iter_mut().enumerate() {
                let v = s * c(g[pos]);
                if v != 0 {
                    support |= 1 << k;
                    occurrences += 1;
                }
                *y += v * x;
                let (j, z) = edge(g, pos);
                pos = j;
                s *= z;
            }
            assert_eq!(s * c(g[pos]), c(g[i]));
            assert_eq!(occurrences, 1);
        } else {
            for _ in 0..3 {
                let (j, z) = edge(g, pos);
                pos = j;
                s *= z;
            }
            short += s * c(g[pos]) * x;
        }
    }
    assert!(nonzero > 0);
    if parity == -1 {
        assert!(n.is_power_of_two() && d == n);
        // A^n=-I. Eisenstein after X -> X+1 gives irreducibility of
        // X^n+1 for n a power of two. C is nonzero and must be cyclic.
        return [n as i64, 0, nonzero, short, 0, 0];
    }
    assert!(d <= 16 && d > 0 && support == (1 << d) - 1);
    let mut pos = first;
    let mut h = 0;
    while c(g[pos]) == 0 {
        pos = edge(g, pos).0;
        h += 1;
        assert!(h < d as i64);
    }
    [
        d as i64,
        h,
        nonzero,
        rowmass[3 % d],
        rowmass[37 % d],
        rowmass[1_000_000_000_039usize % d],
    ]
}
fn main() {
    let claim: Vec<_> = std::env::args()
        .skip(1)
        .map(|a| a.parse::<i64>().unwrap())
        .collect();
    let mut g = vec![0u8; 1usize << claim[0]];
    io::stdin().lock().read_exact(&mut g).unwrap();
    let actual = prove(&g);
    let accepts = |submitted: &[i64]| submitted == actual;
    assert!(accepts(&claim[1..]));
    for i in 0..6 {
        let mut bad = claim[1..].to_vec();
        bad[i] += 1;
        assert!(!accepts(&bad));
    }
    // Toggle the crossing bit on one edge in block zero. The number of
    // outgoing cross-block edges becomes either zero or two.
    g[0] ^= 8;
    assert!(chain(&g).is_none());
    println!("7");
}
