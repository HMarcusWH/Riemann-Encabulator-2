//! Split a rational filtered differential into actual filtered vectors.
//! In degree k, d(v)=w with levels p <= q contributes H^{k+1}(F^s)
//! exactly when p < s <= q. A surviving vector contributes through its
//! own level. Degree-disjoint translated blocks assemble degreewise.
use super::*;

fn bar(degree: [i32; 3], left: Option<[i32; 3]>, right: [i32; 3]) -> V {
    json!({"module":"Q","domain":"N","degree":degree,"left":left,"right":right})
}

fn prove(bars: Vec<V>, theorem: &str, route: &str, m: &mut Meter) -> Res<V> {
    let goal = json!({"format":FORMAT,"kind":"convergence.strong","method":"convergence_boardman",
        "data":{"couple":{"grading":"cohomological","bars":bars},
            "target":"colimit","theorem":theorem,"obstruction":route}});
    let ev = solver_leaf(&goal, m)?;
    let c = &ev["result"]["conclusion"];
    need(
        c["boardman_applied"] == true
            && c["conditional"] == true
            && c["strong_convergence"] == true
            && c["scope"] == "all_degrees_of_input_family"
            && c["theorem"] == theorem,
        "unproved couple",
    )?;
    Ok(json!({"goal":goal,"evidence":ev}))
}

fn bounded(x: &Q) -> Res<()> {
    need(x.numer().bits().max(x.denom().bits()) <= 4096, "budget")
}

type Splitting = (Columns, Vec<(usize, usize)>, Vec<usize>);

// Leading means least (filtration,index). Process in the opposite order
// so every basis change preserves the filtration in both directions.
fn split(d: &Columns, f: &[i32], degrees: &[i32], m: &mut Meter) -> Res<Splitting> {
    let n = d.len();
    let mut order: Vec<_> = (0..n).collect();
    order.sort_by_key(|&j| (f[j], j));
    let mut basis = vec![vec![]; n];
    let mut pairs = vec![];
    let mut pivots = vec![None::<usize>; n];
    for &j in order.iter().rev() {
        let mut v = vec![Q::zero(); n];
        v[j] = Q::one();
        let mut w = d[j].clone();
        for &i in &order {
            if w[i].is_zero() {
                continue;
            }
            if let Some(h) = pivots[i] {
                m.charge(1 + 2 * n)?;
                let a = &w[i] / &basis[i][i];
                bounded(&a)?;
                for t in 0..n {
                    v[t] -= &a * &basis[h][t];
                    w[t] -= &a * &basis[i][t];
                    bounded(&v[t])?;
                    bounded(&w[t])?;
                }
            } else {
                need(
                    f[i] >= f[j] && degrees[i] == degrees[j] + 1,
                    "nonfiltered pair",
                )?;
                pivots[i] = Some(j);
                pairs.push((j, i));
                basis[i] = w;
                break;
            }
        }
        if basis[j].is_empty() {
            basis[j] = v;
        }
    }
    for (j, col) in basis.iter().enumerate() {
        need(
            !col[j].is_zero()
                && col.iter().enumerate().all(|(i, x)| {
                    x.is_zero() || ((f[i], i) >= (f[j], j) && degrees[i] == degrees[j])
                }),
            "nonadapted basis",
        )?;
    }
    // A later processed source can replace a zero-cycle column by a
    // boundary with the same leading index. Its image is still zero.
    let survivors: Vec<_> = (0..n)
        .filter(|&j| pivots[j].is_none() && !pairs.iter().any(|e| e.0 == j))
        .collect();
    need(2 * pairs.len() + survivors.len() == n, "overlapping pivots")?;
    pairs.sort_unstable();
    for (j, col) in basis.iter().enumerate() {
        m.charge(n * n)?;
        for i in 0..n {
            let value: Q = col.iter().zip(d).map(|(x, y)| x * &y[i]).sum();
            let expected = pairs
                .iter()
                .find(|e| e.0 == j)
                .map_or_else(Q::zero, |e| basis[e.1][i].clone());
            need(value == expected, "incorrect interval differential")?;
        }
    }
    Ok((basis, pairs, survivors))
}

pub(super) fn translate(data: &V, m: &mut Meter) -> Res<V> {
    let local = bridges::solve("boardman_pages", data, m)?;
    let g = &data["tower"];
    let proof = &local["pages"]["evidence"]["result"]["proof"];
    let grades = |raw: &V| {
        array(raw)?
            .iter()
            .map(|x| int(x, -1024, 1024))
            .collect::<Res<Vec<_>>>()
    };
    let deg = grades(&proof["degrees"])?;
    let f = grades(&proof["filtration"])?;
    let d = cols(&g["complex"]["d"], 12, 12, m)?;
    let (basis, pairs, survivors) = split(&d, &f, &deg, m)?;
    let step = int(&g["step"], 1, 4096)?;
    let whole = g["method"] == "boardman_whole";
    let mut bars = vec![];
    let mut add = |j: usize, start: Option<i32>| {
        for sign in if whole { &[1, -1][..] } else { &[1][..] } {
            let at = |x: i32| [x + if *sign < 0 { -step } else { 0 }, *sign * step, 0];
            bars.push(bar(at(deg[j]), start.map(at), at(f[j])));
        }
    };
    for &(j, i) in &pairs {
        if f[j] != f[i] {
            add(i, Some(f[j] + 1));
        }
    }
    for &j in &survivors {
        add(j, None);
    }
    let theorem = if whole { "8.2" } else { "7.1" };
    let boardman = prove(bars, theorem, "auto", m)?;
    Ok(
        json!({"local":local,"basis":strings(&basis),"pairs":pairs,"survivors":survivors,
        "boardman":boardman,"summary":{"scope":"degreewise_translated_blocks","shift":[step,step],
        "target":"colimit","theorem":theorem,"strong_convergence":true}}),
    )
}

fn route(data: &V) -> Res<&str> {
    data["route"]
        .as_str()
        .filter(|s| matches!(*s, "direct" | "crossing"))
        .ok_or_else(|| "obstruction route".into())
}

pub(super) fn sparse(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "source block route")?;
    let reg = composition::registry();
    need(data["source"] == reg["source"], "unregistered source")?;
    let n = int(&data["block"], -1_000_000, 1_000_000)?;
    let (i, k) = if n >= 0 { (0, n) } else { (2, -n - 1) };
    let bars = array(&reg["couple"]["bars"])?;
    let eval =
        |p: &V| -> Res<i32> { Ok(int(&p[0], -2, 2)? + int(&p[1], -2, 2)? * k + int(&p[2], 0, 0)?) };
    let (a, z) = (&bars[i], &bars[i + 1]);
    let x = eval(&a["left"])? - 1;
    let y = eval(&a["right"])?;
    let degree = eval(&a["degree"])?;
    need(
        x == n
            && y == n + n.abs() + 1
            && degree == 2 * n + 1
            && z["left"].is_null()
            && eval(&z["right"])? == n
            && eval(&z["degree"])? == degree,
        "wrong indexed translation",
    )?;
    let r = y - x;
    let boardman = prove(bars.to_vec(), "8.2", route(data)?, m)?;
    Ok(
        json!({"boardman":boardman,"bar_indices":[i,i+1],"parameter":k,
        "event":{"page":r,"from":[x,degree-1-x],"to":[y,degree-y],"rank":1},
        "survivor":[n,degree-n],"constant_before":[0,r,3],"stable_from":r+1,"stable_dimension":1,
        "uniform_stable_from":null,"unbounded_witness":{"bound_domain":"N","block":[0,1],"active_page":[1,1]},
        "materialization":{"min_block":-16,"max_block":7,"available":(-16..=7).contains(&n)},
        "source_transfer":"requires_formal_composition"}),
    )
}

// Head entries occupy 0..h. The positive and negative tails start at h
// and -1 respectively. Each affine degree has nonzero slope, so a fixed
// degree meets only finitely many summands (also after shifting by one).
pub(super) fn family(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "source route")?;
    let s = &data["source"];
    fields(
        s,
        "model coefficients grading assembly differential head positive negative",
    )?;
    need(
        s["model"] == "split_blocks_v1"
            && s["coefficients"] == "Q"
            && s["grading"] == "cohomological"
            && s["assembly"] == "degreewise_direct_sum"
            && s["differential"] == json!([[0, 0, 0], [1, 0, 0], [0, 0, 0]]),
        "unsupported split presentation",
    )?;
    let head = array(&s["head"])?;
    need(head.len() <= 14, "head extent")?;
    let mut bars = vec![];
    let mut events = vec![];
    let mut stable = Some(0);
    for (b, block) in head
        .iter()
        .chain([&s["positive"], &s["negative"]])
        .enumerate()
    {
        fields(block, "degree x y z")?;
        let once = b < head.len();
        let coeff = |key: &str| -> Res<[i32; 3]> {
            let w = &block[key];
            if once {
                return Ok([int(w, -9999, 9999)?, 0, 0]);
            }
            need(array(w)?.len() == 2, "affine pair")?;
            Ok([int(&w[0], -9999, 9999)?, int(&w[1], -9999, 9999)?, 0])
        };
        let mut degree = coeff("degree")?;
        need(
            once || degree[1] != 0,
            "tail degree must have finite fibres",
        )?;
        degree[0] += 1;
        let (mut x, y, z) = (coeff("x")?, coeff("y")?, coeff("z")?);
        let delay = [y[0] - x[0], y[1] - x[1]];
        need(
            delay[0] > 0 && delay[1] >= 0,
            "delay must be positive for the full tail",
        )?;
        stable = if delay[1] == 0 {
            stable.map(|r: i32| r.max(delay[0] + 1))
        } else {
            None
        };
        let index = if b <= head.len() {
            [b as i32, i32::from(!once)]
        } else {
            [-1, -1]
        };
        events.push(json!({"index":index,"page":delay,"bars":[2*b,2*b+1]}));
        x[0] += 1;
        for mut interval in [bar(degree, Some(x), y), bar(degree, None, z)] {
            if once {
                interval["domain"] = json!("one");
            }
            bars.push(interval);
        }
    }
    let boardman = prove(bars, "8.2", route(data)?, m)?;
    let facts = &boardman["evidence"]["result"]["proof"]["facts"]["couple"];
    need(
        facts["uniform_stable_from"] == json!(stable),
        "inconsistent uniform bound",
    )?;
    Ok(
        json!({"events":events,"boardman":boardman,"summary":{"scope":"all_integer_blocks",
        "assembly":"degreewise_direct_sum","target":"colimit","strong_convergence":true,
        "uniform_stable_from":stable}}),
    )
}
