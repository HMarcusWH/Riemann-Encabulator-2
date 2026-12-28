//! Constant tower on a finitely presented diagram invariant. An input
//! has at most three rows and columns per matrix. Auxiliary determinants
//! have order at most three. Even for a difference of composites, |det| <= 6 (6e8)^3.
use super::*;
type Mat = Vec<Vec<i128>>;

fn gcd(mut a: i128, mut b: i128) -> i128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn indices(n: usize, k: usize) -> impl Iterator<Item = Vec<usize>> {
    (0..1usize << n)
        .filter(move |s| s.count_ones() as usize == k)
        .map(move |s| (0..n).filter(|i| s & (1 << i) != 0).collect())
}
fn determinant(a: &Mat, rows: &[usize], cols: &[usize]) -> i128 {
    if rows.is_empty() {
        return 1;
    }
    cols.iter()
        .enumerate()
        .map(|(i, &j)| {
            let mut rest = cols.to_vec();
            rest.remove(i);
            let term = a[rows[0]][j] * determinant(a, &rows[1..], &rest);
            if i % 2 == 0 {
                term
            } else {
                -term
            }
        })
        .sum()
}
fn smith(a: &Mat) -> Vec<i128> {
    let mut previous = 1;
    let mut result = Vec::new();
    for k in 1..=a.len().min(a[0].len()) {
        let mut divisor = 0;
        for rows in indices(a.len(), k) {
            for cols in indices(a[0].len(), k) {
                divisor = gcd(divisor, determinant(a, &rows, &cols).abs());
            }
        }
        if divisor == 0 {
            break;
        }
        result.push(divisor / previous);
        previous = divisor;
    }
    result
}
fn multiply(a: &Mat, b: &Mat) -> Result<Mat, String> {
    require(a[0].len() == b.len(), "uncomposable maps")?;
    Ok(a.iter()
        .map(|row| {
            (0..b[0].len())
                .map(|j| row.iter().zip(b).map(|(v, r)| v * r[j]).sum())
                .collect()
        })
        .collect())
}

struct Measure {
    n: usize,
    m: usize,
    divisors: Vec<i128>,
}
impl Measure {
    fn new(a: &Mat) -> Self {
        Self {
            n: a[0].len(),
            m: a.len(),
            divisors: smith(a),
        }
    }
    fn image_size(&self, q: i128) -> i128 {
        self.divisors.iter().map(|&x| q / gcd(q, x)).product()
    }
    fn rank(&self) -> usize {
        self.divisors.len()
    }
    fn invariants(&self) -> Vec<String> {
        self.divisors.iter().map(ToString::to_string).collect()
    }
}

pub(super) fn certify(
    ring: Ring,
    operation: &str,
    maps: &[Vec<Vec<i64>>],
) -> Result<Facts, String> {
    let count = match operation {
        "kernel" | "cokernel" | "image" | "coimage" => 1,
        "pullback" | "pushout" | "intersection" | "homology" => 2,
        "commuting_submodule" => 4,
        _ => return Err("unknown diagram invariant".into()),
    };
    require(maps.len() == count, "wrong number of maps")?;
    let mut matrices = Vec::new();
    for a in maps {
        require(
            (1..=3).contains(&a.len())
                && (1..=3).contains(&a[0].len())
                && a.iter().all(|row| {
                    row.len() == a[0].len() && row.iter().all(|x| x.unsigned_abs() <= 10_000)
                }),
            "expected rectangular maps up to 3 by 3 with magnitude <=10000",
        )?;
        matrices.push(
            a.iter()
                .map(|row| row.iter().map(|&x| i128::from(x)).collect())
                .collect::<Mat>(),
        );
    }
    let modulus = match ring {
        Ring::Field(q) | Ring::Cyclic(q) => Some(q as i128),
        _ => None,
    };
    let zero_map = |a: &Mat| {
        a.iter()
            .flatten()
            .all(|x| modulus.map_or(*x == 0, |m| x % m == 0))
    };
    let f = &matrices[0];
    let mut p = json!({"operation":operation,"transition":"identity"});
    let (a, kind) = match operation {
        "pullback" | "intersection" => {
            let g = &matrices[1];
            require(f.len() == g.len(), "common codomain required")?;
            (
                f.iter()
                    .zip(g)
                    .map(|(s, t)| s.iter().copied().chain(t.iter().map(|v| -v)).collect())
                    .collect(),
                if operation == "pullback" {
                    "kernel"
                } else {
                    "intersection"
                },
            )
        }
        "pushout" => {
            let g = &matrices[1];
            require(f[0].len() == g[0].len(), "common domain required")?;
            (
                f.iter()
                    .cloned()
                    .chain(g.iter().map(|r| r.iter().map(|x| -x).collect()))
                    .collect(),
                "cokernel",
            )
        }
        "homology" => {
            require(zero_map(&multiply(&matrices[1], f)?), "nonzero composite")?;
            p["zero_composite"] = json!(true);
            (f.clone(), "homology")
        }
        "commuting_submodule" => {
            let mut r = multiply(&matrices[3], f)?;
            let s = multiply(&matrices[1], &matrices[2])?;
            require(
                r.len() == s.len() && r[0].len() == s[0].len(),
                "square shape mismatch",
            )?;
            for (row, b) in r.iter_mut().zip(s) {
                for (x, y) in row.iter_mut().zip(b) {
                    *x -= y;
                }
            }
            p["commutes"] = json!(zero_map(&r));
            (r, "kernel")
        }
        "coimage" => (f.clone(), "image"),
        _ => (f.clone(), operation),
    };
    let data: Vec<_> = matrices.iter().map(Measure::new).collect();
    let t = Measure::new(&a);
    p["input_smith"] = json!(data.iter().map(Measure::invariants).collect::<Vec<_>>());
    p["operator_smith"] = json!(t.invariants());
    let zero = if let Some(q) = modulus {
        let cardinality = |n: usize| q.pow(n as u32);
        let im = t.image_size(q);
        let size = match kind {
            "kernel" => cardinality(t.n) / im,
            "image" => im,
            "cokernel" => cardinality(t.m) / im,
            "homology" => cardinality(t.m) / data[1].image_size(q) / im,
            "intersection" => data[0].image_size(q) * data[1].image_size(q) / im,
            _ => unreachable!(),
        };
        p["order"] = json!(size.to_string());
        p["operator_isomorphism"] = json!(t.m == t.n && im == cardinality(t.m));
        size == 1
    } else {
        let integral = matches!(ring, Ring::Integer);
        let rank = match kind {
            "kernel" => t.n - t.rank(),
            "image" => t.rank(),
            "cokernel" => t.m - t.rank(),
            "homology" => t.m - data[1].rank() - t.rank(),
            "intersection" => data[0].rank() + data[1].rank() - t.rank(),
            _ => unreachable!(),
        };
        let torsion: Vec<_> = t
            .divisors
            .iter()
            .filter(|&&x| integral && x > 1 && matches!(kind, "homology" | "cokernel"))
            .map(ToString::to_string)
            .collect();
        p["rank"] = json!(rank);
        p["torsion"] = json!(torsion);
        p["operator_isomorphism"] = json!(
            t.m == t.n && t.rank() == t.n && (!integral || t.divisors.iter().all(|&x| x == 1))
        );
        rank == 0 && torsion.is_empty()
    };
    if kind == "homology" {
        p["exact_at_middle"] = json!(zero);
    }
    Ok(Facts::stable(zero, "constant_diagram", p))
}
