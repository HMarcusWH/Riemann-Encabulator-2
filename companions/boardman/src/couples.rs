//! Certified unrolled exact couples. The family grammar is constructive:
//! no finite prefix or client-supplied claim can certify an infinite tail.
//! See BOARDMAN-COUPLES.md for the degree conventions and obstruction proofs.
use serde_json::{json, Value as V};
mod grid;
type R<T> = Result<T, String>;
type Poly = [i64; 3];
fn require(ok: bool, why: &str) -> R<()> {
    if ok {
        Ok(())
    } else {
        Err(why.to_owned())
    }
}
fn fields(x: &V, required: &[&str], optional: &[&str]) -> R<()> {
    let o = x.as_object().ok_or("object required")?;
    require(
        required.iter().all(|k| o.contains_key(*k))
            && o.keys()
                .all(|k| required.contains(&k.as_str()) || optional.contains(&k.as_str())),
        "unexpected or missing field",
    )
}
fn integer(x: &V, lo: i64, hi: i64) -> R<i64> {
    x.as_i64()
        .filter(|n| (lo..=hi).contains(n))
        .ok_or_else(|| "integer outside allowed range".into())
}
fn poly(x: &V, once: bool) -> R<Poly> {
    require(
        x.as_array().is_some_and(|a| a.len() == 3),
        "expected three coefficients",
    )?;
    let get = |j: usize| integer(&x[j], -10000, 10000);
    let p = [get(0)?, get(1)?, get(2)?];
    require(
        !once || trend(p) == 0,
        "singleton requires constant polynomials",
    )?;
    Ok(p)
}
fn at([a, b, c]: Poly, n: i64) -> i64 {
    a + n * (b + n * c)
}
fn trend([_, b, c]: Poly) -> i64 {
    if c != 0 {
        c.signum()
    } else {
        b.signum()
    }
}
fn neg([a, b, c]: Poly) -> Poly {
    [-a, -b, -c]
}
fn shift([a, b, c]: Poly, k: i64) -> Poly {
    [a + k, b, c]
}
fn difference([a, b, c]: Poly, [x, y, z]: Poly) -> Poly {
    [a - x, b - y, c - z]
}
/// Compute the exact discrete minimum on N. A convex quadratic has a
/// nondecreasing first difference b+c(2n+1), so its first nonnegative
/// difference gives a global minimizer.
fn minimum(p: Poly) -> Option<i64> {
    let [a, b, c] = p;
    if trend(p) < 0 {
        return None;
    }
    if c == 0 || b + c >= 0 {
        return Some(a);
    }
    Some(at(p, (-b + c - 1) / (2 * c)))
}
fn maximum(p: Poly) -> Option<i64> {
    minimum(neg(p)).map(|k| -k)
}
fn module(m: &V) -> R<()> {
    if m == "Q" || m == "Z" {
        return Ok(());
    }
    if let Some(v) = m.get("prime") {
        fields(m, &["prime"], &[])?;
        let p = integer(v, 2, 65521)?;
        return require(
            !(2..).take_while(|d| d * d <= p).any(|d| p % d == 0),
            "composite modulus",
        );
    }
    fields(m, &["cyclic"], &[])?;
    integer(&m["cyclic"], 2, 1_000_000)?;
    Ok(())
}
#[derive(Clone, Copy, PartialEq)]
enum Model {
    Interval,
    FoldSum,
    FoldProduct,
}
struct Bar {
    model: Model,
    once: bool,
    degree: Poly,
    left: Option<Poly>,
    right: Option<Poly>,
    signs: Poly,
}
impl Bar {
    fn parse(x: &V, homological: bool) -> R<Self> {
        if x.get("model").is_some() {
            fields(x, &["model", "completion"], &[])?;
            require(x["model"] == "boardman_fold", "unknown special family")?;
            let model = match x["completion"].as_str() {
                Some("sum") => Model::FoldSum,
                Some("product") => Model::FoldProduct,
                _ => return Err("unknown completion".into()),
            };
            return Ok(Self {
                model,
                once: false,
                degree: [0; 3],
                left: Some([0, -1, 0]),
                right: Some([0, 1, 0]),
                signs: [1; 3],
            });
        }
        fields(
            x,
            &["module", "domain", "degree", "left", "right"],
            &["maps"],
        )?;
        module(&x["module"])?;
        require(
            x["domain"] == "N" || x["domain"] == "one",
            "unknown index domain",
        )?;
        let once = x["domain"] == "one";
        let d = poly(&x["degree"], once)?;
        let degree = if homological { neg(d) } else { d };
        let read = |k: &str| {
            if x[k].is_null() {
                Ok(None)
            } else {
                poly(&x[k], once).map(Some)
            }
        };
        let left = read("left")?;
        let right = read("right")?;
        if let Some((l, r)) = left.zip(right) {
            require(
                minimum(difference(r, l)).is_some_and(|x| x >= 0),
                "interval empties on its domain",
            )?;
        }
        let signs = if let Some(v) = x.get("maps") {
            let p = poly(v, false)?;
            require(
                p.iter().all(|x| x.abs() == 1),
                "expected units +1 or -1 on i,j,k",
            )?;
            p
        } else {
            [1; 3]
        };
        Ok(Self {
            model: Model::Interval,
            once,
            degree,
            left,
            right,
            signs,
        })
    }
    fn delay(&self) -> Option<Poly> {
        self.left
            .zip(self.right)
            .map(|(l, r)| shift(difference(r, l), 1))
    }
    fn boundaries(&self) -> Vec<Poly> {
        self.left
            .map(|l| shift(l, -1))
            .into_iter()
            .chain(self.right)
            .collect()
    }
    /// For every possible source total degree m, produce crossing bounds
    /// polynomial in |m|. No derived-limit facts are used by this test.
    fn crossing(&self) -> Option<(Poly, Poly)> {
        let one = [1, 0, 0];
        let Some((l, r)) = self.left.zip(self.right) else {
            return Some((one, one));
        };
        if let Some(m) = minimum(l) {
            return Some(([(2 - m).max(1), 0, 0], one));
        }
        if let Some(m) = maximum(r) {
            return Some((one, [(m + 1).max(1), 0, 0]));
        }
        if trend(self.degree) == 0 {
            return None;
        }
        // An integral root of D(n)-1=m has n <= q+|m| by the elementary
        // polynomial root bound. Therefore 1-L(n)<2+sum |L_j|*(q+|m|)^j.
        let q = 2 + self.degree[0].abs() + self.degree[1].abs();
        let [a, b, c] = l.map(i64::abs);
        Some(([2 + a + b * q + c * q * q, b + 2 * c * q, c], one))
    }
    fn probe(&self, x: &V) -> R<V> {
        let n = integer(&x["n"], 0, if self.once { 0 } else { 1_000_000 })?;
        let s = integer(&x["s"], -100_000_000_000_000_000, 100_000_000_000_000_000)?;
        let r = integer(&x["page"], 1, 100_000_000_000_000_000)?;
        let depth = integer(&x["depth"], 0, 100_000_000_000_000_000)?;
        let l = self.left.map(|p| at(p, n));
        let h = self.right.map(|p| at(p, n));
        let d = at(self.degree, n);
        let len = self.delay().map(|p| at(p, n));
        let source = l == Some(s + 1);
        let target = h == Some(s);
        let active = len.is_none_or(|a| r <= a);
        let z = target || source && active;
        let boundary = target && !active;
        let a = l.is_none_or(|u| s >= u) && h.is_none_or(|v| s <= v);
        let image = |k| a && h.is_none_or(|v| s + k <= v);
        let [i, j, k] = self.signs;
        // D_r^s = im(A^{s+r-1} -> A^s). The j map lifts r-1 steps,
        // and k is restricted to cycles. At a fold one column joins
        // the next, whose coefficient cancels in the kernel generator.
        let next = l.is_none_or(|u| s + 1 >= u) && h.is_none_or(|v| s + r <= v);
        let lift = j * if r % 2 == 1 { 1 } else { i };
        let i_r = if !next {
            json!([])
        } else if image(r - 1) {
            json!([[n, i]])
        } else if self.model != Model::Interval {
            json!([[n + 1, 1]])
        } else {
            json!([])
        };
        let j_r = if image(r - 1) && h == Some(s + r - 1) {
            lift
        } else {
            0
        };
        let k_r = if !source || !active {
            json!([])
        } else if self.model != Model::Interval {
            json!([[n, 1], [n + 1, -1]])
        } else {
            json!([[n, k]])
        };
        let arrow = if source && next && h == Some(s + r) {
            lift * k
        } else {
            0
        };
        let incoming = target && len == Some(r);
        let homology = z && !boundary && !incoming && arrow == 0;
        require(
            homology == ((source || target) && len.is_none_or(|a| r < a)),
            "page comparison",
        )?;
        Ok(
            json!({"A":a,"D_r":image(r-1),"E1":if source{Some(d-1)}else if target{Some(d)}else{None},
      "i_r":i_r,"j_r":j_r,"k_r":k_r,"E_next":homology,
      "Z_r":z,"B_r":boundary,"E_r":z&&!boundary,"d_r":arrow,
      "Z_infty":target || source && h.is_none(),"B_infty":target && l.is_some(),
      "E_infty": (source || target) && len.is_none(),
      "K_depth":a && l.is_some_and(|u|s-depth<u),"K_infty":a && l.is_some(),
      "Im_depth":image(depth),"T":image(depth)&&l.is_some()}),
        )
    }
}

/// A filtration is complete here only if the canonical map to the
/// inverse limit of quotients is an isomorphism.
fn filtration(exhaustive: bool, hausdorff: bool, onto: bool, graded: bool) -> V {
    json!({"exhaustive":exhaustive,"hausdorff":hausdorff,"complete":hausdorff&&onto,
           "completion_surjective":onto,"graded_iso":graded,"strong":exhaustive&&hausdorff&&onto&&graded})
}
fn combine(bound: &mut Poly, p: Poly) {
    for (x, y) in bound.iter_mut().zip(p) {
        *x = (*x).max(y)
    }
}
enum Family {
    Interval(Bar),
    Grid(grid::Grid),
}

// Parsing and probe validation can be requested independently of theorem search.
fn presentation(data: &V) -> R<(Vec<Family>, Vec<V>)> {
    fields(data, &["grading", "bars"], &["probes"])?;
    let homological = data["grading"] == "homological";
    require(
        homological || data["grading"] == "cohomological",
        "invalid grading",
    )?;
    let raw = data["bars"].as_array().ok_or("bars must be an array")?;
    let probes = match data.get("probes") {
        Some(v) => v.as_array().ok_or("probes must be an array")?.as_slice(),
        None => &[],
    };
    require(raw.len() <= 32 && probes.len() <= 96, "couple size limit")?;
    let bars = raw
        .iter()
        .map(|x| {
            if x["model"] == "recurrence_grid" {
                grid::Grid::parse(x, homological).map(Family::Grid)
            } else {
                Bar::parse(x, homological).map(Family::Interval)
            }
        })
        .collect::<R<Vec<_>>>()?;
    let mut values = vec![];
    for x in probes {
        let b = integer(&x["bar"], 0, 31)? as usize;
        values.push(match bars.get(b).ok_or("probe bar missing")? {
            Family::Interval(a) => {
                fields(x, &["bar", "n", "s", "page", "depth"], &[])?;
                a.probe(x)?
            }
            Family::Grid(g) => g.probe(x)?,
        });
    }
    Ok((bars, values))
}

/// Validate an indexed presentation without asserting convergence.
pub fn validate(data: &V) -> R<()> {
    presentation(data).map(|_| ())
}

/// Construct a certificate for every bar, not just for the requested probes.
/// All limits and infinite sums below are taken degreewise.
pub fn certify(data: &V) -> R<V> {
    let (bars, values) = presentation(data)?;
    let mut rows = vec![];
    let (mut entering, mut exiting) = (true, true);
    let mut bounded = true;
    let (mut line, mut fold, mut left_ray, mut right_ray) = (false, false, false, false);
    let (mut derived, mut re, mut w, mut incomplete) = (false, false, false, false);
    let mut ml = true;
    let (mut ub, mut vb) = ([1, 0, 0], [1, 0, 0]);
    let (mut crossing, mut cell_stable) = (true, true);
    let mut stable = Some(1);
    for family in &bars {
        let a = match family {
            Family::Interval(a) => a,
            Family::Grid(g) => {
                let row = g.row();
                let finite = row["unbounded_u"] == false && row["unbounded_v"] == false;
                let zero = row["min_delay"].is_null();
                entering &= zero;
                exiting &= zero;
                bounded &= finite;
                cell_stable &= finite;
                if !finite {
                    stable = None
                } else if let Some(len) = row["max_delay"].as_i64() {
                    stable = stable.map(|r| r.max(len + 1))
                }
                ml &= row["ML"] == true;
                derived |= row["derived_limit"] != "zero";
                re |= row["RE"] != "zero";
                w |= row["W"] != "zero";
                if row["crossing_bounds"].is_null() {
                    crossing = false;
                } else {
                    ub[0] = ub[0].max(row["crossing_bounds"][0][0].as_i64().ok_or("u bound")?);
                    vb[0] = vb[0].max(row["crossing_bounds"][1][0].as_i64().ok_or("v bound")?);
                }
                rows.push(row);
                continue;
            }
        };
        let special = a.model != Model::Interval;
        let l = a.left;
        let h = a.right;
        line |= l.is_none() && h.is_none();
        fold |= special;
        left_ray |= l.is_none() && h.is_some();
        right_ray |= l.is_some() && h.is_none();
        let endpoints = a.boundaries();
        entering &= endpoints
            .iter()
            .all(|&p| minimum(p).is_some_and(|x| x >= 0));
        exiting &= endpoints
            .iter()
            .all(|&p| maximum(p).is_some_and(|x| x <= 0));
        bounded &= endpoints.iter().all(|&p| trend(p) == 0);
        let delay = a.delay();
        if let Some(len) = delay {
            stable = stable.zip(maximum(len)).map(|(r, k)| r.max(1 + k));
            if trend(a.degree) == 0 && trend(len) > 0 && endpoints.iter().any(|&p| trend(p) == 0) {
                cell_stable = false;
            }
        }
        let cross = a.crossing();
        if let Some((u, v)) = cross {
            combine(&mut ub, u);
            combine(&mut vb, v);
        } else {
            crossing = false;
        }
        // Every nonconstant degree has finite fibres. In a constant
        // degree a direct sum of finite-right intervals contributes a
        // reduced product iff infinitely many reach a fixed column and
        // their right endpoints escape to +infinity.
        let escape = trend(a.degree) == 0 && h.is_some_and(|p| trend(p) > 0);
        let class = match l {
            None => "left_infinite",
            Some(p) if trend(p) < 0 => "escapes_left",
            Some(p) if trend(p) > 0 => "escapes_right",
            _ => "fixed_left",
        };
        // The completed fold still has strictly shrinking tail images.
        // Its difference operator is onto by coordinatewise summation.
        let row_ml = !escape || class == "escapes_right";
        ml &= row_ml;
        let row_derived = !row_ml && a.model != Model::FoldProduct;
        let row_re = escape && class == "fixed_left";
        let inner = if escape {
            match class {
                "fixed_left" => "killed_at_lower_endpoint",
                "escapes_left" => "cofinal_isomorphisms",
                _ => "zero",
            }
        } else {
            "zero"
        };
        let row_w = inner == "cofinal_isomorphisms";
        derived |= row_derived;
        re |= row_re;
        w |= row_w;
        incomplete |= escape && l.is_none();
        let target = if special {
            if a.model == Model::FoldProduct {
                "product_mod_finite_zero_sum"
            } else {
                "Z"
            }
        } else if l.is_none() {
            "sum"
        } else {
            "zero"
        };
        let limit = if h.is_some() {
            "zero"
        } else if class == "escapes_right" && trend(a.degree) == 0 {
            "product"
        } else {
            "sum"
        };
        let cycle = match (delay, l, h) {
            (Some(p), _, _) => json!({"through":p,"boundary_after":p}),
            (_, Some(_), None) => json!({"permanent":"k"}),
            (_, None, Some(_)) => json!({"permanent":"j"}),
            _ => json!({"permanent":"none"}),
        };
        rows.push(json!({"degree":a.degree, "source":l.map(|p|shift(p,-1)),
           "destination":h,"exactness":if special{"sum_adjacent_fibres"}else{"signed_split"},
           "cycles":cycle,"min_delay":delay.and_then(minimum),"max_delay":delay.and_then(maximum),
           "limit":limit,"colimit":target,"ML":row_ml,
           "derived_limit":if row_derived{"product_mod_sum"}else{"zero"},
           "RE":if row_re{"product_mod_sum"}else{"zero"},
           "inner_lim1":if inner=="zero"{"zero"}else{"product_mod_sum"},
           "outer_map":inner,"W":if row_w{"product_mod_sum"}else{"zero"},
           "crossing_bounds":cross}));
    }
    // A constant-degree family can escape simultaneously towards both
    // ends iff its K-infinity row obstructions persist in the colimit.
    require(crossing != w, "inconsistent crossing calculation")?;
    Ok(
        json!({"exact":true,"entering":entering,"exiting":exiting,"bounded":bounded,
       "uniform_stable_from":stable,"bidegree_stable":cell_stable,
       "limit_zero":!line&&!right_ray,"colimit_zero":!line&&!left_ray&&!fold,
       "derived_limit_zero":!derived,"ML":ml,"RE_zero":!re,"W_zero":!w,
       "crossing":crossing,"crossing_bounds":crossing.then_some([ub,vb]),
       "E_infty_zero":!left_ray&&!right_ray,
       "filtration":{"colimit":filtration(true,!line&&!fold,!incomplete,!right_ray),
                     "limit":filtration(!line,true,true,!left_ray)},
       "rows":rows,"probes":values}),
    )
}
