//! Compare finite flag schedules with integral contractions, translated towers,
//! and a block of the registered nonuniform family. The indexed couple is
//! certified separately. A sampled page never proves a tail assertion.
use super::*;
use crate::{composition, schur};
use num_traits::{One, Zero};

const GOAL: &str = "encabulator/solver-goal-v1";

fn leaf(goal: V, m: &mut Meter) -> Res<V> {
    let evidence = solver_leaf(&goal, m)?;
    Ok(json!({"goal":goal,"evidence":evidence}))
}

fn pages(complex: &V, filtration: &V, m: &mut Meter) -> Res<V> {
    leaf(
        json!({"format":GOAL,"kind":"spectral.page_ranks","method":"filtered_page_ranks",
        "ring":"Q","complex":complex,"filtration":filtration}),
        m,
    )
}

fn conclusion(pair: &V) -> &V {
    &pair["evidence"]["result"]["conclusion"]
}

fn proof(pair: &V) -> &V {
    &pair["evidence"]["result"]["proof"]
}

// After the last recorded page, the differential is permanently zero.
fn page(pair: &V, r: usize) -> Res<&V> {
    let c = conclusion(pair);
    let last = idx(&c["stable_from"], 33)?;
    array(&c["pages"])?
        .get(r.min(last))
        .ok_or_else(|| "missing stable page".into())
}

fn support(pair: &V, r: usize) -> Res<Vec<&[V]>> {
    let r = r.min(idx(&conclusion(pair)["stable_from"], 33)?);
    let mut out = vec![];
    for cell in array(&proof(pair)["cells"])? {
        if cell[0] == r && cell[3] != 0 {
            out.push(&array(cell)?[1..]);
        }
    }
    Ok(out)
}

// Degree-local Schur matrices have target rows. Spectral solvers expect
// columns in a single ambient basis, including zero maps out of the last degree.
fn assemble(raw: &V, from: &[V], to: &[V], shift: usize) -> Res<V> {
    let offsets = |groups: &[V]| -> Res<Vec<usize>> {
        let mut offsets = vec![0];
        for row in groups {
            offsets.push(offsets.last().unwrap() + array(row)?.len());
        }
        Ok(offsets)
    };
    let x = offsets(from)?;
    let y = offsets(to)?;
    let matrices = array(raw)?;
    need(
        from.len() == to.len() && matrices.len() + shift == from.len(),
        "map extent",
    )?;
    let mut columns = vec![vec![json!("0"); y[to.len()]]; x[from.len()]];
    for (j, matrix) in matrices.iter().enumerate() {
        let rows = array(matrix)?;
        let k = j + shift;
        need(rows.len() == y[k + 1] - y[k], "map target")?;
        for (i, row) in rows.iter().enumerate() {
            let entries = array(row)?;
            need(entries.len() == x[j + 1] - x[j], "map source")?;
            for (l, value) in entries.iter().enumerate() {
                columns[x[j] + l][y[k] + i] = value.clone();
            }
        }
    }
    Ok(json!(columns))
}

// Called only after normalize/conclusion have checked the coefficient bounds,
// degree shapes and componentwise inequalities, including both infinite tails.
fn level(s: &V, n: i32, j: usize, i: usize) -> Res<i128> {
    let coeff =
        |w: &V| -> Res<i128> { Ok(i128::from(int(&w[j][i], -1_000_000_000, 1_000_000_000)?)) };
    let base = coeff(&s["weights"])?;
    let family = &s["index"];
    if n == 0 || family.is_null() {
        return Ok(base);
    }
    let n = i128::from(n);
    if let Some(head) = family.get("head") {
        let head = array(head)?;
        let radius = (head.len() / 2) as i128;
        if n.abs() <= radius {
            return coeff(&head[2 * (n.unsigned_abs() as usize - 1) + usize::from(n < 0)]);
        }
        let tail = &family[if n > 0 { "positive" } else { "negative" }];
        let t = n.abs() - radius - 1;
        // |n| <= 10^6 and degree <= 3, hence all values fit i128.
        let mut weight = 0;
        for term in array(tail)?.iter().rev() {
            weight = weight * t + coeff(term)?;
        }
        Ok(weight)
    } else {
        Ok(base + coeff(&family["linear"])? * n + coeff(&family["absolute"])? * n.abs())
    }
}

fn schur_block(s: &V, n: i32, m: &mut Meter) -> Res<V> {
    let groups = array(&s["weights"])?;
    let mut degrees = vec![];
    let mut filtration = vec![];
    for (j, row) in groups.iter().enumerate() {
        for i in 0..array(row)?.len() {
            let p = level(s, n, j, i)?;
            need(
                (-16..=16).contains(&p),
                "selected block exceeds filtration support",
            )?;
            degrees.push(j);
            filtration.push(p as i32);
        }
    }
    let d = assemble(&s["differentials"], groups, groups, 1)?;
    pages(
        &json!({"grading":"cochain","degrees":degrees,"d":d}),
        &json!(filtration),
        m,
    )
}

fn induce(from: &V, to: &V, map: V, r: usize, m: &mut Meter) -> Res<V> {
    let (a, b) = (&from["goal"], &to["goal"]);
    let witness = leaf(
        json!({"format":GOAL,"kind":"spectral.page","method":"filtered_lifts",
       "ring":"Q","page":r,"complex":a["complex"],"filtration":a["filtration"],
       "target":{"complex":b["complex"],"filtration":b["filtration"]},"map":map}),
        m,
    )?;
    let c = conclusion(&witness);
    let e1 = page(from, r)?;
    need(
        c["map_rank"] == e1[1]
            && c["dimension"] == e1[1]
            && c["d_rank"] == e1[2]
            && c["next_dimension"] == page(from, r + 1)?[1],
        "page comparison rank",
    )?;
    Ok(witness)
}

fn inverse_maps(a: &V, b: &V, n: usize, m: &mut Meter) -> Res<()> {
    let u = cols(a, n, n, m)?;
    let v = cols(b, n, n, m)?;
    need(
        [&u, &v]
            .iter()
            .all(|w| w.len() == n && w.iter().all(|c| c.len() == n)),
        "induced map shape",
    )?;
    m.charge(n * n * n)?;
    // Both maps are n by n over Q, so a one-sided inverse is two-sided.
    for (j, column) in v.iter().enumerate() {
        for i in 0..n {
            let entry: Q = u.iter().zip(column).map(|(x, y)| &x[i] * y).sum();
            need(
                if i == j {
                    entry.is_one()
                } else {
                    entry.is_zero()
                },
                "induced maps not inverse",
            )?;
        }
    }
    Ok(())
}

fn schur_pages(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "source block")?;
    let s = &data["source"];
    let receipt = prepare(s, m)?;
    let mut result = compare(s, &receipt, &data["block"], 1, m)?;
    result["schur"] = receipt;
    Ok(result)
}

pub(super) fn prepare(s: &V, m: &mut Meter) -> Res<V> {
    fields(s, "kind ring weights differentials degree pivot rhs index")?;
    let x = array(&s["weights"])?;
    let mut size = 0;
    for row in x {
        size += array(row)?.len();
        need(size <= 12, "finite page support")?;
    }
    let normalized = composition::integral::normalize(s)?;
    let mut cert = schur::solve(&normalized, m)?;
    schur::check(&normalized, &cert, m)?;
    let root = composition::integral::conclusion(s, &cert)?;
    let obj = cert.as_object_mut().ok_or("Schur evidence")?;
    let response = json!({"smith":obj.remove("smith"),"response":obj.remove("response")});
    Ok(json!({"root":root,"response":response,"contraction":cert}))
}

pub(super) fn compare(s: &V, receipt: &V, block: &V, r: usize, m: &mut Meter) -> Res<V> {
    let n = int(block, -1_000_000, 1_000_000)?;
    need(
        !s["index"].is_null() || n == 0,
        "finite source has only block zero",
    )?;
    need((1..=63).contains(&r), "comparison page outside 1..63")?;
    let x = array(&s["weights"])?;
    let (root, cert) = (&receipt["root"], &receipt["contraction"]);
    let cancelled = idx(&root["cancelled"], 6)?;
    let reduced = &root["reduced"];
    let y = array(&reduced["weights"])?;
    let before = schur_block(s, n, m)?;
    let after = schur_block(reduced, n, m)?;
    let (a, b) = (page(&before, 0)?, page(&after, 0)?);
    need(
        idx(&a[1], 12)? == idx(&b[1], 12)? + 2 * cancelled
            && idx(&a[2], 12)? == idx(&b[2], 12)? + cancelled,
        "wrong E0 change",
    )?;
    let end = idx(&conclusion(&before)["stable_from"], 33)?.max(1);
    need(
        idx(&conclusion(&after)["stable_from"], 33)?.max(1) == end,
        "stability mismatch",
    )?;
    for r in 1..=end {
        need(
            array(page(&before, r)?)?[1..] == array(page(&after, r)?)?[1..]
                && support(&before, r)? == support(&after, r)?,
            "different transferred page ranks",
        )?;
    }
    let projection = induce(
        &before,
        &after,
        assemble(&cert["projection"], x, y, 0)?,
        r,
        m,
    )?;
    let inclusion = induce(
        &after,
        &before,
        assemble(&cert["inclusion"], y, x, 0)?,
        r,
        m,
    )?;
    for (r, key) in [(r, "page"), (r + 1, "next")] {
        inverse_maps(
            &proof(&projection)["comparison"][key],
            &proof(&inclusion)["comparison"][key],
            idx(&page(&before, r)?[1], 12)?,
            m,
        )?;
    }
    Ok(
        json!({"pages":before,"reduced_pages":after,"projection":projection,"inclusion":inclusion,
        "summary":{"scope":"selected_rational_block","block":n,"cancelled":cancelled,
        "status":if cancelled==0 {"no_cancellation"} else {"compressed"},
        "integral_member":root["image_member"],"from_page":1,
        "stable_dimension":conclusion(&before)["stable_dimension"]}}),
    )
}

// Bidegrees may be listed in different basis order. Compare multiplicities,
// not just the total dimension of the surviving block.
fn compare_cells(schedule: &V, r: usize, page_basis: &V) -> Res<()> {
    let positions = array(&page_basis["bidegrees"])?;
    let mut total = 0;
    for cell in support(schedule, r)? {
        let dim = idx(&cell[2], 12)?;
        let count = positions
            .iter()
            .filter(|v| v[0] == cell[0] && v[1] == cell[1])
            .count();
        need(count == dim, "tower bidegree mismatch")?;
        total += dim;
    }
    need(total == positions.len(), "unmatched tower bidegrees")
}

fn boardman_pages(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "tower")?;
    let g = &data["tower"];
    let ranks = pages(&g["complex"], &g["filtration"], m)?;
    let mut result = compare_tower(g, &ranks, m)?;
    result["pages"] = ranks;
    Ok(result)
}

/// Reuse an already verified finite schedule only for its own block.
pub(super) fn compare_tower(g: &V, ranks: &V, m: &mut Meter) -> Res<V> {
    let source = &ranks["goal"];
    need(
        source["complex"] == g["complex"] && source["filtration"] == g["filtration"],
        "tower on different block",
    )?;
    need(
        matches!(
            g["method"].as_str(),
            Some("boardman_half" | "boardman_whole")
        ),
        "translated tower required",
    )?;
    let tower = leaf(g.clone(), m)?;

    let c = conclusion(&tower);
    let p = proof(&tower);
    let stable = idx(&conclusion(ranks)["stable_from"], 33)?;
    let h = array(&p["block"]["cohomology"])?.len();
    need(
        stable <= idx(&c["uniform_stable_by"], 33)?
            && conclusion(ranks)["stable_dimension"] == h
            && c["translated_strong"] == true
            && c["boardman_applied"] == false,
        "tower comparison failed",
    )?;
    compare_cells(ranks, 1, &p["cycle_tower"]["E1"])?;
    compare_cells(ranks, stable, &p["block"]["stable"])?;
    if g["compute_W"] == true {
        let rows: Vec<_> = array(&p["whole_plane"]["towers"])?
            .iter()
            .map(|row| json!([row["level"], row["dimensions"]]))
            .collect();
        need(
            c["W_zero"] == true && proof(ranks)["block_8_7"] == json!(rows),
            "Boardman (8.7) kernel/image mismatch",
        )?;
    }
    Ok(json!({"tower":tower,
        "summary":{"scope":"translated_tower","index_set":p["index_set"],
        "stable_from":stable,"stable_dimension":h,"translated_strong":c["translated_strong"],
        "boardman_applied":c["boardman_applied"],"RE_infty_zero":c["RE_infty_zero"],
        "W_zero":c["W_zero"],"obligations":p["obligations"]}}))
}

fn family_pages(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "source block route")?;
    let source = &data["source"];
    let registered = composition::registry();
    need(
        source == &registered["source"],
        "unregistered filtered family",
    )?;
    let n = int(&data["block"], -16, 7)?;
    let route = &data["route"];
    need(
        matches!(route.as_str(), Some("direct" | "crossing")),
        "obstruction route",
    )?;

    // The registered source uses (1,n) and (1,n,|n|). The four bars use
    // (1,k,k²), k >= 0. Negative indices start at n = -1 for k = 0.
    let eval = |v: &V, x: i32, y: i32| -> Res<i32> {
        let a = int(&v[0], -2, 2)? + int(&v[1], -2, 2)? * x;
        Ok(if array(v)?.len() == 2 {
            a
        } else {
            a + int(&v[2], -2, 2)? * y
        })
    };
    let at = |v: &V| -> Res<Vec<i32>> { array(v)?.iter().map(|w| eval(w, n, n.abs())).collect() };
    let deg = at(&source["degrees"])?;
    let p = at(&source["levels"])?;
    let rows = array(&source["differential"])?;
    let d: Vec<Vec<_>> = (0..deg.len())
        .map(|i| rows.iter().map(|row| row[i].to_string()).collect())
        .collect();
    let ranks = pages(
        &json!({"grading":"cochain","degrees":deg,"d":d}),
        &json!(p),
        m,
    )?;
    let couple = &registered["couple"];
    let (b, k) = if n < 0 { (2, -n - 1) } else { (0, n) };
    let bar = &couple["bars"][b];
    let ray = &couple["bars"][b + 1];
    let value = |v: &V| eval(v, k, k * k);
    need(
        value(&bar["left"])? == p[0] + 1
            && value(&bar["right"])? == p[1]
            && value(&bar["degree"])? == deg[1]
            && deg[1] == deg[0] + 1
            && ray["left"].is_null()
            && value(&ray["right"])? == p[2]
            && value(&ray["degree"])? == deg[2],
        "block does not match registered bars",
    )?;
    let r = (p[1] - p[0]) as usize;
    let c = conclusion(&ranks);
    need(
        c["stable_from"] == r + 1
            && c["stable_dimension"] == 1
            && page(&ranks, r)? == &json!([r, 3, 1])
            && support(&ranks, r + 1)?
                == vec![&[json!(p[2]), json!(deg[2] - p[2]), json!(1), json!(0)][..]]
            && array(&proof(&ranks)["cells"])?.contains(&json!([r, p[0], deg[0] - p[0], 1, 1])),
        "block differential or survivor disagrees with bars",
    )?;

    // This leaf uses the *entire* registered couple, never the sampled
    // schedule. Transferring its conclusion to the source requires the
    // separate formal composition theorem.
    let boardman = leaf(
        json!({"format":GOAL,"kind":"convergence.strong","method":"convergence_boardman",
        "data":{"couple":couple,"theorem":"8.2","obstruction":route,"target":"colimit"}}),
        m,
    )?;
    let a = conclusion(&boardman);
    need(
        a["scope"] == "all_degrees_of_input_family"
            && a["boardman_applied"] == true
            && a["strong_convergence"] == true
            && a["obstruction_route"] == *route,
        "missing indexed Boardman conclusion",
    )?;
    Ok(json!({"pages":ranks,"boardman":boardman,
        "summary":{"scope":"selected_block_and_registered_couple","block":n,"parameter":k,
        "bar_indices":[b,b+1],"differential_page":r,"stable_from":r+1,"stable_dimension":1,
        "couple_strong":a["strong_convergence"],"source_transfer":"requires_formal_composition"}}))
}

pub(super) fn solve(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    match op {
        "schur_pages" => schur_pages(data, m),
        "boardman_pages" => boardman_pages(data, m),
        "family_pages" => family_pages(data, m),
        _ => Err("unknown page bridge".into()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn example(op: &str) -> V {
        let cases: V =
            serde_json::from_str(include_str!("../../data/shtuka/bridges.json")).unwrap();
        cases[op]["data"].clone()
    }

    fn run(op: &str, data: &V) -> V {
        super::super::run("solve", &json!({"operation":op,"data":data})).unwrap()["result"].clone()
    }

    #[test]
    fn smith_obstruction_survives_rational_comparison() {
        let input = example("schur_pages");
        let answer = run("schur_pages", &input);
        assert_eq!(answer["summary"]["cancelled"], 1);
        assert_eq!(answer["summary"]["integral_member"], false);
        assert_eq!(answer["schur"]["root"]["smith_diagonal"], json!(["1", "2"]));
        assert_eq!(answer["pages"]["goal"]["filtration"], json!([2, 2, 2, 5]));
        assert_eq!(
            answer["reduced_pages"]["goal"]["complex"]["d"],
            json!([["0", "2"], ["0", "0"]])
        );
        assert_eq!(
            conclusion(&answer["pages"])["pages"],
            json!([[0, 4, 1], [1, 2, 0], [2, 2, 0], [3, 2, 1], [4, 0, 0]])
        );
        assert_eq!(conclusion(&answer["projection"])["map_rank"], 2);
    }

    #[test]
    fn unit_nonunit_and_late_differential() {
        let mut input = json!({"source":{"kind":"integral_schur","ring":"Z","degree":0,
            "weights":[[0],[0]],"differentials":[[["1"]]],"pivot":null,"rhs":["1"],"index":null},"block":0});
        let empty = run("schur_pages", &input);
        assert_eq!(
            conclusion(&empty["reduced_pages"])["pages"],
            json!([[0, 0, 0]])
        );
        assert_eq!(empty["summary"]["integral_member"], true);
        input["source"]["differentials"][0][0][0] = json!("2");
        let torsion = run("schur_pages", &input);
        assert_eq!(torsion["summary"]["integral_member"], false);
        assert_eq!(torsion["summary"]["status"], "no_cancellation");
        input["source"]["differentials"][0][0][0] = json!("1");
        input["source"]["weights"][1][0] = json!(1);
        let late = run("schur_pages", &input);
        assert_eq!(late["summary"]["status"], "no_cancellation");
        assert_eq!(conclusion(&late["pages"])["stable_from"], 2);
    }

    #[test]
    fn exceptional_head_and_two_tail_origins() {
        let mut input = example("schur_pages");
        input["source"]["index"] = json!({"assembly":"product",
            "head":[[[0,0],[0,2]],[[0,0],[0,3]]],
            "positive":[[[0,0],[0,4]],[[0,0],[0,2]]],
            "negative":[[[0,0],[0,5]],[[0,0],[0,2]],[[0,0],[0,1]]]});
        for (n, p) in [(0, 1), (1, 2), (-1, 3), (2, 4), (-2, 5), (3, 6), (-3, 8)] {
            input["block"] = json!(n);
            let out = run("schur_pages", &input);
            assert_eq!(out["reduced_pages"]["goal"]["filtration"], json!([0, p]));
        }
        // A nonselected, unfiltered tail invalidates the contraction.
        input["source"]["index"]["positive"][1][1][1] = json!(-1);
        assert!(solve("schur_pages", &input, &mut Meter::new(10_000_000, 65536)).is_err());
    }

    #[test]
    fn translated_tower_does_not_apply_boardman() {
        let mut input = example("boardman_pages");
        let with_w = run("boardman_pages", &input);
        assert_eq!(with_w["summary"]["W_zero"], true);
        assert_eq!(with_w["summary"]["boardman_applied"], false);
        assert_eq!(
            proof(&with_w["pages"])["block_8_7"],
            json!([[1, [1, 1]], [2, [1]]])
        );
        input["tower"].as_object_mut().unwrap().remove("compute_W");
        let no_w = run("boardman_pages", &input);
        assert!(no_w["summary"]["W_zero"].is_null());
        assert_eq!(no_w["summary"]["obligations"], json!(["W", "theorem_8_2"]));
        input["tower"]["method"] = json!("boardman_half");
        assert_eq!(
            run("boardman_pages", &input)["summary"]["obligations"],
            json!(["theorem_7_1"])
        );
    }

    #[test]
    fn registered_family_matches_both_rays() {
        let mut input = example("family_pages");
        for n in -16_i32..=7 {
            input["block"] = json!(n);
            input["route"] = json!(if n % 2 == 0 { "crossing" } else { "direct" });
            let a = run("family_pages", &input);
            assert_eq!(a["summary"]["differential_page"], 1 + n.abs());
            assert_eq!(a["summary"]["couple_strong"], true);
        }
        input["source"]["degrees"][0][0] = json!(1);
        assert!(solve("family_pages", &input, &mut Meter::new(10_000_000, 65536)).is_err());
    }

    #[test]
    fn shared_budget_reaches_every_bridge() {
        for op in ["family_pages", "schur_pages", "boardman_pages"] {
            assert!(solve(op, &example(op), &mut Meter::new(1, 65536)).is_err());
        }
    }
}
