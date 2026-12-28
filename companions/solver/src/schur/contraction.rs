//! Construct in the Smith bases on each weight and return maps in the
//! original bases. The resulting complex retains all noncancelled degrees.
use super::*;

struct Coordinates {
    u: Mat,
    ui: Mat,
    v: Mat,
    vi: Mat,
    rows: Vec<usize>,
    columns: Vec<usize>,
    blocks: Vec<V>,
}

fn at(pool: &[usize], weights: &[i64], w: i64) -> Vec<usize> {
    pool.iter().copied().filter(|&j| weights[j] == w).collect()
}

fn coordinates(g: &Problem, cert: Option<&V>, b: &mut Meter) -> R<Coordinates> {
    let d = &g.d[g.degree];
    let mut c = Coordinates {
        u: Mat::identity(d.nrows()),
        ui: Mat::identity(d.nrows()),
        v: Mat::identity(d.ncols()),
        vi: Mat::identity(d.ncols()),
        rows: vec![],
        columns: vec![],
        blocks: vec![],
    };
    let from = &g.weights[g.degree];
    let to = &g.weights[g.degree + 1];
    // Order shared weights increasingly, preserving the user's order
    // inside each weight. Off-weight entries remain in the full matrix.
    for w in g.rows.iter().map(|&i| to[i]).collect::<BTreeSet<_>>() {
        let ci = at(&g.columns, from, w);
        if ci.is_empty() {
            continue;
        }
        let ri = at(&g.rows, to, w);
        let sub = d.submatrix(&ri, &ci);
        let supplied = cert.map(|p| &p["blocks"][c.blocks.len()]["smith"]);
        let s = smith::certified(&sub, supplied, b)?;
        let units = s.invariants.iter().take_while(|x| x.is_one()).count();
        c.rows.extend_from_slice(&ri[..units]);
        c.columns.extend_from_slice(&ci[..units]);
        c.u.embed(&ri, &s.u);
        c.ui.embed(&ri, &s.u_inverse);
        c.v.embed(&ci, &s.v);
        c.vi.embed(&ci, &s.v_inverse);
        c.blocks.push(json!({"weight":w,"smith":smith::wire(&s)}));
    }
    Ok(c)
}

fn inverse(a: &Mat, cert: Option<&V>, b: &mut Meter) -> R<Mat> {
    let n = a.nrows();
    if n == 0 {
        return Ok(Mat::zero(0, 0));
    }
    let inv = match cert {
        Some(p) => Mat::parse(&p["inverse"], n, n, b.max_bits)?,
        None => a.inverse_unit_lower(b)?,
    };
    let id = Mat::identity(n);
    need(
        inv.mul(a, b)? == id && a.mul(&inv, b)? == id,
        "bad integral pivot inverse",
    )?;
    Ok(inv)
}

struct Reduction {
    weights: Vec<Vec<i64>>,
    d: Vec<Mat>,
    projection: Vec<Mat>,
    inclusion: Vec<Mat>,
    homotopy: Vec<Mat>,
}

fn retain(weights: &[i64], idx: &[usize]) -> Vec<i64> {
    idx.iter().map(|&i| weights[i]).collect()
}

fn construct(g: &Problem, c: &Coordinates, inv: &Mat, b: &mut Meter) -> R<Reduction> {
    let j = g.degree;
    let d = &g.d[j];
    let all_x: Vec<_> = (0..d.ncols()).collect();
    let all_y: Vec<_> = (0..d.nrows()).collect();
    let keep_x: Vec<_> = all_x
        .iter()
        .copied()
        .filter(|i| !c.columns.contains(i))
        .collect();
    let keep_y: Vec<_> = all_y
        .iter()
        .copied()
        .filter(|i| !c.rows.contains(i))
        .collect();
    let mut weights = g.weights.clone();
    weights[j] = retain(&weights[j], &keep_x);
    weights[j + 1] = retain(&weights[j + 1], &keep_y);

    let mut homotopy: Vec<_> =
        g.d.iter()
            .map(|a| Mat::zero(a.ncols(), a.nrows()))
            .collect();
    let mut projection: Vec<_> = g.weights.iter().map(|x| Mat::identity(x.len())).collect();
    let mut inclusion = projection.clone();

    // H = V[:,J] A⁻¹ U[I,:]. Thus I-HD picks the graph of -A⁻¹B
    // in the source and I-DH is the target correction by -CA⁻¹.
    homotopy[j] =
        c.v.submatrix(&all_x, &c.columns)
            .mul(inv, b)?
            .mul(&c.u.submatrix(&c.rows, &all_y), b)?;
    let h = &homotopy[j];
    let x = Mat::identity(d.ncols()).sub(&h.mul(d, b)?, b)?;
    let y = Mat::identity(d.nrows()).sub(&d.mul(h, b)?, b)?;
    projection[j] = c.vi.submatrix(&keep_x, &all_x);
    projection[j + 1] = c.u.submatrix(&keep_y, &all_y).mul(&y, b)?;
    inclusion[j] = x.mul(&c.v.submatrix(&all_x, &keep_x), b)?;
    inclusion[j + 1] = c.ui.submatrix(&all_y, &keep_y);
    // Transport incoming and outgoing matrices too. Keeping stale
    // coordinates there would not yield a chain equivalence.
    let reduced =
        g.d.iter()
            .enumerate()
            .map(|(k, f)| projection[k + 1].mul(f, b)?.mul(&inclusion[k], b))
            .collect::<R<Vec<_>>>()?;
    Ok(Reduction {
        weights,
        d: reduced,
        projection,
        inclusion,
        homotopy,
    })
}

impl Reduction {
    fn verify(&self, g: &Problem, b: &mut Meter) -> R<()> {
        check_complex(&self.d, &self.weights, b)?;
        let (p, i, h) = (&self.projection, &self.inclusion, &self.homotopy);
        for (k, (source, target)) in g.weights.iter().zip(&self.weights).enumerate() {
            need(
                p[k].filtered(source, target) && i[k].filtered(target, source),
                "unfiltered chain maps",
            )?;
            need(
                p[k].mul(&i[k], b)? == Mat::identity(target.len()),
                "projection after inclusion",
            )?;
            let mut end = Mat::identity(source.len());
            if k > 0 {
                end = end.sub(&g.d[k - 1].mul(&h[k - 1], b)?, b)?;
            }
            if k < g.d.len() {
                let d = &g.d[k];
                need(
                    h[k].filtered(&g.weights[k + 1], source),
                    "unfiltered homotopy",
                )?;
                end = end.sub(&h[k].mul(d, b)?, b)?;
                need(
                    p[k + 1].mul(d, b)? == self.d[k].mul(&p[k], b)?,
                    "projection does not commute with the differential",
                )?;
                need(
                    d.mul(&i[k], b)? == i[k + 1].mul(&self.d[k], b)?,
                    "inclusion does not commute with the differential",
                )?;
                need(
                    h[k].mul(&i[k + 1], b)?.is_zero()
                        && p[k].mul(&h[k], b)?.is_zero()
                        && (k == 0 || h[k - 1].mul(&h[k], b)?.is_zero()),
                    "homotopy side conditions",
                )?;
            }
            need(i[k].mul(&p[k], b)? == end, "chain homotopy identity")?;
        }
        Ok(())
    }
}

fn matrices(a: &[Mat]) -> V {
    V::Array(a.iter().map(Mat::json).collect())
}

/// During replay all free witnesses come from the certificate. Every
/// remaining component is determined by these witnesses and the subject.
pub(super) fn certificate(g: &Problem, cert: Option<&V>, b: &mut Meter) -> R<V> {
    let d = &g.d[g.degree];
    let s = smith::certified(d, cert.map(|p| &p["smith"]), b)?;
    let response = smith::response(g, &s, cert.map(|p| &p["response"]), b)?;
    let c = coordinates(g, cert, b)?;
    let pivot = c.u.mul(d, b)?.mul(&c.v, b)?.submatrix(&c.rows, &c.columns);
    let inv = inverse(&pivot, cert, b)?;
    let r = construct(g, &c, &inv, b)?;
    r.verify(g, b)?;
    Ok(json!({
        "rows":c.rows,"columns":c.columns,"cancelled":c.rows.len(),
        "smith":smith::wire(&s),"blocks":c.blocks,"response":response,
        "inverse":if c.rows.is_empty(){V::Null}else{inv.json()},
        "reduced":{"weights":r.weights,"differentials":matrices(&r.d)},
        "projection":matrices(&r.projection),"inclusion":matrices(&r.inclusion),"homotopy":matrices(&r.homotopy),
    }))
}
