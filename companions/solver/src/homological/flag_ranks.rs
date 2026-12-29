//! Two exact finite rank routes. Construction eliminates in grade order.
//! Replay recovers the answer from ranks of independently rebuilt subspaces.
use super::pages::Filtered;
use super::*;
use crate::flags::joint::{match_flags, match_image};
use std::collections::BTreeMap;

type Pair = (i32, i32);
type Event = (i32, i32, i32);

#[derive(Clone, Copy)]
enum Mode {
    Construct,
    Replay,
}

fn cuts(levels: &[i32]) -> Vec<i32> {
    let mut values = levels.to_vec();
    values.sort_unstable();
    values.dedup();
    values
}

fn marginal(grades: impl Iterator<Item = i32>) -> Vec<(i32, usize)> {
    let mut counts = BTreeMap::new();
    for x in grades {
        *counts.entry(x).or_insert(0_usize) += 1;
    }
    counts.into_iter().collect()
}

// The logical rank bank addresses every pair of distinct input cuts,
// including grades that disappear in the image.
fn quadrants(x: &[i32], y: &[i32], pairs: &[Pair], b: &mut Meter) -> R<Vec<(i32, i32, usize)>> {
    let (xs, ys) = (cuts(x), cuts(y));
    b.charge(xs.len() * ys.len() * (1 + pairs.len()))?;
    let mut rows = vec![];
    for i in xs {
        for &j in &ys {
            let d = pairs.iter().filter(|&&(u, v)| u >= i && v >= j).count();
            rows.push((i, j, d));
        }
    }
    Ok(rows)
}

// Use the arbitrary-precision minor and kernel checker for each new rank.
// Empty matrices have an explicit row count and require no pivot work.
fn rank(columns: &[Col], rows: usize, b: &mut Meter) -> R<usize> {
    b.charge(1 + rows * columns.len())?;
    if rows == 0 || columns.is_empty() {
        return Ok(0);
    }
    let a = sparse(columns, rows)?;
    let cert = exact(b, |w| lin::certify_rank(&a, false, w))?;
    if let Some(kernel) = &cert.kernel {
        for q in kernel.vectors.iter().flatten() {
            width(q, b)?;
        }
    }
    exact(b, |w| lin::check_rank(&a, &cert, w))
}

/// Recover all multiplicities from the table of intersections, with a
/// zero sentinel after the last jump of each filtration.
fn invert(
    x: &[i32],
    y: &[i32],
    b: &mut Meter,
    mut intersection: impl FnMut(i32, i32, &mut Meter) -> R<usize>,
) -> R<Vec<Pair>> {
    let (xs, ys) = (cuts(x), cuts(y));
    b.charge((1 + xs.len()) * (1 + ys.len()))?;
    let mut table = vec![vec![0; ys.len() + 1]; xs.len() + 1];
    let mut pairs = vec![];
    for (a, &i) in xs.iter().enumerate().rev() {
        for (c, &j) in ys.iter().enumerate().rev() {
            table[a][c] = intersection(i, j, b)?;
            let n = (table[a][c] + table[a + 1][c + 1])
                .checked_sub(table[a + 1][c] + table[a][c + 1])
                .ok_or("negative joint multiplicity")?;
            pairs.extend(std::iter::repeat_n((i, j), n));
        }
    }
    need(pairs.len() == table[0][0], "joint rank mismatch")?;
    pairs.reverse();
    Ok(pairs)
}

fn filtered_columns(a: &[Col], p: &[i32], i: i32) -> Mat {
    a.iter()
        .zip(p)
        .filter(|&(_, &level)| level >= i)
        .map(|(col, _)| col.clone())
        .collect()
}

fn basis(v: &V, n: usize, b: &Meter) -> R<(Mat, Vec<i32>)> {
    keys(v, "basis levels")?;
    let raw = arr(&v["levels"])?;
    need(raw.len() == n, "level count")?;
    let levels = raw.iter().map(deg).collect::<R<Vec<_>>>()?;
    need(levels.iter().all(|i| (-16..=16).contains(i)), "flag grade")?;
    Ok((mat(&v["basis"], n, n, b)?, levels))
}

fn flags(g: &V, mode: Mode, b: &mut Meter) -> R<V> {
    goal(g, "flag.joint", "Q", "n left right")?;
    let n = nat(&g["n"], 16)?;
    b.charge(1 + 2 * n * n)?;
    let (left, x) = basis(&g["left"], n, b)?;
    let (right, y) = basis(&g["right"], n, b)?;
    let pairs = match mode {
        Mode::Construct => match_flags(&left, &x, &right, &y, b)?,
        Mode::Replay => {
            need(rank(&left, n, b)? == n, "singular left basis")?;
            need(rank(&right, n, b)? == n, "singular right basis")?;
            // Use the dimension formula in the common ambient space.
            // This never solves for a change of basis.
            invert(&x, &y, b, |i, j, b| {
                let mut both = filtered_columns(&left, &x, i);
                both.extend(filtered_columns(&right, &y, j));
                Ok(both.len() - rank(&both, n, b)?)
            })?
        }
    };
    let a = marginal(x.iter().copied());
    let c = marginal(y.iter().copied());
    need(
        marginal(pairs.iter().map(|p| p.0)) == a && marginal(pairs.iter().map(|p| p.1)) == c,
        "flag marginal mismatch",
    )?;
    let mut pos: Vec<_> = pairs.iter().map(|&(i, j)| j - i).collect();
    pos.sort_unstable();
    let degree: i32 = pos.iter().sum();
    Ok(answer(
        g,
        "finite_flags",
        json!({"joint":pairs,"pos":pos,"degree":degree}),
        json!({"source_sha256":crate::digest(g),"left":a,"right":c,
               "quadrants":quadrants(&x,&y,&pairs,b)?}),
    ))
}

fn image_pairs(d: &[Col], x: &[i32], y: &[i32], mode: Mode, b: &mut Meter) -> R<Vec<Pair>> {
    if let Mode::Construct = mode {
        return match_image(d, x, y, b);
    }
    // D_ij is the dimension lost on projection to target grades < j.
    // Reuse the full rank for every threshold j in the same source row.
    let mut full = BTreeMap::new();
    for i in cuts(x) {
        full.insert(i, rank(&filtered_columns(d, x, i), y.len(), b)?);
    }
    invert(x, y, b, |i, j, b| {
        let low: Vec<_> = (0..y.len()).filter(|&a| y[a] < j).collect();
        let projected: Mat = filtered_columns(d, x, i)
            .iter()
            .map(|col| low.iter().map(|&a| col[a].clone()).collect())
            .collect();
        Ok(full[&i] - rank(&projected, low.len(), b)?)
    })
}

fn block_rows(p: &[i32], events: &[Event], b: &mut Meter) -> R<Vec<(i32, Vec<usize>)>> {
    let low = p.iter().min().copied().unwrap_or(0);
    let high = p.iter().max().copied().unwrap_or(0);
    let mut rows = vec![];
    for s in low + 1..=high {
        b.charge((1 + events.len()) * (high - s + 1) as usize)?;
        let dims = (s..=high)
            .map(|t| events.iter().filter(|&&(_, i, j)| i < s && t <= j).count())
            .collect();
        rows.push((s, dims));
    }
    Ok(rows)
}

fn planner(g: &V, mode: Mode, b: &mut Meter) -> R<V> {
    goal(g, "spectral.page_ranks", "Q", "complex filtration")?;
    let raw = &g["filtration"];
    let n = arr(&g["complex"]["degrees"])?.len();
    need(
        n <= 12 && arr(raw.get("increasing").unwrap_or(raw))?.len() == n,
        "filtration size",
    )?;
    let f = Filtered::read(g, b)?;
    let degrees = &f.c.degrees;
    let p = &f.p;
    let mut images = vec![];
    let mut events = vec![];
    for k in cuts(degrees) {
        let indices = |degree| (0..n).filter(|&i| degrees[i] == degree).collect::<Vec<_>>();
        let (cols, rows) = (indices(k), indices(k + 1));
        let x: Vec<_> = cols.iter().map(|&i| p[i]).collect();
        let y: Vec<_> = rows.iter().map(|&i| p[i]).collect();
        let d: Mat = cols
            .iter()
            .map(|&j| rows.iter().map(|&i| f.c.d[j][i].clone()).collect())
            .collect();
        let pairs = image_pairs(&d, &x, &y, mode, b)?;
        need(pairs.iter().all(|&(i, j)| j >= i), "negative page")?;
        images.push(json!({"degree":k,"joint":pairs,"quadrants":quadrants(&x,&y,&pairs,b)?}));
        events.extend(pairs.into_iter().map(|(i, j)| (k, i, j)));
    }

    // Only the initial support can occur, including its zero-dimensional
    // positions after cancellation. Keep the original order in p and degrees.
    let mut dims = BTreeMap::new();
    for (&i, &k) in p.iter().zip(degrees) {
        *dims.entry((i, k - i)).or_insert(0_usize) += 1;
    }
    let stable = events.iter().map(|&(_, i, j)| 1 + j - i).max().unwrap_or(0);
    b.charge((stable + 1) as usize * (1 + dims.len() + events.len()))?;
    let mut pages = vec![];
    let mut cells = vec![];
    for r in 0..=stable {
        let mut outgoing = BTreeMap::new();
        let mut removed = BTreeMap::new();
        for &(k, i, j) in &events {
            if j - i == r {
                *outgoing.entry((i, k - i)).or_insert(0_usize) += 1;
                *removed.entry((i, k - i)).or_insert(0_usize) += 1;
                *removed.entry((j, k + 1 - j)).or_insert(0_usize) += 1;
            }
        }
        let total: usize = dims.values().sum();
        let rank: usize = outgoing.values().sum();
        pages.push((r, total, rank));
        for (&(i, q), &dim) in &dims {
            let out = outgoing.get(&(i, q)).copied().unwrap_or(0);
            cells.push((r, i, q, dim, out));
        }
        for (cell, loss) in removed {
            let dim = dims.get_mut(&cell).ok_or("missing page cell")?;
            *dim = dim.checked_sub(loss).ok_or("page dimension underflow")?;
        }
    }
    let dim: usize = dims.values().sum();
    need(dim + 2 * events.len() == n, "nonconserving page ranks")?;
    Ok(answer(
        g,
        "finite_page_ranks",
        json!({"stable_from":stable,"stable_dimension":dim,"pages":pages}),
        json!({"source_sha256":crate::digest(g),"degrees":degrees,"filtration":p,
               "images":images,"cells":cells,"block_8_7":block_rows(p,&events,b)?}),
    ))
}

fn evaluate(g: &V, mode: Mode, b: &mut Meter) -> R<V> {
    let result = match text(&g["method"])? {
        "flag_joint" => flags(g, mode, b),
        "filtered_page_ranks" => planner(g, mode, b),
        _ => return Err("unsupported flag method".into()),
    }
    .map_err(|e| {
        if e == lin::LinearError::Capacity.to_string()
            || e == enc_core::wide::WideError::Overflow.to_string()
        {
            "budget".to_string()
        } else {
            e
        }
    })?;
    b.charge(
        serde_json::to_vec(&result)
            .map_err(|e| e.to_string())?
            .len(),
    )?;
    Ok(result)
}

pub(super) fn solve(g: &V, b: &mut Meter) -> R<V> {
    evaluate(g, Mode::Construct, b)
}

pub(super) fn check(g: &V, result: &V, b: &mut Meter) -> R<()> {
    b.charge(1)?;
    need(
        &evaluate(g, Mode::Replay, b)? == result,
        "flag rank evidence rejected",
    )
}
