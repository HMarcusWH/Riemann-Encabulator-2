//! Filtered integral Schur cancellation on bounded free cochain complexes.
//!
//! The filtration is decreasing. Every matrix uses target rows, including
//! matrices for the homotopy from degree j+1 to degree j. Only Smith units
//! of the *same weight* can be cancelled. The Smith form on the entire
//! differential is independent evidence for integral response questions.
use crate::Meter;
use enc_arbitrary::linear as lin;
use num_bigint::BigInt as Z;
use num_traits::{One, Zero};
use serde_json::{json, Value as V};
use std::collections::BTreeSet;

mod contraction;
mod matrix;
mod smith;
use matrix::Mat;

type R<T> = Result<T, String>;
fn need(test: bool, why: &str) -> R<()> {
    if test {
        Ok(())
    } else {
        Err(why.to_owned())
    }
}
fn array(v: &V) -> R<&[V]> {
    v.as_array()
        .map(Vec::as_slice)
        .ok_or("expected array".into())
}
fn fields(v: &V, keys: &str) -> R<()> {
    let a = v.as_object().ok_or("expected an object")?;
    need(
        a.len() == keys.split_whitespace().count()
            && keys.split_whitespace().all(|k| a.contains_key(k)),
        "unexpected or missing integral Schur field",
    )
}
fn index(v: &V, n: usize) -> R<usize> {
    v.as_u64()
        .filter(|&j| j < n as u64)
        .map(|j| j as usize)
        .ok_or("index outside range".into())
}
fn pool(v: &V, n: usize) -> R<Vec<usize>> {
    let a = array(v)?;
    need(!a.is_empty() && a.len() <= n, "invalid pivot extent")?;
    let indices = a.iter().map(|j| index(j, n)).collect::<R<Vec<_>>>()?;
    need(
        indices.iter().collect::<BTreeSet<_>>().len() == indices.len(),
        "repeated pivot",
    )?;
    Ok(indices)
}

struct Problem {
    weights: Vec<Vec<i64>>,
    d: Vec<Mat>,
    degree: usize,
    rows: Vec<usize>,
    columns: Vec<usize>,
    rhs: Option<Vec<Z>>,
}

fn check_complex(d: &[Mat], weights: &[Vec<i64>], b: &mut Meter) -> R<()> {
    need(d.len() + 1 == weights.len(), "number of differentials")?;
    for (j, a) in d.iter().enumerate() {
        need(
            a.filtered(&weights[j], &weights[j + 1]),
            "differential violates filtration",
        )?;
        if j > 0 {
            need(
                a.mul(&d[j - 1], b)?.is_zero(),
                "differential does not square to zero",
            )?;
        }
    }
    Ok(())
}

impl Problem {
    fn parse(g: &V, b: &mut Meter) -> R<Self> {
        fields(g, "kind ring weights differentials degree pivot rhs")?;
        need(
            g["kind"] == "integral_schur" && g["ring"] == "Z",
            "integral_schur requires Z",
        )?;
        let groups = array(&g["weights"])?;
        need((2..=16).contains(&groups.len()), "number of groups")?;
        let degree = index(&g["degree"], groups.len() - 1)?;
        let weights = groups
            .iter()
            .map(|v| {
                let a = array(v)?;
                need(a.len() <= 32, "group too large")?;
                a.iter()
                    .map(|w| {
                        w.as_i64()
                            .filter(|k| k.unsigned_abs() <= 1_000_000_000)
                            .ok_or("invalid weight".into())
                    })
                    .collect::<R<Vec<_>>>()
            })
            .collect::<R<Vec<_>>>()?;
        let total = weights.iter().map(Vec::len).sum::<usize>();
        need(total <= 128, "complex too large")?;
        b.charge(
            1 + total
                + weights
                    .windows(2)
                    .map(|p| p[0].len() * p[1].len())
                    .sum::<usize>(),
        )?;
        let maps = array(&g["differentials"])?;
        need(maps.len() + 1 == weights.len(), "number of differentials")?;
        let d = maps
            .iter()
            .zip(weights.windows(2))
            .map(|(a, w)| Mat::parse(a, w[1].len(), w[0].len(), b.max_bits))
            .collect::<R<Vec<_>>>()?;
        let m = weights[degree + 1].len();
        let n = weights[degree].len();
        let (rows, columns) = match &g["pivot"] {
            V::Null => ((0..m).collect(), (0..n).collect()),
            pivot => {
                fields(pivot, "rows columns")?;
                let rows = pool(&pivot["rows"], m)?;
                let columns = pool(&pivot["columns"], n)?;
                need(rows.len() == columns.len(), "nonsquare pivot selection")?;
                (rows, columns)
            }
        };
        let rhs = match &g["rhs"] {
            V::Null => None,
            rhs => Some(matrix::vector(rhs, m, b.max_bits)?),
        };
        check_complex(&d, &weights, b)?;
        Ok(Self {
            d,
            weights,
            degree,
            rows,
            columns,
            rhs,
        })
    }
}

/// Validate the subject apart from the per-request computation allowance.
pub fn validate(g: &V) -> R<()> {
    Problem::parse(g, &mut Meter::new(usize::MAX, 4096)).map(|_| ())
}

/// Automatically cancel the Smith units in all allowed weight blocks.
/// A pivot selection restricts the rows and columns eligible for deletion.
pub fn solve(g: &V, b: &mut Meter) -> R<V> {
    let problem = Problem::parse(g, b)?;
    contraction::certificate(&problem, None, b)
}

/// Verify the supplied transforms, response, inverse, retained coordinates,
/// all differentials, chain maps, filtration and homotopy identities. This
/// path uses neither Smith elimination nor a search for a different pivot.
pub fn check(g: &V, cert: &V, b: &mut Meter) -> R<()> {
    let problem = Problem::parse(g, b)?;
    let checked = contraction::certificate(&problem, Some(cert), b)?;
    need(checked == *cert, "incorrect integral Schur certificate")
}
