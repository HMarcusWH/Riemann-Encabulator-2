//! Checked workloads for compare_optional_profiles.py. Setup and controls are untimed.
#![forbid(unsafe_code)]

use riemann_encabulator_arbitrary_precision::Arithmetic;
use riemann_encabulator_exact_complex::{
    matrix::ComplexMatrix, GaussianRational as G, Rational128 as Q,
};
use riemann_encabulator_finite_combinatorics::sphere::{SphereBudget, SpherePlan};
use riemann_encabulator_integer_lattice::{check_chain_boundary, IntegerMatrix};
use riemann_encabulator_multivariate::{
    residue,
    sparse::{self, Limits, Polynomial, SubstitutionScratch, Term},
    PolynomialError,
};
use riemann_encabulator_validated_real::{enclose_preconditioned, Interval};
use std::hint::black_box as bb;
use std::time::Instant;

fn measure<T>(name: &str, calls: usize, mut run: impl FnMut() -> T) {
    let start = Instant::now();
    for _ in 0..calls {
        bb(run());
    }
    let elapsed = start.elapsed().as_nanos();
    println!("{name}\t{calls}\t{elapsed}");
}

fn sphere(d: usize, a: usize) {
    let budget = SphereBudget {
        table_entries: usize::MAX,
        transition_checks: usize::MAX,
        count_bits: 128,
    };
    let full = SpherePlan::new(d, a, 1, u128::MAX, budget).unwrap();
    let mut table = vec![0; full.cost().table_entries];
    full.construct(&mut table).unwrap();
    let width = d * (a - 1).pow(2) + 1;
    assert_eq!(
        table[width * d..].iter().sum::<u128>(),
        (a as u128).pow(d as u32)
    );
    let check = |plan: SpherePlan, mut counts: Vec<u128>, layout: &str| {
        let result = plan.verify_counts(&counts).unwrap().unwrap();
        assert_eq!(
            result.cardinality(),
            *table[width * d..].iter().max().unwrap()
        );
        for i in (0..counts.len()).step_by((counts.len() / 100).max(1)) {
            counts[i] += 1;
            assert!(plan.verify_counts(&counts).unwrap().is_none());
            counts[i] -= 1;
        }
        measure(&format!("sphere-{d}x{a}-{layout}"), 8, || {
            plan.verify_counts(bb(&counts)).unwrap().unwrap()
        });
    };
    check(full, table.clone(), "full");
    #[cfg(candidate)]
    {
        let packed = SpherePlan::new_packed(d, a, 1, u128::MAX, budget).unwrap();
        let counts = table
            .chunks_exact(width)
            .enumerate()
            .flat_map(|(i, row)| row[..=i * (a - 1).pow(2)].iter().copied())
            .collect();
        check(packed, counts, "packed");
    }
}

fn convolution(m: u64, stride: usize) {
    const N: usize = 256;
    let a: Vec<_> = (0..N)
        .map(|i| {
            if (N - 1 - i) % stride == 0 {
                m - 1 - i as u64 % ((m - 1) / 2)
            } else {
                0
            }
        })
        .collect();
    let b: Vec<_> = (0..N)
        .map(|i| m - 1 - (3 * i) as u64 % ((m - 1) / 2))
        .collect();
    let mut out = vec![0; 2 * N - 1];
    let work = N * N + 4 * N - 1;
    assert_eq!(
        residue::multiply_into(&a, &b, m, &mut out, 2 * N, work - 1),
        Err(PolynomialError::Capacity)
    );
    let len = residue::multiply_into(&a, &b, m, &mut out, 2 * N, work).unwrap();
    let mut expected = vec![0u64; 2 * N - 1];
    for (i, &x) in a.iter().enumerate() {
        for (j, &y) in b.iter().enumerate() {
            expected[i + j] =
                ((expected[i + j] as u128 + x as u128 * y as u128) % m as u128) as u64;
        }
    }
    assert_eq!(out, expected);
    assert_eq!(len, expected.iter().rposition(|&x| x != 0).unwrap() + 1);
    measure(&format!("residue-{m}-stride-{stride}"), 10, || {
        residue::multiply_into(bb(&a), bb(&b), bb(m), bb(&mut out), 2 * N, work).unwrap()
    });
}

fn complex(mode: &str) {
    const N: usize = 32;
    let imag = if mode == "complex" {
        Q::new(2, 7).unwrap()
    } else {
        Q::ZERO
    };
    let entries: Vec<_> = (0..N * N)
        .map(|i| {
            if mode == "diagonal" && i % (N + 1) != 0 {
                G::ZERO
            } else {
                G::new(Q::new(1 + (i % 7) as i128, 3).unwrap(), imag)
            }
        })
        .collect();
    let v = [G::new(Q::new(2, 3).unwrap(), Q::new(1, 3).unwrap()); N];
    let mut out = [G::ZERO; N];
    measure(&format!("complex-{mode}"), 4, || {
        ComplexMatrix::new(N, N, bb(&entries))
            .unwrap()
            .apply_into(bb(&v), bb(&mut out))
            .unwrap()
    });
    for (row, &value) in entries.chunks_exact(N).zip(&out) {
        let expected = row.iter().zip(v).fold(G::ZERO, |s, (x, y)| {
            s.checked_add(x.checked_mul(y).unwrap()).unwrap()
        });
        assert_eq!(value, expected);
    }
}

fn intervals(dense: bool) {
    const N: usize = 32;
    let off = if dense {
        Q::new(1, 1000).unwrap()
    } else {
        Q::ZERO
    };
    let a: Vec<_> = (0..N * N)
        .map(|i| Interval::point(if i % (N + 1) == 0 { Q::ONE } else { Q::ZERO }))
        .collect();
    let p: Vec<_> = (0..N * N)
        .map(|i| if i % (N + 1) == 0 { Q::ONE } else { off })
        .collect();
    let (b, x) = ([Interval::point(Q::ONE); N], [Q::ONE; N]);
    let mut work = [Interval::point(Q::ZERO); N];
    let mut solve = || {
        enclose_preconditioned(bb(&a), bb(&b), bb(&p), bb(&x), None, bb(&mut work))
            .unwrap()
            .unwrap()
    };
    let result = solve();
    assert_eq!(
        result.contraction(),
        if dense {
            Q::new(31, 1000).unwrap()
        } else {
            Q::ZERO
        }
    );
    assert_eq!((result.residual(), result.radius()), (Q::ZERO, Q::ZERO));
    for i in 0..N {
        assert_eq!(result.coordinate(i).unwrap(), b[i]);
    }
    if dense {
        measure("interval-dense", 1, solve)
    } else {
        measure("interval-identity", 3, solve)
    }
}

fn lattice(pairs: usize) {
    const N: usize = 64;
    let a: Vec<_> = (0..N * N)
        .map(|i| {
            if pairs == 0 {
                (i % N == i / N % (N / 2)) as i128
            } else {
                (((i % N / 2 + i / N) * 13) % (N / 2) < pairs) as i128
            }
        })
        .collect();
    let b: Vec<_> = (0..N * N)
        .map(|i| {
            if pairs == 0 {
                (i / N >= N / 2) as i128
            } else if i / N % 2 == 0 {
                1
            } else {
                -1
            }
        })
        .collect();
    let check = || {
        check_chain_boundary(
            IntegerMatrix::new(N, N, bb(&a)).unwrap(),
            IntegerMatrix::new(N, N, bb(&b)).unwrap(),
        )
        .unwrap()
    };
    assert!(check());
    measure(&format!("lattice-{}-per-row", (2 * pairs).max(1)), 5, check);
}

fn polynomials() {
    let limits = Limits {
        degree: 4096,
        terms: 4096,
        work: usize::MAX,
    };
    let terms = |step| {
        (0..64)
            .map(|i| Term {
                exponents: [i * step],
                coefficient: Q::ONE,
            })
            .collect::<Vec<_>>()
    };
    let (left, right) = (terms(1u32), terms(64u32));
    let a = Polynomial::new(&left, limits).unwrap();
    let b = Polynomial::new(&right, limits).unwrap();
    let mut out = vec![Term::ZERO; 4096];
    let check = |out: &[Term<1>]| {
        for (i, t) in out.iter().enumerate() {
            assert_eq!((t.exponents, t.coefficient), ([i as u32], Q::ONE));
        }
    };
    measure("product-insert", 2, || {
        sparse::multiply_into(bb(a), bb(b), bb(&mut out), limits).unwrap()
    });
    check(&out);
    #[cfg(candidate)]
    {
        let mut scratch = vec![Term::ZERO; 4096];
        out.fill(Term::ZERO);
        measure("product-scratch", 2, || {
            sparse::multiply_with_scratch_into(bb(a), bb(b), bb(&mut out), bb(&mut scratch), limits)
                .unwrap()
        });
        check(&out);
    }
    let m = [[Q::ONE; 4]; 4];
    let mut buf = vec![Term::ZERO; 512];
    let mut first = buf.clone();
    let mut second = buf.clone();
    let mut pair = || {
        sparse::verify_normalized_transpose_pairing(
            bb([3; 4]),
            bb([3; 4]),
            bb(&m),
            &mut buf,
            SubstitutionScratch {
                first: &mut first,
                second: &mut second,
            },
            limits,
        )
        .unwrap()
    };
    assert!(pair());
    measure("transpose-4x4", 8, pair);
}

fn fractions(bits: usize) {
    let op = Arithmetic::new(bits as u64).unwrap();
    let one = op.parse_integer("1").unwrap();
    let d = (&one << bits) - &one;
    let x = (&one << (bits - 1)) - &one;
    let y = &one << (bits - 2);
    let expected = op.rational(&x + &y, d.clone()).unwrap();
    let a = op.rational(x, d.clone()).unwrap();
    let b = op.rational(y, d).unwrap();
    assert_eq!(a.denom(), b.denom());
    let add = || op.add_rational(bb(&a), bb(&b)).unwrap();
    assert_eq!(add(), expected);
    measure(&format!("fraction-{bits}"), 64, add);
}

fn main() {
    for (d, a) in [(1, 128), (2, 64), (6, 16), (15, 8)] {
        sphere(d, a)
    }
    for m in [17, 1_000_000_007, u64::MAX] {
        for step in [1, 16] {
            convolution(m, step)
        }
    }
    for mode in ["diagonal", "real", "complex"] {
        complex(mode)
    }
    for dense in [false, true] {
        intervals(dense)
    }
    for k in [0, 1, 2, 4, 8, 12, 16, 24, 32] {
        lattice(k)
    }
    polynomials();
    for bits in [128, 1024, 4096] {
        fractions(bits)
    }
}
