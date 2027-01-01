//! Filtered pages by explicit cycle lifts, derived couples and bounded targets.
use super::*;
use std::{cell::RefCell, collections::BTreeMap, ops::Range};

struct Projection {
    indices: Vec<usize>,
    reduction: Reduction,
}
struct Page {
    columns: Mat,
    positions: Vec<(i32, i32)>,
    d: Mat,
    denominators: Mat,
    den_ranges: BTreeMap<i32, Range<usize>>,
    // Per-page only, indexed by destination level. A new source or
    // fresh replay always receives new projections.
    projections: RefCell<BTreeMap<i32, Projection>>,
}
impl Page {
    fn proof(&self) -> V {
        json!({"bidegrees":self.positions,"lifts":pack(&self.columns),"denominators":pack(&self.denominators),"d":pack(&self.d)})
    }
}
type CycleCache = BTreeMap<(Option<i32>, Option<i32>), Mat>;

pub(super) struct Filtered {
    field: Field,
    pub(super) c: Complex,
    pub(super) p: Vec<i32>,
    levels: BTreeSet<i32>,
    cycles: RefCell<CycleCache>,
}
impl Filtered {
    pub(super) fn read(g: &V, b: &mut Meter) -> R<Self> {
        Self::read_over(g, Field::Rational, b)
    }
    fn read_over(g: &V, field: Field, b: &mut Meter) -> R<Self> {
        let c = Complex::read_over(&g["complex"], field, b)?;
        let raw = &g["filtration"];
        let (levels, sign) = if let Some(v) = raw.get("increasing") {
            keys(raw, "increasing")?;
            (v, -1)
        } else {
            (raw, 1)
        };
        let p = arr(levels)?
            .iter()
            .map(|x| Ok(deg(x)? * sign))
            .collect::<R<Vec<_>>>()?;
        let levels = p.iter().copied().collect::<BTreeSet<_>>();
        need(
            c.n() <= field.page_limit()
                && p.len() == c.n()
                && p.iter().all(|i| (-16..=16).contains(i)),
            "invalid filtration support",
        )?;
        let data = wide(&c.d)?;
        need(
            enc_core::filtered_map::preserves(&p, &p, view(c.n(), c.n(), &data)?, 0)
                .map_err(|e| e.to_string())?,
            "differential escapes filtration",
        )?;
        Ok(Self {
            field,
            c,
            p,
            levels,
            cycles: RefCell::default(),
        })
    }
    fn cycles(&self, p: i32, r: i32, b: &mut Meter) -> R<Mat> {
        let n = self.c.n();
        // A cycle calculation depends only on the two filtered spaces
        // F^p and F^(p+r). Collapse gaps, including the zero tail.
        let next = |s| self.levels.range(s..).next().copied();
        let key = (next(p), next(p + r));
        if let Some(z) = self.cycles.borrow().get(&key) {
            b.charge(1 + n * z.len())?;
            return Ok(z.clone());
        }
        let indices = (0..n).filter(|&i| self.p[i] >= p).collect::<Vec<_>>();
        let mut a = cols(&self.c.d, &indices);
        for col in &mut a {
            for (i, &k) in self.p.iter().enumerate() {
                if k >= p + r {
                    col[i] = Q::zero()
                }
            }
        }
        let lifts = self.field.kernel(&a, b)?;
        let z: Mat = lifts
            .iter()
            .map(|v| {
                let mut y = vec![Q::zero(); n];
                for (&i, x) in indices.iter().zip(v) {
                    y[i] = x.clone()
                }
                y
            })
            .collect();
        b.charge(1 + n * z.len())?;
        self.cycles.borrow_mut().insert(key, z.clone());
        Ok(z)
    }
    fn denominator(&self, p: i32, r: i32, b: &mut Meter) -> R<Mat> {
        let mut den = self.cycles(p + 1, (r - 1).max(0), b)?;
        if r > 0 {
            den.extend(self.field.compose(
                &self.c.d,
                &self.cycles(p - r + 1, r - 1, b)?,
                self.c.n(),
            ));
        }
        Ok(den)
    }
    fn project(&self, r: i32, dst: &Page, p: i32, y: &Col, b: &mut Meter) -> R<Col> {
        b.charge(1 + dst.columns.len() + y.len())?;
        let mut result = vec![Q::zero(); dst.columns.len()];
        if y.iter().all(Zero::is_zero) {
            return Ok(result);
        }
        let mut projections = dst.projections.borrow_mut();
        if let std::collections::btree_map::Entry::Vacant(slot) = projections.entry(p) {
            let indices = dst
                .positions
                .iter()
                .enumerate()
                .filter_map(|(i, &(s, _))| (s == p).then_some(i))
                .collect::<Vec<_>>();
            let mut basis = cols(&dst.columns, &indices);
            if let Some(range) = dst.den_ranges.get(&p) {
                basis.extend_from_slice(&dst.denominators[range.clone()]);
            } else {
                // A map/product can land in a gap. Still check a genuine
                // lift into its denominator before returning a zero class.
                basis.extend(self.denominator(p, r, b)?);
            }
            slot.insert(Projection {
                indices,
                reduction: self.field.reduction(&basis, b)?,
            });
        }
        let projection = &projections[&p];
        let coord = projection.reduction.lift(y, b)?;
        for (&i, val) in projection.indices.iter().zip(coord) {
            result[i] = val
        }
        Ok(result)
    }
    /// Induce a map from cycle representatives modulo the full destination
    /// denominator, preparing each destination only on first use.
    fn induce(&self, r: i32, src: &Page, dst: &Page, map: &Mat, b: &mut Meter) -> R<Mat> {
        src.columns
            .iter()
            .zip(&src.positions)
            .map(|(x, &(p, _))| self.project(r, dst, p, &self.field.apply(map, x, self.c.n()), b))
            .collect()
    }
    fn page(&self, r: i32, b: &mut Meter) -> R<Page> {
        let n = self.c.n();
        let mut den_ranges = BTreeMap::new();
        let mut columns = Mat::new();
        let mut positions = vec![];
        let mut denominators = Mat::new();
        for &p in &self.levels {
            let z = self.cycles(p, r, b)?;
            let den = self.field.image(&self.denominator(p, r, b)?, b)?;
            let basis = self.field.quotient(&z, &den, b)?;
            for x in &basis {
                positions.push((p, self.c.degree(x)? - p))
            }
            columns.extend(basis);
            den_ranges.insert(p, denominators.len()..denominators.len() + den.len());
            denominators.extend(den);
        }
        let mut page = Page {
            columns,
            positions,
            d: Mat::new(),
            denominators,
            den_ranges,
            projections: RefCell::default(),
        };
        for (x, &(p, q)) in page.columns.iter().zip(&page.positions) {
            let [_, to] =
                enc_core::filtered_map::neighbors(p, q, r as u32).map_err(|e| e.to_string())?;
            let y = if self.levels.contains(&(p + r)) {
                self.project(r, &page, p + r, &self.field.apply(&self.c.d, x, n), b)?
            } else {
                vec![Q::zero(); page.columns.len()]
            };
            need(
                y.iter()
                    .zip(&page.positions)
                    .all(|(v, &at)| v.is_zero() || at == to),
                "wrong bidegree",
            )?;
            page.d.push(y)
        }
        need(
            zero(&self.field.compose(&page.d, &page.d, page.d.len())),
            "page differential square",
        )?;
        Ok(page)
    }
}
/// Descend only the filtered binary operation to the requested page. Its
/// chain-level Leibniz rule and filtration imply independence of lifts.
/// We also check the signed Leibniz rule in the actual page coordinates.
pub(super) fn product(g: &V, cup: &Mat, r: i32, b: &mut Meter) -> R<V> {
    let f = Filtered::read(g, b)?;
    let page = f.page(r, b)?;
    let n = page.d.len();
    let mut table = vec![];
    for (x, &(p, _)) in page.columns.iter().zip(&page.positions) {
        for (y, &(s, _)) in page.columns.iter().zip(&page.positions) {
            let input = x
                .iter()
                .flat_map(|u| y.iter().map(move |v| u * v))
                .collect::<Col>();
            let z = apply(cup, &input, f.c.n());
            table.push(f.project(r, &page, p + s, &z, b)?);
        }
    }
    for (i, &(p, q)) in page.positions.iter().enumerate() {
        for (j, &(s, t)) in page.positions.iter().enumerate() {
            let xy = &table[i * n + j];
            need(
                xy.iter()
                    .zip(&page.positions)
                    .all(|(v, &bidegree)| v.is_zero() || bidegree == (p + s, q + t)),
                "product bidegree",
            )?;
            let mut delta = apply(&page.d, xy, n);
            for k in 0..n {
                axpy(&mut delta, &table[k * n + j], &(-&page.d[i][k]));
                axpy(
                    &mut delta,
                    &table[i * n + k],
                    &(&page.d[j][k] * int(if (p + q) % 2 == 0 { -1 } else { 1 })),
                );
            }
            need(delta.iter().all(Zero::is_zero), "page Leibniz identity")?;
        }
    }
    Ok(json!({"page":page.proof(),"binary":pack(&table)}))
}
fn dimensions(pos: &[(i32, i32)], h: &Mat) -> R<Vec<(i32, i32)>> {
    let mut out = vec![];
    for v in h {
        let mut nz = v
            .iter()
            .zip(pos)
            .filter_map(|(x, p)| (!x.is_zero()).then_some(p));
        let p = nz.next().ok_or("zero class")?;
        need(nz.all(|q| q == p), "mixed bidegrees")?;
        out.push(*p);
    }
    out.sort();
    Ok(out)
}
fn filtered(g: &V, b: &mut Meter) -> R<V> {
    let field = Field::page(g)?;
    let compare = g.get("map").is_some();
    let (kind, fields) = match g["method"].as_str() {
        Some("filtered_lifts") if compare => {
            ("spectral.page", "complex filtration page map target")
        }
        Some("filtered_lifts") => ("spectral.page", "complex filtration page"),
        _ => ("convergence.strong", "complex filtration"),
    };
    match field {
        Field::Rational => goal(g, kind, "Q", fields)?,
        Field::Prime(_) => goal(g, kind, "F_p", &format!("{fields} prime"))?,
    }
    let f = Filtered::read_over(g, field, b)?;
    if g["method"] == "filtered_lifts" {
        let r = nat(&g["page"], 64)? as i32;
        let a = f.page(r, b)?;
        let next = f.page(r + 1, b)?;
        let h = field.quotient(&field.kernel(&a.d, b)?, &a.d, b)?;
        let positions = dimensions(&a.positions, &h)?;
        let mut target = next.positions.clone();
        target.sort();
        need(positions == target, "page transition")?;
        // A lift on the next page determines a cycle on this page. Express
        // it in this page's quotient, then reduce modulo its boundaries.
        let cycles = f.induce(r, &next, &a, &eye(f.c.n()), b)?;
        let homology = field.reduction(&[h.clone(), a.d.clone()].concat(), b)?;
        let transitions = cycles
            .iter()
            .map(|x| Ok(homology.lift(x, b)?[..h.len()].to_vec()))
            .collect::<R<Mat>>()?;
        let back = field.reduction(&transitions, b)?;
        let inverse = eye(h.len())
            .iter()
            .map(|x| back.lift(x, b))
            .collect::<R<Mat>>()?;
        let mut proof = json!({"source":a.proof(),"target":next.proof(),"homology":pack(&h),"transition":pack(&transitions),"inverse":pack(&inverse)});
        let mut conclusion = json!({"page":r,"dimension":a.columns.len(),"d_rank":field.image(&a.d,b)?.len(),"next_dimension":h.len()});
        if compare {
            keys(&g["target"], "complex filtration")?;
            let z = Filtered::read_over(&g["target"], field, b)?;
            let map = f.c.map_over(&z.c, &g["map"], field, b)?;
            let data = wide(&map)?;
            need(
                enc_core::filtered_map::preserves(&f.p, &z.p, view(z.c.n(), f.c.n(), &data)?, 0)
                    .map_err(|e| e.to_string())?,
                "map escapes filtration",
            )?;
            let y = z.page(r, b)?;
            let v = z.page(r + 1, b)?;
            let mr = z.induce(r, &a, &y, &map, b)?;
            let ms = z.induce(r + 1, &next, &v, &map, b)?;
            need(
                field.compose(&mr, &a.d, y.d.len()) == field.compose(&y.d, &mr, y.d.len()),
                "page map square",
            )?;
            // Check that the direct next-page map equals the map induced on
            // page homology, reducing differences by actual boundaries.
            let left = cycles;
            let right = z.induce(r, &v, &y, &eye(z.c.n()), b)?;
            let delta = sub(
                &field.compose(&mr, &left, y.d.len()),
                &field.compose(&right, &ms, y.d.len()),
            );
            let boundaries = field.reduction(&y.d, b)?;
            for v in delta {
                boundaries.lift(&v, b)?;
            }
            proof["comparison"] = json!({"page":pack(&mr),"next":pack(&ms)});
            conclusion["map_rank"] = json!(field.image(&mr, b)?.len());
        }
        return Ok(answer(g, "finite_complex", conclusion, proof));
    }
    bounded(g, &f, &field.image(&f.c.d, b)?, b)
}

fn bounded(g: &V, f: &Filtered, all: &Mat, b: &mut Meter) -> R<V> {
    let field = f.field;
    let lo = f.levels.first().copied().unwrap_or(0);
    let hi = f.levels.last().copied().unwrap_or(0);
    let bound = hi - lo + 1;
    let stable = f.page(bound, b)?;
    let h = field.quotient(&field.kernel(&f.c.d, b)?, &f.c.d, b)?;
    let r = field.reduction(&[h.clone(), f.c.d.clone()].concat(), b)?;
    let comparison = stable
        .columns
        .iter()
        .map(|x| Ok(r.lift(x, b)?[..h.len()].to_vec()))
        .collect::<R<Mat>>()?;
    need(
        zero(&stable.d)
            && h.len() == comparison.len()
            && field.image(&comparison, b)?.len() == h.len(),
        "stable comparison",
    )?;
    for &p in &f.levels {
        let mut z = f.cycles(p, bound, b)?;
        z.extend_from_slice(all);
        let rank = field
            .image(&z, b)?
            .len()
            .checked_sub(all.len())
            .ok_or("boundary rank")?;
        need(
            rank == stable.positions.iter().filter(|(s, _)| *s >= p).count(),
            "wrong induced filtration",
        )?;
    }
    Ok(answer(
        g,
        "finite_complex",
        json!({"strong":true,"target_dimension":h.len(),"stable_by":bound}),
        json!({"stable":stable.proof(),"cohomology":pack(&h),"comparison":pack(&comparison),"exhaustive_at":lo,"zero_at":hi+1,"rule":theorem("FilteredTowers.shiftedStrong")}),
    ))
}

fn couple(g: &V, b: &mut Meter) -> R<V> {
    goal(g, "spectral.page", "Q", "page D E i j k")?;
    let r = nat(&g["page"], 64)? as i32;
    let labels = |v: &V| -> R<Vec<(i32, i32)>> {
        let x = arr(v)?;
        need(x.len() <= 16, "budget")?;
        x.iter()
            .map(|p| {
                need(arr(p)?.len() == 2, "bidegree")?;
                Ok((deg(&p[0])?, deg(&p[1])?))
            })
            .collect()
    };
    let a = labels(&g["D"])?;
    let e = labels(&g["E"])?;
    let (n, m) = (a.len(), e.len());
    let arrow = |name: &str, src: &[(i32, i32)], dst: &[(i32, i32)], u: i32, v: i32| -> R<Mat> {
        let mat = mat(&g[name], dst.len(), src.len(), b)?;
        for (col, &(p, q)) in mat.iter().zip(src) {
            for (x, &target) in col.iter().zip(dst) {
                need(
                    x.is_zero() || target == (p + u, q + v),
                    "wrong exact couple degrees",
                )?;
            }
        }
        Ok(mat)
    };
    need(r > 0, "couple starts at E1")?;
    let i = arrow("i", &a, &a, -1, 1)?;
    let j = arrow("j", &a, &e, r - 1, 1 - r)?;
    let k = arrow("k", &e, &a, 1, 0)?;
    for (x, y, size) in [(&i, &j, m), (&j, &k, n), (&k, &i, n)] {
        need(
            zero(&composite(y, x, size)) && image(x, b)?.len() + image(y, b)?.len() == y.len(),
            "nonexact couple",
        )?;
    }
    let d = composite(&j, &k, m);
    let dp = image(&i, b)?;
    let ep = quotient(&ker(&d, b)?, &d, b)?;
    let ds = Reduction::new(&dp, b)?;
    let es = Reduction::new(&[ep.clone(), d.clone()].concat(), b)?;
    let pi = Reduction::new(&i, b)?;
    let mut ip = vec![];
    let mut jp = vec![];
    let mut kp = vec![];
    for x in &dp {
        ip.push(ds.lift(&apply(&i, x, n), b)?);
        let y = pi.lift(x, b)?;
        jp.push(es.lift(&apply(&j, &y, m), b)?[..ep.len()].to_vec());
    }
    for y in &ep {
        kp.push(ds.lift(&apply(&k, y, n), b)?)
    }
    for (x, y, size) in [
        (&ip, &jp, ep.len()),
        (&jp, &kp, dp.len()),
        (&kp, &ip, dp.len()),
    ] {
        need(
            zero(&composite(y, x, size)) && image(x, b)?.len() + image(y, b)?.len() == y.len(),
            "derived couple not exact",
        )?;
    }
    Ok(answer(
        g,
        "finite_complex",
        json!({"page":r,"d_rank":image(&d,b)?.len(),"next_dimension":ep.len()}),
        json!({"d":pack(&d),"D":pack(&dp),"E":pack(&ep),"i":pack(&ip),"j":pack(&jp),"k":pack(&kp),"next_d":pack(&composite(&jp,&kp,ep.len()))}),
    ))
}

/// Boardman (8.7), in one degreewise finite block. With t=s+r, the
/// dimension of ker(A^s -> H(C)) intersected with im(A^t -> A^s) is
/// the difference of the two image ranks from A^t. Z_t is the space
/// of closed lifts in F^t. Its image modulo boundaries B has dimension
/// rank([B,Z_t])-rank(B). All calculations use the original coordinates.
fn whole_plane(t: &Filtered, lo: i32, top: i32, all: &Mat, b: &mut Meter) -> R<V> {
    let rank_mod = |z: &Mat, boundaries: &Mat, b: &mut Meter| -> R<usize> {
        Reduction::new(&[boundaries.as_slice(), z.as_slice()].concat(), b)?
            .basis
            .len()
            .checked_sub(boundaries.len())
            .ok_or_else(|| "invalid boundary rank".into())
    };
    let mut closed = vec![];
    // At most twelve filtration jumps. A missing integer level has the
    // same filtered subcomplex as its next jump, even if E1 there is zero.
    for &u in t.levels.range((lo + 1)..) {
        let z = t.cycles(u, top - u, b)?;
        let rank = rank_mod(&z, all, b)?;
        closed.push((u, z, rank));
    }
    let mut rows = vec![];
    let mut lower = lo + 1;
    for (i, &(s, _, _)) in closed.iter().enumerate() {
        let indices = (0..t.c.n()).filter(|&j| t.p[j] >= s).collect::<Vec<_>>();
        let local = image(&cols(&t.c.d, &indices), b)?;
        let mut dims = vec![];
        let mut start = lower;
        for (u, z, rank) in &closed[i..] {
            let dim = rank_mod(z, &local, b)?
                .checked_sub(*rank)
                .ok_or("invalid kernel/image rank")?;
            dims.extend((start..=*u).map(|_| dim));
            start = u + 1;
        }
        for level in lower..=s {
            b.charge((top - level) as usize)?;
            rows.push(json!({"level":level, "zero_from":top-level,
                              "dimensions":&dims[(level-lower) as usize..]}));
        }
        lower = s + 1;
    }
    // In each translated copy all levels shift by the same amount.
    // Below the interval the kernel is zero. Above it the source is
    // zero. The zero tail splits, so each derived limit vanishes.
    Ok(
        json!({"definition":"Boardman (8.7)", "kernel_zero_through":lo,
              "source_zero_from":top, "towers":rows,
              "derived_limit":theorem("FilteredTowers.eventualDifference")}),
    )
}

fn tower(g: &V, b: &mut Meter) -> R<V> {
    // These are direct degreewise bounds on a specific infinite presentation.
    // No finite prefix may serve as a witness to an unspecified tail.
    let half = g["method"] == "boardman_half";
    let compute_w = !half && g.get("compute_W").is_some();
    if compute_w {
        need(g["compute_W"] == true, "compute_W must be true if present")?;
        goal(
            g,
            "convergence.strong",
            "Q",
            "complex filtration step compute_W",
        )?;
    } else {
        goal(g, "convergence.strong", "Q", "complex filtration step")?;
    }
    let t = Filtered::read(g, b)?;
    let step = nat(&g["step"], 4096)? as i32;
    need(t.c.n() > 0, "nonempty block")?;
    let lo = *t.c.degrees.iter().min().ok_or("degrees")?;
    let hi = *t.c.degrees.iter().max().ok_or("degrees")?;
    let p = *t.levels.first().ok_or("filtration")?;
    need(
        step > hi - lo + 1 && (!half || p >= 0),
        "overlap or half-plane support",
    )?;
    let all = image(&t.c.d, b)?;
    let direct = bounded(g, &t, &all, b)?;
    // In the colimit direction the A tower is H(F^s C) with inclusion
    // transitions. It vanishes after the translated upper endpoint. The
    // cycle tower is DIFFERENT: Z_r in E1, with inclusion transitions.
    // Once p+r exceeds the last filtration level its numerator is exactly
    // ker(d) in F^p and its inclusion maps are identities thereafter.
    let top = *t.levels.last().ok_or("filtration")? + 1;
    let e = t.page(1, b)?;
    let mut tails = vec![];
    for &s in &t.levels {
        let closed = t.cycles(s, top - s, b)?;
        need(zero(&composite(&t.c.d, &closed, t.c.n())), "cycle tail")?;
        let initial = closed
            .iter()
            .map(|x| t.project(1, &e, s, x, b))
            .collect::<R<Mat>>()?;
        let stable = image(&initial, b)?;
        tails.push(json!({"level":s,"from_page":top-s,"basis_in_E1":pack(&stable)}));
    }
    let mut result = answer(
        g,
        "tower_diagnostic",
        json!({"degreewise_finite":true,"translated_strong":true,"uniform_stable_by":direct["conclusion"]["stable_by"],"boardman_applied":false,
          "conditional_to_colimit":true,"RE_infty_zero":true}),
        json!({"rule":theorem("FilteredTowers.translatedStrong"),"block":direct["proof"],"block_degrees":[lo,hi],"index_set":if half{"N"}else{"Z"},"shift":[step,step],
               "cohomology_tower":{"target":"H(C)","maps":"inclusions","constant_through":p,"zero_from":top,
                 "limit":theorem("FilteredTowers.eventualZero"),"derived_limit":theorem("FilteredTowers.eventualDifference")},
               "cycle_tower":{"E1":e.proof(),"maps":"inclusions","constant_tails":tails,"derived_limit":theorem("FilteredTowers.eventualDifference")},
               "obligations":if half{json!(["theorem_7_1"])}else{json!(["W","theorem_8_2"])}}),
    );
    if compute_w {
        result["proof"]["whole_plane"] = whole_plane(&t, p, top, &all, b)?;
        result["proof"]["obligations"] = json!(["theorem_8_2"]);
        result["conclusion"]["W_zero"] = json!(true);
    }
    Ok(result)
}
pub(super) fn solve(g: &V, b: &mut Meter) -> R<V> {
    match text(&g["method"])? {
        "derived_couple" => couple(g, b),
        "filtered_lifts" | "bounded_filtration" => filtered(g, b),
        _ => tower(g, b),
    }
}

#[cfg(test)]
mod cache_tests {
    use super::*;
    #[test]
    fn reuse_stops_at_page_and_source_boundaries() {
        let base = json!({"complex":{"degrees":[0,0,1],"grading":"cochain",
            "d":[["0","0","1"],["0","0","0"],["0","0","0"]]},"filtration":[-16,-16,16]});
        let b = &mut Meter::new(10_000_000, 4096);
        let f = Filtered::read(&base, b).unwrap();
        let z = f.cycles(-16, 33, b).unwrap();
        assert_eq!(f.cycles(-16, 60, b).unwrap(), z);
        assert_eq!(f.cycles.borrow().len(), 1);
        let p = f.page(17, b).unwrap();
        let mut other = f.page(18, b).unwrap();
        let x = unit(3, 1);
        assert!(p.projections.borrow().is_empty());
        let first = f.project(17, &p, -16, &x, b).unwrap();
        assert_eq!(first, f.project(17, &p, -16, &x, b).unwrap());
        assert_eq!(p.projections.borrow().len(), 1);
        assert!(other.projections.get_mut().is_empty());
        let g = Filtered::read(&base, b).unwrap();
        assert!(g.cycles.borrow().is_empty());
        let mut changed = base;
        changed["complex"]["d"][0][2] = json!("0");
        let g = Filtered::read(&changed, b).unwrap();
        assert_ne!(g.cycles(-16, 33, b).unwrap(), z);
        // No reduction is needed for zero inputs. A nonzero vector
        // outside the destination denominator must still be rejected.
        assert!(f.project(17, &p, 17, &x, b).is_err());
        assert!(f.project(17, &p, 17, &vec![int(0); 3], b).is_ok());
    }
}
