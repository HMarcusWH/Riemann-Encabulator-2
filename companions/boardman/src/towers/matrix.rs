//! Fitting decomposition at a cofinal subsequence of square matrices.
use super::*;

type Mat = Vec<Vec<Z>>;
type Input = Vec<Vec<i64>>;

fn identity(d: usize) -> Mat {
    (0..d)
        .map(|i| (0..d).map(|j| Z::from((i == j) as u8)).collect())
        .collect()
}

fn mul(a: &Mat, b: &Mat, m: Option<usize>) -> Mat {
    a.iter()
        .map(|row| {
            (0..b.len())
                .map(|j| {
                    let x: Z = row.iter().zip(b).map(|(x, r)| x * &r[j]).sum();
                    if let Some(q) = m {
                        ((x % q) + q) % q
                    } else {
                        x
                    }
                })
                .collect()
        })
        .collect()
}

// Fraction-free elimination without division by a nonunit. For prime fields
// reduce after each row operation. Rational row operations are on integers.
fn pivots(a: &Mat, prime: Option<usize>) -> Vec<usize> {
    let d = a.len();
    let mut v = a.clone();
    if let Some(p) = prime {
        for x in v.iter_mut().flatten() {
            *x %= p;
        }
    }
    let mut result = Vec::new();
    for j in 0..d {
        let i = result.len();
        let Some(k) = (i..d).find(|&k| !v[k][j].is_zero()) else {
            continue;
        };
        v.swap(i, k);
        let (top, tail) = v.split_at_mut(i + 1);
        let pivot = &top[i];
        for row in tail {
            let t = row[j].clone();
            for c in j..d {
                row[c] = &row[c] * &pivot[j] - &t * &pivot[c];
                if let Some(p) = prime {
                    row[c] %= p;
                }
            }
        }
        result.push(j);
    }
    result
}

fn profile(t: &Mat, prime: Option<usize>) -> (usize, Value) {
    let d = t.len();
    let mut a = identity(d);
    let mut basis: Vec<_> = (0..d).collect();
    let mut ranks = vec![d];
    for h in 0..=d {
        let next = mul(&a, t, prime);
        let cols = pivots(&next, prime);
        ranks.push(cols.len());
        if basis.len() == cols.len() {
            return (
                basis.len(),
                json!({"ranks":ranks,"stable_power":h,
                 "image_columns":basis,"kernel_dimension":d-basis.len(),
                 "cokernel_dimension":d-basis.len()}),
            );
        }
        a = next;
        basis = cols;
    }
    unreachable!("ranks of powers decrease until stationary")
}

fn det(a: &Mat) -> Z {
    if a.is_empty() {
        return Z::one();
    }
    (0..a.len())
        .map(|j| {
            let sub = a[1..]
                .iter()
                .map(|row| {
                    row.iter()
                        .enumerate()
                        .filter(|(k, _)| *k != j)
                        .map(|(_, x)| x.clone())
                        .collect()
                })
                .collect();
            let term = &a[0][j] * det(&sub);
            if j % 2 == 0 {
                term
            } else {
                -term
            }
        })
        .sum()
}

fn stable_determinant(t: &Mat, r: usize) -> Z {
    let d = t.len();
    (0..(1usize << d))
        .filter(|&mask| mask.count_ones() as usize == r)
        .map(|mask| {
            let indices: Vec<_> = (0..d).filter(|i| mask & (1usize << i) != 0).collect();
            let minor = indices
                .iter()
                .map(|&i| indices.iter().map(|&j| t[i][j].clone()).collect())
                .collect();
            det(&minor)
        })
        .sum()
}

fn eigenvalue(t: &Mat, lambda: &Z) -> bool {
    let mut z = t.clone();
    for (i, row) in z.iter_mut().enumerate() {
        row[i] -= lambda;
    }
    det(&z).is_zero()
}

fn finite_module(mut m: usize, t: &Mat, p: &mut Value) -> bool {
    // On each p-primary component image and kernel split after at most
    // length=(valuation of m)*d steps. Its image is a direct summand, with
    // free rank equal to the rank of the stable image after reduction mod p.
    let mut parts = Vec::new();
    let mut order = Z::one();
    let mut bound = 0;
    let bound_m = m;
    for prime in 2..=bound_m {
        if m == 1 {
            break;
        }
        if m % prime != 0 {
            continue;
        }
        let (mut e, mut modulus) = (0, 1usize);
        while m % prime == 0 {
            m /= prime;
            modulus *= prime;
            e += 1;
        }
        let (rank, info) = profile(t, Some(prime));
        order *= Z::from(modulus).pow(rank as u32);
        bound = bound.max(e * t.len());
        parts.push(json!({"prime":prime,"exponent":e,"rank":rank,"reduction":info}));
    }
    p["primary"] = json!(parts);
    p["stable_order"] = json!(order.to_string());
    p["stable_after_periods"] = json!(bound);
    order.is_one()
}

pub(super) fn periodic(
    ring: Ring,
    prefix: &[Input],
    cycle: &[Input],
    dir: Direction,
) -> Result<Facts, String> {
    require(
        prefix.len() <= 8 && (1..=8).contains(&cycle.len()),
        "matrix blocks up to 8, nonempty cycle required",
    )?;
    let d = cycle[0].len();
    require(
        (1..=5).contains(&d)
            && prefix.iter().chain(cycle).all(|a| {
                a.len() == d
                    && a.iter()
                        .all(|row| row.len() == d && row.iter().all(|x| x.unsigned_abs() <= 10000))
            }),
        "expected square matrices of common size 1..5 and entries of magnitude <=10000",
    )?;
    let modulus = match ring {
        Ring::Field(p) | Ring::Cyclic(p) => Some(p),
        _ => None,
    };
    let inv = dir == Direction::Inverse;
    let mut t = identity(d);
    for a in cycle {
        let m: Mat = a
            .iter()
            .map(|r| r.iter().map(|&x| Z::from(x)).collect())
            .collect();
        t = if inv {
            mul(&t, &m, modulus)
        } else {
            mul(&m, &t, modulus)
        };
    }
    let entries: Vec<Vec<_>> = t
        .iter()
        .map(|r| r.iter().map(ToString::to_string).collect())
        .collect();
    let mut p =
        json!({"cofinal":{"start":prefix.len(),"stride":cycle.len()},"period_matrix":entries});
    if let Ring::Cyclic(m) = ring {
        let zero = finite_module(m, &t, &mut p);
        return Ok(Facts::stable(zero, "primary_stable_image", p));
    }
    let prime = match ring {
        Ring::Field(p) => Some(p),
        _ => None,
    };
    let (rank, info) = profile(&t, prime);
    p["image"] = info;
    if !matches!(ring, Ring::Integer) {
        p["dimension"] = json!(rank);
        return Ok(Facts::stable(rank == 0, "field_stable_image", p));
    }
    // On the lattice L=T^h Z^d, T is injective with index equal to the
    // absolute determinant on its rational span. Nonunit index gives a
    // strictly descending image sequence, and nested cosets witness lim^1.
    let index = stable_determinant(&t, rank).abs();
    require(!index.is_zero(), "stable determinant vanished")?;
    p["lattice_index"] = json!(index.to_string());
    if index.is_one() {
        p["free_rank"] = json!(rank);
        return Ok(Facts::stable(rank == 0, "integral_stable_image", p));
    }
    if !inv {
        p["object"] = json!("ascending_union_of_inverse_images_of_stable_lattice");
        return Ok(Facts {
            zero: Some(false),
            ml: Some(false),
            method: "integral_direct_union",
            proof: p,
        });
    }
    p["obstruction"] = json!("strict_nested_cosets_in_countable_image");
    let unit_line = eigenvalue(&t, &Z::one()) || eigenvalue(&t, &(-Z::one()));
    // A nonzero infinitely divisible lattice summand has unimodular
    // restriction. At rank <=3 it either contains a unit eigenline or
    // has codimension one with complementary eigenvalue ±index.
    let unit_plane = rank == 3 && (eigenvalue(&t, &index) || eigenvalue(&t, &(-&index)));
    let zero = if unit_line || unit_plane {
        Some(false)
    } else if rank <= 3 {
        Some(true)
    } else {
        None
    };
    p["kernel_test"] = json!(if unit_line {
        "unit_line"
    } else if unit_plane {
        "unit_plane"
    } else if rank <= 3 {
        "no_unit_factor"
    } else {
        "higher_factor_unresolved"
    });
    Ok(Facts {
        zero,
        ml: Some(false),
        method: "integral_nonsurjective",
        proof: p,
    })
}

fn action(a: &Mat, v: &[Z]) -> Vec<Z> {
    a.iter()
        .map(|r| r.iter().zip(v).map(|(x, y)| x * y).sum())
        .collect()
}
fn add(a: &[Z], b: &[Z]) -> Vec<Z> {
    a.iter().zip(b).map(|(x, y)| x + y).collect()
}
fn strings(a: &Mat) -> Value {
    json!(a
        .iter()
        .map(|r| r.iter().map(ToString::to_string).collect::<Vec<_>>())
        .collect::<Vec<_>>())
}

// The map at index n consists of n+1 identical two-block rows [A B],
// each shifted one block right. Inversion of the diagonal yields a right
// section by backward substitution with a zero last block.
pub(super) fn sections(ring: Ring, cycle: &[[Input; 2]]) -> Result<Facts, String> {
    require(
        (1..=8).contains(&cycle.len()),
        "expected one to eight block pairs",
    )?;
    let d = cycle[0][0].len();
    require(
        (1..=3).contains(&d)
            && cycle.iter().flatten().all(|m| {
                m.len() == d
                    && m.iter()
                        .all(|row| row.len() == d && row.iter().all(|x| x.unsigned_abs() <= 10000))
            }),
        "expected square block pairs of common order up to three",
    )?;
    let mut records = Vec::new();
    let maps: Vec<_> = cycle
        .iter()
        .map(|pair| {
            pair.each_ref().map(|a| {
                a.iter()
                    .map(|row| row.iter().copied().map(Z::from).collect())
                    .collect::<Mat>()
            })
        })
        .collect();
    for (i, [a, b]) in maps.iter().enumerate() {
        let signed = det(a);
        require(
            !signed.is_zero() && (matches!(ring, Ring::Rational) || signed.abs().is_one()),
            "diagonal must be invertible over the specified ring",
        )?;
        let den = signed.abs();
        let mut adj = identity(d);
        for (r, row) in adj.iter_mut().enumerate() {
            for (s, x) in row.iter_mut().enumerate() {
                let mut minor = a.clone();
                minor.remove(s);
                for line in &mut minor {
                    line.remove(r);
                }
                *x = det(&minor) * signed.signum();
                if (r + s) % 2 == 1 {
                    *x = -x.clone();
                }
            }
        }
        let scaled: Mat = identity(d)
            .iter()
            .map(|r| r.iter().map(|v| v * &den).collect())
            .collect();
        require(
            mul(a, &adj, None) == scaled && mul(&adj, a, None) == scaled,
            "invalid section",
        )?;
        let [c, e] = &maps[(i + 1) % maps.len()];
        let u = mul(a, c, None);
        let v: Mat = mul(a, e, None)
            .iter()
            .zip(mul(b, c, None))
            .map(|(r, s)| add(r, &s))
            .collect();
        let w = mul(b, e, None);
        // Replay both original rows on the free basis of (x''_i, x''_(i+1),
        // x''_(i+2), y_i, y'_i, y'_(i+1)). Every interior row is a shift
        // of this stencil, including across period boundaries.
        for unit in identity(6 * d) {
            let t: Vec<_> = unit.chunks(d).collect();
            let step = |l: &Mat, r: &Mat, x: &[Z], y: &[Z]| add(&action(l, x), &action(r, y));
            let x1 = add(t[4], &step(c, e, t[0], t[1]));
            let x2 = add(t[5], &step(c, e, t[1], t[2]));
            let compressed = add(
                &add(t[3], &step(a, b, t[4], t[5])),
                &add(&step(&u, &v, t[0], t[1]), &action(&w, t[2])),
            );
            require(
                compressed == add(t[3], &step(a, b, &x1, &x2)),
                "Schur lift residual",
            )?;
        }
        records.push(json!({"section_numerator":strings(&adj),"section_denominator":den.to_string(),
            "compressed":[strings(&u),strings(&v),strings(&w)],"lift_basis_columns":6*d,"residual_rows":0}));
    }
    Ok(Facts::stable(
        false,
        "periodic_block_section",
        json!({
        "period":records,"block_dimension":d,"blocks":"n+1","quantifier":"all_product_targets",
        "initial":"zero","recurrence":"section_n(x_n-y_n)","last_block":"zero","stabilization":"n"}),
    ))
}
