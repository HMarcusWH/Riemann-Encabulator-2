//! Two exact finite rank routes. Construction eliminates in grade order.
//! Replay recovers the answer from ranks of independently rebuilt subspaces.
use super::pages::Filtered;
use super::*;
use crate::flags::joint::{match_flags, match_image};
use std::collections::BTreeMap;

type Pair = (i32, i32);
type Event = (i32, i32, i32);

#[cfg(test)]
thread_local! {
    static MEASURE: std::cell::Cell<(usize,u64)> = const { std::cell::Cell::new((0,0)) };
}

fn checked_width(x: &Q, b: &Meter) -> R<()> {
    #[cfg(test)]
    MEASURE.with(|m| {
        let (calls, bits) = m.get();
        m.set((calls, bits.max(x.numer().bits()).max(x.denom().bits())));
    });
    width(x, b)
}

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

// The ambient bases and final image have independent minor/kernel checks.
// Empty matrices have an explicit row count and require no pivot work.
fn rank(columns: &[Col], rows: usize, b: &mut Meter) -> R<usize> {
    #[cfg(test)]
    MEASURE.with(|m| m.set((m.get().0 + 1, m.get().1)));
    b.charge(1 + rows * columns.len())?;
    if rows == 0 || columns.is_empty() {
        return Ok(0);
    }
    let a = sparse(columns, rows)?;
    let cert = exact(b, |w| lin::certify_rank(&a, false, w))?;
    if let Some(kernel) = &cert.kernel {
        for q in kernel.vectors.iter().flatten() {
            checked_width(q, b)?;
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

// Replay is independent of the graded matching in the constructor.
// Store only an ambient image basis in original coordinate order.
// Appending a generator does not alter earlier pivots. Avoid normalizing
// an unused pivot, which could exceed the caller's bit limit.
#[derive(Clone, Default)]
struct Span(Vec<(usize, Col)>);

fn eliminate_at(v: &mut Col, pivot: &Col, i: usize, b: &mut Meter) -> R<()> {
    if !v[i].is_zero() {
        b.charge(1 + v.len())?;
        let factor = -&v[i] / &pivot[i];
        checked_width(&factor, b)?;
        axpy(v, pivot, &factor);
        for x in v.iter() {
            checked_width(x, b)?;
        }
    }
    Ok(())
}
impl Span {
    fn add(&mut self, column: &Col, b: &mut Meter) -> R<()> {
        b.charge(1 + column.len())?;
        if self.0.len() == column.len() {
            return Ok(());
        }
        let mut v = column.clone();
        for (i, pivot) in &self.0 {
            eliminate_at(&mut v, pivot, *i, b)?;
        }
        if let Some(i) = v.iter().position(|q| !q.is_zero()) {
            self.0.push((i, v));
        }
        Ok(())
    }
    fn extend(&mut self, a: &[Col], levels: &[i32], grade: i32, b: &mut Meter) -> R<()> {
        for (v, &k) in a.iter().zip(levels) {
            if k == grade {
                self.add(v, b)?;
            }
        }
        Ok(())
    }
}

fn flag_pairs(left: &[Col], x: &[i32], right: &[Col], y: &[i32], b: &mut Meter) -> R<Vec<Pair>> {
    let mut prefix = Span::default();
    let mut dims = BTreeMap::new();
    let ys = cuts(y);
    for i in cuts(x).into_iter().rev() {
        prefix.extend(left, x, i, b)?;
        b.charge(1 + prefix.0.len() * x.len())?;
        let mut joined = prefix.clone();
        let mut count = prefix.0.len();
        for &j in ys.iter().rev() {
            joined.extend(right, y, j, b)?;
            count += y.iter().filter(|&&k| k == j).count();
            dims.insert((i, j), count - joined.0.len());
        }
    }
    invert(x, y, b, |i, j, _| Ok(dims[&(i, j)]))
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
            flag_pairs(&left, &x, &right, &y, b)?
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
    // At fixed i, impose one more coordinate equation at each target
    // jump. If nonzero on this kernel, eliminate it with one basis vector
    // and drop that vector. Remaining vectors are still a basis.
    let mut image = Span::default();
    let mut dims = BTreeMap::new();
    let ys = cuts(y);
    for i in cuts(x).into_iter().rev() {
        image.extend(d, x, i, b)?;
        b.charge(1 + image.0.len() * y.len())?;
        let mut kernel: Mat = image.0.iter().map(|(_, v)| v.clone()).collect();
        for &j in &ys {
            dims.insert((i, j), kernel.len());
            for (r, &grade) in y.iter().enumerate() {
                if grade != j {
                    continue;
                }
                b.charge(1 + kernel.len())?;
                if let Some(k) = kernel.iter().position(|v| !v[r].is_zero()) {
                    let pivot = kernel.swap_remove(k);
                    for v in &mut kernel {
                        eliminate_at(v, &pivot, r, b)?;
                    }
                }
            }
        }
        need(kernel.is_empty(), "nonzero kernel after all projections")?;
    }
    need(image.0.len() == rank(d, y.len(), b)?, "image rank mismatch")?;
    invert(x, y, b, |i, j, _| Ok(dims[&(i, j)]))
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

#[cfg(test)]
mod tests {
    use super::*;

    // A deliberately direct reference: each cell gets a fresh certified
    // rank, sharing no pivots or elimination order with the sweep.
    fn direct(
        a: &[Col],
        x: &[i32],
        y: &[i32],
        other: Option<&[Col]>,
        m: &mut Meter,
    ) -> R<Vec<Pair>> {
        invert(x, y, m, |i, j, m| {
            let mut source: Mat = a
                .iter()
                .zip(x)
                .filter(|(_, p)| **p >= i)
                .map(|(v, _)| v.clone())
                .collect();
            if let Some(z) = other {
                source.extend(
                    z.iter()
                        .zip(y)
                        .filter(|(_, p)| **p >= j)
                        .map(|(v, _)| v.clone()),
                );
                return Ok(source.len() - rank(&source, y.len(), m)?);
            }
            let low: Vec<_> = (0..y.len()).filter(|&k| y[k] < j).collect();
            let projected: Mat = source
                .iter()
                .map(|v| low.iter().map(|&k| v[k].clone()).collect())
                .collect();
            Ok(rank(&source, y.len(), m)? - rank(&projected, low.len(), m)?)
        })
    }

    #[test]
    fn narrow_source_uses_original_coordinate_order() {
        let d = vec![vec![int(3), int(2)], vec![int(3), int(-1)]];
        for mode in [Mode::Construct, Mode::Replay] {
            assert_eq!(
                image_pairs(&d, &[0, 0], &[0, 0], mode, &mut Meter::new(1_000_000, 2)).unwrap(),
                vec![(0, 0); 2]
            );
        }
    }

    #[test]
    fn independent_dense_sparse_and_tied_rank_grids() {
        for n in [0, 1, 6, 9] {
            let dense: Mat = (0..n)
                .map(|i| (0..n).map(|j| int((i == j) as i32 + 1)).collect())
                .collect();
            let x: Vec<_> = (0..n).map(|i| i as i32 - 4).collect();
            let tied: Vec<_> = (0..n).map(|i| if i % 2 == 0 { -16 } else { 16 }).collect();
            for y in [&x, &tied] {
                let mut slow = Meter::new(10_000_000, 4096);
                let mut fast = Meter::new(10_000_000, 4096);
                let z = eye(n);
                let actual = flag_pairs(&dense, &x, &z, y, &mut fast).unwrap();
                assert_eq!(actual, direct(&dense, &x, y, Some(&z), &mut slow).unwrap());
                assert_eq!(actual, match_flags(&dense, &x, &z, y, &mut fast).unwrap());
                for map in [&dense, &z, &vec![vec![int(0); n]; n]] {
                    let verified = image_pairs(map, &x, y, Mode::Replay, &mut fast).unwrap();
                    assert_eq!(verified, direct(map, &x, y, None, &mut slow).unwrap());
                    assert_eq!(verified, match_image(map, &x, y, &mut fast).unwrap());
                }
            }
        }
        let huge = vec![vec![int(3), int(2)], vec![int(1), int(-3)]];
        assert!(image_pairs(
            &huge,
            &[0, 0],
            &[0, 1],
            Mode::Replay,
            &mut Meter::new(10000, 2)
        )
        .is_err());
        assert!(flag_pairs(&eye(2), &[1, 2], &eye(2), &[1, 2], &mut Meter::new(2, 4096)).is_err());
    }

    #[test]
    #[ignore = "release comparison of direct cell ranks and incremental flag replay"]
    fn measure_rank_grid() {
        let n = 16;
        let dense: Mat = (0..n)
            .map(|i| {
                (0..n)
                    .map(|j| int((i == j) as i32 + 1 + (i * j % 3) as i32))
                    .collect()
            })
            .collect();
        let levels: Vec<_> = (0..n as i32).collect();
        let mut results = vec![];
        for sweep in [false, true] {
            let mut b = Meter::new(100_000_000, 4096);
            MEASURE.with(|m| m.set((0, 0)));
            let start = std::time::Instant::now();
            let result = if sweep {
                flag_pairs(&eye(n), &levels, &dense, &levels, &mut b)
            } else {
                direct(&eye(n), &levels, &levels, Some(&dense), &mut b)
            }
            .unwrap();
            let elapsed = start.elapsed();
            let (rank_calls, peak_bits) = MEASURE.with(|m| m.get());
            assert_eq!(rank_calls, if sweep { 0 } else { n * n });
            eprintln!(
                "incremental={sweep}, rank_grid={elapsed:?}, rank_calls={rank_calls}, checked_peak_bits={peak_bits}, work={}",
                100_000_000 - b.remaining()
            );
            results.push(result);
        }
        assert_eq!(results[0], results[1]);
    }
}
