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

// The composition normalizer and raw parser must admit the same ranks.
pub(crate) const MAX_GROUP: usize = 128;
// Admit two adjacent differentials with all three groups at the rank cap.
const MAX_TOTAL: usize = 3 * MAX_GROUP;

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
                need(a.len() <= MAX_GROUP, "group too large")?;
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
        need(total <= MAX_TOTAL, "complex too large")?;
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

/// A Smith certificate in each true degree at every jump of A and E.
/// A's omitted intervals equal the next jump, E is zero off the jumps.
/// We retain V and V^-1 so the reviewer can lift cycles and test relations.
pub(crate) fn sections(x: &V, supplied: Option<&V>, meter: &mut Meter) -> R<V> {
    let weights = array(&x["weights"])?
        .iter()
        .map(|w| {
            array(w)?
                .iter()
                .map(|z| z.as_i64().ok_or("integer weight".into()))
                .collect::<R<Vec<_>>>()
        })
        .collect::<R<Vec<_>>>()?;
    let d = array(&x["differentials"])?
        .iter()
        .enumerate()
        .map(|(i, f)| Mat::parse(f, weights[i + 1].len(), weights[i].len(), meter.max_bits))
        .collect::<R<Vec<_>>>()?;
    let mut result = Vec::new();
    for level in weights.iter().flatten().copied().collect::<BTreeSet<_>>() {
        let mut row = json!({"level":level});
        for key in ["A", "E"] {
            let at = weights
                .iter()
                .map(|w| {
                    w.iter()
                        .enumerate()
                        .filter_map(|(i, &t)| (t == level || key == "A" && t > level).then_some(i))
                        .collect::<Vec<_>>()
                })
                .collect::<Vec<_>>();
            let mut certs = vec![];
            for (j, f) in d.iter().enumerate() {
                let part = f.submatrix(&at[j + 1], &at[j]);
                meter.charge(1 + part.nrows() * part.ncols())?;
                let proof = if part.nrows() == 0 || part.ncols() == 0 {
                    V::Null
                } else {
                    smith::wire(&smith::certified(
                        &part,
                        supplied.map(|s| &s[result.len()][key]["smith"][j]),
                        meter,
                    )?)
                };
                certs.push(proof);
            }
            row[key] = json!({"coordinates":at,"smith":certs});
        }
        result.push(row);
    }
    Ok(V::Array(result))
}

pub(crate) fn simultaneous(system: &V, rational: bool, prior: Option<&V>, b: &mut Meter) -> R<V> {
    let m = array(&system["rhs"])?.len();
    let n = array(&system["matrix"][0])?.len();
    let d = Mat::parse(&system["matrix"], m, n, b.max_bits)?;
    let rhs = matrix::vector(&system["rhs"], m, b.max_bits)?;
    smith::simultaneous(&d, &rhs, rational, prior, b)
}
